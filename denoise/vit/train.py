"""
Train the MAE-ST center-frame denoiser.

Self-supervised: predict the (held-out) noisy center frame from its temporal
context. Loss = 0.5*L1 + 0.5*L2 over the valid (unpadded) region only, so the
edge padding doesn't dominate. No clean target exists -- the supervision is the
noisy center frame itself, which is unbiased because its noise is independent of
the context (white temporal noise, per the gate).
"""
import argparse, os, time, sys
import numpy as np
import torch
from torch.utils.data import DataLoader

sys.path.insert(0, os.path.dirname(__file__))
from model import MAEST_Denoiser, load_pretrained_encoder
from dataset import VoltageWindowDataset
from epoch_eval import run_epoch_eval


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", default="aligned_to_session")
    ap.add_argument("--acqs", default="", help="comma-separated acq numbers to TRAIN on (e.g. 00001,00002); empty=all")
    ap.add_argument("--k", type=int, default=4, help="context half-window (T=2k frames)")
    ap.add_argument("--epochs", type=int, default=40)
    ap.add_argument("--batch_size", type=int, default=16)
    ap.add_argument("--lr", type=float, default=2e-4)
    ap.add_argument("--patch", type=int, default=16)
    ap.add_argument("--dim", type=int, default=768)
    ap.add_argument("--depth", type=int, default=12)
    ap.add_argument("--pretrained", action="store_true", help="warm-start encoder from VideoMAE (ablation)")
    ap.add_argument("--amp", action="store_true")
    # ROI-mean preservation auxiliary control (guards against denoising away real
    # signal). OFF by default so existing baseline chains stay pure on resume; the
    # aux ablation opts in explicitly (--aux_corr 0.1 --aux_mse 0.05 --grad_clip 1.0).
    ap.add_argument("--aux_corr", type=float, default=0.0,
                    help="weight on (1-corr) between input/output ROI-mean traces (shape preservation)")
    ap.add_argument("--aux_mse", type=float, default=0.0,
                    help="weight on ROI-mean MSE input vs output (amplitude+DC preservation; fixes flicker)")
    ap.add_argument("--grad_clip", type=float, default=0.0,
                    help="max grad norm (<=0 disables); guards against the SUPPORT-style NaN cliff")
    # MULTI-TASK: temporal whole-frame (subthreshold) + spatial N2V blind-spot (spikes)
    ap.add_argument("--multitask", action="store_true",
                    help="train both the temporal (subthreshold) and spatial-blind-spot (spike) regimes")
    ap.add_argument("--lam_temporal", type=float, default=1.0, help="weight on the temporal regime loss")
    ap.add_argument("--lam_spatial", type=float, default=1.0, help="weight on the spatial-blind-spot loss")
    ap.add_argument("--mask_frac", type=float, default=0.015, help="fraction of center pixels blind-spotted per sample")
    ap.add_argument("--max_frames", type=int, default=0)
    ap.add_argument("--results_dir", default="/scratch/sd5963/voltage_denoising_2026/denoise/results_vit")
    ap.add_argument("--exp", default="vit_subthresh")
    ap.add_argument("--workers", type=int, default=8)
    opt = ap.parse_args()

    dev = "cuda" if torch.cuda.is_available() else "cpu"
    os.makedirs(f"{opt.results_dir}/{opt.exp}", exist_ok=True)
    print(f"device={dev} opt={vars(opt)}")

    acqs = [a for a in opt.acqs.split(",") if a] or None
    ds = VoltageWindowDataset(stage=opt.stage, k=opt.k, max_frames=opt.max_frames, acqs=acqs,
                              multitask=opt.multitask, mask_frac=opt.mask_frac)
    dl = DataLoader(ds, batch_size=opt.batch_size, shuffle=True,
                    num_workers=opt.workers, pin_memory=True, drop_last=True,
                    persistent_workers=opt.workers > 0)
    # save normalization + geometry for inference
    np.savez(f"{opt.results_dir}/{opt.exp}/norm.npz",
             mean=ds.mean, std=ds.std, k=opt.k, img_size=ds.img_size,
             offsets=np.array(ds.offsets, dtype=object), patch=opt.patch)

    model = MAEST_Denoiser(img_size=ds.img_size, patch=opt.patch, n_context=2 * opt.k,
                           dim=opt.dim, depth=opt.depth).to(dev)
    if opt.pretrained:
        try:
            n, tot = load_pretrained_encoder(model)
            print(f"[pretrained] warm-started {n} tensors")
        except Exception as e:
            print(f"[pretrained] FAILED ({e}); continuing from scratch")
    print("params(M):", sum(p.numel() for p in model.parameters()) / 1e6)

    opt_ = torch.optim.AdamW(model.parameters(), lr=opt.lr, weight_decay=0.05)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt_, opt.epochs * len(dl))
    scaler = torch.amp.GradScaler('cuda', enabled=opt.amp)
    # valid (unpadded) region mask
    (py, px) = ds.offsets[0]
    H, W = ds.img_size
    vy = slice(py, H - (H - 150 - py)); vx = slice(px, W - (W - 382 - px))

    # ROI masks for the auxiliary preservation control: load roi_masks (19,150,382)
    # from extracted.pkl, place into the padded (H,W) frame at the same offset the
    # dataset uses (zeros elsewhere). Parameter-free pooling tensors on GPU.
    use_aux = (opt.aux_corr > 0) or (opt.aux_mse > 0)
    Mt = At = None
    if use_aux:
        import pickle
        roi = pickle.load(open("/scratch/sd5963/voltage_denoising_2026/data/extracted.pkl", "rb"))["roi_masks"]
        Mnp = np.zeros((roi.shape[0], H, W), np.float32)
        Mnp[:, py:py + 150, px:px + 382] = (roi > 0).astype(np.float32)
        Mt = torch.from_numpy(Mnp).to(dev)                  # (R,H,W)
        At = Mt.reshape(roi.shape[0], -1).sum(1).clamp_min(1.0)  # (R,)
        print(f"[aux] ROI-mean control on: {roi.shape[0]} ROIs, "
              f"aux_corr={opt.aux_corr} aux_mse={opt.aux_mse} grad_clip={opt.grad_clip}", flush=True)

    # ---- RESUME: load model+optimizer+scaler+sched+epoch from last.ckpt if present ----
    ckpt_path = f"{opt.results_dir}/{opt.exp}/last.ckpt"
    start_ep = 0
    if os.path.exists(ckpt_path):
        ck = torch.load(ckpt_path, map_location=dev)
        model.load_state_dict(ck["model"]); opt_.load_state_dict(ck["opt"])
        scaler.load_state_dict(ck["scaler"]); sched.load_state_dict(ck["sched"])
        start_ep = ck["epoch"] + 1
        print(f"[resume] loaded {ckpt_path}: continuing from epoch {start_ep}", flush=True)

    n_skipped = 0
    for ep in range(start_ep, opt.epochs):
        model.train(); t0 = time.time(); run = 0.0; run_aux = 0.0
        for bi, batch in enumerate(dl):
            if opt.multitask:
                ctx, tgt, center_in, smask = batch
                center_in = center_in.to(dev, non_blocking=True)
                smask = smask.to(dev, non_blocking=True)
            else:
                ctx, tgt = batch
            ctx, tgt = ctx.to(dev, non_blocking=True), tgt.to(dev, non_blocking=True)
            with torch.amp.autocast('cuda', enabled=opt.amp):
                pred = model(ctx)                          # TEMPORAL (subthreshold) regime
                p = pred[..., vy, vx]; g = tgt[..., vy, vx]
                recon = 0.5 * (p - g).abs().mean() + 0.5 * ((p - g) ** 2).mean()
                # SPATIAL blind-spot (spike) regime: model sees the blind-spotted center
                # frame; loss scored ONLY at the masked pixels (so it can't copy noise).
                spatial = torch.zeros((), device=dev)
                if opt.multitask:
                    pred_s = model(ctx, center_in)
                    ps = pred_s[..., vy, vx]
                    mf = smask[..., vy, vx].to(ps.dtype)
                    denom = mf.sum().clamp_min(1.0)
                    d = ps - g
                    spatial = (0.5 * (d.abs() * mf).sum() + 0.5 * ((d * d) * mf).sum()) / denom
            # ---- ROI-mean preservation aux (computed in fp32, outside autocast) ----
            aux = torch.zeros((), device=dev)
            if use_aux:
                pf = pred[:, 0].float(); gf = tgt[:, 0].float()          # (B,H,W)
                rp = torch.einsum('bhw,rhw->br', pf, Mt) / At            # (B,R) pred ROI-mean
                rt = torch.einsum('bhw,rhw->br', gf, Mt) / At            # (B,R) input ROI-mean
                if opt.aux_corr > 0 and rp.shape[0] > 1:
                    pc = rp - rp.mean(0, keepdim=True); tc = rt - rt.mean(0, keepdim=True)
                    corr = (pc * tc).sum(0) / (torch.sqrt((pc * pc).sum(0) * (tc * tc).sum(0)) + 1e-6)
                    aux = aux + opt.aux_corr * (1.0 - corr.mean())
                if opt.aux_mse > 0:
                    aux = aux + opt.aux_mse * ((rp - rt) ** 2).mean()
            loss = opt.lam_temporal * recon + opt.lam_spatial * spatial + aux
            opt_.zero_grad(set_to_none=True)
            scaler.scale(loss).backward()
            # ---- stability: grad-clip + skip step on non-finite loss ----
            if opt.grad_clip > 0:
                scaler.unscale_(opt_)
                torch.nn.utils.clip_grad_norm_(model.parameters(), opt.grad_clip)
            if torch.isfinite(loss):
                scaler.step(opt_)
            else:
                n_skipped += 1
            scaler.update(); sched.step()
            run += float(recon.item())
            run_aux += (float(spatial.item()) if opt.multitask else (float(aux.item()) if use_aux else 0.0))
            if bi % 100 == 0:
                extra = (f"spatial={float(spatial.item()):.4f}" if opt.multitask
                         else f"aux={float(aux.item()):.4f}")
                print(f"  ep{ep} b{bi}/{len(dl)} recon={recon.item():.4f} {extra} "
                      f"lr={sched.get_last_lr()[0]:.2e} skipped={n_skipped}", flush=True)
        ep_time = time.time() - t0
        train_loss = run / len(dl)            # recon-only, comparable to prior runs
        aux_loss = run_aux / len(dl)
        torch.save(model.state_dict(), f"{opt.results_dir}/{opt.exp}/model_{ep}.pth")
        # resumable checkpoint (full optimizer state)
        torch.save(dict(model=model.state_dict(), opt=opt_.state_dict(),
                        scaler=scaler.state_dict(), sched=sched.state_dict(), epoch=ep),
                   ckpt_path)
        print(f"[ep {ep}] mean_loss={train_loss:.4f} aux={aux_loss:.4f} skipped={n_skipped} "
              f"{ep_time:.0f}s -> saved model_{ep}.pth", flush=True)
        # per-epoch 3-split metrics (train-subset / val / test)
        try:
            run_epoch_eval(model, ep, opt.stage, ds.mean, ds.std, opt.k, ds.img_size,
                           opt.results_dir, opt.exp, dev,
                           global_step=(ep + 1) * len(dl), train_loss=train_loss,
                           lr=sched.get_last_lr()[0], epoch_time=ep_time)
        except Exception as e:
            print(f"[eval ep{ep}] FAILED: {e}", flush=True)
    print("DONE")


if __name__ == "__main__":
    main()

"""Frozen clean TimeSFormer + constrained low-res event residual.

The old temporal TimeSFormer gives the best looking movie, but it underestimates
single-frame spikelets because the center frame is hidden. This experiment freezes
that clean baseline and trains only a small same-frame event branch:

    out = frozen_temporal_baseline(window) + event_residual(center_frame, baseline)

The event residual is intentionally constrained:
  * center-frame input passes through a Laine blind-spot stack
  * residual is predicted at low spatial resolution, then bilinear-upsampled
  * a scalar gate starts almost closed
  * sparsity, quiet-region, and TV penalties discourage random white spots

This is not a generic spike add-back filter; it is a trainable image prior whose
residual path is too low-rank/spatially smooth to paint per-pixel speckle.
"""
import argparse
import os
import sys
import time

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import DataLoader, WeightedRandomSampler
import tifffile

sys.path.insert(0, os.path.dirname(__file__))
from dataset import VoltageWindowDataset, pad_to
from laine import LaineBlindSpot


def _as_bool(v):
    if isinstance(v, np.ndarray):
        v = v.item()
    if isinstance(v, str):
        return v.lower() in {"1", "true", "yes"}
    return bool(v)


def build_supportformer_from_norm(norm_path, ckpt_path, dev):
    z = np.load(norm_path, allow_pickle=True)
    k = int(z["k"])
    img_size = tuple(int(v) for v in z["img_size"])
    arch = str(z["arch"]) if "arch" in z.files else "v1"
    T = 2 * k + 1
    if arch != "v3":
        raise ValueError(f"constrained_event currently expects arch=v3 baseline, got {arch!r}")

    from model_v3 import SUPPORTFormerV3
    model = SUPPORTFormerV3(
        in_channels=T,
        img_size=img_size,
        patch=int(z["patch"]),
        dim=int(z["dim"]),
        depth=int(z["depth_tf"]),
        heads=int(z["heads"]),
        backbone=str(z["backbone"]) if "backbone" in z.files else "joint",
        use_spike=_as_bool(z["spike_head"]) if "spike_head" in z.files else False,
        laine_ch=int(z["laine_ch"]) if "laine_ch" in z.files else 48,
        center_mode=str(z["center_mode"]) if "center_mode" in z.files else "blind",
        residual_scale=float(z["residual_scale"]) if "residual_scale" in z.files else 0.25,
    ).to(dev)
    model.load_state_dict(torch.load(ckpt_path, map_location=dev), strict=True)
    model.eval()
    for p in model.parameters():
        p.requires_grad_(False)
    return model, z


class LowResEventBranch(nn.Module):
    def __init__(self, laine_ch=48, feat=32, hidden=48, pool=4, res_scale=0.50,
                 gate_init=-4.0, head_init_std=0.0, gate_floor=0.0,
                 positive=False, head_init_bias=0.0):
        super().__init__()
        self.pool = int(pool)
        self.res_scale = float(res_scale)
        self.gate_floor = float(gate_floor)
        self.positive = bool(positive)
        self.bs = LaineBlindSpot(cin=1, ch=laine_ch, out_ch=feat)
        self.enc = nn.Sequential(
            nn.Conv2d(feat + 1, hidden, 3, padding=1),
            nn.GELU(),
            nn.Conv2d(hidden, hidden, 3, padding=1),
            nn.GELU(),
        )
        self.low = nn.Sequential(
            nn.Conv2d(hidden, hidden, 3, padding=1),
            nn.GELU(),
            nn.Conv2d(hidden, hidden, 3, padding=1),
            nn.GELU(),
        )
        self.head = nn.Conv2d(hidden, 1, 1)
        self.gate = nn.Parameter(torch.tensor(float(gate_init)))
        if head_init_std > 0:
            nn.init.normal_(self.head.weight, std=float(head_init_std))
            nn.init.constant_(self.head.bias, float(head_init_bias))
        else:
            nn.init.zeros_(self.head.weight)
            nn.init.constant_(self.head.bias, float(head_init_bias))

    def forward(self, center, base):
        feat = self.bs(center)
        x = self.enc(torch.cat([feat, base.detach()], dim=1))
        if self.pool > 1:
            x = F.avg_pool2d(x, self.pool, self.pool, ceil_mode=True)
        x = self.low(x)
        raw = self.head(x)
        # Positive voltage events should only add energy. A sigmoid head avoids the
        # dead-gradient-at-zero problem of ReLU while remaining amplitude bounded.
        res = torch.sigmoid(raw) if self.positive else torch.tanh(raw)
        if res.shape[-2:] != center.shape[-2:]:
            res = F.interpolate(res, size=center.shape[-2:], mode="bilinear", align_corners=False)
        gate = self.gate_floor + (1.0 - self.gate_floor) * torch.sigmoid(self.gate)
        res = gate * self.res_scale * res
        return res


class FrozenBaselineEventModel(nn.Module):
    def __init__(self, baseline, laine_ch=48, feat=32, hidden=48, pool=4, res_scale=0.50,
                 gate_init=-4.0, head_init_std=0.0, gate_floor=0.0,
                 positive=False, head_init_bias=0.0, footprint=None):
        super().__init__()
        self.baseline = baseline
        self.event = LowResEventBranch(
            laine_ch=laine_ch, feat=feat, hidden=hidden, pool=pool, res_scale=res_scale,
            gate_init=gate_init, head_init_std=head_init_std, gate_floor=gate_floor,
            positive=positive, head_init_bias=head_init_bias,
        )
        if footprint is None:
            self.footprint = None
        else:
            self.register_buffer("footprint", footprint.float(), persistent=False)

    def forward(self, win):
        center_idx = win.shape[1] // 2
        center = win[:, center_idx:center_idx + 1]
        with torch.no_grad():
            base = self.baseline(win)
        res = self.event(center, base)
        if self.footprint is not None:
            res = res * self.footprint
        return base + res, base, res


def load_event_model(ckpt_path, dev):
    ck = torch.load(ckpt_path, map_location=dev)
    baseline, z = build_supportformer_from_norm(ck["base_norm"], ck["base_ckpt"], dev)
    model = FrozenBaselineEventModel(
        baseline,
        laine_ch=int(ck["laine_ch"]),
        feat=int(ck["feat"]),
        hidden=int(ck["hidden"]),
        pool=int(ck["pool"]),
        res_scale=float(ck["res_scale"]),
        gate_floor=float(ck.get("gate_floor", 0.0)),
        positive=bool(ck.get("positive", False)),
        head_init_bias=float(ck.get("head_init_bias", 0.0)),
        footprint=ck.get("footprint"),
    ).to(dev)
    model.event.load_state_dict(ck["event"])
    model.eval()
    return model, ck, z


def smoothness_tv(x):
    dy = (x[..., 1:, :] - x[..., :-1, :]).abs().mean()
    dx = (x[..., :, 1:] - x[..., :, :-1]).abs().mean()
    return dx + dy


def _load_footprint(path, img_size):
    if not path:
        return None
    masks = tifffile.imread(path)
    if masks.ndim == 2:
        mask = masks > 0
    else:
        mask = np.any(masks > 0, axis=0)
    padded, _ = pad_to(mask[None].astype(np.float32), img_size)
    return torch.from_numpy(padded)[None]  # (1,1,H,W)


def _event_flags(ds, roistack, threshold, radius, cache_path):
    """Detect ROI-coherent positive events and map them onto VoltageWindowDataset indices."""
    if cache_path and os.path.exists(cache_path):
        z = np.load(cache_path)
        flags = z["flags"].astype(bool)
        if len(flags) == len(ds):
            print(f"[event-sampler] cache={cache_path} events={flags.sum()}/{len(flags)}", flush=True)
            return flags

    from scipy.ndimage import median_filter
    from scipy.signal import find_peaks

    masks = tifffile.imread(roistack) > 0
    weights = masks.reshape(masks.shape[0], -1).astype(np.float32)
    weights /= np.maximum(weights.sum(1, keepdims=True), 1)
    by_file = []
    for fi, path in enumerate(ds.files):
        n = ds.nframes[fi]
        traces = np.empty((masks.shape[0], n), np.float32)
        with tifffile.TiffFile(path) as tf:
            for a in range(0, n, 128):
                b = min(n, a + 128)
                chunk = tf.asarray(key=range(a, b)).astype(np.float32)
                traces[:, a:b] = (chunk.reshape(b - a, -1) @ weights.T).T
        band = traces - median_filter(traces, size=(1, 91), mode="nearest")
        med = np.median(band, axis=1, keepdims=True)
        sigma = 1.4826 * np.median(np.abs(band - med), axis=1) + 1e-6
        ef = np.zeros(n, bool)
        for r in range(len(band)):
            peaks, _ = find_peaks(band[r], height=float(threshold) * sigma[r], distance=4)
            for t in peaks:
                ef[max(0, t - radius):min(n, t + radius + 1)] = True
        by_file.append(ef)
        print(f"[event-sampler] {os.path.basename(path)} frames={n} event_windows={ef.sum()}", flush=True)

    flags = np.fromiter((by_file[fi][t] for fi, t in ds.index), dtype=bool, count=len(ds))
    if cache_path:
        os.makedirs(os.path.dirname(cache_path), exist_ok=True)
        np.savez(cache_path, flags=flags)
    print(f"[event-sampler] total events={flags.sum()}/{len(flags)}", flush=True)
    return flags


def _balanced_sampler(flags, event_fraction):
    ne = int(flags.sum())
    nq = int((~flags).sum())
    if ne == 0 or nq == 0:
        raise ValueError(f"cannot balance event windows: events={ne}, quiet={nq}")
    f = float(event_fraction)
    weights = np.where(flags, f / ne, (1.0 - f) / nq).astype(np.float64)
    return WeightedRandomSampler(torch.from_numpy(weights), len(weights), replacement=True)


def train(opt):
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    baseline, z = build_supportformer_from_norm(opt.base_norm, opt.base_ckpt, dev)
    mean, std, k = float(z["mean"]), float(z["std"]), int(z["k"])
    img_size = tuple(int(v) for v in z["img_size"])

    acqs = [a for a in opt.acqs.split(",") if a] or None
    ds = VoltageWindowDataset(stage=opt.stage, k=k, img_size=img_size, max_frames=opt.max_frames, acqs=acqs)
    ds.mean, ds.std = mean, std
    py, px = ds.offsets
    ch, cw = ds.content_hw
    vy = slice(py, py + ch)
    vx = slice(px, px + cw)
    sampler = None
    if opt.roistack and opt.event_fraction > 0:
        cache = os.path.join(opt.results_dir, opt.exp, "event_flags.npz")
        flags = _event_flags(ds, opt.roistack, opt.event_threshold, opt.event_radius, cache)
        sampler = _balanced_sampler(flags, opt.event_fraction)
    dl = DataLoader(
        ds,
        batch_size=opt.batch_size,
        shuffle=sampler is None,
        sampler=sampler,
        num_workers=opt.workers,
        pin_memory=True,
        drop_last=True,
        persistent_workers=opt.workers > 0,
    )

    footprint = _load_footprint(opt.roistack, img_size) if opt.footprint_gate else None
    model = FrozenBaselineEventModel(
        baseline,
        laine_ch=opt.laine_ch,
        feat=opt.feat,
        hidden=opt.hidden,
        pool=opt.pool,
        res_scale=opt.res_scale,
        gate_init=opt.gate_init,
        head_init_std=opt.head_init_std,
        gate_floor=opt.gate_floor,
        positive=opt.positive_events,
        head_init_bias=opt.head_init_bias,
        footprint=footprint,
    ).to(dev)
    params = [p for p in model.event.parameters() if p.requires_grad]
    outdir = os.path.join(opt.results_dir, opt.exp)
    os.makedirs(outdir, exist_ok=True)
    np.savez(
        os.path.join(outdir, "norm.npz"),
        mean=mean,
        std=std,
        k=k,
        img_size=np.array(img_size),
        stage=opt.stage,
        base_norm=opt.base_norm,
        base_ckpt=opt.base_ckpt,
        laine_ch=opt.laine_ch,
        feat=opt.feat,
        hidden=opt.hidden,
        pool=opt.pool,
        res_scale=opt.res_scale,
        gate_init=opt.gate_init,
        head_init_std=opt.head_init_std,
        gate_floor=opt.gate_floor,
        lam_event_res=opt.lam_event_res,
        positive_events=opt.positive_events,
        head_init_bias=opt.head_init_bias,
        footprint_gate=opt.footprint_gate,
        roistack=opt.roistack,
    )
    print(
        f"device={dev} exp={opt.exp} baseline={opt.base_ckpt} stage={opt.stage} "
        f"mean={mean:.3f} std={std:.3f} k={k} img={img_size} "
        f"trainable={sum(p.numel() for p in params) / 1e6:.3f}M",
        flush=True,
    )

    optim = torch.optim.AdamW(params, lr=opt.lr, weight_decay=0.01)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(optim, opt.epochs * len(dl))
    scaler = torch.amp.GradScaler("cuda", enabled=opt.amp)
    best = float("inf")
    for ep in range(opt.epochs):
        model.train()
        model.baseline.eval()
        run = run_rec = run_event = run_sparse = run_quiet = run_tv = run_resabs = 0.0
        t0 = time.time()
        for bi, win in enumerate(dl):
            win = win.to(dev, non_blocking=True)
            tgt = win[:, k:k + 1]
            with torch.amp.autocast("cuda", enabled=opt.amp):
                out, base, res = model(win)

                # Coherent event saliency: true spikelets survive local averaging,
                # pixel-scale noise mostly cancels. Use this for weights and quiet mask.
                cdev = tgt - base.detach()
                coherent = F.avg_pool2d(cdev, opt.sal_ks, 1, opt.sal_ks // 2)
                sal = coherent.clamp_min(0) if opt.positive_events else coherent.abs()
                sv = sal[..., vy, vx]
                sc = sv.reshape(sv.shape[0], -1).float().median(1).values.view(-1, 1, 1, 1) + 1e-6
                saln = torch.clamp((sal - opt.sal_lo * sc) / ((opt.sal_hi - opt.sal_lo) * sc), 0.0, 1.0)
                w = 1.0 + opt.spike_w * saln

                p = out[..., vy, vx].float()
                g = tgt[..., vy, vx].float()
                b = base[..., vy, vx].float()
                ww = w[..., vy, vx].float()
                ev = saln[..., vy, vx].float()
                err = opt.l1_frac * (p - g).abs() + (1.0 - opt.l1_frac) * (p - g) ** 2
                rec = (ww * err).sum() / (ww.sum() + 1e-9)

                rv = res[..., vy, vx].float()
                target_res = (g - b).detach()
                if opt.positive_events:
                    target_res = target_res.clamp_min(0)
                event_res = (ev * F.smooth_l1_loss(rv, target_res, reduction="none")).sum() / (ev.sum() + 1e-9)
                qv = (1.0 - saln[..., vy, vx].float())
                sparse = rv.abs().mean()
                quiet = (qv * rv.pow(2)).sum() / (qv.sum() + 1e-9)
                tv = smoothness_tv(rv)
                loss = (rec + opt.lam_event_res * event_res + opt.lam_sparse * sparse
                        + opt.lam_quiet * quiet + opt.lam_tv * tv)

            optim.zero_grad(set_to_none=True)
            scaler.scale(loss).backward()
            scaler.unscale_(optim)
            torch.nn.utils.clip_grad_norm_(params, opt.grad_clip)
            if torch.isfinite(loss):
                scaler.step(optim)
            scaler.update()
            sched.step()
            run += float(loss.item())
            run_rec += float(rec.item())
            run_event += float(event_res.item())
            run_sparse += float(sparse.item())
            run_quiet += float(quiet.item())
            run_tv += float(tv.item())
            run_resabs += float(rv.abs().mean().item())
            if bi % opt.log_every == 0:
                print(
                    f"  ep{ep} b{bi}/{len(dl)} loss={loss.item():.4f} rec={rec.item():.4f} "
                    f"event={event_res.item():.4f} res_abs={rv.abs().mean().item():.5f} "
                    f"sp={sparse.item():.5f} quiet={quiet.item():.5f} tv={tv.item():.5f} "
                    f"gate={torch.sigmoid(model.event.gate).item():.3f} "
                    f"lr={sched.get_last_lr()[0]:.2e}",
                    flush=True,
                )

        mean_loss = run / len(dl)
        ck = dict(
            event=model.event.state_dict(),
            base_ckpt=opt.base_ckpt,
            base_norm=opt.base_norm,
            laine_ch=opt.laine_ch,
            feat=opt.feat,
            hidden=opt.hidden,
            pool=opt.pool,
            res_scale=opt.res_scale,
            gate_init=opt.gate_init,
            head_init_std=opt.head_init_std,
            gate_floor=opt.gate_floor,
            positive=opt.positive_events,
            head_init_bias=opt.head_init_bias,
            footprint=None if footprint is None else footprint.detach().cpu(),
            epoch=ep,
            mean=mean,
            std=std,
            k=k,
            img_size=img_size,
        )
        torch.save(ck, os.path.join(outdir, "event_last.pth"))
        if mean_loss < best:
            best = mean_loss
            torch.save(ck, os.path.join(outdir, "event_best.pth"))
        print(
            f"[ep {ep}] loss={mean_loss:.4f} rec={run_rec / len(dl):.4f} "
            f"event={run_event / len(dl):.4f} res_abs={run_resabs / len(dl):.5f} "
            f"sparse={run_sparse / len(dl):.5f} quiet={run_quiet / len(dl):.5f} "
            f"tv={run_tv / len(dl):.5f} gate={torch.sigmoid(model.event.gate).item():.3f} "
            f"best={best:.4f} {time.time() - t0:.0f}s",
            flush=True,
        )
    print("DONE", flush=True)


def infer(opt):
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model, ck, z = load_event_model(opt.ckpt, dev)
    mean, std, k = float(z["mean"]), float(z["std"]), int(z["k"])
    img_size = tuple(int(v) for v in z["img_size"])
    print(
        f"device={dev} ckpt={opt.ckpt} gate={torch.sigmoid(model.event.gate).item():.3f} "
        f"mean={mean:.3f} std={std:.3f} k={k} img={img_size}",
        flush=True,
    )

    with tifffile.TiffFile(opt.data_file) as tf:
        n = len(tf.pages)
        mv = (tf.asarray(key=range(n)) if n > 1 else tf.asarray()).astype(np.float32)
    if opt.max_frames:
        mv = mv[:opt.max_frames]
    h0, w0 = mv.shape[1:]
    mvp, (py, px) = pad_to(mv, img_size)
    out = mvp.copy()
    mvt = torch.from_numpy((mvp - mean) / std)
    centers = list(range(k, mvp.shape[0] - k))
    model.eval()
    with torch.no_grad():
        for s in range(0, len(centers), opt.batch_size):
            bt = centers[s:s + opt.batch_size]
            win = torch.stack([mvt[t - k:t + k + 1] for t in bt]).to(dev)
            pred = model(win)[0].squeeze(1).cpu().numpy()
            for bi, t in enumerate(bt):
                out[t] = pred[bi] * std + mean
            if s % (opt.batch_size * 20) == 0:
                print(f"  {s}/{len(centers)}", flush=True)
    out = out[:, py:py + h0, px:px + w0]
    os.makedirs(os.path.dirname(opt.output_file), exist_ok=True)
    tifffile.imwrite(opt.output_file, out.astype(np.float32))
    print("saved", opt.output_file, out.shape, flush=True)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    t = sub.add_parser("train")
    t.add_argument("--base_ckpt", required=True)
    t.add_argument("--base_norm", required=True)
    t.add_argument("--stage", default="kriging")
    t.add_argument("--acqs", default="")
    t.add_argument("--epochs", type=int, default=6)
    t.add_argument("--batch_size", type=int, default=8)
    t.add_argument("--lr", type=float, default=3e-4)
    t.add_argument("--workers", type=int, default=8)
    t.add_argument("--max_frames", type=int, default=0)
    t.add_argument("--amp", action="store_true")
    t.add_argument("--laine_ch", type=int, default=48)
    t.add_argument("--feat", type=int, default=32)
    t.add_argument("--hidden", type=int, default=48)
    t.add_argument("--pool", type=int, default=4)
    t.add_argument("--res_scale", type=float, default=0.50)
    t.add_argument("--gate_init", type=float, default=-4.0,
                   help="initial residual gate logit; -4 is nearly closed, -2 is looser")
    t.add_argument("--head_init_std", type=float, default=0.0,
                   help="normal init std for residual head; 0 keeps exact no-op initialization")
    t.add_argument("--gate_floor", type=float, default=0.0,
                   help="minimum effective residual gate; 0 preserves the original fully closable branch")
    t.add_argument("--positive_events", action="store_true",
                   help="use a bounded non-negative event residual instead of a signed tanh residual")
    t.add_argument("--head_init_bias", type=float, default=-4.0,
                   help="event-head bias; -4 starts a positive sigmoid event map near zero")
    t.add_argument("--roistack", default="",
                   help="ROI masks used for coherent-event sampling and optional footprint gating")
    t.add_argument("--footprint_gate", action="store_true",
                   help="force the event residual to zero outside the union of ROI footprints")
    t.add_argument("--event_fraction", type=float, default=0.0,
                   help="target fraction of sampled windows near detected events; 0 disables balancing")
    t.add_argument("--event_threshold", type=float, default=4.5,
                   help="positive ROI-trace threshold in robust-sigma units for event-window sampling")
    t.add_argument("--event_radius", type=int, default=2,
                   help="include +/- this many frames around each detected event")
    t.add_argument("--spike_w", type=float, default=8.0)
    t.add_argument("--l1_frac", type=float, default=0.75)
    t.add_argument("--sal_ks", type=int, default=5)
    t.add_argument("--sal_lo", type=float, default=2.5)
    t.add_argument("--sal_hi", type=float, default=6.0)
    t.add_argument("--lam_event_res", type=float, default=0.0,
                   help="focused residual-target loss on event-salient pixels; 0 preserves old behavior")
    t.add_argument("--lam_sparse", type=float, default=0.10)
    t.add_argument("--lam_quiet", type=float, default=1.00)
    t.add_argument("--lam_tv", type=float, default=0.35)
    t.add_argument("--grad_clip", type=float, default=1.0)
    t.add_argument("--log_every", type=int, default=100)
    t.add_argument("--results_dir", default="/scratch/vsp7230/Voltage_Denoising/models")
    t.add_argument("--exp", default="sf_krig_constrained_event")

    i = sub.add_parser("infer")
    i.add_argument("--ckpt", required=True)
    i.add_argument("--data_file", required=True)
    i.add_argument("--output_file", required=True)
    i.add_argument("--batch_size", type=int, default=8)
    i.add_argument("--max_frames", type=int, default=0)

    opt = ap.parse_args()
    if opt.cmd == "train":
        train(opt)
    else:
        infer(opt)


if __name__ == "__main__":
    main()

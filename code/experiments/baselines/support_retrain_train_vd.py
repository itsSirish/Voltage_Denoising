"""Resumable training driver for STOCK SUPPORT (NICALab, Eom et al. 2023, upstream HEAD 9fba0f4).

support_retrain_20261113. Run from the source root:  python -m src.train_vd <upstream args> <driver args>

Unchanged from upstream (imported, not copied): model/SUPPORT.py, src/utils/dataset.py
(gen_train_dataloader -> DatasetSUPPORT: whole file in RAM, per-file mean/std normalisation,
random patch POSITIONS redrawn every epoch, patch_interval only sets how many patches an epoch
has), random_transform (rot90/flip per batch), src/utils/util.parse_arguments (all upstream
flags and defaults), loss = loss_coef[0]*L1 + loss_coef[1]*L2 on the centre frame, Adam(lr).

Differences from upstream src/train.py (training loop wrapper only):
  * fp32 only (no --use_amp) + grad-norm clip 1.0 + skip non-finite steps: the project safety
    patch, identical to the working-tree diff of code/baselines/SUPPORT/src/train.py.
  * no mid-epoch checkpoints (upstream writes model+optimizer at batch 0 of every epoch);
    model_<E>.pth (upstream naming, state_dict only) every --save_every epochs, at --keep_epochs
    and at the final epoch; a rolling resume.pt (model, optimizer, next epoch) written atomically
    after every epoch.
  * per-epoch seeding of patch positions, augmentation and shuffling from (seed, epoch), so a
    resumed run draws the same sample stream as an uninterrupted one.
  * --deadline (unix seconds): stop cleanly after an epoch if the next one might not finish.
  * per-epoch summary JSONL (loss, L1, L2, grad-norm median/p90, fraction clipped, skipped steps).
  * no tqdm bar (Slurm logs).
"""
import argparse
import json
import logging
import os
import random
import sys
import time

import numpy as np
import torch
from torch.utils.tensorboard import SummaryWriter

from src.utils.dataset import gen_train_dataloader, random_transform
from src.utils.util import parse_arguments
from model.SUPPORT import SUPPORT

CLIP = 1.0


def driver_args():
    ap = argparse.ArgumentParser(add_help=False)
    ap.add_argument("--save_every", type=int, default=10)
    ap.add_argument("--keep_epochs", type=int, nargs="*", default=[])
    ap.add_argument("--deadline", type=float, default=0.0, help="unix time; 0 = none")
    ap.add_argument("--deadline_margin", type=float, default=300.0)
    ap.add_argument("--max_steps", type=int, default=0, help="smoke only: cap steps per epoch")
    ap.add_argument("--stop_after", type=int, default=0, help="smoke only: stop after this many epochs in this call")
    vd, rest = ap.parse_known_args()
    sys.argv = [sys.argv[0]] + rest
    opt = parse_arguments()
    return vd, opt


def config_key(opt):
    keys = ["input_frames", "patch_size", "patch_interval", "batch_size", "depth", "blind_conv_channels",
            "one_by_one_channels", "last_layer_channels", "bs_size", "bp", "unet_channels", "lr", "loss_coef",
            "random_seed", "n_epochs"]
    d = {k: getattr(opt, k) for k in keys}
    d["noisy_data"] = [os.path.realpath(p) for p in opt.noisy_data]
    return d


def train_epoch(loader, model, optimizer, rng, writer, epoch, opt, max_steps):
    is_rotate = model.bs_size[0] == model.bs_size[1]
    model.train()
    L1 = torch.nn.L1Loss()
    L2 = torch.nn.MSELoss()
    c = opt.loss_coef
    ls, l1s, l2s, gns = [], [], [], []
    skipped = 0
    n = len(loader)
    t0 = time.time()
    for i, data in enumerate(loader):
        if max_steps and i >= max_steps:
            break
        noisy_image, _, ds_idx = data
        B, T, X, Y = noisy_image.shape
        noisy_image = noisy_image.cuda(non_blocking=True)
        noisy_image, _ = random_transform(noisy_image, None, rng, is_rotate)
        target = torch.unsqueeze(noisy_image[:, int(T / 2), :, :], dim=1)

        optimizer.zero_grad()
        out = model(noisy_image)
        l1 = L1(out, target)
        l2 = L2(out, target)
        loss = c[0] * l1 + c[1] * l2
        loss.backward()
        gnorm = torch.nn.utils.clip_grad_norm_(model.parameters(), CLIP)
        if torch.isfinite(loss) and torch.isfinite(gnorm):
            optimizer.step()
        else:
            skipped += 1

        ls.append(loss.item()); l1s.append(l1.item()); l2s.append(l2.item()); gns.append(float(gnorm))
        if i % opt.logging_interval_batch == 0:
            step = epoch * n + i
            el = time.time() - t0
            writer.add_scalar("Loss/train_batch", float(np.mean(ls)), step)
            logging.info(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] Epoch [{epoch}/{opt.n_epochs}] Batch [{i + 1}/{n}] "
                         f"loss : {np.mean(ls):.4f}, loss_l1 : {np.mean(l1s):.4f}, loss_l2 : {np.mean(l2s):.4f} "
                         f"gnorm_med : {np.median(gns):.3f} it/s : {(i + 1) / max(el, 1e-6):.2f}")
    g = np.array(gns)
    return dict(epoch=epoch, steps=len(ls), loss=float(np.mean(ls)), l1=float(np.mean(l1s)), l2=float(np.mean(l2s)),
                gnorm_median=float(np.median(g)), gnorm_p90=float(np.percentile(g, 90)),
                frac_clipped=float(np.mean(g > CLIP)), skipped_nonfinite=skipped, seconds=round(time.time() - t0, 1))


def main():
    vd, opt = driver_args()
    if opt.use_amp:
        raise SystemExit("fp32 only: drop --use_amp (project safety patch)")
    if opt.is_zarr:
        raise SystemExit("tif inputs only")
    seed = opt.random_seed
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
    R = opt.results_dir
    ck = os.path.join(R, "saved_models", opt.exp_name)
    os.makedirs(ck, exist_ok=True)
    os.makedirs(os.path.join(R, "logs"), exist_ok=True)
    logging.basicConfig(level=logging.INFO, filename=os.path.join(R, "logs", f"{opt.exp_name}.log"), filemode="a",
                        format="%(name)s - %(levelname)s - %(message)s")
    writer = SummaryWriter(os.path.join(R, "tsboard", opt.exp_name))
    cfg = config_key(opt)
    cfg_path = os.path.join(R, "config.json")
    if os.path.exists(cfg_path):
        old = json.load(open(cfg_path))
        if old != cfg:
            raise SystemExit(f"config mismatch with {cfg_path}; refusing to resume a different run")
    else:
        json.dump(cfg, open(cfg_path, "w"), indent=1)

    t0 = time.time()
    loader = gen_train_dataloader(opt.patch_size, opt.patch_interval, opt.batch_size, opt.noisy_data, opt, is_zarr=False)
    ds = loader.dataset
    print(f"DATA files={len(opt.noisy_data)} patches/epoch={len(ds)} steps/epoch={len(loader)} "
          f"load_s={time.time() - t0:.0f}", flush=True)

    model = SUPPORT(in_channels=opt.input_frames, mid_channels=opt.unet_channels, depth=opt.depth,
                    blind_conv_channels=opt.blind_conv_channels, one_by_one_channels=opt.one_by_one_channels,
                    last_layer_channels=opt.last_layer_channels, bs_size=opt.bs_size, bp=opt.bp).cuda()
    optimizer = torch.optim.Adam(model.parameters(), lr=opt.lr)
    print(f"MODEL params={sum(p.numel() for p in model.parameters())} bs={opt.bs_size} gpu={torch.cuda.get_device_name(0)}",
          flush=True)

    start = 0
    rp = os.path.join(R, "resume.pt")
    if os.path.exists(rp):
        st = torch.load(rp, map_location="cuda", weights_only=False)
        model.load_state_dict(st["model"])
        optimizer.load_state_dict(st["optimizer"])
        start = int(st["next_epoch"])
        print(f"RESUMED from {rp}: next_epoch={start}", flush=True)
        logging.info(f"RESUMED next_epoch={start}")
    else:
        print("FRESH start (random init, seed %d)" % seed, flush=True)

    summ = open(os.path.join(R, "epochs.jsonl"), "a")
    durations = []
    done_here = 0
    for epoch in range(start, opt.n_epochs):
        if vd.deadline and durations:
            need = 1.25 * max(durations) + vd.deadline_margin
            if time.time() + need > vd.deadline:
                print(f"DEADLINE_STOP before epoch {epoch} (need {need:.0f}s, left {vd.deadline - time.time():.0f}s)",
                      flush=True)
                return 0
        if vd.stop_after and done_here >= vd.stop_after:
            print(f"STOP_AFTER {done_here} epochs (smoke)", flush=True)
            return 0
        ds.patch_rng = np.random.default_rng([seed, epoch, 0])
        ds.precompute_indices()
        torch.manual_seed(seed * 1000003 + epoch)
        rng = np.random.default_rng([seed, epoch, 1])
        s = train_epoch(loader, model, optimizer, rng, writer, epoch, opt, vd.max_steps)
        durations.append(s["seconds"])
        done_here += 1
        writer.add_scalar("Loss/train", s["loss"], epoch)
        writer.add_scalar("Loss_l1/train", s["l1"], epoch)
        writer.add_scalar("Loss_l2/train", s["l2"], epoch)
        logging.info(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] Epoch [{epoch}/{opt.n_epochs}] "
                     f"loss : {s['loss']:.4f}, loss_l1 : {s['l1']:.4f}, loss_l2 : {s['l2']:.4f}")
        final = epoch == opt.n_epochs - 1
        if (epoch + 1) % vd.save_every == 0 or epoch in vd.keep_epochs or final:
            tmp = os.path.join(ck, f".model_{epoch}.pth.tmp")
            torch.save(model.state_dict(), tmp)
            os.replace(tmp, os.path.join(ck, f"model_{epoch}.pth"))
            s["saved_model"] = f"model_{epoch}.pth"
        tmp = rp + ".tmp"
        torch.save(dict(model=model.state_dict(), optimizer=optimizer.state_dict(), next_epoch=epoch + 1,
                        completed_epoch=epoch, time=time.time()), tmp)
        os.replace(tmp, rp)
        s["time"] = time.strftime("%Y-%m-%dT%H:%M:%S")
        s["gpu"] = torch.cuda.get_device_name(0)
        s["peak_mem_gb"] = round(torch.cuda.max_memory_allocated() / 1e9, 2)
        summ.write(json.dumps(s) + "\n"); summ.flush()
        print("EPOCH " + json.dumps(s), flush=True)
        if not np.isfinite(s["loss"]):
            raise SystemExit("non-finite epoch loss")
        if final:
            with open(os.path.join(R, "TRAINING_COMPLETE"), "w") as f:
                f.write(json.dumps(dict(time=s["time"], epochs=opt.n_epochs, final_model=f"model_{epoch}.pth")) + "\n")
            print("TRAINING_COMPLETE", flush=True)
    last = os.path.join(ck, f"model_{opt.n_epochs - 1}.pth")
    if start >= opt.n_epochs and os.path.exists(last) and not os.path.exists(os.path.join(R, "TRAINING_COMPLETE")):
        with open(os.path.join(R, "TRAINING_COMPLETE"), "w") as f:   # killed between final save and marker
            f.write(json.dumps(dict(time=time.strftime("%Y-%m-%dT%H:%M:%S"), epochs=opt.n_epochs,
                                    final_model=os.path.basename(last), note="marker written on re-entry")) + "\n")
        print("TRAINING_COMPLETE (re-entry)", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())

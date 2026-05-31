#!/usr/bin/env python3
"""support_denoise.py - denoise the splatted voltage-imaging TIF with SUPPORT (Eom et al., Nat. Methods 2023).

Self-supervised, no clean ground truth needed. Uses a locally vendored copy of
the NICALab/SUPPORT code (5 files under --pkg) so the repo is never cloned.

Pipeline:
  1. train SUPPORT on the splatted.tif via `python -m src.train` (cwd=--pkg)
  2. infer (stitched, full-frame); first/last N//2 frames are dropped by design
  3. write two visual batches to <out>/SUPPORT/ prefixed support_denoised_*
     (plain + ROI-overlaid), plus the denoised TIF and ROI traces

GPU is required to train. Inference can use CPU.

One-time setup (download the 5 vendored files, NOT a git clone):
  ROOT=/scratch/ka3655/Neuroinformatics/support_pkg
  mkdir -p $ROOT/model $ROOT/src/utils
  B=https://raw.githubusercontent.com/NICALab/SUPPORT/main
  curl -sL $B/model/SUPPORT.py     -o $ROOT/model/SUPPORT.py
  curl -sL $B/model/convhole.py    -o $ROOT/model/convhole.py
  curl -sL $B/src/train.py         -o $ROOT/src/train.py
  curl -sL $B/src/utils/dataset.py -o $ROOT/src/utils/dataset.py
  curl -sL $B/src/utils/util.py    -o $ROOT/src/utils/util.py
  touch $ROOT/src/__init__.py $ROOT/src/utils/__init__.py $ROOT/model/__init__.py

Usage:
  python support_denoise.py ./run016_out/trial_00011/splatted.tif \
      --out ./run016_out/trial_00011 --n-epochs 200
  # re-infer only, using an already-trained model:
  python support_denoise.py ./run016_out/trial_00011/splatted.tif \
      --out ./run016_out/trial_00011 --skip-train --model <path-to.pth>
"""

import argparse
import os
import subprocess
import sys
import time

import numpy as np
import tifffile

ROI_DEFAULT = "/scratch/sd5963/voltage_denoising_2026/data/roistack.tif"

ROI_COLORS = np.array([
    [255, 64, 64], [64, 200, 64], [80, 140, 255], [255, 200, 0],
    [255, 64, 255], [0, 220, 220], [255, 128, 0], [160, 100, 255],
], np.uint8)


# verify the vendored SUPPORT package exists (no cloning)
def verify_pkg(pkg_dir):
    need = ["src/train.py", "src/utils/dataset.py", "src/utils/util.py",
            "model/SUPPORT.py", "model/convhole.py"]
    missing = [f for f in need if not os.path.isfile(os.path.join(pkg_dir, f))]
    if missing:
        raise SystemExit(
            f"vendored SUPPORT package incomplete at {pkg_dir}; missing: {missing}\n"
            "Run the one-time download in this script's docstring.")
    print(f"  using vendored SUPPORT package at {pkg_dir}")


# train SUPPORT on the noisy stack via the repo's src.train entry point
def train_support(repo_dir, noisy_tif, exp_name, results_dir, input_frames,
                  patch_size, patch_interval, bs_size, batch_size, n_epochs, lr,
                  python_exe):
    cmd = [
        python_exe, "-m", "src.train",
        "--exp_name", exp_name,
        "--results_dir", results_dir,
        "--noisy_data", noisy_tif,
        "--input_frames", str(input_frames),
        "--patch_size", *map(str, patch_size),
        "--patch_interval", *map(str, patch_interval),
        "--bs_size", *map(str, bs_size),
        "--batch_size", str(batch_size),
        "--n_epochs", str(n_epochs),
        "--lr", str(lr),
        "--checkpoint_interval", str(max(1, n_epochs - 1)),
    ]
    print("  train:", " ".join(cmd))
    subprocess.run(cmd, cwd=repo_dir, check=True)
    saved = os.path.join(results_dir, "saved_models", exp_name)
    models = sorted(f for f in os.listdir(saved)
                    if f.startswith("model_") and f.endswith(".pth"))
    if not models:
        raise RuntimeError(f"no trained model found in {saved}")
    return os.path.join(saved, models[-1])


# load the repo's SUPPORT model + test stitcher, run stitched full-frame inference
def infer_support(repo_dir, noisy_tif, model_file, input_frames, patch_size,
                  patch_interval, batch_size, bs_size, use_cpu):
    sys.path.insert(0, repo_dir)
    import torch
    import skimage.io as skio
    from src.utils.dataset import DatasetSUPPORT_test_stitch
    from model.SUPPORT import SUPPORT

    dev = "cpu" if (use_cpu or not torch.cuda.is_available()) else "cuda"
    print(f"  inference device: {dev}")

    model = SUPPORT(in_channels=input_frames, mid_channels=[64, 128, 256, 512, 1024],
                    depth=5, blind_conv_channels=64, one_by_one_channels=[32, 16],
                    last_layer_channels=[64, 32, 16], bs_size=bs_size, bp=False).to(dev)
    model.load_state_dict(torch.load(model_file, map_location=dev))
    model.eval()

    stack = tifffile.imread(noisy_tif).astype(np.float32)
    if stack.ndim == 2:
        stack = stack[None]
    demo = torch.from_numpy(stack).type(torch.FloatTensor)

    testset = DatasetSUPPORT_test_stitch(demo, patch_size=patch_size,
                                         patch_interval=patch_interval)
    loader = torch.utils.data.DataLoader(testset, batch_size=batch_size)

    with torch.no_grad():
        denoised = np.zeros(testset.noisy_image.shape, dtype=np.float32)
        for _, (noisy, _, coord) in enumerate(loader):
            noisy = noisy.to(dev)
            out = model(noisy)
            T = noisy.size(1)
            for bi in range(noisy.size(0)):
                sw, ew = int(coord['stack_start_w'][bi]), int(coord['stack_end_w'][bi])
                pw, qw = int(coord['patch_start_w'][bi]), int(coord['patch_end_w'][bi])
                sh, eh = int(coord['stack_start_h'][bi]), int(coord['stack_end_h'][bi])
                ph, qh = int(coord['patch_start_h'][bi]), int(coord['patch_end_h'][bi])
                ss = int(coord['init_s'][bi])
                denoised[ss + (T // 2), sh:eh, sw:ew] = \
                    out[bi].squeeze()[ph:qh, pw:qw].cpu()
        denoised = denoised * testset.std_image.numpy() + testset.mean_image.numpy()

    half = (input_frames - 1) // 2
    return denoised[half:-half] if half > 0 else denoised


# robust percentile contrast stretch -> uint8
def to_uint8(stack, p_lo=1.0, p_hi=99.5):
    s = np.asarray(stack, np.float32)
    vmin, vmax = np.percentile(s, [p_lo, p_hi])
    if vmax <= vmin:
        vmax = vmin + 1.0
    return (np.clip((s - vmin) / (vmax - vmin), 0, 1) * 255 + 0.5).astype(np.uint8)


# load roistack.tif -> list of boolean masks on the (H,W) grid
def load_rois(path, H, W):
    from scipy.ndimage import zoom
    roi = np.asarray(tifffile.imread(path))
    masks = []
    if roi.ndim == 3:
        stack = roi
    elif roi.ndim == 2:
        if np.issubdtype(roi.dtype, np.integer) and roi.max() > 1:
            stack = np.stack([roi == lab for lab in np.unique(roi) if lab != 0])
        else:
            stack = roi[None]
    else:
        raise ValueError(f"unexpected roistack shape {roi.shape}")
    for m in stack:
        mb = m > (m.max() * 0.5 if m.max() > 1 else 0)
        if mb.shape != (H, W):
            mb = zoom(mb.astype(np.float32),
                      (H / mb.shape[0], W / mb.shape[1]), order=0) > 0.5
        if mb.any():
            masks.append(mb)
    print(f"  loaded {len(masks)} ROI masks (resized to {H}x{W} if needed)")
    return masks


# boolean outline per ROI via erosion XOR
def roi_outlines(masks):
    from scipy.ndimage import binary_erosion
    return [m ^ binary_erosion(m) for m in masks]


# burn colored ROI contours into an RGB copy of a gray uint8 stack
def overlay_rois(gray_u8_stack, outlines):
    rgb = np.repeat(gray_u8_stack[..., None], 3, axis=3)
    for k, ol in enumerate(outlines):
        rgb[:, ol] = ROI_COLORS[k % len(ROI_COLORS)]
    return rgb


# plot per-ROI dF/F (F0 = per-ROI temporal median)
def plot_traces(traces, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    T, N = traces.shape
    f0 = np.median(traces, axis=0, keepdims=True)
    f0[np.abs(f0) < 1e-6] = 1e-6
    dff = (traces - f0) / np.abs(f0)
    fig, ax = plt.subplots(figsize=(10, max(3, 0.4 * N)))
    off = np.nanpercentile(np.abs(dff), 95) * 1.5 or 1.0
    for j in range(N):
        c = ROI_COLORS[j % len(ROI_COLORS)] / 255.0
        ax.plot(dff[:, j] + j * off, color=c, lw=0.8)
        ax.text(-0.01 * T, j * off, f"roi{j}", ha="right", va="center",
                fontsize=7, color=c)
    ax.set_xlabel("frame"); ax.set_ylabel("dF/F (offset per ROI)")
    ax.set_title("SUPPORT per-ROI fluorescence"); ax.set_yticks([])
    fig.tight_layout(); fig.savefig(path, dpi=120); plt.close(fig)
    print(f"  wrote {path}")


# write the denoised TIF + two visual batches (plain and ROI-overlaid) + traces
def write_outputs(denoised, out_dir, fps, rois_path):
    import imageio.v2 as imageio
    os.makedirs(out_dir, exist_ok=True)

    tif = os.path.join(out_dir, "support_denoised_stack.tif")
    with tifffile.TiffWriter(tif, bigtiff=True) as tw:
        for fr in denoised:
            tw.write(fr.astype(np.float32), contiguous=True)
    print(f"  wrote {tif}  ({denoised.shape[0]} frames, "
          f"{denoised.shape[1]}x{denoised.shape[2]})")

    u8 = to_uint8(denoised)
    mean_u8 = to_uint8(denoised.mean(0)[None])[0]

    # batch 1: plain
    g = os.path.join(out_dir, "support_denoised_movie.gif")
    imageio.mimsave(g, list(u8), duration=1.0 / max(fps, 1), loop=0)
    print(f"  wrote {g}")
    p = os.path.join(out_dir, "support_denoised_mean.png")
    imageio.imwrite(p, mean_u8); print(f"  wrote {p}")

    # batch 2: ROI-overlaid (+ traces)
    if rois_path:
        H, W = denoised.shape[1:]
        try:
            masks = load_rois(rois_path, H, W)
        except FileNotFoundError:
            print(f"  ROI file not found ({rois_path}); skipping ROI batch")
            masks = []
        if masks:
            ols = roi_outlines(masks)
            gr = os.path.join(out_dir, "support_denoised_movie_rois.gif")
            imageio.mimsave(gr, list(overlay_rois(u8, ols)),
                            duration=1.0 / max(fps, 1), loop=0)
            print(f"  wrote {gr}")
            pr = os.path.join(out_dir, "support_denoised_mean_rois.png")
            imageio.imwrite(pr, overlay_rois(mean_u8[None], ols)[0])
            print(f"  wrote {pr}")
            traces = np.stack([denoised[:, m].mean(1) for m in masks], axis=1)
            csv = os.path.join(out_dir, "support_denoised_roi_traces.csv")
            np.savetxt(csv, traces, delimiter=",",
                       header=",".join(f"roi{j}" for j in range(len(masks))),
                       comments="")
            print(f"  wrote {csv}  ({traces.shape[0]} frames x {traces.shape[1]} ROIs)")
            plot_traces(traces, os.path.join(out_dir, "support_denoised_roi_traces.png"))


# CLI: train SUPPORT on the splatted stack (vendored pkg), infer, write outputs
def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tif", help="splatted.tif to denoise")
    ap.add_argument("--out", default="./run016_out/trial_00011",
                    help="parent output dir; results go in <out>/SUPPORT")
    ap.add_argument("--pkg", default="/scratch/ka3655/Neuroinformatics/support_pkg",
                    help="vendored SUPPORT package dir (contains src/ and model/)")
    ap.add_argument("--rois", default=ROI_DEFAULT,
                    help="roistack.tif for the ROI visual batch (set '' to skip)")
    ap.add_argument("--exp-name", default="run016_splatted")
    ap.add_argument("--input-frames", type=int, default=61,
                    help="temporal window N; first/last N//2 frames are dropped")
    ap.add_argument("--patch-size", type=int, nargs=3, default=[61, 128, 128])
    ap.add_argument("--patch-interval", type=int, nargs=3, default=[1, 64, 64])
    ap.add_argument("--bs-size", type=int, nargs=2, default=[3, 3])
    ap.add_argument("--batch-size", type=int, default=8)
    ap.add_argument("--n-epochs", type=int, default=200)
    ap.add_argument("--lr", type=float, default=5e-4)
    ap.add_argument("--fps", type=int, default=20)
    ap.add_argument("--skip-train", action="store_true",
                    help="skip training; use --model")
    ap.add_argument("--model", default=None, help="trained .pth (with --skip-train)")
    ap.add_argument("--cpu-infer", action="store_true", help="force CPU for inference")
    ap.add_argument("--python", default="/scratch/ka3655/conda_envs/canvas/bin/python",
                    help="interpreter for the src.train subprocess "
                         "(must have torch; defaults to the canvas conda env)")
    args = ap.parse_args()

    out_dir = os.path.join(args.out, "SUPPORT")
    results_dir = os.path.abspath(os.path.join(out_dir, "_train"))
    os.makedirs(results_dir, exist_ok=True)

    # SUPPORT needs patch >= data; shrink spatial patch to fit small splat grids
    H = W = None
    with tifffile.TiffFile(args.tif) as tf:
        n_pages = len(tf.pages)
        H, W = tf.pages[0].shape
    ps = [min(args.patch_size[0], n_pages), min(args.patch_size[1], H),
          min(args.patch_size[2], W)]
    if ps != args.patch_size:
        print(f"  patch_size adjusted to fit data: {ps}")
    args.patch_size = ps
    args.input_frames = ps[0] if ps[0] % 2 == 1 else ps[0] - 1

    verify_pkg(args.pkg)

    if args.skip_train:
        if not args.model:
            raise SystemExit("--skip-train requires --model")
        model_file = args.model
    else:
        t0 = time.time()
        model_file = train_support(
            args.pkg, os.path.abspath(args.tif), args.exp_name, results_dir,
            args.input_frames, args.patch_size, args.patch_interval,
            args.bs_size, args.batch_size, args.n_epochs, args.lr, args.python)
        print(f"  trained model: {model_file}  ({time.time()-t0:.1f}s)")

    t0 = time.time()
    denoised = infer_support(
        args.pkg, os.path.abspath(args.tif), model_file, args.input_frames,
        args.patch_size, args.patch_interval, args.batch_size,
        args.bs_size, args.cpu_infer)
    print(f"  inferred {denoised.shape[0]} frames in {time.time()-t0:.1f}s")

    write_outputs(denoised, out_dir, args.fps, args.rois)
    print("DONE. outputs in:", os.path.abspath(out_dir))


if __name__ == "__main__":
    main()

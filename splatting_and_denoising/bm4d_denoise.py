#!/usr/bin/env python3
"""bm4d_denoise.py - denoise splatted voltage imaging TIF with BM4D.

Treats the (T, H, W) stack as a 3D spatio-temporal volume and applies BM4D
(Maggioni et al. 2013) in overlapping temporal chunks with linear-ramp
blending at the boundaries.

Noise sigma is estimated from temporal differences, exploiting the fact that
shot/readout noise is independent between frames while signal is correlated.

Outputs in <out>/BM4D/: bm4d_denoised_stack.tif, bm4d_denoised_movie.gif,
bm4d_denoised_mean.png

Install: /scratch/ka3655/conda_envs/canvas/bin/pip install bm4d

Usage:
    python bm4d_denoise.py ./run016_out/trial_00011/splatted.tif \
        --out ./run016_out/trial_00011
"""

import argparse
import os
import time

import numpy as np
import tifffile
import imageio.v2 as imageio
from bm4d import bm4d

ROI_DEFAULT = "/scratch/sd5963/voltage_denoising_2026/data/roistack.tif"

ROI_COLORS = np.array([
    [255, 64, 64], [64, 200, 64], [80, 140, 255], [255, 200, 0],
    [255, 64, 255], [0, 220, 220], [255, 128, 0], [160, 100, 255],
], np.uint8)


# load all pages of a multi-page TIF as (T, H, W) float32
def load_tif(path):
    with tifffile.TiffFile(path) as tf:
        arr = np.stack([p.asarray() for p in tf.pages]).astype(np.float32)
    return arr


# estimate noise sigma from temporal differences (noise is temporally independent)
def estimate_sigma(stack):
    diff = np.diff(stack, axis=0).astype(np.float64)
    return float(np.std(diff) / np.sqrt(2))


# robust percentile contrast stretch -> uint8
def to_uint8(stack, p_lo=1.0, p_hi=99.5):
    s = np.asarray(stack, np.float32)
    vmin, vmax = np.percentile(s, [p_lo, p_hi])
    if vmax <= vmin:
        vmax = vmin + 1.0
    return (np.clip((s - vmin) / (vmax - vmin), 0, 1) * 255 + 0.5).astype(np.uint8)


# denoise the stack in overlapping temporal chunks, blending with linear ramps
def denoise_chunks(stack, sigma, chunk_size, overlap):
    T, H, W = stack.shape
    output  = np.zeros((T, H, W), np.float64)
    weights = np.zeros(T, np.float64)

    starts = list(range(0, T, chunk_size - overlap))
    if starts[-1] + chunk_size < T:
        starts.append(T - chunk_size)

    for k, s in enumerate(starts):
        e = min(s + chunk_size, T)
        ct = e - s

        chunk_in = stack[s:e].astype(np.float64).transpose(1, 2, 0)
        chunk_out = bm4d(chunk_in, sigma).transpose(2, 0, 1)

        ramp = np.ones(ct, np.float64)
        ol_head = min(overlap, ct)          # guard: last chunk may be shorter than overlap
        ol_tail = min(overlap, ct)
        if k > 0:
            ramp[:ol_head] = np.linspace(0, 1, ol_head)
        if k < len(starts) - 1 and e < T:
            ramp[ct - ol_tail:] = np.linspace(1, 0, ol_tail)

        output[s:e]  += chunk_out * ramp[:, None, None]
        weights[s:e] += ramp

        print(f"  chunk {k+1}/{len(starts)}  frames [{s}:{e}]  "
              f"chunk_shape={chunk_in.shape}")

    nz = weights > 0
    output[nz] /= weights[nz][:, None, None]
    return output.astype(np.float32)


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
    ax.set_title("BM4D per-ROI fluorescence"); ax.set_yticks([])
    fig.tight_layout(); fig.savefig(path, dpi=120); plt.close(fig)
    print(f"  wrote {path}")


# write the denoised TIF + two visual batches (plain and ROI-overlaid) + traces
def write_outputs(denoised, out_dir, fps, rois_path):
    os.makedirs(out_dir, exist_ok=True)

    tif = os.path.join(out_dir, "bm4d_denoised_stack.tif")
    with tifffile.TiffWriter(tif, bigtiff=True) as tw:
        for fr in denoised:
            tw.write(fr.astype(np.float32), contiguous=True)
    print(f"  wrote {tif}  ({denoised.shape[0]} frames, "
          f"{denoised.shape[1]}x{denoised.shape[2]})")

    u8 = to_uint8(denoised)
    mean_u8 = to_uint8(denoised.mean(0)[None])[0]

    # batch 1: plain
    g = os.path.join(out_dir, "bm4d_denoised_movie.gif")
    imageio.mimsave(g, list(u8), duration=1.0 / max(fps, 1), loop=0)
    print(f"  wrote {g}")
    p = os.path.join(out_dir, "bm4d_denoised_mean.png")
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
            gr = os.path.join(out_dir, "bm4d_denoised_movie_rois.gif")
            imageio.mimsave(gr, list(overlay_rois(u8, ols)),
                            duration=1.0 / max(fps, 1), loop=0)
            print(f"  wrote {gr}")
            pr = os.path.join(out_dir, "bm4d_denoised_mean_rois.png")
            imageio.imwrite(pr, overlay_rois(mean_u8[None], ols)[0])
            print(f"  wrote {pr}")
            traces = np.stack([denoised[:, m].mean(1) for m in masks], axis=1)
            csv = os.path.join(out_dir, "bm4d_denoised_roi_traces.csv")
            np.savetxt(csv, traces, delimiter=",",
                       header=",".join(f"roi{j}" for j in range(len(masks))),
                       comments="")
            print(f"  wrote {csv}  ({traces.shape[0]} frames x {traces.shape[1]} ROIs)")
            plot_traces(traces, os.path.join(out_dir, "bm4d_denoised_roi_traces.png"))


# CLI: load splatted TIF, estimate sigma, denoise in chunks, write outputs
def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tif", help="splatted.tif to denoise")
    ap.add_argument("--out",        default="./run016_out/trial_00011")
    ap.add_argument("--chunk-size", type=int, default=64,
                    help="frames per BM4D chunk (smaller = faster but weaker "
                         "temporal denoising)")
    ap.add_argument("--overlap",    type=int, default=8,
                    help="overlap between chunks for smooth blending")
    ap.add_argument("--sigma",      type=float, default=None,
                    help="noise sigma (auto-estimated from temporal diffs if omitted)")
    ap.add_argument("--fps",        type=int, default=20)
    ap.add_argument("--rois",       default=ROI_DEFAULT,
                    help="roistack.tif for the ROI visual batch (set '' to skip)")
    args = ap.parse_args()

    out_dir = os.path.join(args.out, "BM4D")

    print(f"loading: {args.tif}")
    t0 = time.time()
    stack = load_tif(args.tif)
    T, H, W = stack.shape
    print(f"  loaded {T} frames of {H}x{W} in {time.time()-t0:.1f}s")

    if args.sigma is None:
        sigma = estimate_sigma(stack)
        print(f"  estimated sigma = {sigma:.3f}  (from temporal differences)")
    else:
        sigma = args.sigma
        print(f"  using sigma = {sigma:.3f}  (user-supplied)")

    n_chunks = len(range(0, T, args.chunk_size - args.overlap))
    print(f"denoising: {n_chunks} chunks of {args.chunk_size} frames "
          f"(overlap={args.overlap})")
    t0 = time.time()
    denoised = denoise_chunks(stack, sigma, args.chunk_size, args.overlap)
    print(f"  done in {time.time()-t0:.1f}s")

    write_outputs(denoised, out_dir, args.fps, args.rois)
    print("DONE. outputs in:", os.path.abspath(out_dir))


if __name__ == "__main__":
    main()

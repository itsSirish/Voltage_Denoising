#!/usr/bin/env python3
"""splat_viz.py - visualize splatted.tif: GIFs, mean PNGs (with/without ROIs), traces."""

import argparse
import os
import time

import numpy as np
import tifffile
import imageio.v2 as imageio

DEFAULT_ROIS = "/scratch/sd5963/voltage_denoising_2026/data/roistack.tif"

ROI_COLORS = np.array([
    [255, 64, 64], [64, 200, 64], [80, 140, 255], [255, 200, 0],
    [255, 64, 255], [0, 220, 220], [255, 128, 0], [160, 100, 255],
], np.uint8)


# load all pages of a multi-page TIF as a (T,H,W) float32 array
def load_tif(path):
    with tifffile.TiffFile(path) as tf:
        arr = np.stack([p.asarray() for p in tf.pages]).astype(np.float32)
    return arr


# load roistack.tif -> list of boolean masks on the (H,W) splat grid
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


# robust percentile contrast stretch -> uint8
def to_uint8(stack, p_lo=1.0, p_hi=99.5):
    s = np.asarray(stack, np.float32)
    vmin, vmax = np.percentile(s, [p_lo, p_hi])
    if vmax <= vmin:
        vmax = vmin + 1.0
    return (np.clip((s - vmin) / (vmax - vmin), 0, 1) * 255 + 0.5).astype(np.uint8)


# write a frame stack as an animated GIF
def write_gif(frames, path, fps=20):
    out = list(frames)
    imageio.mimsave(path, out, duration=1.0 / max(fps, 1), loop=0)
    print(f"  wrote {path}  ({len(out)} frames, "
          f"{out[0].shape[1]}x{out[0].shape[0]})")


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


# save mean projection PNG, with or without ROI contours overlaid
def save_mean_png(mean_f32, path, outlines=None):
    mean_u8 = to_uint8(mean_f32[None])[0]
    if outlines:
        img = overlay_rois(mean_u8[None], outlines)[0]
    else:
        img = mean_u8
    imageio.imwrite(path, img)
    print(f"  wrote {path}")


# plot per-ROI dF/F (F0 = per-ROI temporal median)
def _plot_traces(traces, path):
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
    ax.set_xlabel("frame")
    ax.set_ylabel("dF/F (offset per ROI)")
    ax.set_title("Per-ROI fluorescence")
    ax.set_yticks([])
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)
    print(f"  wrote {path}")


# CLI: load splatted.tif, write GIFs + mean PNGs (with/without ROIs) + traces
def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("tif",    help="path to splatted.tif")
    ap.add_argument("--rois", default=DEFAULT_ROIS,
                    help="roistack.tif (set to '' to skip)")
    ap.add_argument("--out",  default=None,
                    help="output folder (default: same directory as tif)")
    ap.add_argument("--fps",  type=int, default=20)
    args = ap.parse_args()

    out = args.out or os.path.dirname(os.path.abspath(args.tif))
    os.makedirs(out, exist_ok=True)

    print(f"loading splatted TIF: {args.tif}")
    t0 = time.time()
    splat = load_tif(args.tif)
    T, H, W = splat.shape
    print(f"  loaded {T} frames of {H}x{W} in {time.time()-t0:.1f}s")

    splat_u8 = to_uint8(splat)
    write_gif(list(splat_u8), os.path.join(out, "splatted.gif"), fps=args.fps)

    mean_f32 = splat.mean(0)
    save_mean_png(mean_f32, os.path.join(out, "splatted_mean.png"))

    if args.rois:
        try:
            masks = load_rois(args.rois, H, W)
        except FileNotFoundError:
            print(f"  ROI file not found ({args.rois}); skipping ROI step")
            masks = []
        if masks:
            ols = roi_outlines(masks)

            save_mean_png(mean_f32, os.path.join(out, "splatted_mean_rois.png"),
                          outlines=ols)

            rgb = overlay_rois(splat_u8, ols)
            write_gif(list(rgb), os.path.join(out, "splatted_rois.gif"), fps=args.fps)

            traces = np.stack([splat[:, m].mean(1) for m in masks], axis=1)
            np.savetxt(os.path.join(out, "roi_traces.csv"), traces,
                       delimiter=",",
                       header=",".join(f"roi{j}" for j in range(len(masks))),
                       comments="")
            print(f"  wrote {os.path.join(out, 'roi_traces.csv')} "
                  f"({traces.shape[0]} frames x {traces.shape[1]} ROIs)")
            _plot_traces(traces, os.path.join(out, "roi_traces.png"))

    print("DONE. outputs in:", os.path.abspath(out))


if __name__ == "__main__":
    main()

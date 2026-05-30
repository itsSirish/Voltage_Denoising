#!/usr/bin/env python3
"""
splat_and_viz.py
================
Reconstruct ("splat") the EOD-accelerated 2-photon data directly from the RAW
interleaved TIF (ignoring any pre-computed *_splatted.tif), overlay the ROI
masks from roistack.tif, and write GIF movies + per-ROI fluorescence traces.

Outputs (in --out):
    splatted.gif          - reconstructed movie
    splatted_mean.png     - mean projection
    splatted_rois.gif     - reconstruction with ROI contours overlaid   (if --rois)
    roi_traces.csv        - per-ROI mean fluorescence over time          (if --rois)
    roi_traces.png        - per-ROI dF/F plot                            (if --rois)

Geometry locked to the run016 logs:
    scan_aspect 2.55          -> output W/H (382/150)
    splat_grid_upsample 3     -> 150 x 382 grid
    reso_temporal_fill 0.71   -> drop resonant turnarounds
    splat_sigma_px 0.25       -> Gaussian splat width
    eod_n_spots 5             -> EOD drives the fine axis; 32 galvo lines coarse

The ONE lab-specific piece is compute_positions() (the EOD-value -> pixel
mapping). It is isolated so the exact model from shohamlab/eo-accelerated-2p
can be dropped in for a bit-exact match.

Usage:
    python splat_and_viz.py --out ./run016_out/trial_00011 --max-frames 400
    python splat_and_viz.py --rois /scratch/.../data/roistack.tif --out ./out
"""

import argparse
import json
import os
import time

import numpy as np
import tifffile
import imageio.v2 as imageio

DEFAULT_RAW = ("/scratch/sd5963/voltage_denoising_2026/data/"
               "vis-stim-force1s-FOV3_440Hz_8X_2p5x1SAM_0p71t-0p9s-FF_"
               "0p25ms-fb_bin1_filter_on_EOD-off_00011.tif")
DEFAULT_PARAMS = "/scratch/sd5963/voltage_denoising_2026/data/splat_params.json"
DEFAULT_ROIS = "/scratch/sd5963/voltage_denoising_2026/data/roistack.tif"

# distinct overlay colors (RGB) cycled across ROIs
ROI_COLORS = np.array([
    [255, 64, 64], [64, 200, 64], [80, 140, 255], [255, 200, 0],
    [255, 64, 255], [0, 220, 220], [255, 128, 0], [160, 100, 255],
], np.uint8)


# --------------------------------------------------------------------------- #
# progress bar: tqdm if available, else zero-dependency fallback
# --------------------------------------------------------------------------- #
try:
    from tqdm import tqdm
except Exception:
    def tqdm(iterable=None, total=None, desc="", **_):
        seq = list(iterable) if iterable is not None else range(total or 0)
        n = len(seq)
        t0 = time.time()
        for i, item in enumerate(seq, 1):
            yield item
            if i == n or i % max(1, n // 50) == 0:
                bar = "#" * int(30 * i / max(n, 1))
                print(f"\r  {desc} [{bar:<30}] {i}/{n} "
                      f"{time.time()-t0:5.1f}s", end="", flush=True)
        print()


# --------------------------------------------------------------------------- #
# I/O
# --------------------------------------------------------------------------- #
def load_params(path):
    sp = json.load(open(path)).get("splatting", {})
    pre = json.load(open(path)).get("preprocessing", {})
    return dict(
        drop_lines=int(pre.get("drop_lines", 0) or 0),
        eod_n_spots=int(sp.get("eod_n_spots", 5)),
        eod_phase_rad=list(sp.get("eod_phase_rad", [0.7, -0.7])),
        eod_amplitude=float(sp.get("eod_amplitude", 0.028)),
        reso_phase_shift_px=list(sp.get("reso_phase_shift_px", [0, 0])),
        reso_temporal_fill_fraction=float(sp.get("reso_temporal_fill_fraction", 0.71)),
        scan_aspect=float(sp.get("scan_aspect", 2.55)),
        splat_grid_upsample_factor=int(sp.get("splat_grid_upsample_factor", 3)),
        splat_sigma_px=float(sp.get("splat_sigma_px", 0.25)),
        impute_missing=bool(sp.get("impute_missing", False)),
    )


def load_raw(path, max_frames=None):
    arr = np.asarray(tifffile.imread(path))
    if arr.ndim == 3:
        n, y, x = arr.shape
        assert n % 2 == 0, f"odd page count {n}"
        arr = arr.reshape(n // 2, 2, y, x)
    elif arr.ndim != 4:
        raise ValueError(f"unexpected raw shape {arr.shape}")
    if max_frames:
        arr = arr[:max_frames]
    ch0, ch1 = arr[:, 0].astype(np.float32), arr[:, 1].astype(np.float32)
    if ch0.mean() > ch1.mean():
        eod, fluo, which = ch0, ch1, "ch0=EOD, ch1=FLUO"
    else:
        eod, fluo, which = ch1, ch0, "ch1=EOD, ch0=FLUO"
    print(f"  de-interleaved: {which}  "
          f"(fluo mean={fluo.mean():.1f}, eod mean={eod.mean():.1f})")
    return fluo, eod


def load_rois(path, H, W):
    """Return list of boolean masks (H,W). Handles (N,H,W) stacks and (H,W) labels."""
    from scipy.ndimage import zoom
    roi = np.asarray(tifffile.imread(path))
    masks = []
    if roi.ndim == 3:                                   # (N, h, w)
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
        if mb.shape != (H, W):                          # resize to splat grid
            mb = zoom(mb.astype(np.float32),
                      (H / mb.shape[0], W / mb.shape[1]), order=0) > 0.5
        if mb.any():
            masks.append(mb)
    print(f"  loaded {len(masks)} ROI masks (resized to {H}x{W} if needed)")
    return masks


# --------------------------------------------------------------------------- #
# rendering
# --------------------------------------------------------------------------- #
def to_uint8(stack, p_lo=1.0, p_hi=99.5):
    s = np.asarray(stack, np.float32)
    vmin, vmax = np.percentile(s, [p_lo, p_hi])
    if vmax <= vmin:
        vmax = vmin + 1.0
    return (np.clip((s - vmin) / (vmax - vmin), 0, 1) * 255 + 0.5).astype(np.uint8)


def write_gif(frames, path, fps=20, desc="frames"):
    out = [f for f in tqdm(frames, total=len(frames), desc=desc)]
    imageio.mimsave(path, out, duration=1.0 / max(fps, 1), loop=0)
    print(f"  wrote {path}  ({len(out)} frames, "
          f"{out[0].shape[1]}x{out[0].shape[0]})")


def roi_outlines(masks):
    """Boolean outline (H,W) per ROI via erosion XOR."""
    from scipy.ndimage import binary_erosion
    return [m ^ binary_erosion(m) for m in masks]


def overlay_rois(gray_u8_stack, outlines):
    """RGB stack with colored ROI contours burned in."""
    T, H, W = gray_u8_stack.shape
    rgb = np.repeat(gray_u8_stack[..., None], 3, axis=3)
    for k, ol in enumerate(outlines):
        color = ROI_COLORS[k % len(ROI_COLORS)]
        rgb[:, ol] = color
    return rgb


# --------------------------------------------------------------------------- #
# >>> THE ONE LAB-SPECIFIC PIECE <<<  (verify vs shohamlab/eo-accelerated-2p)
# --------------------------------------------------------------------------- #
def compute_positions(Y, X, eod_norm, cfg, H_out, W_out,
                      sinusoidal_x=True, y_model="banded"):
    fill = cfg["reso_temporal_fill_fraction"]
    r = np.arange(Y, dtype=np.float32)[:, None]
    c = np.arange(X, dtype=np.float32)[None, :]

    c_norm = c / (X - 1)
    lo, hi = (1 - fill) / 2.0, 1 - (1 - fill) / 2.0
    valid_x = (c_norm >= lo) & (c_norm <= hi)
    t = (c_norm - lo) / (hi - lo)
    if sinusoidal_x:
        theta = (t - 0.5) * np.pi * fill
        x_pos = np.sin(theta) / (np.sin(0.5 * np.pi * fill) * 2.0) + 0.5
    else:
        x_pos = t
    x_pos = x_pos + cfg["reso_phase_shift_px"][0] / max(W_out, 1)
    xx = np.broadcast_to(np.clip(x_pos, 0, 1) * (W_out - 1), (Y, X)).copy()

    if y_model == "banded":
        yy = np.clip((r + eod_norm) / Y, 0, 1) * (H_out - 1)
    elif y_model == "global":
        yy = np.clip(eod_norm, 0, 1) * (H_out - 1)
    else:
        raise ValueError(y_model)
    return yy, xx, valid_x


def splat_frame(fluo_f, eod_n, cfg, H_out, W_out, kernel, **geo):
    Y, X = fluo_f.shape
    yy, xx, valid_x = compute_positions(Y, X, eod_n, cfg, H_out, W_out, **geo)
    m = valid_x & np.isfinite(fluo_f)
    yy, xx, vals = yy[m].ravel(), xx[m].ravel(), fluo_f[m].ravel().astype(np.float32)
    acc = np.zeros((H_out, W_out), np.float32)
    wsum = np.zeros((H_out, W_out), np.float32)
    iy0, ix0 = np.floor(yy).astype(np.int32), np.floor(xx).astype(np.int32)
    s = cfg["splat_sigma_px"]
    for dy, dx in kernel:
        gy, gx = iy0 + dy, ix0 + dx
        w = np.exp(-0.5 * (((gy - yy) / s) ** 2 + ((gx - xx) / s) ** 2))
        inb = (gy >= 0) & (gy < H_out) & (gx >= 0) & (gx < W_out)
        np.add.at(acc, (gy[inb], gx[inb]), (vals * w)[inb])
        np.add.at(wsum, (gy[inb], gx[inb]), w[inb])
    out = np.zeros_like(acc)
    nz = wsum > 0
    out[nz] = acc[nz] / wsum[nz]
    if cfg["impute_missing"] and (~nz).any():
        from scipy.ndimage import grey_dilation
        out[~nz] = grey_dilation(out, size=(3, 3))[~nz]
    return out


# --------------------------------------------------------------------------- #
def main():
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raw", default=DEFAULT_RAW)
    ap.add_argument("--params", default=DEFAULT_PARAMS)
    ap.add_argument("--rois", default=DEFAULT_ROIS,
                    help="roistack.tif (set to '' to skip ROI overlay/traces)")
    ap.add_argument("--out", default="./run016_out/trial_00011")
    ap.add_argument("--max-frames", type=int, default=400, help="0 = all 2200")
    ap.add_argument("--stride", type=int, default=1)
    ap.add_argument("--fps", type=int, default=20)
    ap.add_argument("--H-out", type=int, default=150)
    ap.add_argument("--y-model", choices=["banded", "global"], default="banded")
    ap.add_argument("--no-sinusoidal-x", action="store_true")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    cfg = load_params(args.params)
    H_out = args.H_out
    W_out = int(round(H_out * cfg["scan_aspect"]))
    print(f"output grid: {H_out} x {W_out}  (aspect {W_out/H_out:.3f})")

    print(f"loading raw: {args.raw}")
    t0 = time.time()
    fluo, eod = load_raw(args.raw, max_frames=args.max_frames or None)
    T, Y, X = fluo.shape
    print(f"  loaded {T} frames of {Y}x{X} in {time.time()-t0:.1f}s")

    if cfg["drop_lines"] > 0 and Y > 2 * cfg["drop_lines"]:
        d = cfg["drop_lines"]
        fluo, eod, Y = fluo[:, d:Y-d], eod[:, d:Y-d], Y - 2 * d
        print(f"  dropped {d} lines top/bottom -> Y={Y}")

    # --- splat every (strided) frame, with progress bar --------------------
    e_lo, e_hi = np.percentile(eod, [1, 99]).astype(np.float32)
    e_hi = max(e_hi, e_lo + 1.0)
    kernel = [(dy, dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1)]
    geo = dict(sinusoidal_x=not args.no_sinusoidal_x, y_model=args.y_model)
    idxs = list(range(0, T, args.stride))

    splat = np.zeros((len(idxs), H_out, W_out), np.float32)
    for k, i in enumerate(tqdm(idxs, total=len(idxs), desc="splatting")):
        eod_n = np.clip((eod[i] - e_lo) / (e_hi - e_lo), 0, 1)
        splat[k] = splat_frame(fluo[i], eod_n, cfg, H_out, W_out, kernel, **geo)

    splat_u8 = to_uint8(splat)
    write_gif(list(splat_u8), os.path.join(args.out, "splatted.gif"),
              fps=args.fps, desc="write_splat")
    imageio.imwrite(os.path.join(args.out, "splatted_mean.png"),
                    to_uint8(splat.mean(0)[None])[0])
    print(f"  wrote {os.path.join(args.out, 'splatted_mean.png')}")

    # --- ROI overlay + traces ---------------------------------------------
    if args.rois:
        try:
            masks = load_rois(args.rois, H_out, W_out)
        except FileNotFoundError:
            print(f"  ROI file not found ({args.rois}); skipping ROI step")
            masks = []
        if masks:
            rgb = overlay_rois(splat_u8, roi_outlines(masks))
            write_gif(list(rgb), os.path.join(args.out, "splatted_rois.gif"),
                      fps=args.fps, desc="write_rois")
            # per-ROI mean fluorescence over time
            traces = np.stack([splat[:, m].mean(1) for m in masks], axis=1)  # (T,N)
            np.savetxt(os.path.join(args.out, "roi_traces.csv"), traces,
                       delimiter=",",
                       header=",".join(f"roi{j}" for j in range(len(masks))),
                       comments="")
            print(f"  wrote {os.path.join(args.out, 'roi_traces.csv')} "
                  f"({traces.shape[0]} frames x {traces.shape[1]} ROIs)")
            _plot_traces(traces, os.path.join(args.out, "roi_traces.png"))

    print("DONE. outputs in:", os.path.abspath(args.out))


def _plot_traces(traces, path):
    """dF/F per ROI (F0 = per-ROI temporal median)."""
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


if __name__ == "__main__":
    main()

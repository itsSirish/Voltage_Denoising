#!/usr/bin/env python3
"""calibrate_geometry.py - find which splat geometry best matches the lab reference.

Splats a small number of frames under every (y_model x sinusoidal_x) combination,
compares each to the lab's reference _splatted.tif (best of 4 flips), and reports
the per-frame correlation. Tells you whether a different geometry option matches
the lab, or whether none does (meaning we need the lab's eo-accelerated-2p code).

Reuses load_raw / load_params / compute_positions / splat_frame from
splat_and_reconstruct.py (run from the same directory).

Usage:
  python calibrate_geometry.py \
    --raw /scratch/sd5963/.../vis-...-_00001.tif \
    --ref /scratch/sd5963/.../vis-...-_00001_splatted.tif \
    --frames 30
"""

import argparse
import numpy as np
import tifffile

from splat_and_reconstruct import load_raw, load_params, compute_positions, splat_frame

FLIPS = {
    "identity":   lambda a: a,
    "flip-LR":    lambda a: a[:, ::-1],
    "flip-UD":    lambda a: a[::-1, :],
    "flip-LR+UD": lambda a: a[::-1, ::-1],
}


# Pearson correlation between two arrays
def corr(a, b):
    a = a.ravel().astype(np.float64); b = b.ravel().astype(np.float64)
    a -= a.mean(); b -= b.mean()
    d = np.sqrt((a * a).sum() * (b * b).sum())
    return float((a * b).sum() / d) if d > 0 else 0.0


# splat N frames under one geometry config (no baked-in flip)
def splat_n(fluo, eod, cfg, H_out, W_out, n, e_lo, e_hi, geo):
    kernel = [(dy, dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1)]
    out = np.zeros((n, H_out, W_out), np.float32)
    for i in range(n):
        eod_n = np.clip((eod[i] - e_lo) / (e_hi - e_lo), 0, 1)
        out[i] = splat_frame(fluo[i], eod_n, cfg, H_out, W_out, kernel, **geo)
    return out


# CLI: sweep all geometry configs and report best correlation to the reference
def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raw", required=True)
    ap.add_argument("--ref", required=True)
    ap.add_argument("--params",
                    default="/scratch/sd5963/voltage_denoising_2026/data/splat_params.json")
    ap.add_argument("--frames", type=int, default=30)
    ap.add_argument("--H-out", type=int, default=150)
    args = ap.parse_args()

    cfg = load_params(args.params)
    H_out = args.H_out
    W_out = int(round(H_out * cfg["scan_aspect"]))

    print(f"loading {args.frames} raw frames + reference")
    fluo, eod = load_raw(args.raw, max_frames=args.frames)
    Y = fluo.shape[1]
    if cfg["drop_lines"] > 0 and Y > 2 * cfg["drop_lines"]:
        d = cfg["drop_lines"]
        fluo, eod = fluo[:, d:Y-d], eod[:, d:Y-d]
    with tifffile.TiffFile(args.ref) as tf:
        ref = np.stack([tf.pages[i].asarray()
                        for i in range(min(args.frames, len(tf.pages)))]).astype(np.float32)
    n = min(args.frames, ref.shape[0], fluo.shape[0])
    ref = ref[:n]

    e_lo, e_hi = np.percentile(eod, [1, 99]).astype(np.float32)
    e_hi = max(e_hi, e_lo + 1.0)

    print("=" * 64)
    results = []
    for y_model in ("banded", "global"):
        for sin_x in (True, False):
            geo = dict(sinusoidal_x=sin_x, y_model=y_model)
            ours = splat_n(fluo, eod, cfg, H_out, W_out, n, e_lo, e_hi, geo)
            # best flip by mean-image correlation
            best_flip, best_mr = "identity", -2.0
            for fn_name, fn in FLIPS.items():
                mr = corr(fn(ours.mean(0)), ref.mean(0))
                if mr > best_mr:
                    best_flip, best_mr = fn_name, mr
            fn = FLIPS[best_flip]
            rs = np.array([corr(fn(ours[i]), ref[i]) for i in range(n)])
            tag = f"y={y_model:<6} sinusoidal_x={str(sin_x):<5}"
            print(f"  {tag}  flip={best_flip:<10}  "
                  f"mean_img_r={best_mr:+.3f}  per_frame_r={rs.mean():+.3f}")
            results.append((rs.mean(), best_mr, y_model, sin_x, best_flip))

    print("=" * 64)
    results.sort(reverse=True)
    r, mr, ym, sx, flip = results[0]
    print(f"BEST: y_model={ym}, sinusoidal_x={sx}, flip={flip}  "
          f"(per_frame_r={r:+.3f}, mean_img_r={mr:+.3f})")
    if r > 0.5:
        print("  -> use this config in splat_and_reconstruct.py")
    else:
        print("  -> no config matches; the lab's exact geometry is needed")
        print("     (port compute_positions from shohamlab/eo-accelerated-2p)")
    print("=" * 64)


if __name__ == "__main__":
    main()

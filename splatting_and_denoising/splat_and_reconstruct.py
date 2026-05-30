#!/usr/bin/env python3
"""splat_and_reconstruct.py - splat raw EOD-accelerated 2p TIF -> splatted.tif"""

import argparse
import json
import os
import time

import numpy as np
import tifffile

DEFAULT_PARAMS = "/scratch/sd5963/voltage_denoising_2026/data/splat_params.json"


# parse splat_params.json into a flat config dict
def load_params(path):
    blob = json.load(open(path))
    sp  = blob.get("splatting", {})
    pre = blob.get("preprocessing", {})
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


# load raw interleaved TIF -> de-interleaved (fluo, eod); channels auto-detected by mean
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


# LAB-SPECIFIC: map each raw sample to (y,x) on the splat grid; verify vs shohamlab/eo-accelerated-2p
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


# Gaussian-splat one frame onto the upsampled grid
def splat_frame(fluo_f, eod_n, cfg, H_out, W_out, kernel, **geo):
    Y, X = fluo_f.shape
    yy, xx, valid_x = compute_positions(Y, X, eod_n, cfg, H_out, W_out, **geo)
    m = valid_x & np.isfinite(fluo_f)
    yy, xx, vals = yy[m].ravel(), xx[m].ravel(), fluo_f[m].ravel().astype(np.float32)
    acc  = np.zeros((H_out, W_out), np.float32)
    wsum = np.zeros((H_out, W_out), np.float32)
    iy0, ix0 = np.floor(yy).astype(np.int32), np.floor(xx).astype(np.int32)
    s = cfg["splat_sigma_px"]
    for dy, dx in kernel:
        gy, gx = iy0 + dy, ix0 + dx
        w = np.exp(-0.5 * (((gy - yy) / s) ** 2 + ((gx - xx) / s) ** 2))
        inb = (gy >= 0) & (gy < H_out) & (gx >= 0) & (gx < W_out)
        np.add.at(acc,  (gy[inb], gx[inb]), (vals * w)[inb])
        np.add.at(wsum, (gy[inb], gx[inb]), w[inb])
    out = np.zeros_like(acc)
    nz = wsum > 0
    out[nz] = acc[nz] / wsum[nz]
    if cfg["impute_missing"] and (~nz).any():
        from scipy.ndimage import grey_dilation
        out[~nz] = grey_dilation(out, size=(3, 3))[~nz]
    return out


# CLI: splat all frames from raw TIF and stream results to splatted.tif
def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("raw",               help="path to raw .tif")
    ap.add_argument("--params",          default=DEFAULT_PARAMS)
    ap.add_argument("--out",             default="./run016_out/trial_00011")
    ap.add_argument("--max-frames",      type=int, default=400, help="0 = all 2200")
    ap.add_argument("--stride",          type=int, default=1)
    ap.add_argument("--H-out",           type=int, default=150)
    ap.add_argument("--y-model",         choices=["banded", "global"], default="banded")
    ap.add_argument("--no-sinusoidal-x", action="store_true")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    cfg   = load_params(args.params)
    H_out = args.H_out
    W_out = int(round(H_out * cfg["scan_aspect"]))
    geo   = dict(sinusoidal_x=not args.no_sinusoidal_x, y_model=args.y_model)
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

    e_lo, e_hi = np.percentile(eod, [1, 99]).astype(np.float32)
    e_hi = max(e_hi, e_lo + 1.0)
    kernel = [(dy, dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1)]
    idxs   = list(range(0, T, args.stride))
    tif_path = os.path.join(args.out, "splatted.tif")

    print(f"splatting {len(idxs)} frames -> {tif_path}")
    t0 = time.time()
    with tifffile.TiffWriter(tif_path, bigtiff=True) as tw:
        for i in idxs:
            eod_n = np.clip((eod[i] - e_lo) / (e_hi - e_lo), 0, 1)
            tw.write(splat_frame(fluo[i], eod_n, cfg, H_out, W_out, kernel, **geo)
                     .astype(np.float32), contiguous=True)
    print(f"  wrote {tif_path}  ({len(idxs)} frames, {H_out}x{W_out}) "
          f"in {time.time()-t0:.1f}s")
    print("DONE. outputs in:", os.path.abspath(args.out))


if __name__ == "__main__":
    main()

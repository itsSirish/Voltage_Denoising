#!/usr/bin/env python3
"""viz_raw_data.py - visualize the raw EOD-accelerated 2p TIF for one trial."""

import argparse
import os
import time

import numpy as np
import tifffile
import imageio.v2 as imageio

DEFAULT_RAW = ("/scratch/sd5963/voltage_denoising_2026/data/"
               "vis-stim-force1s-FOV3_440Hz_8X_2p5x1SAM_0p71t-0p9s-FF_"
               "0p25ms-fb_bin1_filter_on_EOD-off_00011.tif")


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
    ch0 = arr[:, 0].astype(np.float32)
    ch1 = arr[:, 1].astype(np.float32)
    if ch0.mean() > ch1.mean():
        eod, fluo, which = ch0, ch1, "ch0=EOD, ch1=FLUO"
    else:
        eod, fluo, which = ch1, ch0, "ch1=EOD, ch0=FLUO"
    print(f"  de-interleaved: {which}  "
          f"(fluo mean={fluo.mean():.1f}, eod mean={eod.mean():.1f})")
    return fluo, eod


# robust percentile contrast stretch -> uint8
def to_uint8(stack, p_lo=1.0, p_hi=99.5):
    s = np.asarray(stack, np.float32)
    vmin, vmax = np.percentile(s, [p_lo, p_hi])
    if vmax <= vmin:
        vmax = vmin + 1.0
    return (np.clip((s - vmin) / (vmax - vmin), 0, 1) * 255 + 0.5).astype(np.uint8)


# write a frame stack as an animated GIF with optional nearest upscale
def write_gif(stack_u8, path, fps=20, upscale=(1, 1)):
    fy, fx = upscale
    frames = []
    for fr in stack_u8:
        if fy != 1 or fx != 1:
            fr = np.repeat(np.repeat(fr, fy, 0), fx, 1)
        frames.append(fr)
    imageio.mimsave(path, frames, duration=1.0 / max(fps, 1), loop=0)
    print(f"  wrote {path}  ({len(frames)} frames, "
          f"{frames[0].shape[1]}x{frames[0].shape[0]})")


# CLI: load the raw trial, write raw fluo + EOD position GIFs
def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("raw", help="path to raw .tif")
    ap.add_argument("--out", default="./run016_out/trial_00011")
    ap.add_argument("--max-frames", type=int, default=400, help="0 = all 2200")
    ap.add_argument("--stride", type=int, default=1)
    ap.add_argument("--fps", type=int, default=20)
    ap.add_argument("--raw-upscale-y", type=int, default=6)
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    print(f"loading raw: {args.raw}")
    t0 = time.time()
    fluo, eod = load_raw(args.raw, max_frames=args.max_frames or None)
    print(f"  loaded {fluo.shape[0]} frames of {fluo.shape[1]}x{fluo.shape[2]} "
          f"in {time.time()-t0:.1f}s")

    sel = slice(0, fluo.shape[0], args.stride)
    write_gif(to_uint8(fluo[sel]), os.path.join(args.out, "raw_fluo.gif"),
              fps=args.fps, upscale=(args.raw_upscale_y, 1))
    write_gif(to_uint8(eod[sel], 0.5, 99.9),
              os.path.join(args.out, "raw_eod_position.gif"),
              fps=args.fps, upscale=(args.raw_upscale_y, 1))
    print("DONE. outputs in:", os.path.abspath(args.out))


if __name__ == "__main__":
    main()

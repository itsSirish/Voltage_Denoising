#!/usr/bin/env python3
"""Simple GIF of one splatted movie. Default acq 00056.

  python3 make_splatted_gif.py [ACQ] [STEP]

ACQ  = 5-digit trial id (default 00056)
STEP = take every STEP-th frame (default 8)  -> keeps memory low

Reads frames by explicit page index (key=...) so it works on the bare
`*_splatted.tif` phantom-series files, not just splatted_aligned.
"""
import sys, glob, numpy as np, tifffile, imageio.v2 as imageio

ACQ  = sys.argv[1] if len(sys.argv) > 1 else "00056"
STEP = int(sys.argv[2]) if len(sys.argv) > 2 else 8
DATA = "/scratch/sd5963/voltage_denoising_2026/data"
OUT  = f"/scratch/sd5963/voltage_denoising_2026/figs/movie_splatted_{ACQ}.gif"

path = glob.glob(f"{DATA}/*_{ACQ}_splatted.tif")[0]
print(f"[gif] reading {path}")

with tifffile.TiffFile(path) as tf:
    n = len(tf.pages)
    keys = list(range(0, n, STEP))
    mov = tf.asarray(key=keys).astype(np.float32)        # (len(keys),150,382)
print(f"[gif] {n} pages -> {mov.shape} (step={STEP})")

lo, hi = np.percentile(mov, [1, 99.5])                    # robust contrast
mov = np.clip((mov - lo) / (hi - lo), 0, 1)
frames = (mov * 255).astype(np.uint8)

imageio.mimsave(OUT, list(frames), fps=20, loop=0)
print(f"[gif] saved {OUT}  frames={len(frames)}")

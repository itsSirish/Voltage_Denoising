"""
inspect_tifs.py
===============
Run this on the HPC cluster to print everything needed to reverse-engineer
the splatting geometry. Paste the full output back so the pipeline can be fixed.

Usage
-----
  python inspect_tifs.py \
      --raw     /scratch/sd5963/voltage_denoising_2026/data/vis-stim-..._00011.tif \
      --splatted /scratch/sd5963/voltage_denoising_2026/data/vis-stim-..._00011_splatted.tif \
      --splat_params /scratch/sd5963/voltage_denoising_2026/data/splat_params.json
"""

import argparse
import json
import numpy as np
import tifffile

def inspect(label, path):
    print(f"\n{'='*60}")
    print(f"  {label}")
    print(f"  {path}")
    print(f"{'='*60}")
    with tifffile.TiffFile(path) as tf:
        s = tf.series[0]
        data = s.asarray()
        print(f"  shape        : {data.shape}")
        print(f"  dtype        : {data.dtype}")
        print(f"  axes         : {s.axes}")
        print(f"  n_pages      : {len(tf.pages)}")
        print(f"  page[0] shape: {tf.pages[0].shape}")

        # Value stats
        flat = data.astype(np.float32).ravel()
        print(f"  min          : {flat.min():.4f}")
        print(f"  max          : {flat.max():.4f}")
        print(f"  mean         : {flat.mean():.4f}")
        print(f"  std          : {flat.std():.4f}")
        print(f"  p1           : {np.percentile(flat,  1):.4f}")
        print(f"  p99          : {np.percentile(flat, 99):.4f}")

        # ImageJ / OME metadata
        if tf.imagej_metadata:
            print(f"\n  ImageJ metadata:")
            for k, v in tf.imagej_metadata.items():
                print(f"    {k}: {v}")
        if tf.ome_metadata:
            print(f"\n  OME metadata (first 800 chars):")
            print(f"    {str(tf.ome_metadata)[:800]}")

        # Resolution tags
        page = tf.pages[0]
        for tag in page.tags.values():
            if any(x in tag.name.lower() for x in
                   ['resolution', 'pixel', 'spacing', 'scale', 'unit',
                    'xresolution', 'yresolution']):
                print(f"  tag [{tag.code}] {tag.name}: {tag.value}")

    return data

def print_ratio(raw, splatted):
    print(f"\n{'='*60}")
    print("  GEOMETRY RATIOS  (splatted / raw)")
    print(f"{'='*60}")
    rshape = raw.shape
    sshape = splatted.shape

    # Identify frame / Y / X axes
    # raw      likely (N, 2, H_r, W_r)  or (N, H_r, W_r)
    # splatted likely (N, H_s, W_s)     or (N, 1, H_s, W_s)

    def hw(shape):
        """Return (N_frames, H, W) regardless of channel dim."""
        if len(shape) == 4:
            return shape[0], shape[2], shape[3]
        elif len(shape) == 3:
            return shape[0], shape[1], shape[2]
        else:
            return 1, shape[-2], shape[-1]

    rN, rH, rW = hw(rshape)
    sN, sH, sW = hw(sshape)

    print(f"  raw      frames={rN}  H={rH}  W={rW}")
    print(f"  splatted frames={sN}  H={sH}  W={sW}")
    print(f"  H ratio  splatted/raw = {sH}/{rH} = {sH/rH:.6f}")
    print(f"  W ratio  splatted/raw = {sW}/{rW} = {sW/rW:.6f}")
    print(f"  N ratio  splatted/raw = {sN}/{rN} = {sN/rN:.6f}")

    # What upsample factor would make these match?
    import math
    for axis_name, s_dim, r_dim in [("H", sH, rH), ("W", sW, rW)]:
        ratio = s_dim / r_dim
        nearest_int = round(ratio)
        print(f"\n  {axis_name}: splatted={s_dim}  raw={r_dim}  "
              f"ratio={ratio:.4f}  nearest_int={nearest_int}")
        # Check if it's close to an integer
        if abs(ratio - nearest_int) < 0.05:
            print(f"      → likely upsample factor = {nearest_int}")
        else:
            # Maybe it's scan_aspect * something
            for upsample in [1, 2, 3, 4]:
                for aspect in [1.0, 2.0, 2.55, 3.0]:
                    predicted = r_dim * upsample * aspect
                    if abs(predicted - s_dim) < 2:
                        print(f"      → fits:  raw * upsample({upsample}) * aspect({aspect}) "
                              f"= {predicted:.1f} ≈ {s_dim}")

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--raw",          required=True)
    p.add_argument("--splatted",     required=True)
    p.add_argument("--splat_params", required=True)
    args = p.parse_args()

    with open(args.splat_params) as f:
        params = json.load(f)
    print("\n=== splat_params.json ===")
    print(json.dumps(params, indent=2))

    raw      = inspect("RAW",      args.raw)
    splatted = inspect("SPLATTED", args.splatted)
    print_ratio(raw, splatted)

    # Extra: print one row of EOD channel from raw to understand signal shape
    print(f"\n{'='*60}")
    print("  EOD CHANNEL SAMPLE  (frame 10, row 16)")
    print(f"{'='*60}")
    if raw.ndim == 4:
        eod_row = raw[10, 1, 16, :]     # (N, ch, H, W)
    else:
        eod_row = raw[11, 16, :]        # fallback
    print(f"  shape  : {eod_row.shape}")
    print(f"  min    : {eod_row.min()}")
    print(f"  max    : {eod_row.max()}")
    print(f"  mean   : {eod_row.mean():.2f}")
    print(f"  std    : {eod_row.std():.2f}")
    # Print 20 evenly-spaced samples across the row
    idx = np.linspace(0, len(eod_row)-1, 20, dtype=int)
    vals = eod_row[idx]
    print(f"  samples at cols {idx.tolist()}:")
    print(f"  values         {vals.tolist()}")

    # Same for fluo channel
    print(f"\n  FLUO CHANNEL SAMPLE  (frame 10, row 16)")
    if raw.ndim == 4:
        fluo_row = raw[10, 0, 16, :]
    else:
        fluo_row = raw[10, 16, :]
    print(f"  min: {fluo_row.min()}  max: {fluo_row.max()}  mean: {fluo_row.mean():.2f}")
    print(f"  samples: {fluo_row[idx].tolist()}")

if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""splat_viz.py — visualize a splatted.tif with the canonical viz_movie method.

Writes {stem}_mean.png, {stem}_movie.gif, {stem}_cells_dff.gif,
{stem}_cells_rollmean.gif (stem defaults to the tif basename).
"""

import argparse
import os
import time

import viz_movie

DEFAULT_ROIS = "/scratch/vsp7230/Voltage_Denoising/data/roistack.tif"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("tif", help="path to splatted.tif")
    ap.add_argument("--rois", default=DEFAULT_ROIS, help="roistack.tif (set '' to skip ROIs)")
    ap.add_argument("--out", default=None, help="output folder (default: tif's folder)")
    ap.add_argument("--stem", default=None, help="output filename stem (default: tif basename)")
    ap.add_argument("--fps", type=int, default=viz_movie.GIF_FPS)
    args = ap.parse_args()

    out = args.out or os.path.dirname(os.path.abspath(args.tif))
    stem = args.stem or os.path.splitext(os.path.basename(args.tif))[0]
    os.makedirs(out, exist_ok=True)

    print(f"loading {args.tif}")
    t0 = time.time()
    mov = viz_movie.load_movie(args.tif)
    print(f"  {mov.shape} in {time.time()-t0:.1f}s")

    roi = contour = None
    if args.rois and os.path.exists(args.rois):
        roi, contour = viz_movie.load_roi(args.rois, shape=mov.shape[1:])
        print(f"  {roi.shape[0]} ROI masks")
    elif args.rois:
        print(f"  ROI file not found ({args.rois}); movie + mean only")

    viz_movie.visualize(mov, out, stem, roi=roi, contour=contour, title=stem, fps=args.fps)
    print("DONE. outputs in:", os.path.abspath(out))


if __name__ == "__main__":
    main()

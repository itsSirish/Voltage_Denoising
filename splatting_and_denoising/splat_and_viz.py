#!/usr/bin/env python3
"""splat_and_viz.py — reconstruct raw -> splatted.tif via splat_and_reconstruct,
then visualize it with the canonical viz_movie method.

Outputs in --out: splatted.tif (+ preview) and the 4 viz_movie artifacts
(splatted_mean.png, splatted_movie.gif, splatted_cells_dff.gif,
splatted_cells_rollmean.gif).
"""

import argparse
import os
import time

import splat_and_reconstruct as sar
import viz_movie

DATA = "/scratch/vsp7230/Voltage_Denoising/data"
DEFAULT_RAW = os.path.join(
    DATA, "vis-stim-force1s-FOV3_440Hz_8X_2p5x1SAM_0p71t-0p9s-FF_"
          "0p25ms-fb_bin1_filter_on_EOD-off_00011.tif")
DEFAULT_PARAMS = os.path.join(DATA, "splat_params.json")
DEFAULT_ROIS = os.path.join(DATA, "roistack.tif")


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raw", default=DEFAULT_RAW)
    ap.add_argument("--params", default=DEFAULT_PARAMS)
    ap.add_argument("--rois", default=DEFAULT_ROIS, help="roistack.tif (set '' to skip ROIs)")
    ap.add_argument("--out", default="./run016_out/trial_00011")
    ap.add_argument("--max-frames", type=int, default=0, help="0 = all frames")
    ap.add_argument("--no-mp", action="store_true")
    ap.add_argument("--fps", type=int, default=viz_movie.GIF_FPS)
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    params = sar.load_params(args.params)
    if args.max_frames:
        params["preprocessing"]["n_frames"] = args.max_frames
    if args.no_mp:
        params["splatting"]["use_multiprocessing"] = False

    out_tif = os.path.join(args.out, "splatted.tif")
    print(f"loading raw: {args.raw}")
    t0 = time.time()
    series = sar.load_ojami_tiff(args.raw, n_frames=params["preprocessing"]["n_frames"], verbose=True)
    print(f"  loaded {series.shape} in {time.time()-t0:.1f}s")
    print(f"splatting -> {out_tif}")
    sar._process_series(out_tif, series, params, save_preview=True, verbose=True)

    mov = viz_movie.load_movie(out_tif)
    roi = contour = None
    if args.rois and os.path.exists(args.rois):
        roi, contour = viz_movie.load_roi(args.rois, shape=mov.shape[1:])
        print(f"  {roi.shape[0]} ROI masks")
    elif args.rois:
        print(f"  ROI file not found ({args.rois}); movie + mean only")

    viz_movie.visualize(mov, args.out, "splatted", roi=roi, contour=contour,
                        title="splatted", fps=args.fps)
    print("DONE. outputs in:", os.path.abspath(args.out))


if __name__ == "__main__":
    main()

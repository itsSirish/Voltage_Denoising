#!/usr/bin/env python3
"""compare_movies.py — side-by-side comparison of two or more movies using the
canonical viz_movie method.

For each movie it builds the dF/F overlay, the rolling-mean+contour movie and the
plain rolling-mean movie, tiles them left-to-right, and writes:
    {out}_mean.png        means side by side
    {out}_movie.gif       plain rolling-mean movies side by side
    {out}_cells_dff.gif   dF/F overlays side by side          (if ROIs available)
    {out}_cells_rollmean.gif  rolling-mean + contours side by side  (if ROIs)

Usage:
    python compare_movies.py a.tif b.tif --out figs/cmp
    python compare_movies.py "raw=a.tif" "bm4d=b.tif" --rois roistack.tif --out figs/cmp
"""

import argparse
import os

import numpy as np
from scipy.ndimage import zoom

import viz_movie

DEFAULT_ROIS = "/scratch/vsp7230/Voltage_Denoising/data/roistack.tif"


def _parse(spec):
    if "=" in spec:
        label, path = spec.split("=", 1)
    else:
        label, path = os.path.splitext(os.path.basename(spec))[0], spec
    return label, path


def _resize_to(mov, shape):
    if mov.shape[1:] == shape:
        return mov
    zy, zx = shape[0] / mov.shape[1], shape[1] / mov.shape[2]
    return np.stack([zoom(fr, (zy, zx), order=1) for fr in mov])


def _tile(frame_lists, out_gif, fps):
    T = min(len(f) for f in frame_lists)
    h = frame_lists[0][0].shape[0]
    sep = np.full((h, 6, 3), 255, np.uint8)
    frames = []
    for i in range(T):
        tiles = []
        for fl in frame_lists:
            tiles += [fl[i], sep]
        frames.append(viz_movie.up2(np.concatenate(tiles[:-1], axis=1)))
    viz_movie.imageio.mimsave(out_gif, frames, fps=fps, loop=0)
    print(f"  wrote {out_gif}  ({T} frames)")


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("movies", nargs="+", help="movie tifs (optionally label=path.tif)")
    ap.add_argument("--rois", default=DEFAULT_ROIS, help="roistack.tif (set '' to skip ROIs)")
    ap.add_argument("--out", required=True, help="output path prefix")
    ap.add_argument("--fps", type=int, default=viz_movie.GIF_FPS)
    ap.add_argument("--n", type=int, default=200, help="frames per movie")
    args = ap.parse_args()

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    labels, paths = zip(*[_parse(s) for s in args.movies])
    movies = [viz_movie.load_movie(p, n=args.n) for p in paths]
    shape = movies[0].shape[1:]
    movies = [_resize_to(m, shape) for m in movies]
    print(f"comparing {len(movies)} movies @ {shape}: {', '.join(labels)}")

    roi = contour = None
    if args.rois and os.path.exists(args.rois):
        roi, contour = viz_movie.load_roi(args.rois, shape=shape)
        print(f"  {roi.shape[0]} ROI masks")

    means = [viz_movie.gray_rgb(m.mean(0)) for m in movies]
    sep_h = np.full((means[0].shape[0], 6, 3), 1.0)
    panel = np.concatenate([t for m in means for t in (m, sep_h)][:-1], axis=1)
    viz_movie.imageio.imwrite(f"{args.out}_mean.png", (panel * 255).astype(np.uint8))
    print(f"  wrote {args.out}_mean.png")

    _tile([viz_movie.rollmean_frames(m) for m in movies], f"{args.out}_movie.gif", args.fps)
    if roi is not None:
        _tile([viz_movie.dff_overlay_frames(m, roi, viz_movie.gray_rgb(m.mean(0))) for m in movies],
              f"{args.out}_cells_dff.gif", args.fps)
        _tile([viz_movie.rollmean_contour_frames(m, contour) for m in movies],
              f"{args.out}_cells_rollmean.gif", args.fps)
    print("DONE.")


if __name__ == "__main__":
    main()

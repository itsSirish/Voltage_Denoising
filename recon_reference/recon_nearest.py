"""recon_nearest.py -- reconstruct an EOD-accelerated 2P acquisition by NEAREST-NEIGHBOUR.

Method
------
Each reconstruction-grid cell takes the intensity of the single closest scattered
sample (a Voronoi / piecewise-constant image). No averaging, so it is the sharpest
and the noisiest of the four methods and preserves sample-independent noise best.

Mean projection
---------------
The output is the temporal MEAN image (Tucker's "does the mean projection look good"
check). It is built PER FRAME and averaged: reconstruct each frame from its own samples,
then average the images. A single time-averaged cloud instead would freeze the samples
at one EOD phase and bake the scan-row sampling pattern into the mean image (blocky);
per-frame reconstruction averages that pattern out.

Usage
-----
    python recon_nearest.py RAW.tif splat_params.json [--nframes 100] [--out recon_nearest.tif]
"""
import argparse
import os

import numpy as np
import tifffile
from scipy.spatial import cKDTree

from scan_geometry import load, frame_cloud


def nearest(pts, vals, query):
    """Nearest-neighbour estimate at each query point.

    pts   (N, 2)  sample positions,   vals (N,) sample values,
    query (Q, 2)  grid-cell centres -> returns (Q,) estimated values.
    """
    _, idx = cKDTree(pts).query(query, k=1)
    return vals[idx]


def reconstruct(raw_tif, params, nframes=100):
    """Raw acquisition -> mean-projection image (fy, fx) via per-frame nearest + average."""
    series, model, grid = load(raw_tif, params, nframes)
    q = grid.centres()
    acc = np.zeros((grid.fy, grid.fx), np.float64)
    for f in range(len(series)):
        pts, vals = frame_cloud(series[f], model)
        acc += nearest(pts, vals, q).reshape(grid.fy, grid.fx)
    return (acc / len(series)).astype(np.float32), grid


def save_preview(img, path):
    """Write a display PNG next to the tif (skipped if matplotlib is unavailable)."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return
    lo, hi = np.percentile(img, [1, 99.5])
    plt.figure(figsize=(img.shape[1] / 40, img.shape[0] / 40))
    plt.imshow(img, cmap="gray", vmin=lo, vmax=hi)
    plt.axis("off")
    plt.tight_layout(pad=0)
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("raw", help="raw ScanImage .tif")
    ap.add_argument("params", help="splat_params.json for this run")
    ap.add_argument("--nframes", type=int, default=100,
                    help="frames reconstructed and averaged (more = cleaner mean)")
    ap.add_argument("--out", default="recon_nearest.tif")
    a = ap.parse_args()

    img, _ = reconstruct(a.raw, a.params, nframes=a.nframes)
    tifffile.imwrite(a.out, img)
    save_preview(img, os.path.splitext(a.out)[0] + ".png")
    print(f"nearest ({a.nframes}f) -> {a.out}  shape={img.shape}  "
          f"mean={img.mean():.1f}  std={img.std():.1f}")


if __name__ == "__main__":
    main()

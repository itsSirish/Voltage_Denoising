"""recon_idw.py -- reconstruct an EOD-accelerated 2P acquisition by INVERSE-DISTANCE WEIGHTING.

Method
------
Each reconstruction-grid cell is a weighted average of its k nearest scattered samples,
with weight = 1 / distance**power. Higher `power` concentrates weight on the closest
sample (approaching nearest-neighbour); lower `power` gives a smoother blend. Cheap,
robust, always within the data range -- a good middle ground between nearest and kriging.

Mean projection
---------------
The output is the temporal MEAN image, built PER FRAME and averaged: reconstruct each
frame from its own samples, then average the images. A single time-averaged cloud instead
would freeze the samples at one EOD phase and bake the scan-row sampling pattern into the
mean image (blocky); per-frame reconstruction averages that pattern out.

Usage
-----
    python recon_idw.py RAW.tif splat_params.json [--k 12] [--power 2.0] [--nframes 100]
"""
import argparse
import os

import numpy as np
import tifffile
from scipy.spatial import cKDTree

from scan_geometry import load, frame_cloud


def idw(pts, vals, query, k=12, power=2.0):
    """Inverse-distance-weighted estimate over the k nearest samples.

    pts   (N, 2)  sample positions,   vals (N,) sample values,
    query (Q, 2)  grid-cell centres -> returns (Q,) estimated values.
    The 1e-12 distance floor keeps a query that coincides with a sample finite.
    """
    k = min(int(k), len(pts))                          # cap at the sample count
    d, idx = cKDTree(pts).query(query, k=k)
    if k == 1:                                          # scipy squeezes the neighbour axis
        d, idx = d[:, None], idx[:, None]
    w = 1.0 / np.maximum(d, 1e-12) ** power            # (Q, k)
    return (w * vals[idx]).sum(1) / w.sum(1)


def reconstruct(raw_tif, params, nframes=100, k=12, power=2.0):
    """Raw acquisition -> mean-projection image (fy, fx) via per-frame IDW + average."""
    series, model, grid = load(raw_tif, params, nframes)
    q = grid.centres()
    acc = np.zeros((grid.fy, grid.fx), np.float64)
    for f in range(len(series)):
        pts, vals = frame_cloud(series[f], model)
        acc += idw(pts, vals, q, k=k, power=power).reshape(grid.fy, grid.fx)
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
    ap.add_argument("--k", type=int, default=12, help="nearest samples per grid cell")
    ap.add_argument("--power", type=float, default=2.0, help="inverse-distance exponent")
    ap.add_argument("--nframes", type=int, default=100,
                    help="frames reconstructed and averaged (more = cleaner mean)")
    ap.add_argument("--out", default="recon_idw.tif")
    a = ap.parse_args()

    img, _ = reconstruct(a.raw, a.params, nframes=a.nframes, k=a.k, power=a.power)
    tifffile.imwrite(a.out, img)
    save_preview(img, os.path.splitext(a.out)[0] + ".png")
    print(f"idw ({a.nframes}f, k={a.k}, power={a.power}) -> {a.out}  shape={img.shape}  "
          f"mean={img.mean():.1f}  std={img.std():.1f}")


if __name__ == "__main__":
    main()

"""recon_ordinary_kriging.py -- reconstruct an EOD-accelerated 2P acquisition by
LOCAL ORDINARY KRIGING.

Method
------
For every reconstruction-grid cell, solve the ordinary-kriging system over its k nearest
scattered samples using a FIXED (fit-free) variogram gamma(h):

    [ G   1 ] [ w      ]   [ g0 ]          G[i,j] = gamma(|s_i - s_j|)   (neighbour-neighbour)
    [ 1^T 0 ] [ lambda ] = [ 1  ]          g0[i]  = gamma(|s_i - x|)     (neighbour-query)

The Lagrange row/column enforces sum(w) = 1 (unbiasedness), which is what makes it
"ordinary" kriging. The estimate is w . vals over the neighbours. The variogram is
parameterised by nugget (given as a FRACTION of the sample variance), sill (= sample
variance), and range (correlation length in grid px) -- no variogram is fitted from the
data, so the knobs are interpretable and the whole frame solves in one batched solve.

Mean projection
---------------
The output is the temporal MEAN image, built PER FRAME and averaged: krige each frame from
its own samples, then average the images. A single time-averaged cloud instead would freeze
the samples at one EOD phase and bake the scan-row sampling pattern into the mean image
(blocky); per-frame reconstruction averages that pattern out.

Usage
-----
    python recon_ordinary_kriging.py RAW.tif splat_params.json
        [--model gaussian] [--nugget 0.3] [--range 6.0] [--k 12] [--nframes 100]
"""
import argparse
import os

import numpy as np
import tifffile
from scipy.spatial import cKDTree

from scan_geometry import load, frame_cloud


def variogram(h, nugget, sill, rng, model="gaussian"):
    """Semivariance gamma(h). gamma(0)=0; the nugget adds a discontinuity for h>0."""
    h = np.asarray(h, np.float64)
    rng = max(float(rng), 1e-6)
    if model == "gaussian":
        g = sill * (1.0 - np.exp(-(h * h) / (rng * rng)))
    elif model == "exponential":
        g = sill * (1.0 - np.exp(-h / rng))
    elif model == "spherical":
        hr = np.clip(h / rng, 0, 1)
        g = sill * (1.5 * hr - 0.5 * hr ** 3)
    else:
        raise ValueError(f"unknown variogram model: {model}")
    return g + nugget * (h > 0)


def ordinary_kriging(pts, vals, query, model="gaussian", nugget=0.3, rng=6.0, k=12):
    """Local ordinary-kriging estimate at each query point.

    pts   (N, 2)  sample positions,   vals (N,) sample values,
    query (Q, 2)  grid-cell centres -> returns (Q,) estimated values.
    `nugget` is a fraction of the sample variance (sill); `rng` is in grid px.
    Solved as one batched (Q, k+1, k+1) system over each cell's k nearest samples.
    """
    k = min(int(k), len(pts))                          # cap at the sample count
    sill = float(vals.var())
    nug = float(nugget) * sill                         # nugget as a fraction of sill

    d0, idx = cKDTree(pts).query(query, k=k)           # (Q, k) query-neighbour distances
    if k == 1:                                          # scipy squeezes the neighbour axis
        d0, idx = d0[:, None], idx[:, None]
    nb = pts[idx]                                      # (Q, k, 2) neighbour coords
    vnb = vals[idx]                                    # (Q, k) neighbour values
    diff = nb[:, :, None, :] - nb[:, None, :, :]
    D = np.sqrt((diff * diff).sum(-1))                 # (Q, k, k) neighbour-neighbour dists
    Q = query.shape[0]
    di = np.arange(k)

    G = variogram(D, nug, sill, rng, model)            # neighbour-neighbour semivariance
    G[:, di, di] = 0.0                                 # gamma(0) = 0 on the diagonal
    g0 = variogram(d0, nug, sill, rng, model)          # query-neighbour semivariance

    A = np.zeros((Q, k + 1, k + 1), np.float64)        # kriging matrix with Lagrange row/col
    A[:, :k, :k] = G
    A[:, :k, k] = 1.0
    A[:, k, :k] = 1.0
    A[:, di, di] += 1e-9                               # tiny ridge for singular local systems
    b = np.zeros((Q, k + 1, 1), np.float64)
    b[:, :k, 0] = g0
    b[:, k, 0] = 1.0

    w = np.linalg.solve(A, b)[:, :k, 0]                # (Q, k) kriging weights (drop lambda)
    return (w * vnb).sum(1)


def reconstruct(raw_tif, params, nframes=100, model="gaussian", nugget=0.3, rng=6.0, k=12):
    """Raw acquisition -> mean-projection image (fy, fx) via per-frame ordinary kriging + average."""
    series, sm_model, grid = load(raw_tif, params, nframes)
    q = grid.centres()
    acc = np.zeros((grid.fy, grid.fx), np.float64)
    for f in range(len(series)):
        pts, vals = frame_cloud(series[f], sm_model)
        acc += ordinary_kriging(pts, vals, q, model=model, nugget=nugget,
                                rng=rng, k=k).reshape(grid.fy, grid.fx)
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
    ap.add_argument("--model", default="gaussian",
                    help="variogram model: gaussian | exponential | spherical")
    ap.add_argument("--nugget", type=float, default=0.3,
                    help="nugget as a fraction of the sample variance (sill)")
    ap.add_argument("--range", type=float, default=6.0, dest="rng",
                    help="variogram correlation range in grid px")
    ap.add_argument("--k", type=int, default=12, help="nearest samples per grid cell")
    ap.add_argument("--nframes", type=int, default=100,
                    help="frames reconstructed and averaged (more = cleaner mean)")
    ap.add_argument("--out", default="recon_ordinary_kriging.tif")
    a = ap.parse_args()

    img, _ = reconstruct(a.raw, a.params, nframes=a.nframes, model=a.model,
                         nugget=a.nugget, rng=a.rng, k=a.k)
    tifffile.imwrite(a.out, img)
    save_preview(img, os.path.splitext(a.out)[0] + ".png")
    print(f"ordinary_kriging ({a.nframes}f, {a.model}, nugget={a.nugget}, range={a.rng}, "
          f"k={a.k}) -> {a.out}  shape={img.shape}  mean={img.mean():.1f}  std={img.std():.1f}")


if __name__ == "__main__":
    main()

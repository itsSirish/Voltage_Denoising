"""recon_rbf_kriging.py -- reconstruct an EOD-accelerated 2P acquisition by RBF KRIGING.

Method
------
Local radial-basis-function interpolation (scipy RBFInterpolator with neighbors=k).
An RBF fit is kriging in the geostatistical sense: each grid cell is a linear combination
of nearby samples with weights set by a radial kernel. The gaussian kernel with
epsilon~1.78 and smoothing~1.0 (k=24) is the clean, over-shoot-free setting used for the
lab mean image; `smoothing` plays the role of the nugget (0 = interpolate exactly through
every sample = grainy). Scale-free kernels (thin_plate_spline / cubic / quintic / linear)
ignore `epsilon`.

Mean projection
---------------
The output is the temporal MEAN image, built PER FRAME and averaged: krige each frame from
its own samples, then average the images. A single time-averaged cloud instead would freeze
the samples at one EOD phase and bake the scan-row sampling pattern into the mean image
(blocky); per-frame reconstruction averages that pattern out.

Usage
-----
    python recon_rbf_kriging.py RAW.tif splat_params.json
        [--kernel gaussian] [--epsilon 1.78] [--smoothing 1.0] [--k 24] [--nframes 100]
"""
import argparse
import os

import numpy as np
import tifffile
from scipy.interpolate import RBFInterpolator

from scan_geometry import load, frame_cloud

SCALE_FREE = {"linear", "cubic", "quintic", "thin_plate_spline"}


def rbf_kriging(pts, vals, query, kernel="gaussian", epsilon=1.78, smoothing=1.0, k=24):
    """Local RBF ("kriging") estimate at each query point.

    pts   (N, 2)  sample positions,   vals (N,) sample values,
    query (Q, 2)  grid-cell centres -> returns (Q,) estimated values.
    Only the k nearest samples enter each cell's fit, so this stays fast per frame.
    """
    kw = {} if kernel in SCALE_FREE else {"epsilon": float(epsilon)}
    r = RBFInterpolator(pts, vals, neighbors=min(int(k), len(vals)),
                        kernel=kernel, smoothing=float(smoothing), **kw)
    return r(query)


def reconstruct(raw_tif, params, nframes=100, kernel="gaussian",
                epsilon=1.78, smoothing=1.0, k=24):
    """Raw acquisition -> mean-projection image (fy, fx) via per-frame RBF kriging + average."""
    series, model, grid = load(raw_tif, params, nframes)
    q = grid.centres()
    acc = np.zeros((grid.fy, grid.fx), np.float64)
    for f in range(len(series)):
        pts, vals = frame_cloud(series[f], model)
        acc += rbf_kriging(pts, vals, q, kernel=kernel, epsilon=epsilon,
                           smoothing=smoothing, k=k).reshape(grid.fy, grid.fx)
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
    ap.add_argument("--kernel", default="gaussian",
                    help="gaussian | multiquadric | thin_plate_spline | cubic | ...")
    ap.add_argument("--epsilon", type=float, default=1.78,
                    help="RBF shape parameter (ignored by scale-free kernels)")
    ap.add_argument("--smoothing", type=float, default=1.0,
                    help="nugget: 0 = exact interpolation, >0 = smoother")
    ap.add_argument("--k", type=int, default=24, help="nearest samples per grid cell")
    ap.add_argument("--nframes", type=int, default=100,
                    help="frames reconstructed and averaged (more = cleaner mean)")
    ap.add_argument("--out", default="recon_rbf_kriging.tif")
    a = ap.parse_args()

    img, _ = reconstruct(a.raw, a.params, nframes=a.nframes, kernel=a.kernel,
                         epsilon=a.epsilon, smoothing=a.smoothing, k=a.k)
    tifffile.imwrite(a.out, img)
    save_preview(img, os.path.splitext(a.out)[0] + ".png")
    print(f"rbf_kriging ({a.nframes}f, {a.kernel}, eps={a.epsilon}, smooth={a.smoothing}, "
          f"k={a.k}) -> {a.out}  shape={img.shape}  mean={img.mean():.1f}  std={img.std():.1f}")


if __name__ == "__main__":
    main()

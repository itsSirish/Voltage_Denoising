"""make_mip.py -- reconstruct the mean projection with all four methods and tile them.

Decodes each frame once and applies nearest / idw / rbf_kriging / ordinary_kriging,
averaging each per frame, then writes a per-method .tif and a 2x2 comparison PNG. This is
the "does the mean projection look good" panel for the four reference methods.

Usage
-----
    python make_mip.py RAW.tif splat_params.json [--nframes 100] [--out mip_methods.png]
"""
import argparse
import os
import time

import numpy as np
import tifffile
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from scan_geometry import load, frame_cloud
from recon_nearest import nearest
from recon_idw import idw
from recon_rbf_kriging import rbf_kriging
from recon_ordinary_kriging import ordinary_kriging


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("raw", help="raw ScanImage .tif")
    ap.add_argument("params", help="splat_params.json for this run")
    ap.add_argument("--nframes", type=int, default=100)
    ap.add_argument("--out", default="mip_methods.png")
    a = ap.parse_args()

    series, model, grid = load(a.raw, a.params, a.nframes)
    q = grid.centres()
    fy, fx = grid.fy, grid.fx
    N = len(series)
    print(f"frames={N}  grid={fy}x{fx}", flush=True)

    methods = {
        "nearest":          lambda pts, val: nearest(pts, val, q),
        "idw":              lambda pts, val: idw(pts, val, q),
        "rbf_kriging":      lambda pts, val: rbf_kriging(pts, val, q),
        "ordinary_kriging": lambda pts, val: ordinary_kriging(pts, val, q),
    }
    acc = {m: np.zeros((fy, fx), np.float64) for m in methods}
    t0 = time.time()
    for f in range(N):
        pts, val = frame_cloud(series[f], model)
        for m, fn in methods.items():
            acc[m] += fn(pts, val).reshape(fy, fx)
        if f % 20 == 0:
            print(f"  frame {f}/{N}  ({(f + 1) / (time.time() - t0):.1f} fps)", flush=True)
    means = {m: (acc[m] / N).astype(np.float32) for m in methods}

    stem = os.path.splitext(a.out)[0]
    for m, im in means.items():
        tifffile.imwrite(f"{stem}_{m}.tif", im)

    fig, ax = plt.subplots(2, 2, figsize=(13, 6))
    for a_, m in zip(ax.ravel(), methods):
        im = means[m]
        lo, hi = np.percentile(im, [1, 99.5])
        a_.imshow(im, cmap="gray", vmin=lo, vmax=hi)
        a_.set_title(f"{m}   std={im.std():.1f}", fontsize=11)
        a_.axis("off")
    fig.suptitle(f"Mean projection — 4 recon methods ({N} frames, per-frame average)",
                 fontweight="bold")
    fig.tight_layout()
    fig.savefig(a.out, dpi=120, bbox_inches="tight")
    print("wrote", a.out, flush=True)


if __name__ == "__main__":
    main()

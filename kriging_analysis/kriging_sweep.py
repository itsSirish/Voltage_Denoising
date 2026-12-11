"""
kriging_sweep.py — sweep kriging (RBF / Gaussian-process) hyper-parameters and
render a grid of mean projections, like the splat_sigma sweep.

Axes:
    rows = kernel   (covariance / variogram shape)
    cols = nugget   (smoothing; regularizes per-frame noise)

Because the scan samples are DENSER than the output grid (~108k pts vs ~57k
cells), kriging here mainly denoises rather than gap-fills, so the nugget is the
dominant knob. Scale-dependent kernels (multiquadric, gaussian) use epsilon as a
length-scale in output pixels.

    python kriging_sweep.py --frames 100
    python kriging_sweep.py --frames 100 --kernels thin_plate_spline gaussian \
        --nuggets 0.1 1 10 --epsilon 1.0
"""
import argparse
import multiprocessing as mp
import os
import tempfile
import time

import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import RBFInterpolator

import recon_methods as R
import splat_and_reconstruct as S

SCALE_KERNELS = {"multiquadric", "inverse_multiquadric", "inverse_quadratic", "gaussian"}
KERNELS_DEFAULT = ["thin_plate_spline", "cubic", "quintic", "linear", "multiquadric", "gaussian"]
NUGGETS_DEFAULT = [0.01, 0.1, 1.0, 10.0]


def krig_image(upts, uval, q, shp, kernel, smoothing, epsilon, neighbors=24):
    kw = dict(neighbors=min(neighbors, len(uval)), kernel=kernel, smoothing=smoothing)
    if kernel in SCALE_KERNELS:
        kw["epsilon"] = epsilon
    for sm in (smoothing, max(smoothing, 1.0) * 10, 100.0):
        try:
            kw["smoothing"] = sm
            rbf = RBFInterpolator(upts, uval, **kw)
            return rbf(q).reshape(shp).astype(np.float32)
        except np.linalg.LinAlgError:
            continue
    return np.full(shp, np.nan, np.float32)


_W = {}


def _init(mm_path, mm_shape, sm, n_y, n_x, p, oy, ox, configs, epsilon):
    _W.update(dict(mm=np.memmap(mm_path, dtype=np.float32, mode="r", shape=mm_shape),
                   sm=sm, n_y=n_y, n_x=n_x, p=p, oy=oy, ox=ox,
                   configs=configs, epsilon=epsilon,
                   q=np.column_stack([c.ravel() for c in np.mgrid[0:oy, 0:ox]]).astype(np.float64),
                   shp=(oy, ox)))


def _work(frame_idx):
    p = _W["p"]; up = p["splat_grid_upsample_factor"]
    sums = {c: None for c in _W["configs"]}
    for f in frame_idx:
        py, px, val = R.frame_samples(_W["mm"][f], _W["sm"], _W["n_y"], _W["n_x"], p, up)
        pts = np.column_stack([py, px])
        _, inv = np.unique(np.round(pts, 3), axis=0, return_inverse=True)
        n = int(inv.max()) + 1
        cnt = np.bincount(inv, minlength=n)
        upts = np.column_stack([np.bincount(inv, weights=pts[:, 0], minlength=n) / cnt,
                                np.bincount(inv, weights=pts[:, 1], minlength=n) / cnt])
        uval = np.bincount(inv, weights=val, minlength=n) / cnt
        for (kernel, nugget) in _W["configs"]:
            img = krig_image(upts, uval, _W["q"], _W["shp"], kernel, nugget, _W["epsilon"])
            sums[(kernel, nugget)] = img.astype(np.float64) if sums[(kernel, nugget)] is None \
                else sums[(kernel, nugget)] + img
    return len(frame_idx), sums


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default=R.RAW_DEFAULT)
    ap.add_argument("--params", default=R.PARAMS_DEFAULT)
    ap.add_argument("--frames", type=int, default=100)
    ap.add_argument("--kernels", nargs="+", default=KERNELS_DEFAULT)
    ap.add_argument("--nuggets", nargs="+", type=float, default=NUGGETS_DEFAULT)
    ap.add_argument("--epsilon", type=float, default=1.0, help="length scale (output px) for scale kernels")
    ap.add_argument("--procs", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    ap.add_argument("--out", default="recon_out")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    params = S.load_params(args.params); p = params["splatting"]
    drop = params["preprocessing"]["drop_lines"]
    nf = args.frames if args.frames > 0 else None
    series = S.load_ojami_tiff(args.raw, n_frames=nf, verbose=True)
    series = np.ascontiguousarray(series[:, :, drop:, :], dtype=np.float32)
    n_frames, _, n_lines, n_line = series.shape
    up = p["splat_grid_upsample_factor"]
    sm, n_y, n_x = R.build_scan_model(n_lines, n_line, p)
    oy, ox = n_y // up, n_x // up
    configs = [(k, n) for k in args.kernels for n in args.nuggets]
    print(f"frames={n_frames} output={oy}x{ox} configs={len(configs)} "
          f"({len(args.kernels)} kernels x {len(args.nuggets)} nuggets) eps={args.epsilon} procs={args.procs}")

    tmp = tempfile.NamedTemporaryFile(suffix=".dat", delete=False); tmp.close()
    mm = np.memmap(tmp.name, dtype=np.float32, mode="w+", shape=series.shape)
    mm[:] = series[:]; mm.flush(); del series

    chunks = [list(range(i, n_frames, args.procs)) for i in range(args.procs)]
    chunks = [c for c in chunks if c]
    sums = {c: None for c in configs}; done = 0; t0 = time.time()
    ctx = mp.get_context("spawn")
    with ctx.Pool(args.procs, initializer=_init,
                  initargs=(tmp.name, tuple(mm.shape), sm, n_y, n_x, p, oy, ox, configs, args.epsilon)) as pool:
        for nc, part in pool.imap_unordered(_work, chunks):
            done += nc
            for c in configs:
                sums[c] = part[c] if sums[c] is None else sums[c] + part[c]
            print(f"  {done}/{n_frames} ({done/(time.time()-t0):.2f} fps)", end="\r")
    print()
    S._safe_unlink(tmp.name)

    means = {c: (sums[c] / n_frames).astype(np.float32) for c in configs}

    # shared contrast from the best-behaved config: largest nugget (most stable,
    # in-range) so the low-nugget overshoot doesn't blow out the scale.
    refkey = max(configs, key=lambda c: (c[1], c[0] == "thin_plate_spline"))
    ref = means[refkey]; refnz = ref[np.isfinite(ref) & (ref > 0)]
    vmin, vmax = np.percentile(refnz, [35, 99.5])
    print(f"shared scale [{vmin:.0f},{vmax:.0f}] from {refkey}")

    nrow, ncol = len(args.kernels), len(args.nuggets)
    fig, ax = plt.subplots(nrow, ncol, figsize=(2.7 * ncol, 1.9 * nrow), constrained_layout=True)
    ax = np.atleast_2d(ax)
    for i, k in enumerate(args.kernels):
        for j, ng in enumerate(args.nuggets):
            a = ax[i, j]
            a.imshow(means[(k, ng)], cmap="gray", vmin=vmin, vmax=vmax)
            a.set_xticks([]); a.set_yticks([])
            if i == 0:
                a.set_title(f"nugget={ng:g}", fontsize=10)
            if j == 0:
                a.set_ylabel(k, fontsize=9)
    fig.suptitle(f"Kriging sweep — mean projection ({n_frames} frames, eps={args.epsilon}, "
                 f"scale {vmin:.0f}-{vmax:.0f})", fontsize=12)
    panel = os.path.join(args.out, f"kriging_sweep_{n_frames}f.png")
    fig.savefig(panel, dpi=150)
    print("saved:", panel)


if __name__ == "__main__":
    main()

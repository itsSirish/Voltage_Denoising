"""
recon_methods.py — Mean-image comparison of scattered-data RECON methods.

Starts from RAW interleaved data. For every frame the scan geometry from
splat_and_reconstruct.py (resonant fast-x, coarse slow-y, EOD-modelled position)
turns each sample into a scattered point (y, x, value). The whole dense image is
then reconstructed from those scattered points by several methods:

    splat     Gaussian kernel-density splat (the reference pipeline)
    nearest   nearest-sample / Voronoi            (cKDTree)
    linear    Delaunay triangulation linear interp (griddata, nearest-filled)
    idw       inverse-distance weighting, k neighbours
    kriging   Gaussian-process / RBF interp (thin-plate-spline, local kNN)

Each method is run per frame and averaged over time -> a clean structural mean
image per method. Frames are processed in parallel across CPU cores.

Usage:
    python recon_methods.py --frames 300
    python recon_methods.py --frames 0 --procs 10          # all frames
    python recon_methods.py --methods splat nearest kriging
"""
import argparse
import multiprocessing as mp
import os
import tempfile
import time

import matplotlib.pyplot as plt
import numpy as np
import scipy.ndimage
from scipy.interpolate import RBFInterpolator, griddata
from scipy.spatial import cKDTree

import splat_and_reconstruct as S

RAW_DEFAULT = ("vis-stim-force1s-FOV3_440Hz_8X_2p5x1SAM_0p71t-0p9s-FF_"
               "0p25ms-fb_bin1_filter_on_EOD-off_00050.tif")
PARAMS_DEFAULT = "splat_params.json"
METHODS = ["splat", "nearest", "linear", "idw", "kriging"]


# ---------------------------------------------------------------- scan model
def build_scan_model(n_lines, n_line, p):
    """Resonant-x / coarse-y scan model — geometry from splat_series."""
    up = p["splat_grid_upsample_factor"]
    n_y = int(n_lines * p["eod_n_spots"] * up)
    n_x = int(n_y * p["scan_aspect"])
    nml = int(n_line / p["reso_temporal_fill_fraction"])
    nbl = nml - n_line
    ntot = n_lines * nml
    sff = np.sin(p["reso_temporal_fill_fraction"] * np.pi / 2)
    t = np.arange(ntot)
    y = np.linspace(0, n_y, ntot)
    x = np.cos(np.pi / nml * t) / sff
    x = (x + 1.0) / 2.0 * n_x
    ps = p["reso_phase_shift_px"]
    odd = (np.arange(n_line) + nbl / 2 - ps[0]).astype(int)
    even = (np.arange(n_line) + nbl / 2 + ps[1]).astype(int)
    sm = np.zeros((n_lines, n_line, 2), np.float32)
    for i in range(n_lines):
        m = even if i % 2 == 0 else odd
        sm[i, :, 0] = y[m + i * nml]
        sm[i, :, 1] = x[m + i * nml]
    return sm, n_y, n_x


def frame_samples(frame, sm, n_y, n_x, p, up):
    """Raw frame -> scattered points (py, px, val) at OUTPUT resolution."""
    v = sm[:, :, 0].astype(np.float32, copy=True)
    u = sm[:, :, 1]
    s = np.empty(v.shape, np.float32)
    eod_amp_px = p["eod_amplitude"] * n_y
    eod_freq = None
    for i in range(frame.shape[1]):
        le = frame[1, i, :]
        le, eod_freq = S.osc_matched_filt(le, eod_freq, phase_shift=p["eod_phase_rad"][i % 2])
        le = (le - le.min()) / (le.max() - le.min()) - 0.5
        le = (eod_amp_px * le).astype(np.float32, copy=False)
        if i % 2 == 0:
            v[i, :] += le
            s[i, :] = frame[0, i, :]
        else:
            v[i, :] += le[::-1]
            s[i, :] = frame[0, i, :][::-1]
    py = (v.ravel() / up).astype(np.float64)
    px = (u.ravel() / up).astype(np.float64)
    val = s.ravel().astype(np.float64)
    return py, px, val


# ------------------------------------------------------------ recon methods
def recon_splat(frame, sm, n_y, n_x, p):
    """Reference Gaussian-kernel splat on the fine grid, then downsample."""
    up = p["splat_grid_upsample_factor"]
    v = sm[:, :, 0].astype(np.float32, copy=True)
    u = sm[:, :, 1]
    s = np.empty(v.shape, np.float32)
    eod_amp_px = p["eod_amplitude"] * n_y
    eod_freq = None
    for i in range(frame.shape[1]):
        le = frame[1, i, :]
        le, eod_freq = S.osc_matched_filt(le, eod_freq, phase_shift=p["eod_phase_rad"][i % 2])
        le = (le - le.min()) / (le.max() - le.min()) - 0.5
        le = (eod_amp_px * le).astype(np.float32, copy=False)
        if i % 2 == 0:
            v[i, :] += le; s[i, :] = frame[0, i, :]
        else:
            v[i, :] += le[::-1]; s[i, :] = frame[0, i, :][::-1]
    ii = np.clip(v, 0, n_y - 1).astype(np.int32)
    jj = np.clip(u, 0, n_x - 1).astype(np.int32)
    idx = ii.ravel().astype(np.int64) * n_x + jj.ravel().astype(np.int64)
    num = np.bincount(idx, weights=s.ravel().astype(np.float32),
                      minlength=n_y * n_x).reshape(n_y, n_x).astype(np.float32)
    den = np.bincount(idx, minlength=n_y * n_x).reshape(n_y, n_x).astype(np.float32)
    kt = p.get("kernel_type", "gauss")
    S._apply_kernel(num, kt, p["splat_sigma_px"], up, 8.0)
    S._apply_kernel(den, kt, p["splat_sigma_px"], up, 8.0)
    img = np.divide(num, np.maximum(den, 1e-18)).astype(np.float32)
    fy, fx = n_y // up, n_x // up
    return scipy.ndimage.zoom(img, zoom=1.0 / up, order=1)[:fy, :fx]


def _grid_q(oy, ox):
    gy, gx = np.mgrid[0:oy, 0:ox]
    return np.column_stack([gy.ravel(), gx.ravel()]).astype(np.float64), (oy, ox)


def recon_nearest(py, px, val, oy, ox, tree=None):
    if tree is None:
        tree = cKDTree(np.column_stack([py, px]))
    q, shp = _grid_q(oy, ox)
    _, idx = tree.query(q, k=1)
    return val[idx].reshape(shp).astype(np.float32)


def recon_linear(py, px, val, oy, ox):
    gy, gx = np.mgrid[0:oy, 0:ox]
    out = griddata((py, px), val, (gy, gx), method="linear")
    nan = ~np.isfinite(out)
    if nan.any():
        out[nan] = griddata((py, px), val, (gy[nan], gx[nan]), method="nearest")
    return out.astype(np.float32)


def recon_idw(py, px, val, oy, ox, k=8, power=2.0, tree=None):
    if tree is None:
        tree = cKDTree(np.column_stack([py, px]))
    q, shp = _grid_q(oy, ox)
    d, idx = tree.query(q, k=k)
    w = 1.0 / (d ** power + 1e-12)
    out = (w * val[idx]).sum(1) / w.sum(1)
    return out.reshape(shp).astype(np.float32)


SCALE_KERNELS = {"multiquadric", "inverse_multiquadric", "inverse_quadratic", "gaussian"}


def recon_kriging(py, px, val, oy, ox, neighbors=24, kernel="gaussian",
                  smoothing=2.0, epsilon=1.0):
    # Tuned (Jun-2026 sweep): gaussian + nugget=2 is the optimum for the MEAN
    # image. Optimal nugget falls ~1/N with frames averaged (~8 @N=20, 4 @N=60,
    # 2 @N=120); for per-frame/few-frame use raise to ~8-10. Keep nugget>=~1: a
    # tiny nugget makes the RBF overshoot wildly (values out of range -> speckle).
    # Average near-coincident samples (many raw samples snap to the same output
    # cell) -> removes the degenerate rows that make the RBF system singular.
    pts = np.column_stack([py, px])
    _, inv = np.unique(np.round(pts, 3), axis=0, return_inverse=True)
    n = int(inv.max()) + 1
    sy = np.bincount(inv, weights=pts[:, 0], minlength=n)
    sx = np.bincount(inv, weights=pts[:, 1], minlength=n)
    sv = np.bincount(inv, weights=val, minlength=n)
    cnt = np.bincount(inv, minlength=n)
    upts = np.column_stack([sy / cnt, sx / cnt])
    uval = sv / cnt
    q, shp = _grid_q(oy, ox)
    kw = dict(neighbors=min(neighbors, len(uval)), kernel=kernel)
    if kernel in SCALE_KERNELS:        # gaussian/multiquadric need a length-scale
        kw["epsilon"] = epsilon
    # smoothing>0 is the kriging "nugget"; retry with more if still ill-conditioned
    for sm in (smoothing, max(smoothing, 1.0) * 10, 100.0):
        try:
            rbf = RBFInterpolator(upts, uval, smoothing=sm, **kw)
            return rbf(q).reshape(shp).astype(np.float32)
        except np.linalg.LinAlgError:
            continue
    # last resort: fall back to IDW so one bad frame never kills the run
    return recon_idw(upts[:, 0], upts[:, 1], uval, oy, ox)


def recon_one(frame, sm, n_y, n_x, p, oy, ox, methods):
    """All requested recon methods for one frame -> dict name->image."""
    up = p["splat_grid_upsample_factor"]
    out = {}
    need_scatter = any(m in ("nearest", "linear", "idw", "kriging") for m in methods)
    if need_scatter:
        py, px, val = frame_samples(frame, sm, n_y, n_x, p, up)
        tree = cKDTree(np.column_stack([py, px])) if ("nearest" in methods or "idw" in methods) else None
    for m in methods:
        if m == "splat":
            out[m] = recon_splat(frame, sm, n_y, n_x, p)
        elif m == "nearest":
            out[m] = recon_nearest(py, px, val, oy, ox, tree=tree)
        elif m == "linear":
            out[m] = recon_linear(py, px, val, oy, ox)
        elif m == "idw":
            out[m] = recon_idw(py, px, val, oy, ox, tree=tree)
        elif m == "kriging":
            out[m] = recon_kriging(py, px, val, oy, ox)
    return out


# ----------------------------------------------------------- multiprocessing
_W = {}


def _init_worker(mm_path, mm_shape, sm, n_y, n_x, p, oy, ox, methods):
    _W.update(dict(mm=np.memmap(mm_path, dtype=np.float32, mode="r", shape=mm_shape),
                   sm=sm, n_y=n_y, n_x=n_x, p=p, oy=oy, ox=ox, methods=methods))


def _work_chunk(frame_idx):
    sums = {m: None for m in _W["methods"]}
    for f in frame_idx:
        rec = recon_one(_W["mm"][f], _W["sm"], _W["n_y"], _W["n_x"], _W["p"],
                        _W["oy"], _W["ox"], _W["methods"])
        for m, img in rec.items():
            sums[m] = img.astype(np.float64) if sums[m] is None else sums[m] + img
    return len(frame_idx), sums


# ---------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raw", default=RAW_DEFAULT)
    ap.add_argument("--params", default=PARAMS_DEFAULT)
    ap.add_argument("--frames", type=int, default=300, help="0 = all frames")
    ap.add_argument("--methods", nargs="+", default=METHODS, choices=METHODS)
    ap.add_argument("--procs", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    ap.add_argument("--out", default="recon_out")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    params = S.load_params(args.params)
    p = params["splatting"]
    drop = params["preprocessing"]["drop_lines"]
    nf = args.frames if args.frames > 0 else None

    print(f"loading raw: {args.raw}")
    series = S.load_ojami_tiff(args.raw, n_frames=nf, verbose=True)
    series = np.ascontiguousarray(series[:, :, drop:, :], dtype=np.float32)
    n_frames, _, n_lines, n_line = series.shape
    up = p["splat_grid_upsample_factor"]
    sm, n_y, n_x = build_scan_model(n_lines, n_line, p)
    oy, ox = n_y // up, n_x // up
    print(f"frames={n_frames}  fine={n_y}x{n_x}  output={oy}x{ox}  procs={args.procs}")
    print(f"methods: {args.methods}")

    # stage series to a memmap so workers share it without copies
    tmp = tempfile.NamedTemporaryFile(suffix=".dat", delete=False)
    tmp.close()
    mm = np.memmap(tmp.name, dtype=np.float32, mode="w+", shape=series.shape)
    mm[:] = series[:]
    mm.flush()
    del series

    chunks = [list(range(i, n_frames, args.procs)) for i in range(args.procs)]
    chunks = [c for c in chunks if c]
    sums = {m: None for m in args.methods}
    done = 0
    t0 = time.time()
    ctx = mp.get_context("spawn")
    init_args = (tmp.name, tuple(mm.shape), sm, n_y, n_x, p, oy, ox, args.methods)
    with ctx.Pool(args.procs, initializer=_init_worker, initargs=init_args) as pool:
        for nc, part in pool.imap_unordered(_work_chunk, chunks):
            done += nc
            for m in args.methods:
                sums[m] = part[m] if sums[m] is None else sums[m] + part[m]
            print(f"  {done}/{n_frames}  ({done/(time.time()-t0):.1f} fps)", end="\r")
    print()
    S._safe_unlink(tmp.name)

    means = {m: (sums[m] / n_frames).astype(np.float32) for m in args.methods}

    import tifffile
    for m in args.methods:
        tifffile.imwrite(os.path.join(args.out, f"mean_{m}_{n_frames}f.tif"), means[m])
    ncol = len(args.methods)
    # Structure sits in a narrow band above the background median; clip vmin near
    # the background and stretch the bright-cell tail. Shared scale from a
    # hole-free method (ignore zeros) so the splat's empty cells don't skew it.
    ref = means["linear"] if "linear" in means else means[args.methods[0]]
    refnz = ref[ref > 0]
    vmin, vmax = np.percentile(refnz, [35, 99.5])
    fig, ax = plt.subplots(1, ncol, figsize=(4.2 * ncol, 4.6), constrained_layout=True)
    if ncol == 1:
        ax = [ax]
    for a, m in zip(ax, args.methods):
        a.imshow(means[m], cmap="gray", vmin=vmin, vmax=vmax)
        a.set_title(m, fontsize=12); a.set_xticks([]); a.set_yticks([])
    fig.suptitle(f"Mean image ({n_frames} frames) — scattered-data recon methods", fontsize=13)
    panel = os.path.join(args.out, f"recon_methods_panel_{n_frames}f.png")
    fig.savefig(panel, dpi=150)
    print("saved:", panel)
    for m in args.methods:
        print("       ", os.path.join(args.out, f"mean_{m}_{n_frames}f.tif"))


if __name__ == "__main__":
    main()

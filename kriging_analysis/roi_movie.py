"""
roi_movie.py — side-by-side movie of SPLAT vs KRIGING reconstruction with ROI
waveform traces, from raw interleaved data.

  - left/right image panels: per-frame splat recon vs kriging recon (same grid)
  - kriging: gaussian kernel, epsilon length-scale, nugget (smoothing)
  - N ROIs auto-detected from the mean image (same ROIs for both)
  - right: stacked ROI dF/F traces, splat (grey) vs kriging (colour), moving cursor

  python roi_movie.py --frames 0 --nrois 19 --nugget 10 --kernel gaussian --epsilon 1
  python roi_movie.py --frames 600 --nugget 5        # quick preview
"""
import argparse
import multiprocessing as mp
import os
import tempfile
import time

import matplotlib
matplotlib.use("Agg")
import imageio.v2 as imageio
import matplotlib.pyplot as plt
import numpy as np
import scipy.ndimage as ndi
from scipy.interpolate import RBFInterpolator

import recon_methods as R
import splat_and_reconstruct as S

SCALE_KERNELS = {"multiquadric", "inverse_multiquadric", "inverse_quadratic", "gaussian"}


def krig_frame(py, px, val, q, shp, kernel, nugget, epsilon, neighbors=24):
    pts = np.column_stack([py, px])
    _, inv = np.unique(np.round(pts, 3), axis=0, return_inverse=True)
    n = int(inv.max()) + 1
    cnt = np.bincount(inv, minlength=n)
    upts = np.column_stack([np.bincount(inv, weights=pts[:, 0], minlength=n) / cnt,
                            np.bincount(inv, weights=pts[:, 1], minlength=n) / cnt])
    uval = np.bincount(inv, weights=val, minlength=n) / cnt
    kw = dict(neighbors=min(neighbors, len(uval)), kernel=kernel, smoothing=nugget)
    if kernel in SCALE_KERNELS:
        kw["epsilon"] = epsilon
    for sm in (nugget, max(nugget, 1.0) * 10, 100.0):
        try:
            kw["smoothing"] = sm
            return RBFInterpolator(upts, uval, **kw)(q).reshape(shp).astype(np.float32)
        except np.linalg.LinAlgError:
            continue
    return np.full(shp, np.nan, np.float32)


_W = {}


def _init(in_path, in_shape, sp_path, kr_path, out_shape, sm, n_y, n_x, p, kernel, nugget, epsilon):
    oy, ox = out_shape[1], out_shape[2]
    _W.update(dict(
        mm=np.memmap(in_path, dtype=np.float32, mode="r", shape=in_shape),
        sp=np.memmap(sp_path, dtype=np.float32, mode="r+", shape=out_shape),
        kr=np.memmap(kr_path, dtype=np.float32, mode="r+", shape=out_shape),
        sm=sm, n_y=n_y, n_x=n_x, p=p, kernel=kernel, nugget=nugget, epsilon=epsilon,
        q=np.column_stack([c.ravel() for c in np.mgrid[0:oy, 0:ox]]).astype(np.float64),
        shp=(oy, ox)))


def _work(frame_idx):
    p = _W["p"]; up = p["splat_grid_upsample_factor"]
    for f in frame_idx:
        frame = _W["mm"][f]
        _W["sp"][f] = R.recon_splat(frame, _W["sm"], _W["n_y"], _W["n_x"], p)
        py, px, val = R.frame_samples(frame, _W["sm"], _W["n_y"], _W["n_x"], p, up)
        _W["kr"][f] = krig_frame(py, px, val, _W["q"], _W["shp"],
                                 _W["kernel"], _W["nugget"], _W["epsilon"])
    _W["sp"].flush(); _W["kr"].flush()
    return len(frame_idx)


def detect_rois(mean_img, nrois, radius=3, min_sep=10, border=6):
    sm = ndi.gaussian_filter(mean_img, 1.0)
    mx = ndi.maximum_filter(sm, size=2 * min_sep + 1)
    cand = np.argwhere((sm == mx) & (sm > np.percentile(sm, 90)))
    cand = cand[(cand[:, 0] >= border) & (cand[:, 0] < mean_img.shape[0] - border) &
                (cand[:, 1] >= border) & (cand[:, 1] < mean_img.shape[1] - border)]
    cand = cand[np.argsort(sm[cand[:, 0], cand[:, 1]])[::-1]]
    picked = []
    for y, x in cand:
        if all((y - py) ** 2 + (x - px) ** 2 >= min_sep ** 2 for py, px in picked):
            picked.append((y, x))
        if len(picked) >= nrois:
            break
    yy, xx = np.ogrid[:mean_img.shape[0], :mean_img.shape[1]]
    masks = [((yy - y) ** 2 + (xx - x) ** 2 <= radius ** 2) for y, x in picked]
    return picked, masks


def extract_traces(movie, masks):
    T = movie.shape[0]
    tr = np.zeros((len(masks), T), np.float32)
    ys = [np.nonzero(m) for m in masks]
    for i, (r, c) in enumerate(ys):
        tr[i] = movie[:, r, c].mean(axis=1)
    return tr


def dff(tr):
    f0 = np.median(tr, axis=1, keepdims=True)
    f0[f0 == 0] = 1.0
    return (tr - f0) / np.abs(f0) * 100.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default=R.RAW_DEFAULT)
    ap.add_argument("--params", default=R.PARAMS_DEFAULT)
    ap.add_argument("--frames", type=int, default=0, help="0 = all")
    ap.add_argument("--nrois", type=int, default=19)
    ap.add_argument("--kernel", default="gaussian")
    ap.add_argument("--nugget", type=float, default=10.0)
    ap.add_argument("--epsilon", type=float, default=1.0)
    ap.add_argument("--fps", type=int, default=60)
    ap.add_argument("--procs", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    ap.add_argument("--out", default="Movies/roi_splat_vs_kriging_00050.mp4")
    args = ap.parse_args()
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)

    params = S.load_params(args.params); p = params["splatting"]
    drop = params["preprocessing"]["drop_lines"]
    nf = args.frames if args.frames > 0 else None
    series = S.load_ojami_tiff(args.raw, n_frames=nf, verbose=True)
    series = np.ascontiguousarray(series[:, :, drop:, :], dtype=np.float32)
    n_frames, _, n_lines, n_line = series.shape
    up = p["splat_grid_upsample_factor"]
    sm, n_y, n_x = R.build_scan_model(n_lines, n_line, p)
    oy, ox = n_y // up, n_x // up
    out_shape = (n_frames, oy, ox)
    print(f"frames={n_frames} output={oy}x{ox} kriging={args.kernel} nugget={args.nugget} procs={args.procs}")

    tin = tempfile.NamedTemporaryFile(suffix=".dat", delete=False); tin.close()
    tsp = tempfile.NamedTemporaryFile(suffix=".dat", delete=False); tsp.close()
    tkr = tempfile.NamedTemporaryFile(suffix=".dat", delete=False); tkr.close()
    mmin = np.memmap(tin.name, dtype=np.float32, mode="w+", shape=series.shape)
    mmin[:] = series[:]; mmin.flush(); del series
    np.memmap(tsp.name, dtype=np.float32, mode="w+", shape=out_shape).flush()
    np.memmap(tkr.name, dtype=np.float32, mode="w+", shape=out_shape).flush()

    chunks = [list(range(i, n_frames, args.procs)) for i in range(args.procs)]
    chunks = [c for c in chunks if c]
    done = 0; t0 = time.time()
    ctx = mp.get_context("spawn")
    init = (tin.name, tuple(mmin.shape), tsp.name, tkr.name, out_shape,
            sm, n_y, n_x, p, args.kernel, args.nugget, args.epsilon)
    with ctx.Pool(args.procs, initializer=_init, initargs=init) as pool:
        for nc in pool.imap_unordered(_work, chunks):
            done += nc
            print(f"  recon {done}/{n_frames} ({done/(time.time()-t0):.1f} fps)", end="\r")
    print()

    splat = np.memmap(tsp.name, dtype=np.float32, mode="r", shape=out_shape)
    krig = np.memmap(tkr.name, dtype=np.float32, mode="r", shape=out_shape)

    mean_img = np.asarray(krig).mean(axis=0)
    centers, masks = detect_rois(mean_img, args.nrois)
    print(f"detected {len(centers)} ROIs")
    tr_sp = dff(extract_traces(splat, masks))
    tr_kr = dff(extract_traces(krig, masks))

    # ---- render ----
    vmin, vmax = np.percentile(mean_img[mean_img > 0], [35, 99.5])
    colors = plt.cm.turbo(np.linspace(0.05, 0.95, len(centers)))
    span = np.percentile(np.abs(np.concatenate([tr_sp, tr_kr])), 99)
    off = 2.4 * span
    T = n_frames
    tx = np.arange(T)

    fig = plt.figure(figsize=(13, 7.2))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.15, 1.0], height_ratios=[1, 1],
                          hspace=0.12, wspace=0.12)
    ax_sp = fig.add_subplot(gs[0, 0]); ax_kr = fig.add_subplot(gs[1, 0])
    ax_tr = fig.add_subplot(gs[:, 1])
    im_sp = ax_sp.imshow(splat[0], cmap="gray", vmin=vmin, vmax=vmax)
    im_kr = ax_kr.imshow(krig[0], cmap="gray", vmin=vmin, vmax=vmax)
    for ax, title in ((ax_sp, "splat"), (ax_kr, f"kriging ({args.kernel}, nugget={args.nugget:g})")):
        ax.set_title(title, fontsize=11); ax.set_xticks([]); ax.set_yticks([])
        for i, (y, x) in enumerate(centers):
            ax.add_patch(plt.Circle((x, y), 4, fill=False, ec=colors[i], lw=1.2))
            ax.text(x + 5, y - 3, str(i + 1), color=colors[i], fontsize=7, weight="bold")
    for i in range(len(centers)):
        base = i * off
        ax_tr.plot(tx, tr_sp[i] + base, color="0.6", lw=0.5)
        ax_tr.plot(tx, tr_kr[i] + base, color=colors[i], lw=0.7)
        ax_tr.text(-T * 0.015, base, str(i + 1), color=colors[i], fontsize=7,
                   ha="right", va="center", weight="bold")
    ax_tr.set_title("ROI dF/F: splat (grey) vs kriging (colour)", fontsize=11)
    ax_tr.set_xlabel("frame"); ax_tr.set_yticks([]); ax_tr.set_xlim(0, T)
    ax_tr.margins(y=0.01)
    cursor = ax_tr.axvline(0, color="k", lw=1.0)
    fig.suptitle("00050 — splat vs kriging reconstruction + ROI waveforms", fontsize=13)
    fig.canvas.draw()

    writer = imageio.get_writer(args.out, fps=args.fps, codec="libx264",
                                quality=8, macro_block_size=None)
    t0 = time.time()
    for f in range(T):
        im_sp.set_data(splat[f]); im_kr.set_data(krig[f])
        cursor.set_xdata([f, f])
        fig.canvas.draw()
        buf = np.asarray(fig.canvas.buffer_rgba())[..., :3]
        writer.append_data(buf)
        if (f + 1) % 100 == 0:
            print(f"  render {f+1}/{T} ({(f+1)/(time.time()-t0):.1f} fps)", end="\r")
    writer.close()
    print(f"\nsaved: {args.out}")
    for t in (tin.name, tsp.name, tkr.name):
        S._safe_unlink(t)


if __name__ == "__main__":
    main()

"""Three ROI-waveform movies (kriging gaussian/2 | splat | raw=nearest), screenshot
format: image (top) with roistack.tif ROI contours + numbers, z-scored raw-mean ROI
traces (bottom) stacked & offset, time axis (s) + moving playhead. Same ROIs/scale.
"""
import argparse, multiprocessing as mp, os, tempfile, time
import matplotlib; matplotlib.use("Agg")
import imageio.v2 as imageio
import matplotlib.pyplot as plt
import numpy as np, tifffile
from scipy.spatial import cKDTree
import recon_methods as R, splat_and_reconstruct as S
from roi_movie import krig_frame

FR = 440.0
_W = {}
def _init(in_path, in_shape, p_raw, p_sp, p_kr, out_shape, sm, n_y, n_x, p, nugget, epsilon):
    oy, ox = out_shape[1], out_shape[2]
    _W.update(dict(mm=np.memmap(in_path, dtype=np.float32, mode="r", shape=in_shape),
        raw=np.memmap(p_raw, dtype=np.float32, mode="r+", shape=out_shape),
        sp=np.memmap(p_sp, dtype=np.float32, mode="r+", shape=out_shape),
        kr=np.memmap(p_kr, dtype=np.float32, mode="r+", shape=out_shape),
        sm=sm, n_y=n_y, n_x=n_x, p=p, nugget=nugget, epsilon=epsilon,
        q=np.column_stack([c.ravel() for c in np.mgrid[0:oy, 0:ox]]).astype(np.float64), shp=(oy, ox)))

def _work(idx):
    p = _W["p"]; up = p["splat_grid_upsample_factor"]
    for f in idx:
        fr = _W["mm"][f]
        _W["sp"][f] = R.recon_splat(fr, _W["sm"], _W["n_y"], _W["n_x"], p)
        py, px, val = R.frame_samples(fr, _W["sm"], _W["n_y"], _W["n_x"], p, up)
        tree = cKDTree(np.column_stack([py, px]))
        _W["raw"][f] = R.recon_nearest(py, px, val, _W["shp"][0], _W["shp"][1], tree=tree)
        _W["kr"][f] = krig_frame(py, px, val, _W["q"], _W["shp"], "gaussian", _W["nugget"], _W["epsilon"])
    _W["raw"].flush(); _W["sp"].flush(); _W["kr"].flush()
    return len(idx)

def zscore_traces(movie, masks):
    tr = np.stack([movie[:, m].mean(1) for m in masks])           # (nroi, T) raw-mean
    return (tr - tr.mean(1, keepdims=True)) / (tr.std(1, keepdims=True) + 1e-9)

def render(movie, trz, masks, cents, mean_img, title, outpath, fps, off, colors):
    T = movie.shape[0]; t = np.arange(T) / FR; nroi = len(masks)
    vmin, vmax = np.percentile(mean_img[mean_img > 0], [35, 99.5])
    fig = plt.figure(figsize=(10, 8.6)); gs = fig.add_gridspec(2, 1, height_ratios=[1.0, 1.25], hspace=0.13)
    axi = fig.add_subplot(gs[0]); axt = fig.add_subplot(gs[1])
    im = axi.imshow(movie[0], cmap="gray", vmin=vmin, vmax=vmax); axi.set_xticks([]); axi.set_yticks([])
    for i, m in enumerate(masks):
        axi.contour(m.astype(float), levels=[0.5], colors=[colors[i]], linewidths=0.9)
        cy, cx = cents[i]; axi.text(cx, cy, str(i), color=colors[i], fontsize=6, ha="center", va="center", weight="bold")
    ttl = axi.set_title("", fontsize=11)
    for i in range(nroi):
        axt.plot(t, trz[i] + i * off, color=colors[i], lw=0.5)
        axt.text(-T / FR * 0.012, i * off, str(i), color=colors[i], fontsize=6, ha="right", va="center", weight="bold")
    cur = axt.axvline(0, color="k", lw=1.0)
    axt.set_xlim(0, t[-1]); axt.set_yticks([]); axt.set_xlabel("time (s)"); axt.margins(y=0.01)
    axt.set_title(f"{nroi} ROI raw-mean traces (z-scored, offset); playhead=frame", fontsize=11)
    w = imageio.get_writer(outpath, fps=fps, codec="libx264", quality=8, macro_block_size=None)
    t0 = time.time()
    for f in range(T):
        im.set_data(movie[f]); cur.set_xdata([t[f], t[f]])
        ttl.set_text(f"{title} — {nroi} ROIs marked (acq_00050, t={f/FR:.3f}s)")
        fig.canvas.draw(); w.append_data(np.asarray(fig.canvas.buffer_rgba())[..., :3])
        if (f + 1) % 300 == 0: print(f"  {os.path.basename(outpath)} {f+1}/{T} ({(f+1)/(time.time()-t0):.0f} fps)", end="\r")
    w.close(); plt.close(fig); print(f"\nsaved: {outpath}")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", type=int, default=0)
    ap.add_argument("--nugget", type=float, default=2.0)
    ap.add_argument("--epsilon", type=float, default=1.0)
    ap.add_argument("--fps", type=int, default=60)
    ap.add_argument("--procs", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    args = ap.parse_args()
    os.makedirs("Movies", exist_ok=True)
    params = S.load_params(R.PARAMS_DEFAULT); p = params["splatting"]; drop = params["preprocessing"]["drop_lines"]
    nf = args.frames if args.frames > 0 else None
    series = S.load_ojami_tiff(R.RAW_DEFAULT, n_frames=nf, verbose=True)
    series = np.ascontiguousarray(series[:, :, drop:, :], dtype=np.float32)
    n_frames, _, n_lines, n_line = series.shape; up = p["splat_grid_upsample_factor"]
    sm, n_y, n_x = R.build_scan_model(n_lines, n_line, p); oy, ox = n_y // up, n_x // up
    out_shape = (n_frames, oy, ox)
    roi = tifffile.imread("roistack.tif"); masks = [roi[i] > 0 for i in range(roi.shape[0])]
    cents = [np.argwhere(m).mean(0) for m in masks]
    print(f"frames={n_frames} out={oy}x{ox} rois={len(masks)} nugget={args.nugget} procs={args.procs}")
    tin = tempfile.NamedTemporaryFile(suffix=".dat", delete=False); tin.close()
    paths = {k: tempfile.NamedTemporaryFile(suffix=".dat", delete=False).name for k in ("raw", "sp", "kr")}
    mmin = np.memmap(tin.name, dtype=np.float32, mode="w+", shape=series.shape); mmin[:] = series[:]; mmin.flush(); del series
    for k in paths: np.memmap(paths[k], dtype=np.float32, mode="w+", shape=out_shape).flush()
    chunks = [c for c in (list(range(i, n_frames, args.procs)) for i in range(args.procs)) if c]
    done = 0; t0 = time.time(); ctx = mp.get_context("spawn")
    init = (tin.name, tuple(mmin.shape), paths["raw"], paths["sp"], paths["kr"], out_shape, sm, n_y, n_x, p, args.nugget, args.epsilon)
    with ctx.Pool(args.procs, initializer=_init, initargs=init) as pool:
        for nc in pool.imap_unordered(_work, chunks):
            done += nc; print(f"  recon {done}/{n_frames} ({done/(time.time()-t0):.1f} fps)", end="\r")
    print()
    raw = np.memmap(paths["raw"], dtype=np.float32, mode="r", shape=out_shape)
    sp = np.memmap(paths["sp"], dtype=np.float32, mode="r", shape=out_shape)
    kr = np.memmap(paths["kr"], dtype=np.float32, mode="r", shape=out_shape)
    trz = {"raw": zscore_traces(raw, masks), "splat": zscore_traces(sp, masks), "kriging": zscore_traces(kr, masks)}
    span = np.percentile(np.abs(np.concatenate(list(trz.values()))), 99); off = 2.6 * span
    colors = plt.cm.turbo(np.linspace(0.05, 0.95, len(masks)))
    means = {"raw": np.asarray(raw).mean(0), "splat": np.asarray(sp).mean(0), "kriging": np.asarray(kr).mean(0)}
    movs = {"raw": raw, "splat": sp, "kriging": kr}
    titles = {"raw": "raw (nearest, no smoothing)", "splat": "splat", "kriging": "kriging (gaussian, nugget=2)"}
    for k in ("kriging", "splat", "raw"):
        render(movs[k], trz[k], masks, cents, means[k], titles[k], f"Movies/roi_{k}_00050.mp4", args.fps, off, colors)
    for t in [tin.name, *paths.values()]: S._safe_unlink(t)

if __name__ == "__main__":
    main()

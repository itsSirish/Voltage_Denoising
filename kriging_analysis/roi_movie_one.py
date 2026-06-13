"""
roi_movie_one.py — single-method ROI-waveform movie for one kriging config
(default: the over-smoothed eps=1.78 / nugget=8 / kNN=24 variant), same screenshot
format as roi_movies3.py (image + roistack ROI contours + z-scored traces + playhead).

  python roi_movie_one.py --nugget 8 --epsilon 1.7757 --neighbors 24
"""
import argparse, multiprocessing as mp, os, tempfile, time
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np, tifffile
import recon_methods as R, splat_and_reconstruct as S
from roi_movie import krig_frame
from roi_movies3 import render, zscore_traces

_W = {}


def _init(in_path, in_shape, kr_path, out_shape, sm, n_y, n_x, p, kernel, nugget, epsilon, neighbors):
    oy, ox = out_shape[1], out_shape[2]
    _W.update(dict(mm=np.memmap(in_path, dtype=np.float32, mode="r", shape=in_shape),
        kr=np.memmap(kr_path, dtype=np.float32, mode="r+", shape=out_shape),
        sm=sm, n_y=n_y, n_x=n_x, p=p, kernel=kernel, nugget=nugget, epsilon=epsilon, neighbors=neighbors,
        q=np.column_stack([c.ravel() for c in np.mgrid[0:oy, 0:ox]]).astype(np.float64), shp=(oy, ox)))


def _work(idx):
    p = _W["p"]; up = p["splat_grid_upsample_factor"]
    for f in idx:
        fr = _W["mm"][f]
        py, px, val = R.frame_samples(fr, _W["sm"], _W["n_y"], _W["n_x"], p, up)
        _W["kr"][f] = krig_frame(py, px, val, _W["q"], _W["shp"], _W["kernel"],
                                 _W["nugget"], _W["epsilon"], _W["neighbors"])
    _W["kr"].flush(); return len(idx)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", type=int, default=0)
    ap.add_argument("--kernel", default="gaussian")
    ap.add_argument("--nugget", type=float, default=8.0)
    ap.add_argument("--epsilon", type=float, default=1.7757)
    ap.add_argument("--neighbors", type=int, default=24)
    ap.add_argument("--fps", type=int, default=60)
    ap.add_argument("--procs", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    args = ap.parse_args()
    os.makedirs("Movies", exist_ok=True)
    params = S.load_params(R.PARAMS_DEFAULT); p = params["splatting"]; drop = params["preprocessing"]["drop_lines"]
    nf = args.frames if args.frames > 0 else None
    series = S.load_ojami_tiff(R.RAW_DEFAULT, n_frames=nf, verbose=True)
    series = np.ascontiguousarray(series[:, :, drop:, :], dtype=np.float32)
    n_frames, _, n_lines, n_line = series.shape
    up = p["splat_grid_upsample_factor"]
    sm, n_y, n_x = R.build_scan_model(n_lines, n_line, p); oy, ox = n_y // up, n_x // up
    out_shape = (n_frames, oy, ox)
    roi = tifffile.imread("roistack.tif"); masks = [roi[i] > 0 for i in range(roi.shape[0])]
    cents = [np.argwhere(m).mean(0) for m in masks]
    tag = f"e{args.epsilon:g}_n{args.nugget:g}_k{args.neighbors}"
    print(f"frames={n_frames} out={oy}x{ox} rois={len(masks)} kriging {tag} procs={args.procs}")

    tin = tempfile.NamedTemporaryFile(suffix=".dat", delete=False); tin.close()
    tkr = tempfile.NamedTemporaryFile(suffix=".dat", delete=False); tkr.close()
    mmin = np.memmap(tin.name, dtype=np.float32, mode="w+", shape=series.shape); mmin[:] = series[:]; mmin.flush(); del series
    np.memmap(tkr.name, dtype=np.float32, mode="w+", shape=out_shape).flush()
    chunks = [c for c in (list(range(i, n_frames, args.procs)) for i in range(args.procs)) if c]
    done = 0; t0 = time.time(); ctx = mp.get_context("spawn")
    init = (tin.name, tuple(mmin.shape), tkr.name, out_shape, sm, n_y, n_x, p,
            args.kernel, args.nugget, args.epsilon, args.neighbors)
    with ctx.Pool(args.procs, initializer=_init, initargs=init) as pool:
        for nc in pool.imap_unordered(_work, chunks):
            done += nc; print(f"  recon {done}/{n_frames} ({done/(time.time()-t0):.1f} fps)", end="\r")
    print()
    kr = np.memmap(tkr.name, dtype=np.float32, mode="r", shape=out_shape)
    trz = zscore_traces(kr, masks)
    span = np.percentile(np.abs(trz), 99); off = 2.6 * span
    colors = plt.cm.turbo(np.linspace(0.05, 0.95, len(masks)))
    mean_img = np.asarray(kr).mean(0)
    outpath = f"Movies/roi_kriging_{tag}_00050.mp4"
    title = f"kriging ({args.kernel}, eps={args.epsilon:g}, nugget={args.nugget:g}, kNN={args.neighbors}) — over-smoothed"
    render(kr, trz, masks, cents, mean_img, title, outpath, args.fps, off, colors)
    for t in (tin.name, tkr.name): S._safe_unlink(t)


if __name__ == "__main__":
    main()

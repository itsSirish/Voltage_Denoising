"""
meanframe_panel.py — comparative TEMPORAL-MEAN reconstruction of acq_00050 across
splat, raw(nearest), and the kriging sweep variants (epsilon / nugget / neighbors),
on ONE shared grayscale. Two figures: full frame + a zoom on the brightest cluster
(reveals over-smoothing blur). Per-panel background-noise (std of dark bg) annotated.

  python meanframe_panel.py --frames 500
"""
import argparse, multiprocessing as mp, os, tempfile, time
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import scipy.ndimage as ndi
import tifffile
from scipy.spatial import cKDTree
from scipy.interpolate import RBFInterpolator
import recon_methods as R
import splat_and_reconstruct as S

# kriging sweep variants spanning the three axes (+ old default), all gaussian
KRIG = [
    ("krig e1.78 n1 k24", dict(eps=1.7757, nug=1.0, knn=24)),   # CV-optimal / cleanest
    ("krig e1.78 n1 k6",  dict(eps=1.7757, nug=1.0, knn=6)),    # tight footprint
    ("krig e1.0 n2 k24",  dict(eps=1.0,    nug=2.0, knn=24)),   # old default
    ("krig e1.78 n8 k24", dict(eps=1.7757, nug=8.0, knn=24)),   # over-smoothed nugget
    ("krig e0.44 n1 k24", dict(eps=0.4439, nug=1.0, knn=24)),   # wide kernel (over-smooth)
    ("krig e7.1 n1 k24",  dict(eps=7.1029, nug=1.0, knn=24)),   # very tight kernel
]
ORDER = ["raw", "splat"] + [k for k, _ in KRIG]
_W = {}


def _init(in_path, in_shape, sm, n_y, n_x, p):
    up = p["splat_grid_upsample_factor"]; oy, ox = n_y // up, n_x // up
    _W.update(dict(mm=np.memmap(in_path, dtype=np.float32, mode="r", shape=in_shape),
                   sm=sm, n_y=n_y, n_x=n_x, p=p, shp=(oy, ox),
                   q=np.column_stack([c.ravel() for c in np.mgrid[0:oy, 0:ox]]).astype(np.float64)))


def _dedup(py, px, val):
    pts = np.column_stack([py, px]); _, inv = np.unique(np.round(pts, 3), axis=0, return_inverse=True)
    n = int(inv.max()) + 1; cnt = np.bincount(inv, minlength=n)
    upts = np.column_stack([np.bincount(inv, weights=pts[:, 0], minlength=n) / cnt,
                            np.bincount(inv, weights=pts[:, 1], minlength=n) / cnt])
    uval = np.bincount(inv, weights=val, minlength=n) / cnt
    return upts, uval


def _work(idx):
    p = _W["p"]; up = p["splat_grid_upsample_factor"]; q = _W["q"]; shp = _W["shp"]
    sums = {k: np.zeros(shp, np.float64) for k in ORDER}
    for f in idx:
        fr = _W["mm"][f]
        sums["splat"] += R.recon_splat(fr, _W["sm"], _W["n_y"], _W["n_x"], p)
        py, px, val = R.frame_samples(fr, _W["sm"], _W["n_y"], _W["n_x"], p, up)
        sums["raw"] += R.recon_nearest(py, px, val, shp[0], shp[1], tree=cKDTree(np.column_stack([py, px])))
        upts, uval = _dedup(py, px, val)
        for name, cfg in KRIG:
            kw = dict(neighbors=min(cfg["knn"], len(uval)), kernel="gaussian", epsilon=cfg["eps"])
            try:
                out = RBFInterpolator(upts, uval, smoothing=cfg["nug"], **kw)(q).reshape(shp)
            except np.linalg.LinAlgError:
                out = R.recon_idw(upts[:, 0], upts[:, 1], uval, shp[0], shp[1])
            sums[name] += out
    return len(idx), sums


def bgnoise(m):
    v = m[m > 0]; thr = np.median(v); bg = v[v <= thr]; return float(bg.std())


def panel(means, order, vmin, vmax, crop, title, outpath):
    fig, ax = plt.subplots(2, 4, figsize=(20, 8))
    for a, k in zip(ax.ravel(), order):
        img = means[k][crop] if crop is not None else means[k]
        a.imshow(img, cmap="gray", vmin=vmin, vmax=vmax); a.set_xticks([]); a.set_yticks([])
        a.set_title(f"{k}\nbg-noise={bgnoise(means[k]):.2f}", fontsize=10)
    for a in ax.ravel()[len(order):]:
        a.axis("off")
    fig.suptitle(title, fontsize=14); plt.tight_layout()
    plt.savefig(outpath, dpi=140); plt.close(fig); print("saved ->", outpath)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--frames", type=int, default=500)
    ap.add_argument("--procs", type=int, default=max(1, (os.cpu_count() or 2) - 2)); args = ap.parse_args()
    os.makedirs("recon_out", exist_ok=True)
    params = S.load_params(R.PARAMS_DEFAULT); p = params["splatting"]; drop = params["preprocessing"]["drop_lines"]
    nf = args.frames if args.frames > 0 else None
    series = S.load_ojami_tiff(R.RAW_DEFAULT, n_frames=nf, verbose=True)
    series = np.ascontiguousarray(series[:, :, drop:, :], dtype=np.float32)
    n_frames, _, n_lines, n_line = series.shape
    sm, n_y, n_x = R.build_scan_model(n_lines, n_line, p); up = p["splat_grid_upsample_factor"]; oy, ox = n_y // up, n_x // up
    print(f"frames={n_frames} out={oy}x{ox} variants={len(ORDER)} procs={args.procs}")
    tin = tempfile.NamedTemporaryFile(suffix=".dat", delete=False); tin.close()
    mm = np.memmap(tin.name, dtype=np.float32, mode="w+", shape=series.shape); mm[:] = series[:]; mm.flush(); del series
    chunks = [c for c in (list(range(i, n_frames, args.procs)) for i in range(args.procs)) if c]
    sums = {k: None for k in ORDER}; done = 0; t0 = time.time(); ctx = mp.get_context("spawn")
    with ctx.Pool(args.procs, initializer=_init, initargs=(tin.name, tuple(mm.shape), sm, n_y, n_x, p)) as pool:
        for nc, part in pool.imap_unordered(_work, chunks):
            done += nc
            for k in ORDER: sums[k] = part[k] if sums[k] is None else sums[k] + part[k]
            print(f"  {done}/{n_frames} ({done/(time.time()-t0):.1f} fps)", end="\r")
    print(); S._safe_unlink(tin.name)
    means = {k: (sums[k] / n_frames).astype(np.float32) for k in ORDER}
    for k in ORDER:
        tifffile.imwrite(f"recon_out/mean_{k.replace(' ', '_')}_{n_frames}f.tif", means[k])

    ref = means["krig e1.78 n1 k24"]; vmin, vmax = np.percentile(ref[ref > 0], [35, 99.5])
    panel(means, ORDER, vmin, vmax, None, f"acq_00050 mean of {n_frames}f — splat vs kriging sweep (shared grayscale)",
          f"recon_out/meanframe_panel_{n_frames}f.png")
    # zoom on brightest cluster
    cy, cx = np.unravel_index(np.argmax(ndi.gaussian_filter(ref, 2)), ref.shape)
    r0, r1 = max(0, cy - 28), min(oy, cy + 28); c0, c1 = max(0, cx - 45), min(ox, cx + 45)
    crop = (slice(r0, r1), slice(c0, c1))
    panel(means, ORDER, vmin, vmax, crop, f"acq_00050 mean of {n_frames}f — ZOOM on brightest cluster",
          f"recon_out/meanframe_panel_zoom_{n_frames}f.png")

    print(f"\n{'variant':20s} {'bg-noise':>9s}")
    for k in ORDER: print(f"{k:20s} {bgnoise(means[k]):9.3f}")


if __name__ == "__main__":
    main()

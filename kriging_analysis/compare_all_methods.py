"""Compare all recon methods (kriging = final-best gaussian/nugget=2), averaged,
with an UNBIASED split-half reliability metric (corr of even-frame mean vs odd-frame mean)."""
import argparse, multiprocessing as mp, os, tempfile, time
import numpy as np, tifffile, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from scipy.interpolate import RBFInterpolator
from scipy.spatial import cKDTree
import recon_methods as R, splat_and_reconstruct as S

METHODS = ["splat", "nearest", "linear", "idw", "kriging(g·2)"]
_W = {}

def _init(mm_path, mm_shape, sm, n_y, n_x, p, oy, ox):
    _W.update(dict(mm=np.memmap(mm_path, dtype=np.float32, mode="r", shape=mm_shape),
                   sm=sm, n_y=n_y, n_x=n_x, p=p, oy=oy, ox=ox,
                   q=np.column_stack([c.ravel() for c in np.mgrid[0:oy, 0:ox]]).astype(np.float64)))

def _recon_all(fr):
    p = _W["p"]; sm = _W["sm"]; n_y = _W["n_y"]; n_x = _W["n_x"]; oy = _W["oy"]; ox = _W["ox"]
    up = p["splat_grid_upsample_factor"]; out = {}
    out["splat"] = R.recon_splat(fr, sm, n_y, n_x, p)
    py, px, val = R.frame_samples(fr, sm, n_y, n_x, p, up)
    tree = cKDTree(np.column_stack([py, px]))
    out["nearest"] = R.recon_nearest(py, px, val, oy, ox, tree=tree)
    out["linear"] = R.recon_linear(py, px, val, oy, ox)
    out["idw"] = R.recon_idw(py, px, val, oy, ox, tree=tree)
    pts = np.column_stack([py, px]); _, inv = np.unique(np.round(pts, 3), axis=0, return_inverse=True)
    n = int(inv.max()) + 1; cnt = np.bincount(inv, minlength=n)
    upts = np.column_stack([np.bincount(inv, weights=pts[:, 0], minlength=n) / cnt,
                            np.bincount(inv, weights=pts[:, 1], minlength=n) / cnt])
    uval = np.bincount(inv, weights=val, minlength=n) / cnt
    out["kriging(g·2)"] = RBFInterpolator(upts, uval, neighbors=24, kernel="gaussian",
                                          smoothing=2.0, epsilon=1.0)(_W["q"]).reshape((oy, ox)).astype(np.float32)
    return out

def _work(frame_idx):
    se = {m: None for m in METHODS}; so = {m: None for m in METHODS}; ne = no = 0
    for f in frame_idx:
        rec = _recon_all(_W["mm"][f]); tgt = se if (f % 2 == 0) else so
        if f % 2 == 0: ne += 1
        else: no += 1
        for m, img in rec.items():
            tgt[m] = img.astype(np.float64) if tgt[m] is None else tgt[m] + img
    return se, so, ne, no

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--frames", type=int, default=200)
    ap.add_argument("--procs", type=int, default=8); args = ap.parse_args()
    params = S.load_params("splat_params.json"); p = params["splatting"]; drop = params["preprocessing"]["drop_lines"]
    series = S.load_ojami_tiff(R.RAW_DEFAULT, n_frames=args.frames)
    series = np.ascontiguousarray(series[:, :, drop:, :], dtype=np.float32)
    nfr, _, n_lines, n_line = series.shape; up = p["splat_grid_upsample_factor"]
    sm, n_y, n_x = R.build_scan_model(n_lines, n_line, p); oy, ox = n_y // up, n_x // up
    print(f"frames={nfr} methods={METHODS}")
    tmp = tempfile.NamedTemporaryFile(suffix=".dat", delete=False); tmp.close()
    mm = np.memmap(tmp.name, dtype=np.float32, mode="w+", shape=series.shape); mm[:] = series[:]; mm.flush(); del series
    chunks = [list(range(i, nfr, args.procs)) for i in range(args.procs)]; chunks = [c for c in chunks if c]
    SE = {m: None for m in METHODS}; SO = {m: None for m in METHODS}; NE = NO = 0; done = 0; t0 = time.time()
    ctx = mp.get_context("spawn")
    with ctx.Pool(args.procs, initializer=_init, initargs=(tmp.name, tuple(mm.shape), sm, n_y, n_x, p, oy, ox)) as pool:
        for se, so, ne, no in pool.imap_unordered(_work, chunks):
            NE += ne; NO += no; done += ne + no
            for m in METHODS:
                if se[m] is not None:
                    SE[m] = se[m] if SE[m] is None else SE[m] + se[m]
                if so[m] is not None:
                    SO[m] = so[m] if SO[m] is None else SO[m] + so[m]
            print(f"  {done}/{nfr} ({done/(time.time()-t0):.2f} fps)", end="\r")
    print(); S._safe_unlink(tmp.name)
    means = {m: ((SE[m] + SO[m]) / nfr).astype(np.float32) for m in METHODS}
    me = {m: (SE[m] / NE) for m in METHODS}; mo = {m: (SO[m] / NO) for m in METHODS}
    def c2(a, b):
        a = (a - a.mean()) / (a.std() + 1e-9); b = (b - b.mean()) / (b.std() + 1e-9); return float(np.mean(a * b))
    split = {m: c2(me[m], mo[m]) for m in METHODS}
    print("\nsplit-half reliability (higher=better):")
    for m in METHODS: print(f"  {m:14s} {split[m]:.4f}")

    g2 = means["kriging(g·2)"]; nz = g2[g2 > 0]; vmin, vmax = np.percentile(nz, [35, 99.6])
    cy, cx = oy // 2, ox // 2; zy, zx = slice(cy - 22, cy + 22), slice(cx - 42, cx + 42)
    nM = len(METHODS); fig, ax = plt.subplots(2, nM, figsize=(2.6 * nM, 5.4))
    for j, m in enumerate(METHODS):
        star = " ⭐" if m == "kriging(g·2)" else ""
        ax[0, j].imshow(means[m], cmap="gray", vmin=vmin, vmax=vmax)
        ax[0, j].set_title(f"{m}{star}\nsplit-half r={split[m]:.3f}", fontsize=9.5,
                           color=('darkgreen' if star else 'black'))
        ax[1, j].imshow(means[m][zy, zx], cmap="gray", vmin=vmin, vmax=vmax)
        for a in (ax[0, j], ax[1, j]): a.set_xticks([]); a.set_yticks([])
    ax[1, 0].set_ylabel("central zoom", fontsize=9)
    fig.suptitle(f"Recon methods, mean of {nfr}f (matched contrast). Final-best kriging = gaussian, nugget=2. "
                 f"Metric: split-half reliability.", fontsize=12)
    plt.tight_layout(); plt.savefig("recon_out/methods_compare_final.png", dpi=130)
    for m in METHODS: tifffile.imwrite(f"recon_out/mean_{m.replace('·','').replace('(','').replace(')','')}_g2_{nfr}f.tif", means[m])
    print("saved -> recon_out/methods_compare_final.png")

if __name__ == "__main__":
    main()

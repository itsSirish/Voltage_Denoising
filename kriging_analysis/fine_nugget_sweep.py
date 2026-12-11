"""Fine nugget sweep (gaussian + multiquadric) with corr-to-reference metric, multiprocessed."""
import argparse, multiprocessing as mp, os, tempfile, time
import numpy as np, tifffile, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from scipy.interpolate import RBFInterpolator
import recon_methods as R, splat_and_reconstruct as S

SCALE = {"multiquadric", "gaussian", "inverse_multiquadric", "inverse_quadratic"}
_W = {}

def _init(mm_path, mm_shape, sm, n_y, n_x, p, oy, ox, configs, eps):
    _W.update(dict(mm=np.memmap(mm_path, dtype=np.float32, mode="r", shape=mm_shape),
                   sm=sm, n_y=n_y, n_x=n_x, p=p, oy=oy, ox=ox, configs=configs, eps=eps,
                   q=np.column_stack([c.ravel() for c in np.mgrid[0:oy, 0:ox]]).astype(np.float64),
                   shp=(oy, ox)))

def _work(frame_idx):
    p = _W["p"]; up = p["splat_grid_upsample_factor"]
    sums = {c: None for c in _W["configs"]}
    for f in frame_idx:
        py, px, val = R.frame_samples(_W["mm"][f], _W["sm"], _W["n_y"], _W["n_x"], p, up)
        pts = np.column_stack([py, px]); _, inv = np.unique(np.round(pts, 3), axis=0, return_inverse=True)
        n = int(inv.max()) + 1; cnt = np.bincount(inv, minlength=n)
        upts = np.column_stack([np.bincount(inv, weights=pts[:, 0], minlength=n) / cnt,
                                np.bincount(inv, weights=pts[:, 1], minlength=n) / cnt])
        uval = np.bincount(inv, weights=val, minlength=n) / cnt
        for (k, ng) in _W["configs"]:
            kw = dict(neighbors=min(24, len(uval)), kernel=k, smoothing=ng)
            if k in SCALE: kw["epsilon"] = _W["eps"]
            try:
                img = RBFInterpolator(upts, uval, **kw)(_W["q"]).reshape(_W["shp"]).astype(np.float32)
            except Exception:
                img = np.full(_W["shp"], np.nan, np.float32)
            sums[(k, ng)] = img.astype(np.float64) if sums[(k, ng)] is None else sums[(k, ng)] + img
    return len(frame_idx), sums

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", type=int, default=100)
    ap.add_argument("--procs", type=int, default=8)
    args = ap.parse_args()
    nuggets = [1, 2, 3, 4, 5, 6, 8, 10, 13, 17, 22]
    kernels = ["gaussian", "multiquadric"]
    configs = [(k, n) for k in kernels for n in nuggets]

    params = S.load_params("splat_params.json"); p = params["splatting"]
    drop = params["preprocessing"]["drop_lines"]
    series = S.load_ojami_tiff(R.RAW_DEFAULT, n_frames=args.frames)
    series = np.ascontiguousarray(series[:, :, drop:, :], dtype=np.float32)
    nfr, _, n_lines, n_line = series.shape
    up = p["splat_grid_upsample_factor"]
    sm, n_y, n_x = R.build_scan_model(n_lines, n_line, p); oy, ox = n_y // up, n_x // up
    print(f"frames={nfr} configs={len(configs)} ({len(kernels)} kernels x {len(nuggets)} nuggets)")

    tmp = tempfile.NamedTemporaryFile(suffix=".dat", delete=False); tmp.close()
    mm = np.memmap(tmp.name, dtype=np.float32, mode="w+", shape=series.shape)
    mm[:] = series[:]; mm.flush(); del series

    chunks = [list(range(i, nfr, args.procs)) for i in range(args.procs)]
    chunks = [c for c in chunks if c]
    sums = {c: None for c in configs}; done = 0; t0 = time.time()
    ctx = mp.get_context("spawn")
    with ctx.Pool(args.procs, initializer=_init,
                  initargs=(tmp.name, tuple(mm.shape), sm, n_y, n_x, p, oy, ox, configs, 1.0)) as pool:
        for nc, part in pool.imap_unordered(_work, chunks):
            done += nc
            for c in configs:
                sums[c] = part[c] if sums[c] is None else sums[c] + part[c]
            print(f"  {done}/{nfr} ({done/(time.time()-t0):.2f} fps)", end="\r")
    print()
    S._safe_unlink(tmp.name)
    means = {c: (sums[c] / nfr).astype(np.float32) for c in configs}

    ref = tifffile.imread("recon_out/mean_linear_300f.tif").astype(np.float64)
    ref = (ref - ref.mean()) / (ref.std() + 1e-9)
    def corr(m):
        mz = (m - m.mean()) / (m.std() + 1e-9); return float(np.mean(mz * ref))

    print(f"\n{'nugget':>7s} " + " ".join(f"{k:>14s}" for k in kernels))
    res = {k: [] for k in kernels}
    for ng in nuggets:
        row = []
        for k in kernels:
            c = corr(means[(k, ng)]); res[k].append(c); row.append(c)
        print(f"{ng:7g} " + " ".join(f"{v:14.4f}" for v in row))
    for k in kernels:
        best = nuggets[int(np.argmax(res[k]))]
        print(f"best {k}: nugget={best} (corr={max(res[k]):.4f})")

    fig, ax = plt.subplots(figsize=(8, 5))
    for k, col in zip(kernels, ["tab:green", "tab:orange"]):
        ax.plot(nuggets, res[k], 'o-', color=col, label=k)
        bi = int(np.argmax(res[k])); ax.plot(nuggets[bi], res[k][bi], '*', color=col, ms=18)
    # coarse-sweep anchors for context
    ax.plot([1, 10, 30], [0.557, 0.594, 0.575], 'k+', ms=10, label="prev coarse (gaussian)")
    ax.set_xscale('log'); ax.set_xlabel("nugget"); ax.set_ylabel("corr to structural reference")
    ax.set_title(f"Fine nugget sweep ({nfr}f) — pinning the peak between 1 and 22")
    ax.legend(fontsize=8); ax.grid(alpha=.3)
    plt.tight_layout(); plt.savefig("recon_out/fine_nugget_sweep.png", dpi=130)
    print("saved -> recon_out/fine_nugget_sweep.png")

if __name__ == "__main__":
    main()

"""
param_explainer.py — one figure explaining the three kriging knobs (epsilon, nugget,
neighbors). Each ROW = one parameter: col 0 is a CONCEPT plot of what the knob does,
cols 1-3 are REAL reconstruction crops at low / optimal / high values (300-frame mean
of acq_00050, shared grayscale). Optimal crop gets a green border.
"""
import multiprocessing as mp, os, tempfile, time
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import scipy.ndimage as ndi
from scipy.spatial import cKDTree
from scipy.interpolate import RBFInterpolator
import recon_methods as R
import splat_and_reconstruct as S

# rows of (param, label, eps, nug, knn, optimal?)
CONFIGS = [
    ("eps", "ε=0.44\ntoo wide → blurry",       0.4439, 1.0, 24, False),
    ("eps", "ε=1.78\nOPTIMAL",                  1.7757, 1.0, 24, True),
    ("eps", "ε=7.1\ntoo tight → degenerate",    7.1029, 1.0, 24, False),
    ("nug", "nugget=1\nOPTIMAL (sharp)",        1.7757, 1.0, 24, True),
    ("nug", "nugget=4\nsmoother",               1.7757, 4.0, 24, False),
    ("nug", "nugget=16\nover-smoothed",         1.7757, 16.0, 24, False),
    ("nei", "kNN=6\ngrainy",                    1.7757, 1.0, 6, False),
    ("nei", "kNN=12",                           1.7757, 1.0, 12, False),
    ("nei", "kNN=24\nOPTIMAL (clean)",          1.7757, 1.0, 24, True),
]
UNIQ = sorted({(c[2], c[3], c[4]) for c in CONFIGS})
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
    return upts, np.bincount(inv, weights=val, minlength=n) / cnt


def _work(idx):
    p = _W["p"]; up = p["splat_grid_upsample_factor"]; q = _W["q"]; shp = _W["shp"]
    sums = {u: np.zeros(shp, np.float64) for u in UNIQ}
    for f in idx:
        py, px, val = R.frame_samples(_W["mm"][f], _W["sm"], _W["n_y"], _W["n_x"], p, up)
        upts, uval = _dedup(py, px, val)
        for (eps, nug, knn) in UNIQ:
            kw = dict(neighbors=min(knn, len(uval)), kernel="gaussian", epsilon=eps)
            try:
                out = RBFInterpolator(upts, uval, smoothing=nug, **kw)(q).reshape(shp)
            except np.linalg.LinAlgError:
                out = R.recon_idw(upts[:, 0], upts[:, 1], uval, shp[0], shp[1])
            sums[(eps, nug, knn)] += out
    return len(idx), sums


def concept_eps(ax):
    r = np.linspace(0, 5, 300)
    for eps, c in [(0.44, "tab:blue"), (1.78, "tab:green"), (7.1, "tab:red")]:
        ax.plot(r, np.exp(-(eps * r) ** 2), color=c, lw=2, label=f"ε={eps}")
    ax.set_title("EPSILON = kernel width\n(a sample's influence vs distance)", fontsize=9)
    ax.set_xlabel("distance to sample (px)"); ax.set_ylabel("weight"); ax.legend(fontsize=8)


def concept_nug(ax):
    xs = np.linspace(0, 10, 41); rng = np.random.RandomState(0)
    true = np.sin(xs * 1.2); noisy = true + rng.normal(0, 0.45, xs.size)
    xq = np.linspace(0, 10, 400)[:, None]
    ax.plot(xs, noisy, "k.", ms=4, label="noisy samples")
    for nug, c in [(0.02, "tab:red"), (1.0, "tab:green"), (10.0, "tab:blue")]:
        pred = RBFInterpolator(xs[:, None], noisy, kernel="gaussian", epsilon=0.9, smoothing=nug)(xq)
        lab = {0.02: "nugget≈0 (through noise)", 1.0: "nugget=1 (optimal)", 10.0: "nugget=10 (over-smooth)"}[nug]
        ax.plot(xq.ravel(), pred, color=c, lw=1.8, label=lab)
    ax.set_title("NUGGET = smoothing\n(fit a noisy 1-D signal)", fontsize=9)
    ax.set_xlabel("position"); ax.legend(fontsize=7)


def concept_nei(ax):
    rng = np.random.RandomState(1); pts = rng.uniform(0, 10, (220, 2)); tgt = np.array([5.0, 5.0])
    d = np.sort(np.hypot(*(pts - tgt).T))
    ax.scatter(pts[:, 0], pts[:, 1], s=8, color="0.6")
    for k, c in [(6, "tab:red"), (12, "tab:orange"), (24, "tab:green")]:
        ax.add_patch(plt.Circle(tgt, d[k - 1], fill=False, ec=c, lw=2, label=f"kNN={k}"))
    ax.plot(*tgt, "k*", ms=14)
    ax.set_xlim(0, 10); ax.set_ylim(0, 10); ax.set_aspect("equal")
    ax.set_title("NEIGHBORS = footprint\n(how many samples each pixel averages)", fontsize=9)
    ax.legend(fontsize=8, loc="upper right")


def main():
    procs = max(1, (os.cpu_count() or 2) - 2); FRAMES = 300
    params = S.load_params(R.PARAMS_DEFAULT); p = params["splatting"]; drop = params["preprocessing"]["drop_lines"]
    series = S.load_ojami_tiff(R.RAW_DEFAULT, n_frames=FRAMES, verbose=True)
    series = np.ascontiguousarray(series[:, :, drop:, :], dtype=np.float32)
    n_frames, _, n_lines, n_line = series.shape
    sm, n_y, n_x = R.build_scan_model(n_lines, n_line, p); up = p["splat_grid_upsample_factor"]; oy, ox = n_y // up, n_x // up
    print(f"frames={n_frames} configs={len(UNIQ)} procs={procs}")
    tin = tempfile.NamedTemporaryFile(suffix=".dat", delete=False); tin.close()
    mm = np.memmap(tin.name, dtype=np.float32, mode="w+", shape=series.shape); mm[:] = series[:]; mm.flush(); del series
    chunks = [c for c in (list(range(i, n_frames, procs)) for i in range(procs)) if c]
    sums = {u: None for u in UNIQ}; done = 0; t0 = time.time(); ctx = mp.get_context("spawn")
    with ctx.Pool(procs, initializer=_init, initargs=(tin.name, tuple(mm.shape), sm, n_y, n_x, p)) as pool:
        for nc, part in pool.imap_unordered(_work, chunks):
            done += nc
            for u in UNIQ: sums[u] = part[u] if sums[u] is None else sums[u] + part[u]
            print(f"  {done}/{n_frames} ({done/(time.time()-t0):.1f} fps)", end="\r")
    print(); S._safe_unlink(tin.name)
    means = {u: (sums[u] / n_frames).astype(np.float32) for u in UNIQ}
    ref = means[(1.7757, 1.0, 24)]; vmin, vmax = np.percentile(ref[ref > 0], [35, 99.5])
    cy, cx = np.unravel_index(np.argmax(ndi.gaussian_filter(ref, 2)), ref.shape)
    r0, r1 = max(0, cy - 26), min(oy, cy + 26); c0, c1 = max(0, cx - 42), min(ox, cx + 42)
    crop = (slice(r0, r1), slice(c0, c1))

    fig, ax = plt.subplots(3, 4, figsize=(18, 11))
    concept_eps(ax[0, 0]); concept_nug(ax[1, 0]); concept_nei(ax[2, 0])
    rows = {"eps": 0, "nug": 1, "nei": 2}; colcount = {0: 1, 1: 1, 2: 1}
    for (param, label, eps, nug, knn, opt) in CONFIGS:
        rr = rows[param]; cc = colcount[rr]; colcount[rr] += 1; a = ax[rr, cc]
        a.imshow(means[(eps, nug, knn)][crop], cmap="gray", vmin=vmin, vmax=vmax)
        a.set_xticks([]); a.set_yticks([]); a.set_title(label, fontsize=9)
        if opt:
            for s in a.spines.values(): s.set_color("limegreen"); s.set_linewidth(3)
    rowname = {0: "EPSILON sweep  (nugget=1, kNN=24)", 1: "NUGGET sweep  (ε=1.78, kNN=24)",
               2: "NEIGHBORS sweep  (ε=1.78, nugget=1)"}
    for rr in range(3):
        ax[rr, 0].set_ylabel(rowname[rr], fontsize=10, weight="bold")
    fig.suptitle("What each kriging parameter does — concept (left) + real acq_00050 recon crops "
                 "(low → optimal → high); green = optimal", fontsize=13, weight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    plt.savefig("recon_out/param_explainer.png", dpi=140); plt.close(fig)
    print("saved -> recon_out/param_explainer.png")


if __name__ == "__main__":
    main()

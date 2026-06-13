"""
krig_cv_sweep.py — SWEEP 2/3: HONEST held-out cross-validation of the RBF/kriging
nugget x epsilon, replacing the old circular "corr-to-a-linear-reference" metric.

For each frame: build the scattered cloud, dedup (as recon_kriging does), randomly
hold out TEST_FRAC of the unique samples, fit the local RBF on the rest at every
(nugget, epsilon), PREDICT the held-out samples, accumulate squared error. The
metric is plain held-out RMSE on real measurements — no proxy image, nothing that
structurally rewards smoothness. Lower = the model genuinely predicts unseen data.

Epsilon grid is auto-centred on the variogram-measured range (sweep 1) so the two
analyses are coupled: variogram says "how far does signal correlate", CV says
"what scipy (nugget, epsilon) actually reconstructs unseen samples best".

  python krig_cv_sweep.py --frames 30
  python krig_cv_sweep.py --frames 30 --epsilons 0.3 0.6 1 2 4   # manual override

Output: recon_out/krig_cv_sweep.png (RMSE heatmap + best-row/col slices),
        recon_out/krig_cv_sweep.npz, parseable "BEST nugget=.. eps=.. rmse=.." line.
"""
import argparse, multiprocessing as mp, os, tempfile, time
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.interpolate import RBFInterpolator
import recon_methods as R
import splat_and_reconstruct as S

NEIGHBORS = 24
TEST_FRAC = 0.12
_W = {}


def _init(in_path, in_shape, sm, n_y, n_x, p, nuggets, epsilons):
    _W.update(dict(mm=np.memmap(in_path, dtype=np.float32, mode="r", shape=in_shape),
                   sm=sm, n_y=n_y, n_x=n_x, p=p, nuggets=nuggets, epsilons=epsilons))


def _dedup(py, px, val):
    pts = np.column_stack([py, px])
    _, inv = np.unique(np.round(pts, 3), axis=0, return_inverse=True)
    n = int(inv.max()) + 1
    cnt = np.bincount(inv, minlength=n)
    upts = np.column_stack([np.bincount(inv, weights=pts[:, 0], minlength=n) / cnt,
                            np.bincount(inv, weights=pts[:, 1], minlength=n) / cnt])
    uval = np.bincount(inv, weights=val, minlength=n) / cnt
    return upts, uval


def _work(frame_idx):
    p = _W["p"]; up = p["splat_grid_upsample_factor"]
    nuggets = _W["nuggets"]; epsilons = _W["epsilons"]
    se = np.zeros((len(nuggets), len(epsilons))); ct = np.zeros_like(se)
    for f in frame_idx:
        py, px, val = R.frame_samples(_W["mm"][f], _W["sm"], _W["n_y"], _W["n_x"], p, up)
        upts, uval = _dedup(py, px, val)
        N = len(uval)
        rng = np.random.RandomState(1000 + f)
        ntest = max(50, int(TEST_FRAC * N))
        perm = rng.permutation(N); te, tr = perm[:ntest], perm[ntest:]
        Xtr, ytr, Xte, yte = upts[tr], uval[tr], upts[te], uval[te]
        kw = dict(neighbors=min(NEIGHBORS, len(ytr)), kernel="gaussian")
        for ei, eps in enumerate(epsilons):
            for ni, nug in enumerate(nuggets):
                try:
                    pred = RBFInterpolator(Xtr, ytr, smoothing=float(nug), epsilon=float(eps), **kw)(Xte)
                    se[ni, ei] += np.sum((pred - yte) ** 2); ct[ni, ei] += ntest
                except np.linalg.LinAlgError:
                    pass
    return se, ct


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", type=int, default=30)
    ap.add_argument("--nuggets", type=float, nargs="+",
                    default=[0.5, 1, 2, 4, 8, 16, 32])
    ap.add_argument("--epsilons", type=float, nargs="+", default=None)
    ap.add_argument("--procs", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    args = ap.parse_args()
    os.makedirs("recon_out", exist_ok=True)

    # auto-centre epsilon grid on the variogram-measured range (sweep 1)
    epsilons = args.epsilons
    if epsilons is None:
        try:
            d = np.load("recon_out/variogram_00050.npz")
            e0 = float(d["eps"])
            epsilons = [round(e0 * m, 4) for m in (0.25, 0.5, 1.0, 2.0, 4.0)]
            print(f"epsilon grid auto-centred on variogram eps={e0:.3f}: {epsilons}")
        except Exception:
            epsilons = [0.2, 0.4, 0.7, 1.0, 1.7, 3.0]
            print(f"variogram npz not found; default epsilon grid: {epsilons}")
    nuggets = args.nuggets

    params = S.load_params(R.PARAMS_DEFAULT); p = params["splatting"]
    drop = params["preprocessing"]["drop_lines"]
    series = S.load_ojami_tiff(R.RAW_DEFAULT, n_frames=args.frames, verbose=True)
    series = np.ascontiguousarray(series[:, :, drop:, :], dtype=np.float32)
    n_frames, _, n_lines, n_line = series.shape
    sm, n_y, n_x = R.build_scan_model(n_lines, n_line, p)
    print(f"CV: {n_frames} frames  nuggets={nuggets}  epsilons={epsilons}  procs={args.procs}")

    tin = tempfile.NamedTemporaryFile(suffix=".dat", delete=False); tin.close()
    mm = np.memmap(tin.name, dtype=np.float32, mode="w+", shape=series.shape)
    mm[:] = series[:]; mm.flush(); del series
    chunks = [c for c in (list(range(i, n_frames, args.procs)) for i in range(args.procs)) if c]
    SE = np.zeros((len(nuggets), len(epsilons))); CT = np.zeros_like(SE)
    done = 0; t0 = time.time(); ctx = mp.get_context("spawn")
    init = (tin.name, tuple(mm.shape), sm, n_y, n_x, p, nuggets, epsilons)
    with ctx.Pool(args.procs, initializer=_init, initargs=init) as pool:
        for se, ct in pool.imap_unordered(_work, chunks):
            SE += se; CT += ct; done += 1
            print(f"  chunk {done}/{len(chunks)} ({time.time()-t0:.0f}s)", end="\r")
    print()
    S._safe_unlink(tin.name)

    rmse = np.sqrt(SE / np.maximum(CT, 1))
    bi, bj = np.unravel_index(np.argmin(rmse), rmse.shape)
    print(f"BEST nugget={nuggets[bi]} eps={epsilons[bj]} rmse={rmse[bi,bj]:.4f}")
    print("RMSE grid (rows=nugget, cols=epsilon):")
    print("        " + "  ".join(f"e={e:<6.3g}" for e in epsilons))
    for ni, nug in enumerate(nuggets):
        print(f"  n={nug:<6g} " + "  ".join(f"{rmse[ni,ej]:8.3f}" for ej in range(len(epsilons))))
    np.savez("recon_out/krig_cv_sweep.npz", rmse=rmse, nuggets=nuggets, epsilons=epsilons,
             best_nugget=nuggets[bi], best_eps=epsilons[bj])

    fig, ax = plt.subplots(1, 3, figsize=(16, 4.6))
    im = ax[0].imshow(rmse, cmap="viridis_r", aspect="auto", origin="lower")
    ax[0].set_xticks(range(len(epsilons))); ax[0].set_xticklabels([f"{e:.3g}" for e in epsilons])
    ax[0].set_yticks(range(len(nuggets))); ax[0].set_yticklabels([f"{n:g}" for n in nuggets])
    ax[0].set_xlabel("epsilon (Gaussian width)"); ax[0].set_ylabel("nugget (smoothing)")
    ax[0].set_title("held-out RMSE (lower=better)"); ax[0].plot(bj, bi, "r*", ms=18)
    fig.colorbar(im, ax=ax[0], fraction=0.046)
    for ej in range(len(epsilons)):
        ax[1].plot(nuggets, rmse[:, ej], "o-", ms=3, label=f"eps={epsilons[ej]:.3g}")
    ax[1].set_xscale("log"); ax[1].set_xlabel("nugget"); ax[1].set_ylabel("RMSE")
    ax[1].set_title("RMSE vs nugget (per epsilon)"); ax[1].legend(fontsize=7)
    for ni in range(len(nuggets)):
        ax[2].plot(epsilons, rmse[ni, :], "o-", ms=3, label=f"nug={nuggets[ni]:g}")
    ax[2].set_xscale("log"); ax[2].set_xlabel("epsilon"); ax[2].set_ylabel("RMSE")
    ax[2].set_title("RMSE vs epsilon (per nugget)"); ax[2].legend(fontsize=7)
    plt.tight_layout(); plt.savefig("recon_out/krig_cv_sweep.png", dpi=140); plt.close(fig)
    print("saved -> recon_out/krig_cv_sweep.png, recon_out/krig_cv_sweep.npz")


if __name__ == "__main__":
    main()

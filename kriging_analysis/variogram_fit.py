"""
variogram_fit.py — SWEEP 1/3: measure the spatial autocorrelation of acq_00050
directly (instead of grid-searching the nugget against a proxy reference).

Empirical semivariogram on the per-frame scattered cloud:
    gamma(h) = 0.5 * mean[ (z(x) - z(x+h))^2 ]   over sample pairs at lag ~h
Estimated by random pairs, binned by lag (output-pixel units), averaged over
K frames so the typical PER-FRAME variogram (including the nugget = per-frame
noise floor) is captured. Fit a spherical model -> nugget, sill, range.

Directional variograms (x-ish vs y-ish lags) expose the resonant-vs-line
anisotropy: x (resonant) is densely sampled, y (32 lines) is sparse, so the
data should decorrelate over a SHORTER range in y.

Outputs:
  recon_out/variogram_00050.png      (omnidirectional + directional + fit)
  recon_out/variogram_00050.npz      (gamma arrays + fitted params, for sweep 2)
Prints a parseable summary line:  FIT nugget=.. sill=.. range=.. eps=..
"""
import os, time
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.optimize import curve_fit
import recon_methods as R
import splat_and_reconstruct as S

K = 40                 # frames to average the variogram over
M = 1_000_000          # random pairs drawn per frame
MAXLAG = 20.0          # output pixels
NB = 30                # lag bins
SEED = 0               # fixed (Math.random-free, reproducible)


def spherical(h, nugget, sill, rng):
    h = np.asarray(h, float)
    out = np.where(h < rng,
                   nugget + (sill - nugget) * (1.5 * h / rng - 0.5 * (h / rng) ** 3),
                   sill)
    return out


def main():
    os.makedirs("recon_out", exist_ok=True)
    params = S.load_params(R.PARAMS_DEFAULT); p = params["splatting"]
    drop = params["preprocessing"]["drop_lines"]
    series = S.load_ojami_tiff(R.RAW_DEFAULT, n_frames=K, verbose=True)
    series = np.ascontiguousarray(series[:, :, drop:, :], dtype=np.float32)
    n_frames, _, n_lines, n_line = series.shape
    up = p["splat_grid_upsample_factor"]
    sm, n_y, n_x = R.build_scan_model(n_lines, n_line, p)
    oy, ox = n_y // up, n_x // up

    # ---- verify the cloud-vs-grid numbers on frame 0 ----
    py0, px0, val0 = R.frame_samples(series[0], sm, n_y, n_x, p, up)
    cells = (np.clip(py0.astype(int), 0, oy - 1) * ox + np.clip(px0.astype(int), 0, ox - 1))
    occ = np.unique(cells).size
    print(f"VERIFY cloud={len(val0)} pts  grid={oy}x{ox}={oy*ox} cells  "
          f"occupied={occ} ({100*occ/(oy*ox):.1f}%)  holes={100*(1-occ/(oy*ox)):.1f}%  "
          f"density={len(val0)/(oy*ox):.2f} pts/cell")

    edges = np.linspace(0, MAXLAG, NB + 1); cen = 0.5 * (edges[:-1] + edges[1:])
    rs = np.random.RandomState(SEED)
    acc = {k: np.zeros(NB) for k in ("all", "x", "y")}
    cnt = {k: np.zeros(NB) for k in ("all", "x", "y")}
    t0 = time.time()
    for f in range(n_frames):
        py, px, val = R.frame_samples(series[f], sm, n_y, n_x, p, up)
        N = len(val)
        i = rs.randint(0, N, M); j = rs.randint(0, N, M)
        dy = py[i] - py[j]; dx = px[i] - px[j]
        h = np.sqrt(dy * dy + dx * dx)
        sel = h < MAXLAG
        h = h[sel]; g = 0.5 * (val[i][sel] - val[j][sel]) ** 2
        b = np.clip((h / MAXLAG * NB).astype(int), 0, NB - 1)
        xish = np.abs(dx[sel]) >= np.abs(dy[sel])
        for key, mask in (("all", slice(None)), ("x", xish), ("y", ~xish)):
            bb = b[mask]; gg = g[mask]
            np.add.at(acc[key], bb, gg); np.add.at(cnt[key], bb, 1)
        print(f"  frame {f+1}/{n_frames} ({(f+1)/(time.time()-t0):.1f} fps)", end="\r")
    print()
    gamma = {k: acc[k] / np.maximum(cnt[k], 1) for k in acc}

    # ---- fit spherical to the omnidirectional variogram ----
    m = cnt["all"] > 0
    g_all = gamma["all"][m]; c_all = cen[m]
    p0 = [g_all[:3].mean(), g_all[-5:].mean(), 6.0]
    bounds = ([0, 0, 0.5], [g_all.max() * 2, g_all.max() * 4, MAXLAG])
    try:
        popt, _ = curve_fit(spherical, c_all, g_all, p0=p0, bounds=bounds, maxfev=40000)
        nugget, sill, rng = popt
        ok = True
    except Exception as e:
        print("fit failed:", e); nugget, sill, rng = p0; ok = False
    # scipy gaussian RBF phi(r)=exp(-(eps*r)^2) decorrelates (~0.05) at r~1.73/eps
    eps_sugg = 1.73 / rng
    print(f"FIT nugget={nugget:.2f} sill={sill:.2f} range={rng:.2f} "
          f"nug/sill={nugget/max(sill,1e-9):.3f} eps={eps_sugg:.3f} ok={ok}")

    np.savez("recon_out/variogram_00050.npz", cen=cen, **{f"gamma_{k}": gamma[k] for k in gamma},
             **{f"cnt_{k}": cnt[k] for k in cnt}, nugget=nugget, sill=sill, rng=rng, eps=eps_sugg)

    # ---- figure ----
    fig, ax = plt.subplots(1, 2, figsize=(13, 5))
    for k, col in (("all", "k"), ("x", "tab:blue"), ("y", "tab:red")):
        mk = cnt[k] > 0
        ax[0].plot(cen[mk], gamma[k][mk], "o-", color=col, ms=3, lw=1,
                   label=f"{k} (x=resonant dense, y=line sparse)" if k != "all" else "omnidirectional")
    hh = np.linspace(0, MAXLAG, 200)
    ax[0].plot(hh, spherical(hh, nugget, sill, rng), "g--", lw=2,
               label=f"spherical fit\nnugget={nugget:.0f} sill={sill:.0f} range={rng:.1f}px")
    ax[0].axhline(nugget, color="gray", ls=":", lw=1); ax[0].axvline(rng, color="green", ls=":", lw=1)
    ax[0].set_xlabel("lag h (output pixels)"); ax[0].set_ylabel("semivariance γ(h)")
    ax[0].set_title("Empirical variogram — acq_00050"); ax[0].legend(fontsize=8); ax[0].set_ylim(0)
    # directional ratio
    mk = (cnt["x"] > 0) & (cnt["y"] > 0)
    ax[1].plot(cen[mk], gamma["y"][mk] / np.maximum(gamma["x"][mk], 1e-9), "o-", color="purple", ms=3)
    ax[1].axhline(1.0, color="gray", ls=":")
    ax[1].set_xlabel("lag h (output pixels)"); ax[1].set_ylabel("γ_y / γ_x")
    ax[1].set_title("Anisotropy: >1 means y decorrelates faster (sparser)")
    plt.tight_layout(); plt.savefig("recon_out/variogram_00050.png", dpi=140); plt.close(fig)
    print("saved -> recon_out/variogram_00050.png, recon_out/variogram_00050.npz")


if __name__ == "__main__":
    main()

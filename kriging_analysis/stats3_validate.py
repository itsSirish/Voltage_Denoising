"""
stats3_validate.py — SWEEP 3/3: validate the CV-chosen kriging optimum on the
metric that actually matters (reading voltage), and separate structure-range from
noise-range.

(a) MEAN-IMAGE VARIOGRAM: the sweep-1 variogram was per-frame (noise-dominated,
    nugget=41%, range~1px). Here we variogram the temporal-MEAN reconstruction
    (regular grid, directional) to see the anatomy's TRUE spatial scale once
    per-frame shot noise is averaged out.

(b) TASK METRIC: reconstruct every frame with
        splat | raw(nearest) | krig_old(eps=1.0,nug=2) | krig_new(eps=1.78,nug=1)
    extract ROI dF/F traces, and report dF/F noise, temporal SNR, and (against the
    acq6/cond1 GT spikes) spike-SNR + spikes-kept %. Confirms whether the held-out
    CV winner (krig_new) also preserves spikes better than the old params / splat.

Output: recon_out/validate_params.png, printed comparison table.
"""
import argparse, multiprocessing as mp, os, pickle, tempfile, time
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import tifffile
from scipy.spatial import cKDTree
from scipy.ndimage import median_filter
from scipy.optimize import curve_fit
import recon_methods as R
import splat_and_reconstruct as S
from roi_movie import krig_frame

FR = 440.0
KNEW = dict(kernel="gaussian", nugget=1.0, epsilon=1.7757)
KOLD = dict(kernel="gaussian", nugget=2.0, epsilon=1.0)
_W = {}


def _init(in_path, in_shape, paths, out_shape, sm, n_y, n_x, p):
    oy, ox = out_shape[1], out_shape[2]
    d = dict(mm=np.memmap(in_path, dtype=np.float32, mode="r", shape=in_shape),
             sm=sm, n_y=n_y, n_x=n_x, p=p,
             q=np.column_stack([c.ravel() for c in np.mgrid[0:oy, 0:ox]]).astype(np.float64),
             shp=(oy, ox))
    for k, pth in paths.items():
        d[k] = np.memmap(pth, dtype=np.float32, mode="r+", shape=out_shape)
    _W.update(d)


def _work(idx):
    p = _W["p"]; up = p["splat_grid_upsample_factor"]
    for f in idx:
        fr = _W["mm"][f]
        _W["splat"][f] = R.recon_splat(fr, _W["sm"], _W["n_y"], _W["n_x"], p)
        py, px, val = R.frame_samples(fr, _W["sm"], _W["n_y"], _W["n_x"], p, up)
        _W["raw"][f] = R.recon_nearest(py, px, val, _W["shp"][0], _W["shp"][1],
                                       tree=cKDTree(np.column_stack([py, px])))
        _W["kold"][f] = krig_frame(py, px, val, _W["q"], _W["shp"], **{
            "kernel": KOLD["kernel"], "nugget": KOLD["nugget"], "epsilon": KOLD["epsilon"]})
        _W["knew"][f] = krig_frame(py, px, val, _W["q"], _W["shp"], **{
            "kernel": KNEW["kernel"], "nugget": KNEW["nugget"], "epsilon": KNEW["epsilon"]})
    for k in ("splat", "raw", "kold", "knew"):
        _W[k].flush()
    return len(idx)


def to_dff(tr):
    F0 = np.percentile(tr, 20, axis=1, keepdims=True); return (tr - F0) / (np.abs(F0) + 1e-3)


def grid_variogram(img, maxlag=30):
    """Directional variogram of a regular-grid image (structure, noise-averaged)."""
    out = {}
    for axis, key in ((1, "x"), (0, "y")):
        g = []
        for h in range(1, maxlag + 1):
            a = np.take(img, range(0, img.shape[axis] - h), axis=axis)
            b = np.take(img, range(h, img.shape[axis]), axis=axis)
            g.append(0.5 * np.mean((a - b) ** 2))
        out[key] = np.array(g)
    return np.arange(1, maxlag + 1), out


def spherical(h, nugget, sill, rng):
    h = np.asarray(h, float)
    return np.where(h < rng, nugget + (sill - nugget) * (1.5 * h / rng - 0.5 * (h / rng) ** 3), sill)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", type=int, default=0)
    ap.add_argument("--procs", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    args = ap.parse_args()
    os.makedirs("recon_out", exist_ok=True)
    params = S.load_params(R.PARAMS_DEFAULT); p = params["splatting"]
    drop = params["preprocessing"]["drop_lines"]
    nf = args.frames if args.frames > 0 else None
    series = S.load_ojami_tiff(R.RAW_DEFAULT, n_frames=nf, verbose=True)
    series = np.ascontiguousarray(series[:, :, drop:, :], dtype=np.float32)
    n_frames, _, n_lines, n_line = series.shape
    up = p["splat_grid_upsample_factor"]
    sm, n_y, n_x = R.build_scan_model(n_lines, n_line, p); oy, ox = n_y // up, n_x // up
    out_shape = (n_frames, oy, ox)
    roi = tifffile.imread("roistack.tif"); masks = [roi[i] > 0 for i in range(roi.shape[0])]; NR = len(masks)
    print(f"frames={n_frames} out={oy}x{ox} rois={NR} procs={args.procs}")
    print(f"  krig_new={KNEW}  krig_old={KOLD}")

    tin = tempfile.NamedTemporaryFile(suffix=".dat", delete=False); tin.close()
    paths = {k: tempfile.NamedTemporaryFile(suffix=".dat", delete=False).name
             for k in ("splat", "raw", "kold", "knew")}
    mmin = np.memmap(tin.name, dtype=np.float32, mode="w+", shape=series.shape)
    mmin[:] = series[:]; mmin.flush(); del series
    for k in paths: np.memmap(paths[k], dtype=np.float32, mode="w+", shape=out_shape).flush()
    chunks = [c for c in (list(range(i, n_frames, args.procs)) for i in range(args.procs)) if c]
    done = 0; t0 = time.time(); ctx = mp.get_context("spawn")
    with ctx.Pool(args.procs, initializer=_init,
                  initargs=(tin.name, tuple(mmin.shape), paths, out_shape, sm, n_y, n_x, p)) as pool:
        for nc in pool.imap_unordered(_work, chunks):
            done += nc; print(f"  recon {done}/{n_frames} ({done/(time.time()-t0):.1f} fps)", end="\r")
    print()
    mov = {k: np.memmap(paths[k], dtype=np.float32, mode="r", shape=out_shape)
           for k in ("splat", "raw", "kold", "knew")}
    means = {k: np.asarray(mov[k]).mean(0) for k in mov}
    raw_tr = {k: np.stack([mov[k][:, m].mean(1) for m in masks]) for k in mov}
    dff = {k: to_dff(raw_tr[k]) for k in mov}

    order = ["raw", "splat", "kold", "knew"]
    lbl = {"raw": "raw(nearest)", "splat": "splat", "kold": "krig eps1/n2 (old)", "knew": "krig eps1.78/n1 (NEW)"}

    # ---- mean-image variogram (structure range, noise-averaged) ----
    lags, gv = grid_variogram(means["knew"], maxlag=30)
    try:
        po, _ = curve_fit(spherical, lags, 0.5 * (gv["x"] + gv["y"]),
                          p0=[gv["x"][0], gv["x"][-1], 5.0],
                          bounds=([0, 0, 0.5], [gv["x"].max() * 2, gv["x"].max() * 4, 30]), maxfev=40000)
        print(f"\nMEAN-IMAGE variogram fit: nugget={po[0]:.1f} sill={po[1]:.1f} range={po[2]:.2f}px "
              f"(per-frame was range~1px) -> structure correlates over ~{po[2]:.1f}px")
    except Exception as e:
        po = None; print("mean-image fit failed:", e)

    # ---- temporal SNR + noise ----
    print(f"\n{'method':22s} {'noise(dF/F)':>12s} {'temporalSNR':>12s}")
    nstd, tsnr = {}, {}
    for k in order:
        sig = median_filter(dff[k], size=(1, 5)); noise = dff[k] - sig
        nstd[k] = noise.std(1).mean(); tsnr[k] = (sig.std(1) / (noise.std(1) + 1e-9)).mean()
        print(f"{lbl[k]:22s} {nstd[k]:12.4f} {tsnr[k]:12.2f}")

    # ---- GT spikes (acq6/cond1, confirm by corr) ----
    gt = None
    try:
        proc = pickle.load(open("processed.pkl", "rb"))
        labdff = np.asarray(proc["dff"]); spk = np.asarray(proc["spikes"])
        A, C, _, LT = labdff.shape; L = min(LT, dff["knew"].shape[1]); mine = dff["knew"][:, :L]
        best = (-1, None)
        for a in range(A):
            for c in range(C):
                lab = labdff[a, c][:, :L]
                cc = np.nanmean([np.corrcoef(mine[i], lab[i])[0, 1] for i in range(NR)])
                if cc > best[0]: best = (cc, (a, c))
        print(f"\nGT-slice match: corr {best[0]:.3f} at (acq,cond)={best[1]}")
        if best[0] > 0.45:
            a, c = best[1]; gt = spk[a, c][:, :L].astype(bool)
    except Exception as e:
        print("GT load failed:", e)

    ssnr_m = {}
    if gt is not None:
        L = gt.shape[1]
        print(f"\n{'method':22s} {'spikeAmp':>10s} {'noise(quiet)':>13s} {'spikeSNR':>9s} {'spikes_kept%':>13s}")
        base_amp = None
        for k in order:
            d = dff[k][:, :L]; a_roi, nq_roi = [], []
            for i in range(NR):
                s_i = gt[i]
                if s_i.sum() < 2: continue
                base = np.median(d[i, ~s_i]); a_roi.append(d[i, s_i].mean() - base); nq_roi.append(d[i, ~s_i].std())
            amp = np.array(a_roi); nq = np.array(nq_roi); ssnr = (amp / (nq + 1e-9)).mean()
            ssnr_m[k] = ssnr
            if base_amp is None: base_amp = amp.mean()
            print(f"{lbl[k]:22s} {amp.mean():10.4f} {nq.mean():13.4f} {ssnr:9.2f} {100*amp.mean()/(base_amp+1e-9):13.1f}")

    # ---- figure ----
    fig, ax = plt.subplots(1, 3, figsize=(16, 4.4))
    ax[0].plot(lags, gv["x"], "o-", color="tab:blue", ms=3, label="x (resonant)")
    ax[0].plot(lags, gv["y"], "o-", color="tab:red", ms=3, label="y (line)")
    if po is not None:
        hh = np.linspace(0, 30, 200); ax[0].plot(hh, spherical(hh, *po), "g--", lw=2,
            label=f"fit range={po[2]:.1f}px")
    ax[0].set_xlabel("lag (px)"); ax[0].set_ylabel("γ(h)"); ax[0].legend(fontsize=8)
    ax[0].set_title("Mean-image variogram (structure, noise-averaged)")
    cols = ["tab:gray", "tab:blue", "tab:orange", "tab:green"]
    ax[1].bar([lbl[k] for k in order], [tsnr[k] for k in order], color=cols)
    ax[1].set_title("temporal SNR (higher=better)"); ax[1].tick_params(axis="x", rotation=20, labelsize=7)
    if ssnr_m:
        ax[2].bar([lbl[k] for k in order], [ssnr_m[k] for k in order], color=cols)
        ax[2].set_title("spike SNR (higher=better)"); ax[2].tick_params(axis="x", rotation=20, labelsize=7)
    plt.tight_layout(); plt.savefig("recon_out/validate_params.png", dpi=140); plt.close(fig)
    print("\nsaved -> recon_out/validate_params.png")
    for t in [tin.name, *paths.values()]: S._safe_unlink(t)


if __name__ == "__main__":
    main()

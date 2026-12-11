"""
sweep4_neighbors.py — SWEEP 4/4: does a TIGHTER kriging footprint recover the
spike amplitude that kNN=24 averaging dilutes?

Sweep 3 found kriging gives the cleanest baseline but loses to splat on spike-SNR
(3.6 vs 3.96) because the 24-nearest-neighbour average spreads a spike's signal
into the surrounding background, shrinking the ROI-mean amplitude. `neighbors` is
the one spatial knob we never swept. Smaller footprint -> less cross-edge
averaging -> spike amplitude preserved (toward splat), at the cost of a slightly
noisier baseline. This finds the trade-off curve.

Reconstructs all frames at kriging eps=1.78 / nugget=1 for neighbors in {6,8,12,24}
(one shared dedup per frame), plus splat + raw(nearest) benchmarks, then reports
dF/F noise, temporal SNR, spike-SNR, spike amplitude, spikes-kept % against the
acq6/cond1 GT spikes. Benchmark to beat: splat spike-SNR = 3.96.

Output: recon_out/sweep4_neighbors.png, printed table.
"""
import argparse, multiprocessing as mp, os, pickle, tempfile, time
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import tifffile
from scipy.spatial import cKDTree
from scipy.ndimage import median_filter
from scipy.interpolate import RBFInterpolator
import recon_methods as R
import splat_and_reconstruct as S

FR = 440.0
EPS, NUG = 1.7757, 1.0
KNN = [6, 8, 12, 24]
KKEYS = [f"k{n}" for n in KNN]
ORDER = ["raw", "splat"] + KKEYS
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


def _dedup(py, px, val):
    pts = np.column_stack([py, px])
    _, inv = np.unique(np.round(pts, 3), axis=0, return_inverse=True)
    n = int(inv.max()) + 1
    cnt = np.bincount(inv, minlength=n)
    upts = np.column_stack([np.bincount(inv, weights=pts[:, 0], minlength=n) / cnt,
                            np.bincount(inv, weights=pts[:, 1], minlength=n) / cnt])
    uval = np.bincount(inv, weights=val, minlength=n) / cnt
    return upts, uval


def _work(idx):
    p = _W["p"]; up = p["splat_grid_upsample_factor"]; q = _W["q"]; shp = _W["shp"]
    for f in idx:
        fr = _W["mm"][f]
        _W["splat"][f] = R.recon_splat(fr, _W["sm"], _W["n_y"], _W["n_x"], p)
        py, px, val = R.frame_samples(fr, _W["sm"], _W["n_y"], _W["n_x"], p, up)
        _W["raw"][f] = R.recon_nearest(py, px, val, shp[0], shp[1],
                                       tree=cKDTree(np.column_stack([py, px])))
        upts, uval = _dedup(py, px, val)   # shared across all neighbour values
        for n in KNN:
            kw = dict(neighbors=min(n, len(uval)), kernel="gaussian", epsilon=EPS)
            try:
                out = RBFInterpolator(upts, uval, smoothing=NUG, **kw)(q).reshape(shp)
            except np.linalg.LinAlgError:
                out = R.recon_idw(upts[:, 0], upts[:, 1], uval, shp[0], shp[1])
            _W[f"k{n}"][f] = out.astype(np.float32)
    for k in ORDER:
        _W[k].flush()
    return len(idx)


def to_dff(tr):
    F0 = np.percentile(tr, 20, axis=1, keepdims=True); return (tr - F0) / (np.abs(F0) + 1e-3)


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
    print(f"frames={n_frames} out={oy}x{ox} rois={NR} procs={args.procs}  eps={EPS} nug={NUG} kNN={KNN}")

    tin = tempfile.NamedTemporaryFile(suffix=".dat", delete=False); tin.close()
    paths = {k: tempfile.NamedTemporaryFile(suffix=".dat", delete=False).name for k in ORDER}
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
    mov = {k: np.memmap(paths[k], dtype=np.float32, mode="r", shape=out_shape) for k in ORDER}
    dff = {k: to_dff(np.stack([mov[k][:, m].mean(1) for m in masks])) for k in ORDER}

    lbl = {"raw": "raw(nearest)", "splat": "splat", **{f"k{n}": f"krig kNN={n}" for n in KNN}}
    print(f"\n{'method':16s} {'noise(dF/F)':>12s} {'temporalSNR':>12s}")
    nstd, tsnr = {}, {}
    for k in ORDER:
        sig = median_filter(dff[k], size=(1, 5)); noise = dff[k] - sig
        nstd[k] = noise.std(1).mean(); tsnr[k] = (sig.std(1) / (noise.std(1) + 1e-9)).mean()
        print(f"{lbl[k]:16s} {nstd[k]:12.4f} {tsnr[k]:12.2f}")

    gt = None
    try:
        proc = pickle.load(open("processed.pkl", "rb"))
        labdff = np.asarray(proc["dff"]); spk = np.asarray(proc["spikes"])
        A, C, _, LT = labdff.shape; L = min(LT, dff["k24"].shape[1]); mine = dff["k24"][:, :L]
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

    ssnr_m, amp_m = {}, {}
    if gt is not None:
        L = gt.shape[1]
        print(f"\n{'method':16s} {'spikeAmp':>10s} {'noise(quiet)':>13s} {'spikeSNR':>9s} {'spikes_kept%':>13s}")
        base_amp = None
        for k in ORDER:
            d = dff[k][:, :L]; a_roi, nq_roi = [], []
            for i in range(NR):
                s_i = gt[i]
                if s_i.sum() < 2: continue
                base = np.median(d[i, ~s_i]); a_roi.append(d[i, s_i].mean() - base); nq_roi.append(d[i, ~s_i].std())
            amp = np.array(a_roi); nq = np.array(nq_roi); ssnr = (amp / (nq + 1e-9)).mean()
            ssnr_m[k] = ssnr; amp_m[k] = amp.mean()
            if base_amp is None: base_amp = amp.mean()
            star = "  <-- beats splat" if (k.startswith("k") and ssnr >= ssnr_m.get("splat", 1e9)) else ""
            print(f"{lbl[k]:16s} {amp.mean():10.4f} {nq.mean():13.4f} {ssnr:9.2f} "
                  f"{100*amp.mean()/(base_amp+1e-9):13.1f}{star}")
        print(f"\nbenchmark: splat spikeSNR={ssnr_m.get('splat', float('nan')):.2f}")

    np.savez("recon_out/sweep4_neighbors.npz", knn=KNN,
             noise=[nstd[k] for k in ORDER], ssnr=[ssnr_m.get(k, np.nan) for k in ORDER],
             amp=[amp_m.get(k, np.nan) for k in ORDER], order=ORDER)

    fig, ax = plt.subplots(1, 3, figsize=(16, 4.4))
    ax[0].plot(KNN, [ssnr_m[f"k{n}"] for n in KNN], "o-", color="tab:green", ms=6, label="kriging")
    if "splat" in ssnr_m: ax[0].axhline(ssnr_m["splat"], color="tab:blue", ls="--", label="splat")
    if "raw" in ssnr_m: ax[0].axhline(ssnr_m["raw"], color="gray", ls=":", label="raw")
    ax[0].set_xlabel("neighbors (kNN footprint)"); ax[0].set_ylabel("spike SNR"); ax[0].legend(fontsize=8)
    ax[0].set_title("spike-SNR vs footprint (smaller=sharper spikes)")
    ax[1].plot(KNN, [amp_m[f"k{n}"] for n in KNN], "o-", color="tab:green", ms=6, label="kriging")
    if "splat" in amp_m: ax[1].axhline(amp_m["splat"], color="tab:blue", ls="--", label="splat")
    ax[1].set_xlabel("neighbors"); ax[1].set_ylabel("spike amplitude (dF/F)"); ax[1].legend(fontsize=8)
    ax[1].set_title("spike amplitude vs footprint")
    ax[2].plot(KNN, [nstd[f"k{n}"] for n in KNN], "o-", color="tab:red", ms=6, label="kriging")
    if "splat" in nstd: ax[2].axhline(nstd["splat"], color="tab:blue", ls="--", label="splat")
    ax[2].set_xlabel("neighbors"); ax[2].set_ylabel("dF/F noise"); ax[2].legend(fontsize=8)
    ax[2].set_title("baseline noise vs footprint (the trade-off cost)")
    plt.tight_layout(); plt.savefig("recon_out/sweep4_neighbors.png", dpi=140); plt.close(fig)
    print("\nsaved -> recon_out/sweep4_neighbors.png")
    for t in [tin.name, *paths.values()]: S._safe_unlink(t)


if __name__ == "__main__":
    main()

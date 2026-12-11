"""Per-method stats: temporal SNR + noise + (if GT spikes can be aligned) spikes-kept %.
Recons all frames (splat/kriging-g2/raw=nearest), extracts ROI dF/F traces, tries to
identify acq_00050's (acq,cond) slice in processed.pkl by trace correlation, then
computes metrics. Also renders the mean-of-all-frames panel.
"""
import multiprocessing as mp, os, pickle, tempfile, time
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import numpy as np, tifffile
from scipy.spatial import cKDTree
from scipy.ndimage import median_filter
import recon_methods as R, splat_and_reconstruct as S
from roi_movie import krig_frame
FR = 440.0
_W = {}
def _init(in_path, in_shape, p_raw, p_sp, p_kr, out_shape, sm, n_y, n_x, p):
    oy, ox = out_shape[1], out_shape[2]
    _W.update(dict(mm=np.memmap(in_path, dtype=np.float32, mode="r", shape=in_shape),
        raw=np.memmap(p_raw, dtype=np.float32, mode="r+", shape=out_shape),
        sp=np.memmap(p_sp, dtype=np.float32, mode="r+", shape=out_shape),
        kr=np.memmap(p_kr, dtype=np.float32, mode="r+", shape=out_shape),
        sm=sm, n_y=n_y, n_x=n_x, p=p,
        q=np.column_stack([c.ravel() for c in np.mgrid[0:oy, 0:ox]]).astype(np.float64), shp=(oy, ox)))
def _work(idx):
    p = _W["p"]; up = p["splat_grid_upsample_factor"]
    for f in idx:
        fr = _W["mm"][f]
        _W["sp"][f] = R.recon_splat(fr, _W["sm"], _W["n_y"], _W["n_x"], p)
        py, px, val = R.frame_samples(fr, _W["sm"], _W["n_y"], _W["n_x"], p, up)
        _W["raw"][f] = R.recon_nearest(py, px, val, _W["shp"][0], _W["shp"][1], tree=cKDTree(np.column_stack([py, px])))
        _W["kr"][f] = krig_frame(py, px, val, _W["q"], _W["shp"], "gaussian", 2.0, 1.0)
    _W["raw"].flush(); _W["sp"].flush(); _W["kr"].flush(); return len(idx)

def to_dff(tr):                                   # (nroi,T) raw-mean -> dF/F
    F0 = np.percentile(tr, 20, axis=1, keepdims=True); return (tr - F0) / (np.abs(F0) + 1e-3)

def main():
    procs = max(1, (os.cpu_count() or 2) - 2)
    params = S.load_params(R.PARAMS_DEFAULT); p = params["splatting"]; drop = params["preprocessing"]["drop_lines"]
    series = S.load_ojami_tiff(R.RAW_DEFAULT, n_frames=None, verbose=True)
    series = np.ascontiguousarray(series[:, :, drop:, :], dtype=np.float32)
    n_frames, _, n_lines, n_line = series.shape; up = p["splat_grid_upsample_factor"]
    sm, n_y, n_x = R.build_scan_model(n_lines, n_line, p); oy, ox = n_y // up, n_x // up
    out_shape = (n_frames, oy, ox)
    roi = tifffile.imread("roistack.tif"); masks = [roi[i] > 0 for i in range(roi.shape[0])]; NR = len(masks)
    tin = tempfile.NamedTemporaryFile(suffix=".dat", delete=False); tin.close()
    paths = {k: tempfile.NamedTemporaryFile(suffix=".dat", delete=False).name for k in ("raw", "sp", "kr")}
    mmin = np.memmap(tin.name, dtype=np.float32, mode="w+", shape=series.shape); mmin[:] = series[:]; mmin.flush(); del series
    for k in paths: np.memmap(paths[k], dtype=np.float32, mode="w+", shape=out_shape).flush()
    chunks = [c for c in (list(range(i, n_frames, procs)) for i in range(procs)) if c]
    done = 0; t0 = time.time(); ctx = mp.get_context("spawn")
    with ctx.Pool(procs, initializer=_init, initargs=(tin.name, tuple(mmin.shape), paths["raw"], paths["sp"], paths["kr"], out_shape, sm, n_y, n_x, p)) as pool:
        for nc in pool.imap_unordered(_work, chunks):
            done += nc; print(f"  recon {done}/{n_frames} ({done/(time.time()-t0):.1f} fps)", end="\r")
    print()
    mov = {"raw": np.memmap(paths["raw"], dtype=np.float32, mode="r", shape=out_shape),
           "splat": np.memmap(paths["sp"], dtype=np.float32, mode="r", shape=out_shape),
           "kriging": np.memmap(paths["kr"], dtype=np.float32, mode="r", shape=out_shape)}
    raw_tr = {k: np.stack([mov[k][:, m].mean(1) for m in masks]) for k in mov}     # (NR,T) raw-mean
    dff = {k: to_dff(raw_tr[k]) for k in mov}
    means = {k: np.asarray(mov[k]).mean(0) for k in mov}

    # ---- temporal SNR + noise (no GT needed) ----
    print(f"\n{'method':10s} {'noise(dF/F)':>12s} {'temporalSNR':>12s}")
    nstd = {}; tsnr = {}
    for k in ("raw", "splat", "kriging"):
        sig = median_filter(dff[k], size=(1, 5)); noise = dff[k] - sig
        nstd[k] = noise.std(1); tsnr[k] = sig.std(1) / (noise.std(1) + 1e-9)
        print(f"{k:10s} {nstd[k].mean():12.4f} {tsnr[k].mean():12.2f}")

    # ---- try to identify acq_00050 slice for GT spikes ----
    gt = None
    try:
        proc = pickle.load(open("processed.pkl", "rb")); labdff = np.asarray(proc["dff"]); spk = np.asarray(proc["spikes"])
        A, C, _, LT = labdff.shape; L = min(LT, dff["kriging"].shape[1]); mine = dff["kriging"][:, :L]
        best = (-1, None)
        for a in range(A):
            for c in range(C):
                lab = labdff[a, c][:, :L]
                cc = np.nanmean([np.corrcoef(mine[i], lab[i])[0, 1] for i in range(NR)])
                if cc > best[0]: best = (cc, (a, c))
        print(f"\nGT-slice trace match: best corr {best[0]:.3f} at (acq,cond)={best[1]}")
        if best[0] > 0.45:
            a, c = best[1]; gt = spk[a, c][:, :L].astype(bool)   # (NR, L)
            print(f"  -> using GT spikes from (acq{a},cond{c}); {int(gt.sum())} spikes")
        else:
            print("  -> match too weak; skipping GT spikes-kept (report SNR only)")
    except Exception as e:
        print("GT load failed:", e)

    # ---- spikes-kept % + spike SNR (if GT) ----
    if gt is not None:
        L = gt.shape[1]
        print(f"\n{'method':10s} {'spikeAmp(dF/F)':>14s} {'noise(quiet)':>13s} {'spikeSNR':>9s} {'spikes_kept%':>13s}")
        amp = {}
        for k in ("raw", "splat", "kriging"):
            d = dff[k][:, :L]
            a_roi, nq_roi = [], []
            for i in range(NR):
                sp_i = gt[i]
                if sp_i.sum() < 2: continue
                base = np.median(d[i, ~sp_i])
                a_roi.append(d[i, sp_i].mean() - base); nq_roi.append(d[i, ~sp_i].std())
            amp[k] = np.array(a_roi); nq = np.array(nq_roi)
            ssnr = amp[k] / (nq + 1e-9)
            print(f"{k:10s} {amp[k].mean():14.4f} {nq.mean():13.4f} {ssnr.mean():9.2f}", end="")
            print(f" {100*amp[k].mean()/(amp['raw'].mean()+1e-9):13.1f}")

    # ---- figures: mean panel + SNR bars ----
    fig, ax = plt.subplots(1, 3, figsize=(13, 3.6))
    for j, k in enumerate(("raw", "splat", "kriging")):
        m = means[k]; vmin, vmax = np.percentile(m[m > 0], [35, 99.5])
        ax[j].imshow(m, cmap="gray", vmin=vmin, vmax=vmax); ax[j].set_xticks([]); ax[j].set_yticks([])
        ax[j].set_title(f"{k} — mean of {n_frames} frames", fontsize=10)
    fig.suptitle("Mean image (all frames)", fontsize=12); plt.tight_layout()
    plt.savefig("recon_out/means_panel_3.png", dpi=130); plt.close(fig)

    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    ks = ["raw", "splat", "kriging"]; col = ["tab:red", "tab:blue", "tab:green"]
    ax[0].bar(ks, [nstd[k].mean() for k in ks], color=col); ax[0].set_title("dF/F noise (lower=better)"); ax[0].set_ylabel("noise std")
    ax[1].bar(ks, [tsnr[k].mean() for k in ks], color=col); ax[1].set_title("temporal SNR (higher=better)")
    plt.tight_layout(); plt.savefig("recon_out/stats_bars.png", dpi=130); plt.close(fig)
    print("\nsaved -> recon_out/means_panel_3.png, recon_out/stats_bars.png")
    for t in [tin.name, *paths.values()]: S._safe_unlink(t)

if __name__ == "__main__":
    main()

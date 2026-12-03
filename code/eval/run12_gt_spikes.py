"""run12_gt_spikes.py — build a defensible spike set for run12, which has NO ground truth.

The user's point is right: run12 has clearly distinct spikes, so we can detect them and use
them as the scoring anchor. The thing that makes that defensible rather than circular is
CALIBRATING THE FALSE-POSITIVE RATE, because a plain sigma threshold on a noisy trace cannot
distinguish "kept a real spike" from "kept a noise excursion" — and this project has already
been burned once by exactly that (a matched-filter add-back scored 88% detect while
fabricating ~140 spike-shaped events in each of three SILENT cells).

Three filters, in increasing order of strength:

  1. AMPLITUDE   trace peak >= K sigma above a rolling-median baseline (sigma from the MAD of
                 the temporal first difference, which is immune to the spikes themselves).
  2. COHERENCE   a real depolarisation brightens the WHOLE cell footprint at once; shot noise
                 does not. At each candidate frame we measure, over the ROI's pixels, the
                 fraction deviating positively and the correlation between the per-pixel
                 deviation and the cell's own brightness profile.
  3. REFRACTORY  spikes closer than the absolute refractory period (~1-2 ms) are physically
                 impossible, so sub-refractory pairs are merged. NB: a 4-frame (9.1 ms)
                 doublet is comfortably legal and is deliberately NOT suppressed.

The null model for filter 2 is the important part. We shift each pixel's time series by an
independent random amount inside the ROI. That leaves every pixel's noise distribution exactly
as it was but destroys the frame-wise spatial coherence a real spike has. Running the identical
detector on that surrogate gives the empirical false-positive rate at every threshold, so the
operating point is chosen from measured FP rather than from taste.

Outputs (per acq):
  <outdir>/run12_<acq>_spikes.npz     spikes (R,F) bool  + per-event stats + the chosen config
  <outdir>/run12_<acq>_gt_report.json human-readable calibration report
  <outdir>/run12_<acq>_gt_calib.png   FP-vs-threshold curves and the per-ROI event raster

Usage:
  python run12_gt_spikes.py --acq 00017 \
      --movie data/training_inputs/data_run12_yfloor/recon_00017_adaptive_yfloor.tif \
      --roistack data/raw_runs/run12/roistack.tif \
      --outdir figs/run12_gt
"""
import argparse, json, os
import numpy as np
import tifffile

# ---------------------------------------------------------------- trace extraction


def roi_and_bg_masks(roistack, bg_inner=2, bg_outer=6):
    """(R,H,W) label/probability stack -> boolean ROI masks + annulus background masks.

    run12 has no extracted.pkl (that is old-FOV only), so unlike spike_snr_eval.roi_traces we
    synthesise the background as a dilated annulus around each ROI, excluding every other ROI
    so a neighbouring cell's spikes cannot leak into another cell's baseline.
    """
    from scipy.ndimage import binary_dilation

    roi = np.asarray(roistack) > 0
    if roi.ndim != 3:
        raise ValueError(f"roistack must be (R,H,W), got {roi.shape}")
    any_roi = roi.any(0)
    bgs = []
    for r in range(roi.shape[0]):
        inner = binary_dilation(roi[r], iterations=bg_inner)
        outer = binary_dilation(roi[r], iterations=bg_outer)
        bgs.append(outer & ~inner & ~any_roi)          # annulus, minus ALL cells
    return roi, np.stack(bgs)


def roi_traces(mov, roi, bg):
    """ROI-mean minus background-mean per ROI -> (R,F). Mirrors spike_snr_eval.roi_traces."""
    T = mov.shape[0]
    R = roi.shape[0]
    Mr = roi.reshape(R, -1).astype(np.float32)
    Mr /= np.maximum(Mr.sum(1, keepdims=True), 1)
    Wb = bg.reshape(R, -1).astype(np.float32)
    Wb /= np.maximum(Wb.sum(1, keepdims=True), 1)
    flat = mov.reshape(T, -1)
    return (Mr @ flat.T) - (Wb @ flat.T)


def roll_med(x, win=51):
    h = win // 2
    pad = np.pad(x, (h, h), mode="edge")
    # vectorised rolling median via stride tricks (the reference loop is O(F*win log win))
    from numpy.lib.stride_tricks import sliding_window_view
    return np.median(sliding_window_view(pad, win), axis=-1)


def band(tr, win=51):
    return np.stack([tr[r] - roll_med(tr[r], win) for r in range(tr.shape[0])])


def diff_sigma(x):
    """Noise sigma from the MAD of the temporal first difference.

    Using the first difference matters: a plain MAD of the trace is inflated by the spikes we
    are trying to find, which would silently raise the threshold on the most active cells.
    """
    d = np.diff(x)
    return float(np.median(np.abs(d - np.median(d))) * 1.4826 / np.sqrt(2))


# ---------------------------------------------------------------- coherence test


def local_baseline(px, t, half=25, guard=3):
    """Per-pixel baseline near frame t, excluding +/-guard frames around t itself."""
    lo, hi = max(0, t - half), min(px.shape[0], t + half + 1)
    seg = px[lo:hi]
    keep = np.ones(seg.shape[0], bool)
    g0, g1 = max(0, t - guard - lo), min(seg.shape[0], t + guard + 1 - lo)
    keep[g0:g1] = False
    return np.median(seg[keep], axis=0) if keep.any() else np.median(seg, axis=0)


def coherence_at(px, profile, t, half=25, guard=3):
    """Spatial coherence of the deviation at frame t over one ROI's pixels.

    px      (F,P) the ROI's pixel time series
    profile (P,)  the cell's time-averaged brightness profile
    Returns (frac_pos, corr): fraction of pixels deviating positively, and the correlation
    between the deviation pattern and the cell's own brightness profile. Independent noise
    gives frac_pos ~ 0.5 and corr ~ 0; a real depolarisation gives both high.
    """
    dev = px[t] - local_baseline(px, t, half, guard)
    frac_pos = float((dev > 0).mean())
    ds, ps = dev.std(), profile.std()
    corr = 0.0 if ds < 1e-9 or ps < 1e-9 else float(
        np.corrcoef(dev, profile)[0, 1])
    return frac_pos, corr


def shift_surrogate(px, rng):
    """Independently circular-shift each pixel's time series.

    Preserves every pixel's marginal noise distribution and its temporal autocorrelation, but
    destroys the frame-wise spatial coherence that distinguishes a real spike. This is the
    null the coherence threshold is calibrated against.
    """
    F, P = px.shape
    shifts = rng.integers(0, F, size=P)
    idx = (np.arange(F)[:, None] + shifts[None, :]) % F
    return np.take_along_axis(px, idx, axis=0)


# ---------------------------------------------------------------- detection


def candidates(b, sigma, k, refractory):
    """Peak frames in one detrended trace at >= k*sigma, merged within the refractory period."""
    from scipy.signal import find_peaks
    pk, _ = find_peaks(b, height=k * sigma, distance=max(1, refractory))
    return pk


def detect_roi(px, b, profile, sigma, k, min_frac, min_corr, refractory, half, guard):
    """Full three-filter detector for one ROI. Returns (kept_frames, per-event stats)."""
    stats = []
    kept = []
    for t in candidates(b, sigma, k, refractory):
        fp, cr = coherence_at(px, profile, t, half, guard)
        rec = dict(frame=int(t), amp_sigma=float(b[t] / (sigma + 1e-9)),
                   frac_pos=fp, corr=cr)
        rec["passed"] = bool(fp >= min_frac and cr >= min_corr)
        stats.append(rec)
        if rec["passed"]:
            kept.append(int(t))
    return np.array(kept, int), stats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--acq", default="00017")
    ap.add_argument("--movie", required=True)
    ap.add_argument("--roistack", required=True)
    ap.add_argument("--outdir", default="figs/run12_gt")
    ap.add_argument("--k", type=float, default=5.0, help="amplitude threshold in sigma")
    ap.add_argument("--k_scan", default="3.5,4.0,4.5,5.0,5.5,6.0,7.0",
                    help="thresholds to calibrate FP over")
    ap.add_argument("--min_frac", type=float, default=0.70,
                    help="floor for the fraction of footprint pixels deviating positively; the "
                         "ACTUAL threshold is max(this, per-ROI null p99 + margin)")
    ap.add_argument("--min_corr", type=float, default=0.0,
                    help="min corr(deviation, brightness profile). Default 0 = OFF. Measured on "
                         "run12/00017 the null p99 for corr (0.204) sits ABOVE the value real "
                         "spikes reach (0.14-0.30), so corr does not separate signal from noise "
                         "here and gating on it rejects true spikes -- frame 1651, a 9.6-sigma "
                         "event brightening 84% of the footprint, failed at corr 0.149. "
                         "frac_pos is the discriminator that works: null 0.50 +/- p99 0.61 vs "
                         "0.79-0.89 at real events.")
    ap.add_argument("--null_frames", type=int, default=400,
                    help="random frames per ROI used to calibrate the frac_pos null")
    ap.add_argument("--null_margin", type=float, default=0.05,
                    help="margin above the null p99 for the per-ROI frac_pos threshold")
    ap.add_argument("--refractory", type=int, default=2,
                    help="frames; 2 @440Hz = 4.5ms. A 4-frame doublet is NOT suppressed.")
    ap.add_argument("--detrend_win", type=int, default=51)
    ap.add_argument("--base_half", type=int, default=25)
    ap.add_argument("--guard", type=int, default=3)
    ap.add_argument("--n_surrogate", type=int, default=3)
    ap.add_argument("--seed", type=int, default=0)
    opt = ap.parse_args()

    os.makedirs(opt.outdir, exist_ok=True)
    rng = np.random.default_rng(opt.seed)

    print(f"[gt] loading {opt.movie}", flush=True)
    mov = tifffile.imread(opt.movie).astype(np.float32)
    roistack = tifffile.imread(opt.roistack)
    print(f"[gt] movie {mov.shape}  roistack {roistack.shape}", flush=True)

    roi, bg = roi_and_bg_masks(roistack)
    R, F = roi.shape[0], mov.shape[0]
    tr = roi_traces(mov, roi, bg)
    b = band(tr, opt.detrend_win)
    sigmas = np.array([diff_sigma(b[r]) for r in range(R)])
    print(f"[gt] {R} ROIs x {F} frames; sigma range "
          f"[{sigmas.min():.3f},{sigmas.max():.3f}]", flush=True)

    flat = mov.reshape(F, -1)
    ks = [float(x) for x in opt.k_scan.split(",")]
    scan = {f"{k:g}": dict(real=0, surrogate=0.0) for k in ks}
    per_roi, all_stats = {}, {}
    spikes = np.zeros((R, F), bool)

    frac_thr = np.zeros(R)
    for r in range(R):
        idx = np.flatnonzero(roi[r].ravel())
        px = flat[:, idx]                                  # (F,P)
        profile = px.mean(0)

        # Calibrate the coherence threshold against this ROI's OWN null: sample random frames
        # (overwhelmingly spike-free, since events are sparse) and take the p99 of frac_pos.
        # Setting the cut from measured noise rather than from a guessed constant is what keeps
        # a 9.6-sigma real spike from being discarded for missing a hand-picked cutoff.
        nf = rng.integers(opt.base_half + 1, F - opt.base_half - 1, size=opt.null_frames)
        null_frac = np.array([coherence_at(px, profile, int(t), opt.base_half, opt.guard)[0]
                              for t in nf])
        frac_thr[r] = max(opt.min_frac, float(np.percentile(null_frac, 99)) + opt.null_margin)

        # amplitude+coherence at the OPERATING point
        kept, stats = detect_roi(px, b[r], profile, sigmas[r], opt.k,
                                 frac_thr[r], opt.min_corr, opt.refractory,
                                 opt.base_half, opt.guard)
        spikes[r, kept] = True
        per_roi[str(r)] = dict(n_candidates=len(stats), n_kept=int(kept.size),
                               sigma=float(sigmas[r]), frac_thr=float(frac_thr[r]),
                               null_frac_p99=float(np.percentile(null_frac, 99)),
                               frames=kept.tolist(), events=stats)
        all_stats[str(r)] = stats

        # FP calibration: identical detector on shift surrogates, swept over k
        for k in ks:
            kk, _ = detect_roi(px, b[r], profile, sigmas[r], k, frac_thr[r],
                               opt.min_corr, opt.refractory, opt.base_half, opt.guard)
            scan[f"{k:g}"]["real"] += int(kk.size)
        for _ in range(opt.n_surrogate):
            sp = shift_surrogate(px, rng)
            sb = sp.mean(1) - roll_med(sp.mean(1), opt.detrend_win)
            ssig = diff_sigma(sb)
            sprof = sp.mean(0)
            for k in ks:
                kk, _ = detect_roi(sp, sb, sprof, ssig, k, frac_thr[r],
                                   opt.min_corr, opt.refractory, opt.base_half, opt.guard)
                scan[f"{k:g}"]["surrogate"] += kk.size / opt.n_surrogate
        print(f"[gt] ROI {r:2d}: {len(stats):4d} candidates -> {kept.size:3d} kept "
              f"(sigma {sigmas[r]:.3f})", flush=True)

    for k, v in scan.items():
        v["fp_rate"] = float(v["surrogate"] / max(v["real"], 1))

    silent = [int(r) for r in range(R) if per_roi[str(r)]["n_kept"] == 0]

    # doublets: consecutive kept spikes <= 6 frames apart (the regime k=4 context merges)
    doublets = []
    for r in range(R):
        f = np.flatnonzero(spikes[r])
        for a, c in zip(f[:-1], f[1:]):
            if c - a <= 6:
                doublets.append(dict(roi=int(r), t0=int(a), t1=int(c), sep=int(c - a),
                                     sep_ms=float((c - a) * 1000.0 / 440.0)))

    report = dict(
        acq=opt.acq, movie=opt.movie, n_rois=int(R), n_frames=int(F),
        config={k: getattr(opt, k) for k in
                ("k", "min_frac", "min_corr", "refractory", "detrend_win",
                 "base_half", "guard", "n_surrogate")},
        n_spikes=int(spikes.sum()), per_roi=per_roi, silent_rois=silent,
        fp_calibration=scan, doublets=doublets, n_doublets=len(doublets),
        sigma_per_roi=sigmas.tolist(), frac_thr_per_roi=frac_thr.tolist(),
    )
    rp = f"{opt.outdir}/run12_{opt.acq}_gt_report.json"
    json.dump(report, open(rp, "w"), indent=2)

    npz = f"{opt.outdir}/run12_{opt.acq}_spikes.npz"
    np.savez_compressed(npz, spikes=spikes, sigmas=sigmas, traces=tr, band=b,
                        config=json.dumps(report["config"]))

    print(f"\n[gt] {int(spikes.sum())} spikes across {R} ROIs "
          f"({len(silent)} silent: {silent})")
    print(f"[gt] {len(doublets)} pairs <=6 frames apart (the merge-prone regime)")
    print("[gt] FP calibration (surrogate detections / real detections):")
    for k in ks:
        v = scan[f"{k:g}"]
        print(f"       k={k:<4g} real={v['real']:5d}  surrogate={v['surrogate']:8.1f}"
              f"  FP={100*v['fp_rate']:6.2f}%")
    print(f"[gt] wrote {npz}\n[gt] wrote {rp}")

    # ---- calibration figure
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(1, 3, figsize=(16, 4.2))
        rr = [scan[f"{k:g}"]["real"] for k in ks]
        ss = [scan[f"{k:g}"]["surrogate"] for k in ks]
        ax[0].plot(ks, rr, "o-", label="real")
        ax[0].plot(ks, ss, "s--", label="shift surrogate (null)")
        ax[0].axvline(opt.k, color="k", ls=":", label=f"operating k={opt.k:g}")
        ax[0].set_xlabel("threshold (sigma)"); ax[0].set_ylabel("detections")
        ax[0].set_yscale("symlog"); ax[0].legend(); ax[0].set_title("detections vs threshold")
        ax[1].plot(ks, [100 * scan[f"{k:g}"]["fp_rate"] for k in ks], "o-", color="crimson")
        ax[1].axvline(opt.k, color="k", ls=":")
        ax[1].set_xlabel("threshold (sigma)"); ax[1].set_ylabel("false-positive rate (%)")
        ax[1].set_title("calibrated FP rate")
        for r in range(R):
            f = np.flatnonzero(spikes[r])
            ax[2].plot(f, np.full(f.size, r), "|", ms=6)
        ax[2].set_xlabel("frame"); ax[2].set_ylabel("ROI")
        ax[2].set_title(f"{int(spikes.sum())} spikes, {len(doublets)} doublets <=6 frames")
        fig.suptitle(f"run12 acq{opt.acq} spike set — amplitude + spatial coherence + refractory")
        fig.tight_layout()
        fp = f"{opt.outdir}/run12_{opt.acq}_gt_calib.png"
        fig.savefig(fp, dpi=130)
        print(f"[gt] wrote {fp}")
    except Exception as e:
        print(f"[gt] figure skipped: {e}")


if __name__ == "__main__":
    main()

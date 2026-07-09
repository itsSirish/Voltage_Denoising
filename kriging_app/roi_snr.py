"""roi_snr.py — ROI waveform + interactive spike/SNR scoring for the GUI's
"Spikes & SNR" tab.

Two data sources feed the SAME waveform+threshold panel:
  (A) a PRECOMPUTED recon stack (data/recon_00050_<method>.tif) -> instant, all ROIs,
      and its spike-SNR matches our offline analysis exactly.
  (B) a window reconstructed LIVE from the raw with tuned params, at ROI pixels only
      (fast enough because we skip the ~57k full grid) -> shows what a param does.

SNR is scored the same way as spike_snr_eval.py (the offline tool) so the numbers agree:
  band   = ROI trace (ROI-mean - bg-mean) minus its rolling median (removes slow drift)
  sigma  = MAD(band) * 1.4826  -> robust noise floor (spikes are sparse, MAD ignores them)
  spikes = local maxima of band above  thr_sigma * sigma  (thr_sigma = the slider)
  amp    = median height of those peaks
  SNR    = amp / sigma          (absolute; what the slider changes is which peaks count)
This file is cluster-side (needs extracted.pkl + recon tifs); the GUI imports it inside a
try/except so the portable desktop build still runs without it.
"""
import os, pickle
import numpy as np
import tifffile


def load_rois(extracted_pkl):
    """(roi_masks (R,H,W) bool, bg_masks (R,H,W) float weights) from extracted.pkl."""
    e = pickle.load(open(extracted_pkl, "rb"))
    return (e["roi_masks"] > 0), e["bg_masks"].astype(np.float32)


def traces_from_stack(stack, roi_masks, bg_masks):
    """ROI-mean minus background-mean per ROI -> (R, F). Same reduction as
    spike_snr_eval.roi_traces, so precomputed-tif traces match the offline scores."""
    T = stack.shape[0]
    H, W = roi_masks.shape[1:]
    R = roi_masks.shape[0]
    flat = stack[:, :H, :W].reshape(T, -1).astype(np.float32)
    Mr = roi_masks.reshape(R, -1).astype(np.float32)
    Mr /= np.maximum(Mr.sum(1, keepdims=True), 1)
    Wb = bg_masks.reshape(R, -1).astype(np.float32)
    Wb /= np.maximum(Wb.sum(1, keepdims=True), 1)
    return (Mr @ flat.T) - (Wb @ flat.T)          # (R, F)


def roll_med(x, win=51):
    h = win // 2
    pad = np.pad(x, (h, h), mode="edge")
    return np.array([np.median(pad[i:i + win]) for i in range(len(x))])


def band_1d(trace, win=51):
    """spike band = trace minus its rolling median."""
    return trace - roll_med(trace, win)


def mad(x):
    return float(np.median(np.abs(x - np.median(x))) * 1.4826) if len(x) else np.nan


def find_peaks(b, thr, min_sep=2):
    """indices of local maxima of b that exceed thr, separated by >= min_sep frames."""
    idx = []
    F = len(b)
    for t in range(1, F - 1):
        if b[t] > thr and b[t] >= b[t - 1] and b[t] > b[t + 1]:
            if not idx or (t - idx[-1]) >= min_sep:
                idx.append(t)
            elif b[t] > b[idx[-1]]:                 # keep the taller of two close peaks
                idx[-1] = t
    return np.array(idx, int)


def spike_metrics(b, thr_sigma=3.0, win_pk=1, min_sep=2):
    """Threshold-driven spike scoring on ONE ROI's band.
    thr_sigma = detection threshold in units of sigma (the GUI slider).
    Returns sigma, threshold, spike indices, per-spike peaks, median amp, SNR, count.
    sigma is refined on spike-FREE frames (matches spike_snr_eval) after a first pass."""
    sigma0 = mad(b)
    thr = thr_sigma * sigma0
    sp = find_peaks(b, thr, min_sep)
    # refine sigma excluding +/-(win_pk+1) around detected spikes (honest noise floor)
    free = np.ones(len(b), bool)
    for t in sp:
        free[max(0, t - win_pk - 1):t + win_pk + 2] = False
    sigma = mad(b[free]) if free.any() else sigma0
    peaks = np.array([b[max(0, t - win_pk):t + win_pk + 1].max() for t in sp]) if len(sp) else np.array([])
    amp = float(np.median(peaks)) if len(peaks) else np.nan
    snr = amp / (sigma + 1e-9) if len(peaks) else np.nan
    return dict(sigma=sigma, sigma_raw=sigma0, thr=thr, spikes=sp, peaks=peaks,
                amp=amp, snr=snr, count=int(len(sp)))


# ----- data sources -------------------------------------------------------------
def precomputed_traces(recon_tif, roi_masks, bg_masks, w0=None, w1=None):
    """ROI traces from a precomputed recon tif (instant path)."""
    with tifffile.TiffFile(recon_tif) as tf:
        n = len(tf.pages)
        keys = range(n) if w0 is None else range(max(0, w0), min(w1, n))
        stack = tf.asarray(key=list(keys)).astype(np.float32)
    return traces_from_stack(stack, roi_masks, bg_masks), (w0 or 0)


# ----- portable waveform bundle (so the GUI's SNR tab runs off-cluster) ----------
# The recon tifs (~0.2-0.5 GB each) + extracted.pkl are cluster-side. bake_waveform_bundle
# reduces them ONCE to a ~0.7 MB npz of per-method ROI traces (full length) that ships in
# kriging_app/data/ and is read by traces_from_bundle on any desktop.
def bake_waveform_bundle(out_npz, tifs, extracted_pkl, mip_w0=1600, mip_w1=2160):
    """tifs = {method: path}. Writes out_npz with, per method: trace_<m> (R, F) full-length
    ROI waveforms, mean_<m> (H, W) full-acq mean image (clean structure), and smip_<m> (H, W)
    the spike-window MIP over the shared spike frames — so the GUI can reproduce the
    multi-method mean/MIP comparison with no cluster data present."""
    roi_masks, bg_masks = load_rois(extracted_pkl)
    stacks, methods = {}, []
    for m, p in tifs.items():
        if not os.path.exists(p):
            continue
        with tifffile.TiffFile(p) as tf:
            stacks[m] = tf.asarray(key=list(range(len(tf.pages)))).astype(np.float32)
        methods.append(m)
    # shared spike frames from the kriging global-mean band (>3 sigma in the MIP window)
    ref = "kriging" if "kriging" in stacks else methods[0]
    gtr = traces_from_stack(stacks[ref], roi_masks, bg_masks).mean(0)
    gb = band_1d(gtr); sig = mad(gb)
    pk = find_peaks(gb[mip_w0:mip_w1], 3.0 * sig) + mip_w0
    frs = sorted({t for p_ in pk for t in range(max(0, p_ - 1), min(gtr.shape[0], p_ + 2))})
    frs = frs or list(range(mip_w0, mip_w1))            # fallback: whole window
    saved = {"methods": np.array(methods), "mip_frames": np.array(frs)}
    for m in methods:
        s = stacks[m]
        saved[f"trace_{m}"] = traces_from_stack(s, roi_masks, bg_masks).astype(np.float32)
        saved[f"mean_{m}"] = s.mean(0).astype(np.float32)
        saved[f"smip_{m}"] = s[frs].max(0).astype(np.float32)
    np.savez_compressed(out_npz, **saved)
    return methods, saved[f"trace_{methods[0]}"].shape


def images_from_bundle(npz_path):
    """{method: (mean_img, spike_mip_img)} from a baked bundle (for the compare tab)."""
    z = np.load(npz_path, allow_pickle=False)
    methods = [str(m) for m in z["methods"]]
    return {m: (z[f"mean_{m}"], z[f"smip_{m}"]) for m in methods if f"mean_{m}" in z.files}


def bake_roi_masks(out_npz, extracted_pkl):
    """Bake the ROI + background masks into a tiny portable npz (~11 KB) that ships in
    kriging_app/data/, so the GUI can reduce a LIVE tuned-config recon to ROI traces off
    the cluster. roi stored bit-packed; bg as float32 weights."""
    roi_masks, bg_masks = load_rois(extracted_pkl)          # (R,H,W) bool, (R,H,W) f32
    np.savez_compressed(out_npz,
                        roi_packed=np.packbits(roi_masks, axis=None),
                        bg=bg_masks.astype(np.float32),
                        shape=np.array(roi_masks.shape, np.int64))
    return roi_masks.shape


def load_roi_masks(npz_path):
    """(roi_masks (R,H,W) bool, bg_masks (R,H,W) float32) from bake_roi_masks output."""
    z = np.load(npz_path, allow_pickle=False)
    shape = tuple(int(s) for s in z["shape"])
    n = int(np.prod(shape))
    roi = np.unpackbits(z["roi_packed"])[:n].reshape(shape).astype(bool)
    return roi, z["bg"].astype(np.float32)


def roi_query_pixels(roi_mask_r, bg_mask_r, up):
    """For ONE ROI: the flat pixel indices used (roi ∪ bg nonzero), their recon-grid query
    positions ((i+0.5)*up, (j+0.5)*up), and the normalized roi/bg weight vectors restricted
    to those pixels — so (roi_w @ recon_sub) - (bg_w @ recon_sub) reproduces the exact
    traces_from_stack reduction on just this ROI's pixels (a small fraction of the grid)."""
    H, W = roi_mask_r.shape
    use = (roi_mask_r > 0) | (bg_mask_r > 0)
    ii, jj = np.nonzero(use)
    query = np.column_stack([(ii + 0.5) * up, (jj + 0.5) * up]).astype(np.float64)
    rw = (roi_mask_r > 0).astype(np.float32)[ii, jj]
    rw = rw / max(float((roi_mask_r > 0).sum()), 1.0)        # normalize over the FULL mask
    bw = bg_mask_r.astype(np.float32)[ii, jj]
    bw = bw / max(float(bg_mask_r.sum()), 1e-9)
    return query, rw, bw


def traces_from_bundle(npz_path, w0=None, w1=None):
    """{method: (R, w1-w0)} from a baked waveform bundle (portable path). Returns
    (traces_dict, w0)."""
    z = np.load(npz_path, allow_pickle=False)
    methods = [str(m) for m in z["methods"]]
    out = {}
    for m in methods:
        tr = z[f"trace_{m}"]
        F = tr.shape[1]
        a = 0 if w0 is None else max(0, w0)
        b = F if w1 is None else min(w1, F)
        out[m] = tr[:, a:b]
    return out, (w0 or 0)


if __name__ == "__main__":
    # numeric self-check: ROI5 kriging over 1600-2160 must reproduce the offline SNR ~4.97
    import sys
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    roi_masks, bg_masks = load_rois(os.path.join(root, "data/extracted.pkl"))
    tr, s0 = precomputed_traces(os.path.join(root, "data/recon_00050_kriging.tif"),
                                roi_masks, bg_masks, 1600, 2160)
    b = band_1d(tr[5])
    for thr in (3.0, 4.0, 5.0):
        m = spike_metrics(b, thr)
        print(f"ROI5 kriging thr={thr}sigma: n={m['count']} sigma={m['sigma']:.2f} "
              f"amp={m['amp']:.2f} SNR={m['snr']:.2f}")

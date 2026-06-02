"""
Evaluation harness shared by BOTH denoising tracks (SUPPORT + our ViT).

Turns a denoised movie into a verdict by comparing it to its raw counterpart
with metrics computed IDENTICALLY on both, so absolute calibration to the
upstream roi_snr (which appears to be a per-ROI spike-detection threshold,
~3.0-3.5, NOT an improvable quality number) is irrelevant -- only the raw->den
delta matters.

Metrics
  (1) per-ROI trace SNR  = peak spike amplitude / robust (MAD) noise floor,
      on traces re-extracted through the SAME roi_masks/bg_masks the upstream
      pipeline used. Reports raw, denoised, and gain (den/raw).
  (2) residual whiteness = temporal + spatial autocorr of (raw - denoised).
      White residual  -> denoiser removed (mostly) noise: GOOD, blind-spot valid.
      Structured resid -> it ate signal (over-denoise): BAD.
  (3) trial reliability (optional, needs >=2 trials of the same orientation):
      mean pairwise correlation of re-extracted dF/F across repeats. Higher
      after denoising (with signal preserved) = real improvement.

Usage:
  python eval_denoise.py --raw  data/aligned_to_session/acq_00011.tif \
                         --den  results_support_aligned_to_session/denoised_acq_00011.tif
  (raw/den must be the same frame count & FOV; extra raw frames are trimmed to den)
"""
import argparse, os, pickle
import numpy as np
import tifffile

EXTRACTED = "/scratch/sd5963/voltage_denoising_2026/data/extracted.pkl"

def mad(x, axis=None):
    med = np.median(x, axis=axis, keepdims=True)
    return np.median(np.abs(x - med), axis=axis) * 1.4826

def rolling_median(x, win):
    """High-pass: subtract a centered rolling median (slow baseline/bleach)."""
    n = len(x); half = win // 2
    pad = np.pad(x, (half, half), mode="edge")
    out = np.empty(n, dtype=x.dtype)
    # strided median; win is small (~50) so this is fine for 2190 frames x19
    for i in range(n):
        out[i] = np.median(pad[i:i + win])
    return out

def extract_traces(movie, roi_masks, bg_masks):
    """movie (T,Y,X) -> roi (R,T) and bg (R,T) mean over (weighted) masks."""
    T = movie.shape[0]; R = roi_masks.shape[0]
    Mr = (roi_masks > 0).reshape(R, -1).astype(np.float32)
    Mr /= np.maximum(Mr.sum(1, keepdims=True), 1)
    Wb = bg_masks.reshape(R, -1).astype(np.float32)
    Wb /= np.maximum(Wb.sum(1, keepdims=True), 1)
    flat = movie.reshape(T, -1).astype(np.float32)
    roi = (Mr @ flat.T)   # (R,T)
    bg  = (Wb @ flat.T)
    return roi, bg

def per_roi_snr(corrected, win=51):
    """corrected (R,T) background-subtracted -> SNR per ROI."""
    R, T = corrected.shape
    snr = np.empty(R)
    for r in range(R):
        c = corrected[r]
        F0 = np.percentile(c, 10)
        dff = (c - F0) / (abs(F0) + 1e-6)
        ac = dff - rolling_median(dff.astype(np.float64), win)   # high-pass
        noise = mad(ac)                       # robust noise floor (spikes sparse)
        signal = np.percentile(ac, 99.5)      # peak spike amplitude
        snr[r] = signal / (noise + 1e-9)
    return snr

def whiteness(resid):
    """resid (T,Y,X). Temporal diff-ACF (white: lag1~-.5, lag>=2~0) and spatial
    ACF of the per-frame residual (white: ~0 at all spatial lags)."""
    T = resid.shape[0]
    # temporal: sample pixels
    Y, X = resid.shape[1:]
    ys = np.linspace(5, Y - 6, 40).astype(int); xs = np.linspace(5, X - 6, 30).astype(int)
    px = resid[:, ys][:, :, xs].reshape(T, -1).astype(np.float64)
    d = np.diff(px, axis=0); d -= d.mean(0, keepdims=True)
    var = (d * d).mean(0); var[var == 0] = np.nan
    tac = {k: float(np.nanmean((d[k:] * d[:-k]).mean(0) / var)) for k in (1, 2, 3)}
    # spatial: on the raw residual frames (signal should be gone if denoise good)
    r = resid - resid.mean(axis=(1, 2), keepdims=True)
    v = (r * r).mean(axis=(1, 2)); v[v == 0] = np.nan
    def lag(dy, dx):
        a = r[:, max(dy, 0):r.shape[1] + min(dy, 0), max(dx, 0):r.shape[2] + min(dx, 0)]
        b = r[:, max(-dy, 0):r.shape[1] + min(-dy, 0), max(-dx, 0):r.shape[2] + min(-dx, 0)]
        return float(np.nanmean((a * b).mean(axis=(1, 2)) / v))
    sac = {"lag1_x": lag(0, 1), "lag1_y": lag(1, 0), "lag2_x": lag(0, 2)}
    return tac, sac

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True)
    ap.add_argument("--den", required=True)
    ap.add_argument("--win", type=int, default=51, help="high-pass rolling-median window (frames)")
    a = ap.parse_args()

    ext = pickle.load(open(EXTRACTED, "rb"))
    roi_masks = ext["roi_masks"]; bg_masks = ext["bg_masks"]

    # robust full-stack read: some stages (splatted) have pages NOT in a series,
    # so a plain imread returns only the first frame -> read pages explicitly.
    def _read(p):
        with tifffile.TiffFile(p) as tf:
            n = len(tf.pages)
            return (tf.asarray(key=range(n)) if n > 1 else tf.asarray()).astype(np.float32)
    raw = _read(a.raw)
    den = _read(a.den)
    T = min(len(raw), len(den)); raw, den = raw[:T], den[:T]
    print(f"raw {raw.shape}  den {den.shape}  (using {T} frames)")

    r_roi, r_bg = extract_traces(raw, roi_masks, bg_masks)
    d_roi, d_bg = extract_traces(den, roi_masks, bg_masks)
    snr_raw = per_roi_snr(r_roi - r_bg, a.win)
    snr_den = per_roi_snr(d_roi - d_bg, a.win)
    gain = snr_den / np.maximum(snr_raw, 1e-9)

    print("\n=== per-ROI trace SNR (peak/MAD) ===")
    print(f"{'roi':>4} {'raw':>7} {'den':>7} {'gain':>6}")
    for i in range(len(snr_raw)):
        print(f"{i:>4} {snr_raw[i]:7.2f} {snr_den[i]:7.2f} {gain[i]:6.2f}")
    print(f"{'MEAN':>4} {snr_raw.mean():7.2f} {snr_den.mean():7.2f} {gain.mean():6.2f}"
          f"   median gain {np.median(gain):.2f}")

    tac, sac = whiteness(raw - den)
    print("\n=== residual (raw - den) whiteness ===")
    print(f"  temporal diff-ACF: lag1={tac[1]:+.3f} lag2={tac[2]:+.3f} lag3={tac[3]:+.3f}"
          "   (white: lag1~-.5, lag2/3~0; |lag>=2| large => signal removed)")
    print(f"  spatial ACF: lag1_x={sac['lag1_x']:+.3f} lag1_y={sac['lag1_y']:+.3f} "
          f"lag2_x={sac['lag2_x']:+.3f}   (white: ~0; structure => over-denoised)")

if __name__ == "__main__":
    main()

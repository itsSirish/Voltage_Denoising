#!/usr/bin/env python3
"""The lab's own ROI-trace pipeline, ported from shohamlab/eo-accelerated-2p.

Source: `vis-stim/analysis/vis-stim-event-extraction.ipynb` + `utils.py` on `main`
(private repo; read 2026-08-17). This is what the senior meant by "pixel roi and
correlation check". Every constant below is theirs, named as they name it.

    1. refine_roi_weights   iteratively correlate each pixel in an ROI against the running
                            weighted-mean trace, keep the best MIN_KEEP_FRAC, re-weight by
                            clip(corr, 0, None), stop when the kept set stops changing
    2. regress_out_bg       ridge-regress the photodiode + global background out of F
    3. rolling_quantile     F0 = rolling 30th percentile over BASELINE_WINDOW_S
    4. dF/F = (F - F0)/F0, then a LPF_DFF_HZ low-pass for display
    5. detect_spikes        rolling-MAD z-score of the 15 Hz high-pass, z > 4

⚠️ THE ONE DELIBERATE DEVIATION, and it matters for this page.
`refine_roi_weights` selects pixels BY CORRELATION. Run per method, every method gets a
different pixel set -- and a spatially smoothing denoiser raises inter-pixel correlation, so
it would be handed a friendlier ROI for free and the comparison would be rigged. Exactly the
same failure mode as a per-method contrast window. So the weights are fitted ONCE on the RAW
movie and the identical weights are applied to every method. Then a trace difference is the
denoiser, not the ROI. `fit_weights()` and `apply_weights()` are split for that reason -- do
not merge them.

Also note: the lab uses FRAME_RATE = 439.44, this repo uses 440.0 (pipeline audit). 0.13%
apart; irrelevant for frame indices, relevant only if you quote absolute Hz.
"""
from __future__ import annotations

import numpy as np
import scipy.ndimage
import scipy.signal

# --- their constants, verbatim ------------------------------------------------
ROI_MIN_KEEP_FRAC = 0.8      # keep this fraction of each ROI's pixels
ROI_REFINE_MAX_ITER = 12
BG_LAMBDA = 0.1              # ridge penalty for the nuisance regression
PD_FILTER_SIGMA = 5.0        # samples, gaussian on the photodiode
BASELINE_QUANTILE = 0.3      # rolling quantile for F0
BASELINE_WINDOW_S = 2.0      # seconds
LPF_DFF_HZ = 150.0           # display low-pass on dF/F
LPF_SUB_HZ = 15.0            # subthreshold low-pass
SPIKE_HPF_CUTOFF_HZ = 15.0   # spike band high-pass
SPIKE_ZSCORE_THRESH = 4.0
SPIKE_ARGRELMAX_ORDER = 2
SPIKE_MAD_WINDOW_S = 2.0
SPIKE_REFRACTORY_MS = 2.0


def fit_weights(pixel_traces: np.ndarray,
                max_iter: int = ROI_REFINE_MAX_ITER,
                min_keep_frac: float = ROI_MIN_KEEP_FRAC):
    """utils.refine_roi_weights, verbatim. pixel_traces is (n_pixels, T) for ONE ROI.

    Returns (weights, keep). Fit this on the RAW movie only -- see the module docstring.
    """
    n_pixels = pixel_traces.shape[0]
    n_keep = max(1, int(np.ceil(min_keep_frac * n_pixels)))
    keep = np.ones(n_pixels, dtype=bool)
    weights = np.ones(n_pixels, dtype=np.float32)
    for _ in range(max_iter):
        mean_trace = np.average(pixel_traces[keep], axis=0, weights=weights[keep])
        corrs = np.nan_to_num(np.array([np.corrcoef(p, mean_trace)[0, 1]
                                        for p in pixel_traces]))
        top_pixels = np.argsort(corrs)[::-1][:n_keep]
        new_keep = np.zeros(n_pixels, dtype=bool)
        new_keep[top_pixels] = True
        weights = np.clip(corrs, 0.0, None).astype(np.float32)
        if np.array_equal(new_keep, keep):
            break
        keep = new_keep
    return weights, keep


def weight_matrix(roi_masks: np.ndarray, weights: list, keeps: list) -> np.ndarray:
    """(n_roi, H*W) row-normalised weights, so W @ frames.T is the refined trace.

    Pixel order must match how the per-pixel traces were extracted: np.flatnonzero of the
    flattened mask, i.e. raster order -- the same convention as utils.extract_traces.
    """
    n_roi, H, W = roi_masks.shape
    out = np.zeros((n_roi, H * W), np.float32)
    flat = roi_masks.reshape(n_roi, -1)
    for r in range(n_roi):
        idx = np.flatnonzero(flat[r])
        w = weights[r] * keeps[r]
        s = w.sum()
        out[r, idx] = (w / s) if s > 0 else (1.0 / max(1, len(idx)))
    return out


def regress_out_bg(t, *bgs, lambda_b: float = BG_LAMBDA):
    """utils.regress_out_bg, verbatim: ridge, mean-removed unit-norm regressors,
    subtracted so the baseline is preserved."""
    t = np.asarray(t, dtype=float)
    if len(bgs) == 0:
        raise ValueError("At least one background signal must be provided.")
    X = np.column_stack([np.asarray(bg, dtype=float) - np.mean(bg) for bg in bgs])
    n = np.linalg.norm(X, axis=0, keepdims=True)
    X = X / np.where(n == 0, 1.0, n)
    t0 = t - np.mean(t)
    beta = np.linalg.solve(X.T @ X + lambda_b * np.eye(X.shape[1]), X.T @ t0)
    bg_fit = X @ beta
    return t - bg_fit, bg_fit, beta


def rolling_quantile(x: np.ndarray, quantile: float, n: int) -> np.ndarray:
    """F0. The lab uses a numba rolling quantile; scipy's percentile_filter is the same
    statistic and is fast enough here (a few hundred ms per trace)."""
    n = max(3, int(n) | 1)
    return scipy.ndimage.percentile_filter(x.astype(np.float64), percentile=quantile * 100.0,
                                           size=n, mode="nearest")


def rolling_mad_zscore(x: np.ndarray, n: int):
    """Rolling centre + MAD, as the notebook's rolling_mad_zscore. Returns (z, centre, mad)."""
    n = max(3, int(n) | 1)
    centre = scipy.ndimage.median_filter(x.astype(np.float64), size=n, mode="nearest")
    mad = scipy.ndimage.median_filter(np.abs(x - centre), size=n, mode="nearest")
    z = (x - centre) / (1.4826 * mad + 1e-16)
    return z, centre, mad


def photodiode_for(stim_path, acq_index: int, T: int):
    """The photodiode channel for one acquisition, preprocessed as the notebook does.

    run12's stim-12.npy is (2, 74800) = 17 x 4400, so acquisition N is [(N-1)T : NT].
    Returns None when there is no stim file (run11 has none) -- the caller then regresses
    the global background alone, which regress_out_bg supports.
    """
    if stim_path is None:
        return None
    s = np.load(stim_path)
    pd = s[0] if s.ndim == 2 else s
    a, b = (acq_index - 1) * T, acq_index * T
    if b > len(pd):
        return None
    pd = np.asarray(pd[a:b], float)
    pd = scipy.ndimage.gaussian_filter1d(pd, sigma=PD_FILTER_SIGMA)
    half = len(pd) // 2
    lo, hi = pd[:half].min(), pd[:half].max()
    pd = (pd - lo) / (hi - lo + 1e-12)
    return np.clip(pd, None, 1.0)


def dff_of(trace: np.ndarray, fr: float, *nuisance) -> np.ndarray:
    """steps 2-4: nuisance regression -> F0 -> dF/F -> display low-pass."""
    nz = [b for b in nuisance if b is not None]
    f = regress_out_bg(trace, *nz)[0] if nz else np.asarray(trace, float)
    f0 = rolling_quantile(f, BASELINE_QUANTILE, int(fr * BASELINE_WINDOW_S))
    dff = (f - f0) / (np.abs(f0) + 1e-16)
    sos = scipy.signal.butter(2, LPF_DFF_HZ / (fr / 2), btype="low", output="sos")
    return scipy.signal.sosfiltfilt(sos, dff).astype(np.float32)


def subthreshold_of(dff: np.ndarray, fr: float) -> np.ndarray:
    sos = scipy.signal.butter(2, LPF_SUB_HZ / (fr / 2), btype="low", output="sos")
    return scipy.signal.sosfiltfilt(sos, dff).astype(np.float32)


def detect_spikes(dff: np.ndarray, fr: float) -> np.ndarray:
    """Frame indices of detected spikes: rolling-MAD z of the 15 Hz high-pass, z > 4,
    argrelmax(order=2), 2 ms refractory."""
    sos = scipy.signal.butter(2, SPIKE_HPF_CUTOFF_HZ / (fr / 2), btype="high", output="sos")
    hp = scipy.signal.sosfiltfilt(sos, dff)
    z, _, _ = rolling_mad_zscore(hp, int(round(SPIKE_MAD_WINDOW_S * fr)))
    cand = scipy.signal.argrelmax(z, order=SPIKE_ARGRELMAX_ORDER)[0]
    cand = cand[z[cand] > SPIKE_ZSCORE_THRESH]
    out, last = [], -np.inf
    refractory = SPIKE_REFRACTORY_MS / 1000.0
    for p in cand:
        if p / fr - last >= refractory:
            out.append(int(p))
            last = p / fr
    return np.asarray(out, dtype=int)

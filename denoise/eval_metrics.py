"""
Shared per-epoch evaluation for BOTH denoising tracks (ViT + SUPPORT).

For a denoised movie of one acquisition, compute (all on the unpadded 150x382 FOV):
  loss_l1, loss_l2, loss          -- vs the noisy frame (the self-sup target)
  psnr_vs_noisy, ssim_vs_noisy    -- prediction vs its own noisy frame (= loss in dB;
                                     bounded by the noise floor, low by construction)
  psnr_vs_repavg, ssim_vs_repavg  -- prediction vs a pseudo-clean reference = mean over
                                     the OTHER same-orientation repeats (train reps only,
                                     so no val/test leakage). Subthreshold Vm averages
                                     well; spikes/fast Vm differ across reps -> imperfect
                                     but interpretable "ground truth".
  snr_gain_mean, snr_gain_median  -- per-ROI trace SNR gain (den/raw) via roi/bg masks
  resid_tlag1, resid_tlag2, resid_slag1x, resid_slag1y  -- residual whiteness (raw-den)

Reference building and the SNR/whiteness math mirror eval_denoise.py so numbers are
comparable across the project. Uses the robust page-range tif read (splatted = phantom
series, see reference-splatted-tif-phantom-series).
"""
import os, glob, json, pickle
import numpy as np
import tifffile
from skimage.metrics import peak_signal_noise_ratio as _psnr
from skimage.metrics import structural_similarity as _ssim

DATA = "/scratch/sd5963/voltage_denoising_2026/data"
EXTRACTED = f"{DATA}/extracted.pkl"
CONDMAP = f"{DATA}/trial_condition_map.json"
STAGE_SUFFIX = {
    "splatted": "_splatted.tif",
    "splatted_aligned": "_splatted_aligned.tif",
    "aligned_to_session": "_splatted_aligned_to_session.tif",
}


def read_tif(path, a=None, b=None):
    """Robust full/partial page read (splatted tifs are a phantom series)."""
    with tifffile.TiffFile(path) as tf:
        n = len(tf.pages)
        if a is None:
            keys = range(n)
        else:
            keys = range(max(a, 0), min(b, n))
        return tf.asarray(key=list(keys)).astype(np.float32)


def acq_path(acq, stage):
    suf = STAGE_SUFFIX[stage]
    g = [f for f in glob.glob(f"{DATA}/*{acq}{suf}")
         if os.path.basename(f).endswith(suf) and os.path.getsize(f) > 1e5]
    if not g:
        raise FileNotFoundError(f"no {stage} tif for acq {acq}")
    return sorted(g, key=len)[0]


# ---------- references ----------
_COND = None
def cond_map():
    global _COND
    if _COND is None:
        _COND = json.load(open(CONDMAP))
    return _COND


def repavg_reference(acq, stage, S, E, cache):
    """Pseudo-clean ref for `acq`: mean of the SAME-orientation TRAIN reps (excluding
    `acq` itself), frames [S,E). Cached per (ori,stage,S,E). Returns (E-S,150,382) or None."""
    cm = cond_map()
    ori = cm["acq2ori"].get(acq)
    if ori is None:
        return None
    train = set(cm["splits"]["train"])
    sibs = [a for a in cm["ori2acqs"][str(ori)] if a != acq and a in train]
    if not sibs:
        return None
    key = (str(ori), stage, S, E, acq)
    if key in cache:
        return cache[key]
    acc, k = None, 0
    for s in sibs:
        try:
            m = read_tif(acq_path(s, stage), S, E)[:, :150, :382]
        except Exception:
            continue
        acc = m if acc is None else acc + m
        k += 1
    ref = (acc / k) if k else None
    cache[key] = ref
    return ref


# ---------- SNR + whiteness (mirrors eval_denoise.py) ----------
def _mad(x):
    med = np.median(x)
    return np.median(np.abs(x - med)) * 1.4826


def _roll_med(x, win):
    n = len(x); half = win // 2
    pad = np.pad(x, (half, half), mode="edge")
    return np.array([np.median(pad[i:i + win]) for i in range(n)])


def _extract(movie, roi, bg):
    T = movie.shape[0]; R = roi.shape[0]
    Mr = (roi > 0).reshape(R, -1).astype(np.float32); Mr /= np.maximum(Mr.sum(1, keepdims=True), 1)
    Wb = bg.reshape(R, -1).astype(np.float32);        Wb /= np.maximum(Wb.sum(1, keepdims=True), 1)
    flat = movie.reshape(T, -1)
    return Mr @ flat.T, Wb @ flat.T


def _snr(corr, win=51):
    R = corr.shape[0]; out = np.empty(R)
    for r in range(R):
        c = corr[r]; F0 = np.percentile(c, 10)
        dff = (c - F0) / (abs(F0) + 1e-6)
        ac = dff - _roll_med(dff.astype(np.float64), win)
        out[r] = np.percentile(ac, 99.5) / (_mad(ac) + 1e-9)
    return out


def _whiteness(resid):
    T, Y, X = resid.shape
    ys = np.linspace(5, Y - 6, 40).astype(int); xs = np.linspace(5, X - 6, 30).astype(int)
    px = resid[:, ys][:, :, xs].reshape(T, -1).astype(np.float64)
    d = np.diff(px, axis=0); d -= d.mean(0, keepdims=True)
    var = (d * d).mean(0); var[var == 0] = np.nan
    tac = {k: float(np.nanmean((d[k:] * d[:-k]).mean(0) / var)) for k in (1, 2)}
    r = resid - resid.mean(axis=(1, 2), keepdims=True)
    v = (r * r).mean(axis=(1, 2)); v[v == 0] = np.nan
    def lag(dy, dx):
        a = r[:, max(dy, 0):Y + min(dy, 0), max(dx, 0):X + min(dx, 0)]
        b = r[:, max(-dy, 0):Y + min(-dy, 0), max(-dx, 0):X + min(-dx, 0)]
        return float(np.nanmean((a * b).mean(axis=(1, 2)) / v))
    return tac[1], tac[2], lag(0, 1), lag(1, 0)


_EXT = None
def _masks():
    global _EXT
    if _EXT is None:
        e = pickle.load(open(EXTRACTED, "rb"))
        _EXT = (e["roi_masks"], e["bg_masks"])
    return _EXT


def metrics_for_movie(den, raw, acq, stage, S, repcache, norm_mean=None, norm_std=None):
    """den,raw: (F,150,382) aligned & same length. Returns a flat dict of metrics.
    If norm_mean/std given, ALSO reports loss in the standardized space the model was
    trained in (so val/test loss is directly comparable to the training loss)."""
    F = min(len(den), len(raw)); den, raw = den[:F], raw[:F]
    roi, bg = _masks()
    out = {}

    # vs noisy target (raw intensity units)
    diff = den - raw
    out["loss_l1"] = float(np.abs(diff).mean())
    out["loss_l2"] = float((diff ** 2).mean())
    out["loss"] = 0.5 * out["loss_l1"] + 0.5 * out["loss_l2"]
    # normalized loss = same standardized space as training (comparable to train_loss)
    sd = norm_std if norm_std else (float(raw.std()) + 1e-6)
    dn = diff / sd
    out["loss_l1_norm"] = float(np.abs(dn).mean())
    out["loss_l2_norm"] = float((dn ** 2).mean())
    out["loss_norm"] = 0.5 * out["loss_l1_norm"] + 0.5 * out["loss_l2_norm"]
    dr_n = float(raw.max() - raw.min()) + 1e-6
    out["psnr_vs_noisy"] = float(_psnr(raw, den, data_range=dr_n))
    out["ssim_vs_noisy"] = float(np.mean([
        _ssim(raw[i], den[i], data_range=dr_n) for i in range(0, F, max(1, F // 40))]))

    # vs rep-averaged pseudo-clean
    ref = repavg_reference(acq, stage, S, S + F, repcache)
    if ref is not None:
        ref = ref[:F]
        dr_r = float(ref.max() - ref.min()) + 1e-6
        out["psnr_vs_repavg"] = float(_psnr(ref, den, data_range=dr_r))
        out["ssim_vs_repavg"] = float(np.mean([
            _ssim(ref[i], den[i], data_range=dr_r) for i in range(0, F, max(1, F // 40))]))
        # also: does denoise move the noisy frame TOWARD the rep-avg ref?
        out["psnr_raw_vs_repavg"] = float(_psnr(ref, raw, data_range=dr_r))
    else:
        out["psnr_vs_repavg"] = out["ssim_vs_repavg"] = out["psnr_raw_vs_repavg"] = float("nan")

    # per-ROI SNR gain. Guard: a near-flat (over-smoothed) output drives the MAD noise
    # floor ->0 -> infinite gain. Floor each ROI's denoised noise at 2% of its RAW noise
    # so the gain stays finite and meaningful (matches the 80-trial-grid scale ~1-2).
    r_corr = (lambda a, b: a - b)(*_extract(raw, roi, bg))
    d_corr = (lambda a, b: a - b)(*_extract(den, roi, bg))
    snr_raw, snr_den = np.empty(r_corr.shape[0]), np.empty(r_corr.shape[0])
    for r in range(r_corr.shape[0]):
        cr, cd = r_corr[r], d_corr[r]
        F0r = np.percentile(cr, 10); dffr = (cr - F0r) / (abs(F0r) + 1e-6)
        acr = dffr - _roll_med(dffr.astype(np.float64), 51); nr = _mad(acr)
        F0d = np.percentile(cd, 10); dffd = (cd - F0d) / (abs(F0d) + 1e-6)
        acd = dffd - _roll_med(dffd.astype(np.float64), 51); nd = max(_mad(acd), 0.02 * nr)
        snr_raw[r] = np.percentile(acr, 99.5) / (nr + 1e-9)
        snr_den[r] = np.percentile(acd, 99.5) / (nd + 1e-9)
    g = snr_den / np.maximum(snr_raw, 1e-9)
    out["snr_raw_mean"] = float(np.mean(snr_raw))      # unclamped, fully recoverable
    out["snr_den_mean"] = float(np.mean(snr_den))
    # clamp per-ROI gain to [0,25] for the summary stats: >25 is physically impossible
    # for this data (would mean 25x SNR), so it only appears for degenerate/over-smoothed
    # outputs whose noise floor collapsed. Raw components above stay unclamped.
    gc = np.clip(g, 0, 25)
    out["snr_gain_mean"] = float(np.mean(gc))
    out["snr_gain_median"] = float(np.median(gc))

    # residual whiteness
    t1, t2, sx, sy = _whiteness(raw - den)
    out["resid_tlag1"], out["resid_tlag2"] = t1, t2
    out["resid_slag1x"], out["resid_slag1y"] = sx, sy

    # ROI-mean signal preservation (mirrors the ViT aux control). Per-ROI Pearson
    # corr + amplitude ratio between the raw and denoised ROI-mean traces. corr~1
    # => the (noise-averaged) ROI signal shape is preserved; amp_ratio~1 => its
    # amplitude is preserved (amp<<1 => over-smoothing/attenuation, the failure the
    # aux loss guards against). Uses the plain ROI-mean trace (no bg subtraction),
    # matching what the training aux operates on.
    rm_raw = _extract(raw, roi, bg)[0]
    rm_den = _extract(den, roi, bg)[0]
    cors, amps = [], []
    for r in range(rm_raw.shape[0]):
        a = rm_raw[r] - rm_raw[r].mean(); b = rm_den[r] - rm_den[r].mean()
        denom = np.sqrt((a * a).sum() * (b * b).sum()) + 1e-9
        cors.append(float((a * b).sum() / denom))
        amps.append(float(b.std() / (a.std() + 1e-9)))
    out["roi_mean_corr"] = float(np.mean(cors))
    out["roi_mean_corr_median"] = float(np.median(cors))
    out["roi_amp_ratio"] = float(np.mean(amps))
    out["roi_amp_ratio_median"] = float(np.median(amps))
    return out

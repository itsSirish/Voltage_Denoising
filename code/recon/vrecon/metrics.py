"""
metrics.py — the DECIDED recon-quality metric set (one place, reused by every script).
For comparing splat / idw / kriging / adaptive on a single 2-D image (MEAN or all-frames MIP).

Headline (what goes on the meeting slide):
  cnr      ↑  contrast-to-noise: do cells pop above the background noise floor?  (THE quality metric)
  bg_noise ↓  background std: how clean is the empty field?
  banding  ↓  horizontal-stripe index (whole-image |∂y|/|∂x|); ~1 isotropic, >1 = scan-row lines
  tv       ↓  total variation: global roughness / the "TV-contrast" number (metric ONLY, never a filter)

CNR works with or without ROIs: pass roi_union (bool mask) when you have it (acq00050),
otherwise it splits signal/background by intensity percentile (3p5, no ROIs) — disclosed via
`cnr_mode` in the returned dict.
"""
import numpy as np


def bg_noise(img):
    """Background std: std of the dim half of the nonzero pixels (the empty field)."""
    v = img[np.isfinite(img)]; v = v[v > 0]
    if v.size == 0:
        return float("nan")
    return float(v[v <= np.median(v)].std())


def edge_snr(img, mask=None):
    """Noise-fair sharpness: 90th-pct Sobel gradient inside the cells / bg_noise.

    Raw sharpness alone is not a quality metric — grain IS gradient, so the noisiest method
    wins. Dividing by the background noise floor is what makes the comparison fair. Pass the
    ROI union as `mask` when you have it; otherwise the bright half of the image stands in.
    """
    import scipy.ndimage as ndi
    g = np.hypot(ndi.sobel(img.astype(float), 0), ndi.sobel(img.astype(float), 1))
    m = mask if mask is not None else (img > np.median(img))
    return float(np.percentile(g[m], 90) / (bg_noise(img) + 1e-9))


def cnr(img, roi_union=None, sig_pct=90.0):
    """Contrast-to-noise = (median(signal) - median(bg)) / std(bg).
    roi_union given  -> signal = ROI pixels, bg = dim non-ROI pixels (true CNR).
    roi_union None   -> signal = pixels above `sig_pct` percentile, bg = below-median pixels."""
    v = img.copy().astype(np.float64); nz = np.isfinite(v) & (v > 0)
    med = np.median(v[nz])
    if roi_union is not None:
        sig = v[roi_union & nz]; bgm = nz & (~roi_union) & (v <= med); mode = "roi"
    else:
        thr = np.percentile(v[nz], sig_pct)
        sig = v[nz & (v >= thr)]; bgm = nz & (v <= med); mode = f"pct{sig_pct:g}"
    bg = v[bgm]
    if sig.size == 0 or bg.size == 0:
        return float("nan"), mode
    return float((np.median(sig) - np.median(bg)) / (bg.std() + 1e-9)), mode


def banding(img):
    """Whole-image horizontal-stripe index: mean|∂/∂y| / mean|∂/∂x| over the nonzero support.
    Isotropic texture -> ~1; horizontal scan-row lines pump the vertical gradient -> >1."""
    m = img.astype(np.float64)
    mask = np.isfinite(m) & (m > 0)
    gy = np.abs(np.diff(m, axis=0)); my = mask[1:, :] & mask[:-1, :]
    gx = np.abs(np.diff(m, axis=1)); mx = mask[:, 1:] & mask[:, :-1]
    vy = gy[my].mean() if my.any() else 0.0
    vx = gx[mx].mean() if mx.any() else 0.0
    return float(vy / (vx + 1e-9))


def tv(img):
    """Total variation (isotropic gradient magnitude, mean per pixel). Global roughness."""
    m = img.astype(np.float64)
    gy = np.diff(m, axis=0)[:, :-1]; gx = np.diff(m, axis=1)[:-1, :]
    return float(np.mean(np.sqrt(gy ** 2 + gx ** 2)))


def stripe_index(img, period):
    """Normalized amplitude of a horizontal stripe at a KNOWN row `period` (e.g. eod_n_spots).
    Column-average to a 1-D row profile, remove structure slower than the stripe, then project onto
    the sin/cos at that period. Returns stripe amplitude / profile std — 0 = no stripe, ~1 = the row
    profile IS the stripe. Whole-image `banding` misses a fine periodic stripe; this catches it."""
    from scipy.ndimage import uniform_filter1d
    prof = img.astype(np.float64).mean(1)
    prof = prof - uniform_filter1d(prof, size=int(2 * period + 1), mode="nearest")   # detrend slower-than-stripe
    n = len(prof); t = np.arange(n)
    c = (prof * np.cos(2 * np.pi * t / period)).sum(); s = (prof * np.sin(2 * np.pi * t / period)).sum()
    amp = 2.0 * np.hypot(c, s) / n
    return float(amp / (prof.std() + 1e-9))


def stripe_peak(img):
    """Period-agnostic stripe strength: peak-to-median ratio of the detrended row-profile power
    spectrum (excludes DC + slowest bin). >~3 means a dominant periodic horizontal stripe."""
    from scipy.ndimage import uniform_filter1d
    prof = img.astype(np.float64).mean(1)
    prof = prof - uniform_filter1d(prof, size=max(5, len(prof) // 10), mode="nearest")
    P = np.abs(np.fft.rfft(prof * np.hanning(len(prof)))) ** 2
    P = P[2:]
    if P.size == 0:
        return 0.0
    return float(P.max() / (np.median(P) + 1e-12))


def all_metrics(img, roi_union=None):
    c, mode = cnr(img, roi_union)
    return dict(cnr=round(c, 3), cnr_mode=mode, bg_noise=round(bg_noise(img), 3),
                banding=round(banding(img), 3), tv=round(tv(img), 3))


# ---------------------------------------------------------------- MIP + destripe
def robust_mip(movie, pct=99.5, subtract_mean=True):
    """Honest all-frames activity MIP — NO SVD, NO TV.
      dF (subtract per-pixel temporal mean) removes the STATIC scan-row lines;
      a high temporal PERCENTILE (not raw max) is robust to per-frame shot-noise spikes.
    movie: (F,H,W) -> (H,W). subtract_mean=False gives an anatomy (non-dF) percentile MIP."""
    M = np.asarray(movie, np.float32)
    F, H, W = M.shape
    X = M.reshape(F, -1)
    if subtract_mean:
        X = X - X.mean(0, keepdims=True)
    mip = np.percentile(X, pct, axis=0)
    return mip.reshape(H, W).astype(np.float32)


def notch_destripe(img, kx_half=1, ky_protect=2):
    """FFT-notch: zero the vertical FFT line (|kx|<=kx_half, |ky|>ky_protect) = horizontal-stripe
    energy. Cells aren't full-width so their spectrum is off that line -> stripe removed, cells kept.
    The proven 3p5 lines fix (~8x stripe_index drop); also cleans the moving stripe in the dF-MIP."""
    F = np.fft.fftshift(np.fft.fft2(img.astype(np.float64)))
    H, W = img.shape; cy, cx = H // 2, W // 2
    yy = np.abs(np.arange(H) - cy)[:, None]; xx = np.abs(np.arange(W) - cx)[None, :]
    mask = np.ones((H, W)); mask[(xx <= kx_half) & (yy > ky_protect)] = 0.0
    return np.real(np.fft.ifft2(np.fft.ifftshift(F * mask))).astype(np.float32)


def harmonic_notch(img, period, kx_rad=4, ky_rad=1):
    """Surgical destripe: zero small FFT patches ONLY at the stripe harmonics ky = k*H/(period/2)
    (covers the period AND its parity half-harmonic), across a narrow kx band. Removes the periodic
    horizontal stripe (both the eod-spot period and the even/odd parity) while leaving all other
    frequencies — sharper cells than the full-line notch. Best 3p5 destripe (stripe_index@6 -> ~0.04)."""
    F = np.fft.fftshift(np.fft.fft2(img.astype(np.float64)))
    H, W = img.shape; cy, cx = H // 2, W // 2
    base = H / (2.0 * period)              # comb at H/(2·period): hits period AND its parity half-harmonic
    mask = np.ones((H, W)); k = 1
    while k * base < H / 2:
        ky = int(round(k * base))
        for sgn in (+1, -1):
            y0 = cy + sgn * ky
            for dy in range(-ky_rad, ky_rad + 1):
                yy = y0 + dy
                if 0 <= yy < H:
                    mask[yy, cx - kx_rad:cx + kx_rad + 1] = 0.0
        k += 1
    return np.real(np.fft.ifft2(np.fft.ifftshift(F * mask))).astype(np.float32)


def destripe_gaussx(img, sx=20, sy=8, mode="mirror"):
    """The real destripe (verified visually). Estimate the horizontal-scan-line stripe by smoothing
    ALONG X (sigma sx) — localized cells average out, x-constant lines survive — then remove the slow
    vertical trend (sigma sy > stripe period) to isolate the fine stripe, and subtract it. Handles an
    x-VARYING stripe (which the FFT-notch misses because its energy isn't confined to kx=0). Keeps cells."""
    from scipy.ndimage import gaussian_filter1d
    x = img.astype(np.float32)
    rp = gaussian_filter1d(x, sx, axis=1, mode=mode)
    stripe = rp - gaussian_filter1d(rp, sy, axis=0, mode=mode)
    return (x - stripe).astype(np.float32)


def destripe_gaussx_log(img, sx=20, sy=8, mode="mirror"):
    """Multiplicative counterpart of :func:`destripe_gaussx`.

    EOD scan seams often scale with local fluorescence: they are dark over
    bright tissue and nearly invisible over background.  Estimating the stripe
    in log-intensity space treats that pattern as a local gain error instead of
    an additive offset, avoiding the dark/bright overshoot that additive
    subtraction can leave at scan-row boundaries.
    """
    from scipy.ndimage import gaussian_filter1d

    x = np.asarray(img, dtype=np.float64)
    finite = x[np.isfinite(x)]
    if finite.size == 0:
        return np.asarray(img, dtype=np.float32)
    positive = finite[finite > 0]
    scale = float(np.percentile(positive, 1.0)) if positive.size else 1.0
    offset = max(0.1 * scale, np.finfo(np.float32).tiny)
    z = np.log(np.maximum(x + offset, offset))
    profile = gaussian_filter1d(z, sx, axis=1, mode=mode)
    stripe = profile - gaussian_filter1d(profile, sy, axis=0, mode=mode)
    return (np.exp(z - stripe) - offset).astype(np.float32)


def deband_scan(img, ysmooth=1.0):
    """Full 3p5 scan-strip clean, in two parts matching the two artefacts:
      1. gauss-x destripe -> removes the period-6 INTENSITY stripe (EOD-spot density modulation)
      2. mild y-smooth   -> equalizes the period-6 RESOLUTION modulation (sharp dense-rows vs blurry
                            sparse-rows from the EOD sinusoid's arcsine dwell) = the 'stitched strips'
    Verified on zoomed crops. The principled recon-level cure is a density-linearised EOD y-mapping."""
    from scipy.ndimage import gaussian_filter1d
    out = destripe_gaussx(img)
    if ysmooth:
        out = gaussian_filter1d(out, ysmooth, axis=0)
    return out.astype(np.float32)


def destripe_rowprofile(img, size=9):
    """Remove the residual per-row DC offset (scan-line destripe): subtract
    row_mean - smooth(row_mean). Leaves smooth vertical structure intact, kills the jitter."""
    from scipy.ndimage import uniform_filter1d
    rm = img.astype(np.float32).mean(1)
    trend = uniform_filter1d(rm, size=size, mode="nearest")
    return (img - (rm - trend)[:, None]).astype(np.float32)

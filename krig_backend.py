"""krig_backend.py — recon engine behind the kriging GUI.

Operates on the TEMPORAL-MEAN scattered sample cloud of one acquisition (real
spatial structure, single solve → fast, ideal for tuning sharpness vs blur).

Three recon methods, all on the SAME sample cloud so the only variable is the
interpolator:
  * splat  — lab gaussian normalized-convolution (the one with edge bars/stripe)
  * rbf    — scipy RBFInterpolator(neighbors=k)  (fast local "kriging" stand-in)
  * ok     — true LOCAL Ordinary Kriging: fit-free variogram (nugget/sill/range
             sliders), kNN OK system solved per grid point. Full-frame & live
             because the scan sample positions are FIXED → the kNN graph and all
             neighbor distances are precomputed ONCE per acq; a param change is
             then just a batched linear solve.

Geometry (scan model, EOD demux, grid) is reused verbatim from recon_kernels.py.
"""
import os, sys, glob
import numpy as np
import scipy.ndimage as ndi
from scipy.spatial import cKDTree
from scipy.interpolate import RBFInterpolator

sys.path.insert(0, "/scratch/vsp7230/Voltage_Denoising")
from recon_kernels import read_window, build_scan_model, positions, apply_kernel
sys.path.insert(0, "/scratch/vsp7230/eo-accelerated-2p")
from splatting import load_params


def find_raw_in_dir(run_dir, acq):
    """Raw (non-splatted) ScanImage tif for `acq` in a run directory."""
    g = [f for f in glob.glob(os.path.join(run_dir, f"*{acq}.tif"))
         if "splat" not in os.path.basename(f).lower() and os.path.getsize(f) > 1e8]
    if not g:
        raise FileNotFoundError(f"no raw tif for acq {acq} in {run_dir}")
    return sorted(g, key=len)[0]


def list_acqs(run_dir):
    """Acquisition ids (e.g. '00001') that have a raw tif in run_dir."""
    out = set()
    for f in glob.glob(os.path.join(run_dir, "*.tif")):
        b = os.path.basename(f)
        if "splat" in b.lower() or os.path.getsize(f) < 1e8:
            continue
        stem = b[:-4]
        tok = stem.split("_")[-1]
        if tok.isdigit() and len(tok) == 5:
            out.add(tok)
    return sorted(out)


# --- variogram models (semivariance γ(h); γ(0)=0, nugget applies for h>0) -----
def variogram(h, nugget, sill, rng, model="gaussian"):
    h = np.asarray(h, np.float64)
    rng = max(float(rng), 1e-6)
    if model == "gaussian":
        g = sill * (1.0 - np.exp(-(h * h) / (rng * rng)))
    elif model == "exponential":
        g = sill * (1.0 - np.exp(-h / rng))
    elif model == "spherical":
        hr = np.clip(h / rng, 0, 1)
        g = sill * (1.5 * hr - 0.5 * hr ** 3)
    elif model == "linear":
        g = sill * np.clip(h / rng, 0, 1)
    else:
        raise ValueError(f"unknown variogram model {model}")
    g = g + nugget * (h > 0)
    return g


class Cloud:
    """Mean sample cloud + cached recon geometry for one acquisition."""

    def __init__(self, run_dir, acq, params_path, navg=200, kmax=24,
                 kframes=8, max_pts=900_000):
        self.run_dir, self.acq = run_dir, acq
        P = load_params(params_path)
        self.P = P
        raw = find_raw_in_dir(run_dir, acq)
        self.raw = raw
        series = read_window(raw, 0, navg)
        dl = P["preprocessing"]["drop_lines"]
        self.dl = dl
        if dl > 0:
            series = series[:, :, dl:, :]
        _, _, n_lines, n_line = series.shape
        sm, n_y, n_x, up, eod_amp_px, eod_phase = build_scan_model(P, n_lines, n_line)
        self.n_y, self.n_x, self.up = n_y, n_x, up
        self.fy, self.fx = n_y // up, n_x // up
        # keep scan geometry so we can splat an arbitrary time window later
        self.sm, self.eod_amp_px, self.eod_phase = sm, eod_amp_px, eod_phase

        # DENSE cloud: a single reference frame samples only ~17% of the upsampled
        # grid (the rest is gaussian-filled → blocky kriging that looks nothing like
        # the full-stack mean image). The horizontal (u) positions are FIXED by the
        # scan model, but the vertical (v) EOD spread WANDERS frame-to-frame — exactly
        # the scan-row-banding axis. So UNION positions from kframes anchors spread
        # across the window to fill the vertical gaps (coverage ~17%→~67% at k=8), and
        # attach the window-MEAN value (denoised, fixed sample index) to each anchor's
        # positions. NOTE: this unions distinct per-frame positions; it does NOT average
        # positions (that collapses the EOD spread onto scan lines = false bars).
        T = series.shape[0]
        asv = None
        for f in range(T):
            _, _, s = positions(series[f], sm, eod_amp_px, eod_phase)
            asv = s.astype(np.float64) if asv is None else asv + s
        mean_vals = (asv / T).ravel()
        anchors = np.unique(np.linspace(0, T - 1, max(1, int(kframes))).astype(int))
        vs, us, vl = [], [], []
        for a in anchors:
            v, u, _ = positions(series[a], sm, eod_amp_px, eod_phase)
            vs.append(v.ravel()); us.append(u.ravel()); vl.append(mean_vals)
        pts = np.column_stack([np.concatenate(vs), np.concatenate(us)]).astype(np.float64)
        vals = np.concatenate(vl).astype(np.float64)
        if max_pts and len(pts) > max_pts:                # bound bundle / tree size
            rng = np.random.default_rng(0)
            sel = rng.choice(len(pts), int(max_pts), replace=False)
            pts, vals = pts[sel], vals[sel]
        self.pts = pts
        self.vals = vals
        self.lo, self.hi = float(self.vals.min()), float(self.vals.max())
        self.sigma_px = float(P["splatting"]["splat_sigma_px"])

        # query grid (recon-cell centres, upsampled coords) — matches lab pipeline
        gy = (np.arange(self.fy) + 0.5) * up
        gx = (np.arange(self.fx) + 0.5) * up
        GY, GX = np.meshgrid(gy, gx, indexing="ij")
        self.query = np.column_stack([GY.ravel(), GX.ravel()]).astype(np.float64)

        # precompute kNN graph ONCE (positions fixed) → live kriging
        self.kmax = kmax
        tree = cKDTree(self.pts)
        d0, idx = tree.query(self.query, k=kmax)        # (Q,kmax)
        self.idx = idx
        self.d0 = d0
        nc = self.pts[idx]                              # (Q,kmax,2)
        diff = nc[:, :, None, :] - nc[:, None, :, :]
        self.D = np.sqrt((diff * diff).sum(-1))          # (Q,kmax,kmax)
        self.vals_nb = self.vals[idx]                    # (Q,kmax)

        self._splat_cache = self._splat()

    # --- recon methods --------------------------------------------------------
    def _splat(self):
        """Lab gaussian normalized convolution → (fy,fx). Shows edge bars/stripe."""
        ii = np.clip(self.pts[:, 0], 0, self.n_y - 1).astype(np.int64)
        jj = np.clip(self.pts[:, 1], 0, self.n_x - 1).astype(np.int64)
        idx = ii * self.n_x + jj
        num = np.bincount(idx, self.vals, self.n_y * self.n_x).reshape(self.n_y, self.n_x)
        den = np.bincount(idx, None, self.n_y * self.n_x).reshape(self.n_y, self.n_x)
        ns, ds = apply_kernel(num.astype(np.float32), den.astype(np.float32),
                              f"gauss:{self.sigma_px}", self.up)
        img = ns / np.maximum(ds, 1e-18)
        img = ndi.zoom(img, 1.0 / self.up, order=1)[:self.fy, :self.fx]
        return np.clip(img, self.lo, self.hi).astype(np.float32)

    def splat(self):
        return self._splat_cache

    def rbf(self, kernel="thin_plate_spline", epsilon=0.5, smoothing=0.0, k=16):
        kw = {} if kernel in {"cubic", "linear", "quintic", "thin_plate_spline"} \
            else {"epsilon": float(epsilon)}
        img = None
        for nug in (float(smoothing), 1e-3, 1e-2, 1e-1, 1.0):
            try:
                r = RBFInterpolator(self.pts, self.vals, neighbors=int(k),
                                    kernel=kernel, smoothing=nug, **kw)
                img = r(self.query).reshape(self.fy, self.fx)
                break
            except np.linalg.LinAlgError:
                continue
        if img is None:
            img = np.full((self.fy, self.fx), self.vals.mean(), np.float32)
        return np.clip(img, self.lo, self.hi).astype(np.float32)

    def ok(self, model="gaussian", nugget=1.0, sill=None, rng=None, k=12):
        """LOCAL ordinary kriging using the cached kNN graph (fast, full-frame)."""
        k = int(min(k, self.kmax))
        if sill is None:
            sill = float(self.vals.var())
        if rng is None:
            rng = 1.5 * self.up
        D = self.D[:, :k, :k]
        d0 = self.d0[:, :k]
        vnb = self.vals_nb[:, :k]
        Q = D.shape[0]

        G = variogram(D, nugget, sill, rng, model)       # (Q,k,k)
        di = np.arange(k)
        G[:, di, di] = 0.0                                # γ(0)=0 on diagonal
        g0 = variogram(d0, nugget, sill, rng, model)      # (Q,k)

        A = np.empty((Q, k + 1, k + 1), np.float64)
        A[:, :k, :k] = G
        A[:, :k, k] = 1.0
        A[:, k, :k] = 1.0
        A[:, k, k] = 0.0
        b = np.empty((Q, k + 1, 1), np.float64)
        b[:, :k, 0] = g0
        b[:, k, 0] = 1.0
        # tiny ridge for numerical safety on singular local systems
        A[:, di, di] += 1e-9
        try:
            w = np.linalg.solve(A, b)[:, :, 0]          # (Q,k+1)
        except np.linalg.LinAlgError:
            # fall back to a damped solve on the whole batch
            A[:, di, di] += 1e-3
            w = np.linalg.solve(A, b)[:, :, 0]
        est = (w[:, :k] * vnb).sum(1)
        img = est.reshape(self.fy, self.fx)
        return np.clip(img, self.lo, self.hi).astype(np.float32)


    # --- temporal preview: splat a WINDOW of frames (fast, per-frame) ---------
    def splat_window(self, start, n, sigma_px=None, progress=None):
        """Per-frame gaussian-splatted recon of frames [start, start+n) → (n,fy,fx).
        Fast (vectorised bincount + gaussian); used for the temporal/preprocess view."""
        sig = self.sigma_px if sigma_px is None else float(sigma_px)
        series = read_window(self.raw, start, start + n)
        if self.dl > 0:
            series = series[:, :, self.dl:, :]
        N = series.shape[0]
        out = np.empty((N, self.fy, self.fx), np.float32)
        for f in range(N):
            v, u, s = positions(series[f], self.sm, self.eod_amp_px, self.eod_phase)
            ii = np.clip(v, 0, self.n_y - 1).astype(np.int64).ravel()
            jj = np.clip(u, 0, self.n_x - 1).astype(np.int64).ravel()
            idx = ii * self.n_x + jj
            num = np.bincount(idx, s.ravel(), self.n_y * self.n_x).reshape(self.n_y, self.n_x)
            den = np.bincount(idx, None, self.n_y * self.n_x).reshape(self.n_y, self.n_x)
            ns, ds = apply_kernel(num.astype(np.float32), den.astype(np.float32),
                                  f"gauss:{sig}", self.up)
            img = ns / np.maximum(ds, 1e-18)
            out[f] = ndi.zoom(img, 1.0 / self.up, order=1)[:self.fy, :self.fx]
            if progress is not None and f % 16 == 0:
                progress(f, N)
        return out


# ===================== temporal preprocessing (post-recon) ===================
from scipy.signal import iirnotch, butter, filtfilt


def apply_notch(stk, fr=440.0, freqs=(60, 120, 180), q=30.0):
    T = stk.shape[0]
    x = stk.reshape(T, -1).astype(np.float32)
    mu = x.mean(0, keepdims=True); x = x - mu
    for f0 in freqs:
        if f0 < fr / 2:
            b, a = iirnotch(f0, q, fr); x = filtfilt(b, a, x, axis=0)
    return (x + mu).reshape(stk.shape).astype(np.float32)


def apply_highpass(stk, fr=440.0, cutoff=2.0, order=3):
    T = stk.shape[0]
    x = stk.reshape(T, -1).astype(np.float32)
    mu = x.mean(0, keepdims=True)
    b, a = butter(order, cutoff / (fr / 2), "high")
    x = filtfilt(b, a, x - mu, axis=0)
    return (x + mu).reshape(stk.shape).astype(np.float32)


def apply_decardio(stk, fr=440.0, lo=0.8, hi=8.0):
    """Regress out the band-limited COMMON-MODE (the old 'de-cardio'). Per pixel:
    subtract beta*gb where gb = band-passed global-mean trace. (We found this misses
    the <0.8Hz drift — toggle it to SEE that vs high-pass.)"""
    T = stk.shape[0]
    x = stk.reshape(T, -1).astype(np.float32)
    g = x.mean(1)                                          # global common-mode trace
    b, a = butter(2, [lo / (fr / 2), hi / (fr / 2)], "band")
    gb = filtfilt(b, a, g - g.mean())
    denom = float((gb * gb).sum()) + 1e-9
    beta = (gb[:, None] * (x - x.mean(0, keepdims=True))).sum(0) / denom   # (H*W,)
    x = x - gb[:, None] * beta[None, :]
    return x.reshape(stk.shape).astype(np.float32)


def apply_motion(stk, upsample=10):
    """Rigid per-frame registration to the window mean via phase correlation.
    Returns (corrected_stack, shifts[N,2]). Subpixel if scikit-image is present."""
    ref = stk.mean(0)
    try:
        from skimage.registration import phase_cross_correlation
        sub = True
    except Exception:
        sub = False
    out = np.empty_like(stk); shifts = np.zeros((stk.shape[0], 2), np.float32)
    for i in range(stk.shape[0]):
        if sub:
            sh, _, _ = phase_cross_correlation(ref, stk[i], upsample_factor=upsample,
                                               normalization=None)
        else:
            # integer-pixel fallback via FFT cross-power peak
            F = np.fft.fft2(ref) * np.conj(np.fft.fft2(stk[i]))
            cc = np.fft.ifft2(F / (np.abs(F) + 1e-12)).real
            p = np.unravel_index(np.argmax(cc), cc.shape)
            sh = np.array([p[0] if p[0] < cc.shape[0] // 2 else p[0] - cc.shape[0],
                           p[1] if p[1] < cc.shape[1] // 2 else p[1] - cc.shape[1]], float)
        shifts[i] = sh
        out[i] = ndi.shift(stk[i], sh, order=1, mode="nearest")
    return out, shifts


def preprocess(stk, fr=440.0, notch=False, hp=False, hp_cut=2.0,
               decardio=False, dc_band=(0.8, 8.0), motion=False):
    """Apply the chosen toggles IN ORDER motion→notch→decardio→highpass."""
    info = {}
    if motion:
        stk, sh = apply_motion(stk); info["motion_rms_px"] = float(np.sqrt((sh ** 2).sum(1)).mean())
    if notch:
        stk = apply_notch(stk, fr)
    if decardio:
        stk = apply_decardio(stk, fr, *dc_band)
    if hp:
        stk = apply_highpass(stk, fr, hp_cut)
    return stk, info


def flicker_map(stk):
    """Per-pixel temporal std = how much each pixel wobbles (drift+line+noise)."""
    return stk.std(0)


def drift_map(stk, fr=440.0, cut=2.0):
    """Per-pixel std of the LOW-FREQUENCY (<cut Hz) part = the slow drift/flicker,
    with shot noise filtered out. This is where notch/high-pass effects are visible."""
    T = stk.shape[0]
    x = stk.reshape(T, -1).astype(np.float32)
    mu = x.mean(0, keepdims=True)
    b, a = butter(3, cut / (fr / 2), "low")
    lf = filtfilt(b, a, x - mu, axis=0)
    return lf.std(0).reshape(stk.shape[1:])


def psd(trace, fr=440.0):
    x = np.asarray(trace, float); x = x - x.mean(); w = np.hanning(len(x))
    return np.fft.rfftfreq(len(x), 1 / fr), np.abs(np.fft.rfft(x * w)) ** 2


def sharpness(img):
    """High-frequency energy proxy: std of the Laplacian (bigger = sharper)."""
    lap = ndi.laplace(img.astype(np.float32))
    return float(lap.std())


if __name__ == "__main__":
    # quick self-test + a static montage so we can eyeball it headlessly
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    run = "/scratch/vsp7230/Voltage_Denoising/DRIVE/3-30-26-force1s-vis-stim/run2-1"
    pp = os.path.join(run, "splat_params.json")
    acq = sys.argv[1] if len(sys.argv) > 1 else "00001"
    print("loading cloud...", flush=True)
    C = Cloud(run, acq, pp, navg=200)
    print(f"grid {C.fy}x{C.fx}, {len(C.vals)} samples, up={C.up}", flush=True)
    imgs = [("splatting (lab)", C.splat()),
            ("RBF kriging (tps, k16)", C.rbf("thin_plate_spline", k=16)),
            ("RBF gauss eps1.78 nug1", C.rbf("gaussian", epsilon=1.78, smoothing=1.0, k=24)),
            ("local OK (gauss)", C.ok("gaussian", nugget=1.0, k=12))]
    fig, ax = plt.subplots(1, len(imgs), figsize=(4.4 * len(imgs), 3.6))
    for a, (nm, im) in zip(ax, imgs):
        lo, hi = np.percentile(im, [1, 99.5])
        a.imshow(im, cmap="gray", vmin=lo, vmax=hi, aspect="auto")
        a.set_title(f"{nm}\nsharp={sharpness(im):.2f}", fontsize=9); a.axis("off")
    fig.suptitle(f"krig_backend self-test — run2-1 acq {acq} (mean of 200)", fontsize=11)
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    out = "/scratch/vsp7230/Voltage_Denoising/figs/krig_backend_selftest.png"
    fig.savefig(out, dpi=130, bbox_inches="tight")
    print("wrote", out, flush=True)

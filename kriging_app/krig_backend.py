"""krig_backend.py — PORTABLE recon engine (no cluster paths, no raw data, no lab repo).

Loads a small precomputed BUNDLE (.npz) holding the temporal-mean scattered sample
cloud + a short splatted preview window, then computes kriging live on the cloud:
  * splat()  — lab gaussian normalized-convolution (reference; shows the bars)
  * rbf()    — scipy RBFInterpolator local kriging (kernel/epsilon/smoothing/k)
  * ok()     — true LOCAL Ordinary Kriging (variogram nugget/sill/range, cached kNN)
Plus temporal preprocessing (notch / high-pass / de-cardio / motion) on the window.

Bundles are made on the cluster with make_bundles.py and shipped in ./data.
Pure numpy/scipy — runs on any desktop.
"""
import numpy as np
import scipy.ndimage as ndi
from scipy.spatial import cKDTree
from scipy.interpolate import RBFInterpolator
from scipy.signal import iirnotch, butter, filtfilt


def variogram(h, nugget, sill, rng, model="gaussian"):
    h = np.asarray(h, np.float64); rng = max(float(rng), 1e-6)
    if model == "gaussian":
        g = sill * (1.0 - np.exp(-(h * h) / (rng * rng)))
    elif model == "exponential":
        g = sill * (1.0 - np.exp(-h / rng))
    elif model == "spherical":
        hr = np.clip(h / rng, 0, 1); g = sill * (1.5 * hr - 0.5 * hr ** 3)
    elif model == "linear":
        g = sill * np.clip(h / rng, 0, 1)
    else:
        raise ValueError(f"unknown variogram model {model}")
    return g + nugget * (h > 0)


class Cloud:
    """Mean sample cloud + cached kNN geometry, loaded from a portable bundle."""

    @classmethod
    def from_raw(cls, raw_tif, params_path, navg=1000, win=96, win_start=0, win_ds=2, kmax=24):
        """Build the cloud (+ preview window) straight from a local raw ScanImage .tif
        + its splat_params.json — the splatgui-style 'Browse' path. Needs geometry.py.
        navg = frames averaged into the values; ≈1000 matches the full-stack mean image."""
        import os
        from geometry import build_cloud, splat_window
        pts, vals, n_y, n_x, up, fy, fx, sigma_px, P, v_anchors = build_cloud(raw_tif, params_path, navg)
        self = cls.__new__(cls)
        self.pts = pts.astype(np.float64); self.vals = vals.astype(np.float64)
        self.v_anchors = v_anchors.astype(np.float64)   # (K,N) per-frame vertical positions
        self.n_y, self.n_x, self.up = n_y, n_x, up
        self.fy, self.fx = fy, fx
        self.sigma_px = float(sigma_px)
        self.lo, self.hi = float(self.vals.min()), float(self.vals.max())
        self.fr = 440.0
        win_stk = splat_window(raw_tif, P, win_start, win)
        if win_ds > 1:
            T, H, W = win_stk.shape; f = win_ds; H2, W2 = H // f, W // f
            win_stk = win_stk[:, :H2 * f, :W2 * f].reshape(T, H2, f, W2, f).mean((2, 4)).astype(np.float32)
        self.window = win_stk; self.win_ds = win_ds
        self.label = os.path.basename(raw_tif)
        # keep the raw source so the smooth per-frame render can re-read frames on demand
        self.raw_tif = raw_tif; self.params = params_path; self._P = P; self.navg = navg
        self.kmax = kmax
        self._build_query(); self._build_knn()
        # SPLAT reference = lab-exact per-frame splat average over navg frames (clean, dense
        # — corr≈1.0 with the lab _splatted mean), NOT the textured single-cloud splat.
        self._splat_cache = splat_window(raw_tif, P, win_start, navg).mean(0).astype(np.float32)
        return self

    @classmethod
    def from_bundle(cls, path, kmax=24):
        z = np.load(path, allow_pickle=False)
        self = cls.__new__(cls)
        self.pts = z["pts"].astype(np.float64)
        self.vals = z["vals"].astype(np.float64)
        # per-frame vertical positions for the smooth per-frame render (None on legacy bundles)
        self.v_anchors = z["v_anchors"].astype(np.float64) if "v_anchors" in z.files else None
        self.n_y, self.n_x, self.up = int(z["n_y"]), int(z["n_x"]), int(z["up"])
        self.fy, self.fx = int(z["fy"]), int(z["fx"])
        self.sigma_px = float(z["sigma_px"])
        self.lo, self.hi = float(z["lo"]), float(z["hi"])
        self.fr = float(z["fr"]) if "fr" in z else 440.0
        self.window = z["window"].astype(np.float32) if "window" in z.files else None
        self.win_ds = int(z["win_ds"]) if "win_ds" in z.files else 1
        self.label = str(z["label"]) if "label" in z.files else path
        # bundles carry no raw frames -> the smooth per-frame render is unavailable
        self.raw_tif = None; self.params = None; self._P = None; self.navg = None
        self.kmax = kmax
        self._build_query(); self._build_knn()
        # the SPLAT reference panel = the lab-exact per-frame splat average if the bundle
        # carries it (clean, dense, matches the lab _splatted mean); fall back to the old
        # single-cloud splat (which has scan-row texture/cuts) only for legacy bundles.
        self._splat_cache = (z["mean_im"].astype(np.float32)
                             if "mean_im" in z.files else self._splat())
        return self

    def _build_query(self):
        gy = (np.arange(self.fy) + 0.5) * self.up
        gx = (np.arange(self.fx) + 0.5) * self.up
        GY, GX = np.meshgrid(gy, gx, indexing="ij")
        self.query = np.column_stack([GY.ravel(), GX.ravel()]).astype(np.float64)

    def _build_knn(self):
        tree = cKDTree(self.pts)
        d0, idx = tree.query(self.query, k=self.kmax)
        self.idx, self.d0 = idx, d0
        nc = self.pts[idx]
        diff = nc[:, :, None, :] - nc[:, None, :, :]
        self.D = np.sqrt((diff * diff).sum(-1))
        self.vals_nb = self.vals[idx]

    # --- recon methods --------------------------------------------------------
    def _splat(self):
        ii = np.clip(self.pts[:, 0], 0, self.n_y - 1).astype(np.int64)
        jj = np.clip(self.pts[:, 1], 0, self.n_x - 1).astype(np.int64)
        idx = ii * self.n_x + jj
        num = np.bincount(idx, self.vals, self.n_y * self.n_x).reshape(self.n_y, self.n_x)
        den = np.bincount(idx, None, self.n_y * self.n_x).reshape(self.n_y, self.n_x)
        s = self.sigma_px * self.up
        nsf = ndi.gaussian_filter(num.astype(np.float32), s)
        dsf = ndi.gaussian_filter(den.astype(np.float32), s)
        img = nsf / np.maximum(dsf, 1e-18)
        img = ndi.zoom(img, 1.0 / self.up, order=1)[:self.fy, :self.fx]
        return np.clip(img, self.lo, self.hi).astype(np.float32)

    def splat(self):
        return self._splat_cache

    def rbf(self, kernel="gaussian", epsilon=1.78, smoothing=1.0, k=16):
        kw = {} if kernel in {"cubic", "linear", "quintic", "thin_plate_spline"} \
            else {"epsilon": float(epsilon)}
        img = None
        for nug in (float(smoothing), 1e-3, 1e-2, 1e-1, 1.0):
            try:
                r = RBFInterpolator(self.pts, self.vals, neighbors=int(k),
                                    kernel=kernel, smoothing=nug, **kw)
                img = r(self.query).reshape(self.fy, self.fx); break
            except np.linalg.LinAlgError:
                continue
        if img is None:
            img = np.full((self.fy, self.fx), self.vals.mean(), np.float32)
        return np.clip(img, self.lo, self.hi).astype(np.float32)

    def has_perframe(self):
        """True if this cloud carries the per-frame anchor positions needed for the
        smooth render (all raw-loaded clouds; bundles baked by a recent make_bundles)."""
        return getattr(self, "v_anchors", None) is not None

    def rbf_perframe(self, kernel="gaussian", epsilon=1.78, smoothing=1.0,
                     k=16, post_sigma=0.8, progress=None):
        """SMOOTH per-frame kriging: krige each anchor frame with ITS OWN positions
        (v from self.v_anchors, shared u) and the denoised window-mean values, then
        AVERAGE the images. The single mean cloud (rbf) is grainy because its sample
        positions sit at one EOD phase → fixed gaps; averaging several frames' position
        sets dithers that out → the band-free smooth mean the MIP figures show. Slower
        (~K solves) so it is an on-demand 'final render', not a live-slider path.

        post_sigma>0 applies a light gaussian AFTER averaging: with a finite anchor count
        the frames sample only K discrete EOD phases, leaving faint medium-scale/scan-row
        patchiness that the kriging NUGGET cannot remove (it's spatial structure, not
        per-sample noise); a ~0.8 px blur erases it while keeping the cells. Falls back to
        the single-cloud rbf() if no anchors are present."""
        if not self.has_perframe():
            return self.rbf(kernel=kernel, epsilon=epsilon, smoothing=smoothing, k=k)
        kw = {} if kernel in {"cubic", "linear", "quintic", "thin_plate_spline"} \
            else {"epsilon": float(epsilon)}
        u = self.pts[:, 1]
        acc = np.zeros((self.fy, self.fx), np.float64)
        K = len(self.v_anchors)
        for i, v in enumerate(self.v_anchors):
            pts = np.column_stack([v, u])
            img = None
            for nug in (float(smoothing), max(float(smoothing), 1e-3), 1e-2, 1e-1, 1.0):
                try:
                    r = RBFInterpolator(pts, self.vals, neighbors=int(k),
                                        kernel=kernel, smoothing=nug, **kw)
                    img = r(self.query).reshape(self.fy, self.fx); break
                except np.linalg.LinAlgError:
                    continue
            if img is None:
                img = np.full((self.fy, self.fx), self.vals.mean(), np.float64)
            acc += img
            if progress is not None:
                progress(i + 1, K)
        out = acc / K
        if post_sigma and post_sigma > 0:
            out = ndi.gaussian_filter(out, float(post_sigma))
        return np.clip(out, self.lo, self.hi).astype(np.float32)

    def idw(self, power=2.0, k=8):
        """Inverse-distance weighting on the mean cloud, using the cached kNN geometry.
        weight = 1/d^power over the k nearest samples; an exact hit (d==0) takes that
        sample. Sharper than kriging (no smoothing solve), noisier."""
        k = int(min(k, self.kmax))
        d = self.d0[:, :k]; vnb = self.vals_nb[:, :k]
        w = 1.0 / (d ** float(power) + 1e-12)
        exact = d[:, 0] < 1e-9                       # query sits on a sample
        est = (w * vnb).sum(1) / w.sum(1)
        est[exact] = vnb[exact, 0]
        return np.clip(est.reshape(self.fy, self.fx), self.lo, self.hi).astype(np.float32)

    def nearest(self):
        """k=1 nearest-neighbour (Voronoi) interpolation — sharpest, noisiest, hole-free."""
        est = self.vals_nb[:, 0]
        return np.clip(est.reshape(self.fy, self.fx), self.lo, self.hi).astype(np.float32)

    def ok(self, model="gaussian", nugget=1.0, sill=None, rng=None, k=12):
        k = int(min(k, self.kmax))
        if sill is None:
            sill = float(self.vals.var())
        if rng is None:
            rng = 1.5 * self.up
        D, d0, vnb = self.D[:, :k, :k], self.d0[:, :k], self.vals_nb[:, :k]
        Q = D.shape[0]
        G = variogram(D, nugget, sill, rng, model)
        di = np.arange(k); G[:, di, di] = 0.0
        g0 = variogram(d0, nugget, sill, rng, model)
        A = np.empty((Q, k + 1, k + 1), np.float64)
        A[:, :k, :k] = G; A[:, :k, k] = 1.0; A[:, k, :k] = 1.0; A[:, k, k] = 0.0
        b = np.empty((Q, k + 1, 1), np.float64); b[:, :k, 0] = g0; b[:, k, 0] = 1.0
        A[:, di, di] += 1e-9
        try:
            w = np.linalg.solve(A, b)[:, :, 0]
        except np.linalg.LinAlgError:
            A[:, di, di] += 1e-3; w = np.linalg.solve(A, b)[:, :, 0]
        est = (w[:, :k] * vnb).sum(1)
        return np.clip(est.reshape(self.fy, self.fx), self.lo, self.hi).astype(np.float32)

    # --- smooth per-frame render (reference quality, needs the raw tif) --------
    def has_raw(self):
        """True if this cloud was built from a raw .tif, so the smooth per-frame render
        can re-read frames. Bundles carry no raw frames -> False."""
        return getattr(self, "raw_tif", None) is not None

    # Each _*_pts krige ONE frame's cloud (pts, val). query=None -> the full recon grid
    # (returns an (fy,fx) image, used by perframe_from_raw); pass a custom query (M,2) to
    # reconstruct ONLY those points (returns a flat (M,) vector, used by roi_series).
    def _q(self, query):
        return (self.query, True) if query is None else (np.asarray(query, np.float64), False)

    def _shape(self, est, grid):
        return est.reshape(self.fy, self.fx) if grid else est

    def _rbf_pts(self, pts, val, kernel="gaussian", epsilon=1.78, smoothing=1.0, k=16, query=None):
        kw = {} if kernel in {"cubic", "linear", "quintic", "thin_plate_spline"} \
            else {"epsilon": float(epsilon)}
        q, grid = self._q(query)
        r = RBFInterpolator(pts, val, neighbors=min(int(k), len(val)),
                            kernel=kernel, smoothing=float(smoothing), **kw)
        return self._shape(r(q), grid)

    def _ok_pts(self, pts, val, model="gaussian", nugget=1.0, sill=None, rng=None, k=12, query=None):
        if sill is None:
            sill = float(val.var())
        if rng is None:
            rng = 1.5 * self.up
        q, grid = self._q(query)
        k = int(min(k, len(pts)))
        d0, idx = cKDTree(pts).query(q, k=k)
        if k == 1:                                        # scipy squeezes the neighbour axis
            d0, idx = d0[:, None], idx[:, None]
        nb = pts[idx]; vnb = val[idx]
        diff = nb[:, :, None, :] - nb[:, None, :, :]
        D = np.sqrt((diff * diff).sum(-1))
        Q = D.shape[0]; di = np.arange(k)
        G = variogram(D, nugget, sill, rng, model); G[:, di, di] = 0.0
        g0 = variogram(d0, nugget, sill, rng, model)
        A = np.empty((Q, k + 1, k + 1), np.float64)
        A[:, :k, :k] = G; A[:, :k, k] = 1.0; A[:, k, :k] = 1.0; A[:, k, k] = 0.0
        b = np.empty((Q, k + 1, 1), np.float64); b[:, :k, 0] = g0; b[:, k, 0] = 1.0
        A[:, di, di] += 1e-9
        try:
            w = np.linalg.solve(A, b)[:, :, 0]
        except np.linalg.LinAlgError:
            A[:, di, di] += 1e-3; w = np.linalg.solve(A, b)[:, :, 0]
        return self._shape((w[:, :k] * vnb).sum(1), grid)

    def _idw_pts(self, pts, val, power=2.0, k=8, query=None):
        q, grid = self._q(query)
        k = int(min(k, len(pts)))
        d, idx = cKDTree(pts).query(q, k=k)
        if k == 1:
            d, idx = d[:, None], idx[:, None]
        w = 1.0 / (d ** float(power) + 1e-12)
        est = (w * val[idx]).sum(1) / w.sum(1)
        exact = d[:, 0] < 1e-9
        est[exact] = val[idx][exact, 0]
        return self._shape(est, grid)

    def _nearest_pts(self, pts, val, query=None):
        q, grid = self._q(query)
        _, idx = cKDTree(pts).query(q, k=1)
        return self._shape(val[idx], grid)

    def _frame_clouds(self, nframes):
        """Read `nframes` raw frames ONCE and return a cached list of (pts, val) scattered
        clouds — so repeated per-frame renders at the same nframes (e.g. while tuning
        method params) skip the raw read + demux and only re-solve. Bundles have no raw."""
        if not self.has_raw():
            raise RuntimeError("per-frame render needs a raw .tif load (bundle has no frames)")
        key = int(nframes)
        cache = getattr(self, "_fc_cache", None)
        if cache is None:
            cache = self._fc_cache = {}
        if key in cache:
            return cache[key]
        from geometry import read_window, build_scan_model, positions
        P = self._P
        series = read_window(self.raw_tif, 0, key)
        dl = P["preprocessing"]["drop_lines"]
        if dl > 0:
            series = series[:, :, dl:, :]
        _, _, n_lines, n_line = series.shape
        sm, n_y, n_x, up, amp, phase = build_scan_model(P, n_lines, n_line)
        clouds = []
        for f in range(len(series)):
            v, u, s = positions(series[f], sm, amp, phase)
            clouds.append((np.column_stack([v.ravel(), u.ravel()]).astype(np.float64),
                           s.ravel().astype(np.float64)))
        cache[key] = clouds
        return clouds

    def perframe_from_raw(self, which="rbf", nframes=48, progress=None, **kw):
        """SMOOTH recon straight from the raw tif: reconstruct EACH of `nframes` frames from
        its OWN sample positions AND values, then average the images. which='rbf'
        (kernel/epsilon/smoothing/k), 'ok' (model/nugget/sill/rng/k), 'idw' (power/k) or
        'nearest' (no params).

        Each frame's EOD phase differs, so averaging the per-frame images washes out the
        scan-row sampling pattern a single frozen cloud bakes in (the 'blocky' look). Because
        it uses each frame's OWN values (not one shared mean vector) it does NOT leave a
        checkerboard. Frame clouds are cached (see _frame_clouds) so re-rendering at the same
        nframes while tuning params only re-solves. Needs a raw load (bundles -> raises)."""
        clouds = self._frame_clouds(nframes)
        solver = {"rbf": self._rbf_pts, "ok": self._ok_pts,
                  "idw": self._idw_pts, "nearest": self._nearest_pts}[which]
        acc = np.zeros((self.fy, self.fx), np.float64)
        N = len(clouds)
        for i, (pts, val) in enumerate(clouds):
            acc += solver(pts, val, **kw)
            if progress is not None:
                progress(i + 1, N)
        return np.clip(acc / N, self.lo, self.hi).astype(np.float32)

    def roi_series(self, which, query, w0, w1, progress=None, **kw):
        """Per-frame reconstruct ONLY `query` points (M,2) over raw frames [w0, w1) with the
        current method+params, returning (M, F). This is the live tuned-config path for the
        Spikes & SNR tab: reconstructing a single ROI's ~2k pixels (not the ~57k full grid)
        is ~25x cheaper, so epsilon/nugget/method flow to the ROI waveform. Needs a raw load.

        Uses each frame's OWN sample values (single-frame recon), so the resulting trace is a
        genuine per-frame ROI waveform — the same object the precomputed recon tifs hold, but
        at whatever params you dialed in."""
        if not self.has_raw():
            raise RuntimeError("roi_series needs a raw .tif load (bundle has no frames)")
        from geometry import read_window, build_scan_model, positions
        P = self._P
        series = read_window(self.raw_tif, int(w0), int(w1))   # read_window end is ABSOLUTE
        dl = P["preprocessing"]["drop_lines"]
        if dl > 0:
            series = series[:, :, dl:, :]
        _, _, n_lines, n_line = series.shape
        sm, n_y, n_x, up, amp, phase = build_scan_model(P, n_lines, n_line)
        solver = {"rbf": self._rbf_pts, "ok": self._ok_pts,
                  "idw": self._idw_pts, "nearest": self._nearest_pts}[which]
        q = np.asarray(query, np.float64)
        F = len(series)
        out = np.empty((len(q), F), np.float32)
        for f in range(F):
            v, u, s = positions(series[f], sm, amp, phase)
            pts = np.column_stack([v.ravel(), u.ravel()]).astype(np.float64)
            out[:, f] = solver(pts, s.ravel().astype(np.float64), query=q, **kw)
            if progress is not None:
                progress(f + 1, F)
        return out

    def recon_stack(self, which, w0, w1, progress=None, **kw):
        """Per-frame FULL-GRID recon of raw frames [w0, w1) with the current method+params →
        (F, fy, fx) stack. This is the tuned recon as a temporal MOVIE, so the preprocessing tab
        can clean it (notch / high-pass / de-cardio) and show the final recon MEAN + spike-window
        MIP before vs after. Same single-frame recon as roi_series/perframe_from_raw but kept as
        a stack instead of averaged/queried. Cost ≈ F × one full-grid solve (idw/nearest ~30–70
        ms/frame, RBF ~1 s/frame), so the GUI runs it on a worker thread. Needs a raw load."""
        if not self.has_raw():
            raise RuntimeError("recon_stack needs a raw .tif load (bundle has no frames)")
        from geometry import read_window, build_scan_model, positions
        P = self._P
        series = read_window(self.raw_tif, int(w0), int(w1))   # read_window end is ABSOLUTE
        dl = P["preprocessing"]["drop_lines"]
        if dl > 0:
            series = series[:, :, dl:, :]
        _, _, n_lines, n_line = series.shape
        sm, n_y, n_x, up, amp, phase = build_scan_model(P, n_lines, n_line)
        solver = {"rbf": self._rbf_pts, "ok": self._ok_pts,
                  "idw": self._idw_pts, "nearest": self._nearest_pts}[which]
        F = len(series)
        out = np.empty((F, self.fy, self.fx), np.float32)
        for f in range(F):
            v, u, s = positions(series[f], sm, amp, phase)
            pts = np.column_stack([v.ravel(), u.ravel()]).astype(np.float64)
            out[f] = solver(pts, s.ravel().astype(np.float64), query=None, **kw)   # full grid
            if progress is not None:
                progress(f + 1, F)
        return out

    def preview_window(self):
        """The shipped splatted preview window (T,h,w) for the preprocessing tab."""
        if self.window is None:
            raise RuntimeError("bundle has no preview window")
        return self.window


# ===================== temporal preprocessing (post-recon) ===================
def apply_notch(stk, fr=440.0, freqs=(60, 120, 180), q=30.0):
    T = stk.shape[0]; x = stk.reshape(T, -1).astype(np.float32)
    mu = x.mean(0, keepdims=True); x = x - mu
    for f0 in freqs:
        if f0 < fr / 2:
            b, a = iirnotch(f0, q, fr); x = filtfilt(b, a, x, axis=0)
    return (x + mu).reshape(stk.shape).astype(np.float32)


def apply_highpass(stk, fr=440.0, cutoff=2.0, order=3):
    T = stk.shape[0]; x = stk.reshape(T, -1).astype(np.float32)
    mu = x.mean(0, keepdims=True)
    b, a = butter(order, cutoff / (fr / 2), "high")
    x = filtfilt(b, a, x - mu, axis=0)
    return (x + mu).reshape(stk.shape).astype(np.float32)


def apply_decardio(stk, fr=440.0, lo=0.8, hi=8.0):
    T = stk.shape[0]; x = stk.reshape(T, -1).astype(np.float32)
    g = x.mean(1)
    b, a = butter(2, [lo / (fr / 2), hi / (fr / 2)], "band")
    gb = filtfilt(b, a, g - g.mean()); denom = float((gb * gb).sum()) + 1e-9
    beta = (gb[:, None] * (x - x.mean(0, keepdims=True))).sum(0) / denom
    return (x - gb[:, None] * beta[None, :]).reshape(stk.shape).astype(np.float32)


def apply_motion(stk, upsample=10):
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
            F = np.fft.fft2(ref) * np.conj(np.fft.fft2(stk[i]))
            cc = np.fft.ifft2(F / (np.abs(F) + 1e-12)).real
            p = np.unravel_index(np.argmax(cc), cc.shape)
            sh = np.array([p[0] if p[0] < cc.shape[0] // 2 else p[0] - cc.shape[0],
                           p[1] if p[1] < cc.shape[1] // 2 else p[1] - cc.shape[1]], float)
        shifts[i] = sh; out[i] = ndi.shift(stk[i], sh, order=1, mode="nearest")
    return out, shifts


def preprocess(stk, fr=440.0, notch=False, hp=False, hp_cut=2.0,
               decardio=False, dc_band=(0.8, 8.0), motion=False):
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


def drift_map(stk, fr=440.0, cut=2.0):
    T = stk.shape[0]; x = stk.reshape(T, -1).astype(np.float32)
    mu = x.mean(0, keepdims=True)
    b, a = butter(3, cut / (fr / 2), "low")
    lf = filtfilt(b, a, x - mu, axis=0)
    return lf.std(0).reshape(stk.shape[1:])


def psd(trace, fr=440.0):
    x = np.asarray(trace, float); x = x - x.mean(); w = np.hanning(len(x))
    return np.fft.rfftfreq(len(x), 1 / fr), np.abs(np.fft.rfft(x * w)) ** 2


def sharpness(img):
    return float(ndi.laplace(img.astype(np.float32)).std())


def scan_row_band(img, lo_cpp=0.06, hi_cpp=0.14):
    """Scan-row banding index: peak vertical-frequency power in the splatting
    scan-row band (~0.1 cyc/px) relative to background. >~2 = visibly banded.

    Measures along the FOV-height axis (rows) and confines the search to the
    scan-row band [lo_cpp, hi_cpp] cyc/px so it does NOT get fooled by the
    large-scale anatomy gradient at very low frequency (the auto-peak bug:
    once kriging removes the 10px band, the dominant freq jumps to ~75px and a
    naive 'find the tallest peak' index reads HIGH despite a clean image)."""
    m = np.nan_to_num(np.asarray(img, np.float64))
    m = m - m.mean()
    n = m.shape[0]
    F = np.abs(np.fft.rfft(m, axis=0)).mean(1)
    freqs = np.fft.rfftfreq(n, d=1.0)                # cycles per pixel
    bg = np.median(F[freqs >= 0.02]) + 1e-12         # background excludes DC/anatomy
    band = (freqs >= lo_cpp) & (freqs <= hi_cpp)
    if not band.any():
        return 0.0
    return float(F[band].max() / bg)

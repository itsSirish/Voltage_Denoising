"""geometry.py — vendored EOD-accelerated-2P splatting geometry (self-contained).

Lets the desktop app turn a raw ScanImage .tif + splat_params.json into the scattered
sample cloud (and a preview window) WITHOUT the lab repo or cluster. Functions are
faithful ports of shohamlab/eo-accelerated-2p (splatting.py / utils.py).
"""
import copy, json, os
import numpy as np
import tifffile
import scipy.ndimage as ndi

DEFAULT_PARAMS = {
    "preprocessing": {"drop_lines": 1, "n_frames": None},
    "splatting": {
        "eod_n_spots": 9, "eod_amplitude": -5.5 / 180,
        "eod_phase_rad": [np.pi / 3.5, -np.pi / 3.5],
        "reso_phase_shift_px": [0, 0], "reso_temporal_fill_fraction": 0.73,
        "scan_aspect": 2.0, "splat_sigma_px": 0.8, "splat_grid_upsample_factor": 2,
        "eod_intensity_correction": True, "impute_missing": True, "use_multiprocessing": True,
    },
}


def load_params(path):
    """Load splat_params.json merged over DEFAULT_PARAMS (faithful to lab load_params)."""
    def merge(dst, src):
        for k, v in src.items():
            if isinstance(v, dict) and isinstance(dst.get(k), dict):
                merge(dst[k], v)
            else:
                dst[k] = v
        return dst
    params = copy.deepcopy(DEFAULT_PARAMS)
    if path is None:
        user = {}
    elif isinstance(path, dict):
        user = path
    else:
        with open(path) as f:
            user = json.load(f)
    for key in list(user.keys()):
        if key not in params:
            del user[key]
        elif isinstance(user[key], dict) and isinstance(params[key], dict):
            for sk in list(user[key].keys()):
                if sk not in params[key]:
                    del user[key][sk]
    merge(params, user)
    s = params["splatting"]
    for f in ("eod_phase_rad", "reso_phase_shift_px"):
        if isinstance(s.get(f), list):
            s[f] = tuple(s[f])
    return params


def osc_matched_filt(x, w=None, phase_shift=0.0):
    x = np.asarray(x, float); N = x.size
    if N == 0:
        return x, w
    n = np.arange(N)
    with np.errstate(invalid="ignore"):
        x0 = x - np.mean(x)
    win = np.hanning(N)
    if w is None:
        X = np.fft.rfft(x0 * win); mag = np.abs(X)
        k = int(np.argmax(mag[1:]) + 1); delta = 0.0
        if 1 <= k < (mag.size - 1):
            a, b, c = mag[k - 1], mag[k], mag[k + 1]; denom = (a - 2.0 * b + c)
            if abs(denom) > 1e-24:
                delta = float(np.clip(0.5 * (a - c) / denom, -0.5, 0.5))
        w = 2.0 * np.pi * (k + delta) / N
    Xw = np.dot(x0 * win, np.exp(-1j * w * n)); win_sum = float(np.sum(win))
    if win_sum <= 0:
        return np.zeros_like(x0), w
    A = (2.0 / win_sum) * np.abs(Xw); phi = np.angle(Xw)
    return A * np.cos(w * n + phi + phase_shift), w


def read_window(path, start, end):
    """Frames [start,end) from an interleaved ScanImage tif -> (N,2,L,S) float32."""
    with tifffile.TiffFile(path) as tf:
        n = len(tf.pages)
        keys = list(range(max(0, 2 * start), min(2 * end, n - (n % 2))))
        arr = tf.asarray(key=keys)
    return arr.reshape(arr.shape[0] // 2, 2, *arr.shape[1:]).astype(np.float32)


def build_scan_model(P, n_lines, n_line):
    s = P["splatting"]; up = s["splat_grid_upsample_factor"]
    n_y = int(n_lines * s["eod_n_spots"] * up); n_x = int(n_y * s["scan_aspect"])
    n_modeled = int(n_line / s["reso_temporal_fill_fraction"]); n_blank = n_modeled - n_line
    n_total = int(n_lines * n_modeled); fillw = np.sin(s["reso_temporal_fill_fraction"] * np.pi / 2)
    t = np.arange(n_total); y = np.linspace(0, n_y, n_total)
    x = np.cos(np.pi / n_modeled * t) / fillw; x = (x + 1.0) / 2.0 * n_x
    rps = s["reso_phase_shift_px"]
    odd = (np.arange(n_line) + n_blank / 2 - rps[0]).astype(int)
    even = (np.arange(n_line) + n_blank / 2 + rps[1]).astype(int)
    sm = np.zeros((n_lines, n_line, 2), np.float32)
    for i in range(n_lines):
        m = even if i % 2 == 0 else odd
        sm[i, :, 0] = y[m + i * n_modeled]; sm[i, :, 1] = x[m + i * n_modeled]
    return sm, n_y, n_x, up, float(s["eod_amplitude"]) * n_y, tuple(s["eod_phase_rad"])


def positions(frame, sm, eod_amp_px, eod_phase):
    v = sm[:, :, 0].astype(np.float32, copy=True); u = sm[:, :, 1]
    s = np.empty(v.shape, np.float32); freq = None
    for i in range(frame.shape[1]):
        le = frame[1, i, :]
        le, freq = osc_matched_filt(le, freq, phase_shift=eod_phase[i % 2])
        le = (le - le.min()) / (le.max() - le.min() + 1e-12) - 0.5
        le = (eod_amp_px * le).astype(np.float32)
        if i % 2 == 0:
            v[i, :] += le; s[i, :] = frame[0, i, :]
        else:
            v[i, :] += le[::-1]; s[i, :] = frame[0, i, ::-1]
    return v, u, s


def _gauss_splat(v, u, s, n_y, n_x, up, fy, fx, sigma_px):
    ii = np.clip(v, 0, n_y - 1).astype(np.int64).ravel()
    jj = np.clip(u, 0, n_x - 1).astype(np.int64).ravel()
    idx = ii * n_x + jj
    num = np.bincount(idx, s.ravel(), n_y * n_x).reshape(n_y, n_x)
    den = np.bincount(idx, None, n_y * n_x).reshape(n_y, n_x)
    sig = sigma_px * up
    nsf = ndi.gaussian_filter(num.astype(np.float32), sig)
    dsf = ndi.gaussian_filter(den.astype(np.float32), sig)
    img = nsf / np.maximum(dsf, 1e-18)
    return ndi.zoom(img, 1.0 / up, order=1)[:fy, :fx]


def build_cloud(raw_tif, params_path, navg=1000, kframes=12):
    """-> (pts(N,2), vals(N), n_y,n_x,up,fy,fx, sigma_px, P, v_anchors(K,N)). Positions
    from a reference frame (averaging per-frame positions collapses the wandering EOD
    spread onto scan lines = false bars), values averaged across `navg` frames to
    suppress shot noise. Cleanliness of the kriged mean image is dominated by navg:
    navg≈1000 matches the full-stack mean projection; navg≈200 is visibly grainy.

    v_anchors = the VERTICAL (EOD) sample positions of `kframes` anchor frames spread
    across the window. The horizontal u is fixed by the scan model (frame-invariant), so
    only v is returned; pair each row with the cloud's shared u (= pts[:,1]). These let a
    consumer krige each anchor frame's own positions and AVERAGE the images (per-frame
    kriging) to get the smooth, band-free mean the lab per-frame splat produces — the
    single frozen cloud alone is grainy because its positions sit at one EOD phase."""
    P = load_params(params_path)
    series = read_window(raw_tif, 0, navg)
    dl = P["preprocessing"]["drop_lines"]
    if dl > 0:
        series = series[:, :, dl:, :]
    _, _, n_lines, n_line = series.shape
    sm, n_y, n_x, up, eod_amp_px, eod_phase = build_scan_model(P, n_lines, n_line)
    nfr = series.shape[0]
    ref = nfr // 2
    anchors = set(np.linspace(0, nfr - 1, int(kframes)).astype(int).tolist())
    v_ref = u_ref = None
    v_anchor = {}
    asv = None
    for f in range(nfr):
        v, u, s = positions(series[f], sm, eod_amp_px, eod_phase)
        asv = s.astype(np.float64) if asv is None else asv + s
        if f == ref:
            v_ref, u_ref = v, u
        if f in anchors:
            v_anchor[f] = v.ravel().astype(np.float32)
    s = asv / nfr
    pts = np.column_stack([v_ref.ravel(), u_ref.ravel()]).astype(np.float64)
    vals = s.ravel().astype(np.float64)
    v_anchors = np.stack([v_anchor[f] for f in sorted(v_anchor)])   # (K, N) float32
    return (pts, vals, n_y, n_x, up, n_y // up, n_x // up,
            float(P["splatting"]["splat_sigma_px"]), P, v_anchors)


def splat_window(raw_tif, P, start, n):
    """Per-frame gaussian-splatted preview window -> (n, fy, fx)."""
    series = read_window(raw_tif, start, start + n)
    dl = P["preprocessing"]["drop_lines"]
    if dl > 0:
        series = series[:, :, dl:, :]
    _, _, n_lines, n_line = series.shape
    sm, n_y, n_x, up, eod_amp_px, eod_phase = build_scan_model(P, n_lines, n_line)
    fy, fx = n_y // up, n_x // up
    out = np.empty((series.shape[0], fy, fx), np.float32)
    sigma_px = float(P["splatting"]["splat_sigma_px"])
    for f in range(series.shape[0]):
        v, u, s = positions(series[f], sm, eod_amp_px, eod_phase)
        out[f] = _gauss_splat(v, u, s, n_y, n_x, up, fy, fx, sigma_px)
    return out

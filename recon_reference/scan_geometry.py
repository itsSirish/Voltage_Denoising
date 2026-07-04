"""scan_geometry.py -- decode a raw EOD-accelerated 2P acquisition into a scattered
sample cloud, WITHOUT any interpolation.

This is the "raw -> scattered samples" half of the pipeline. Every reconstruction
method in interpolators.py consumes its output; the method is the only thing that
changes downstream.

The scan-trajectory model and EOD matched-filter demux are faithful ports of
shohamlab/eo-accelerated-2p (splatting.py / utils.py) so the cloud produced here
matches the lab's `_splat_frame` sample positions exactly. Only numpy/scipy/tifffile
are required -- the lab repo is not needed.

Pipeline
--------
    raw ScanImage .tif  +  splat_params.json
        -> read_window()      interleaved pages -> (N, 2, n_lines, n_line) float32
        -> build_scan_model() resonant x-trajectory + EOD y-offset model  (once)
        -> frame_cloud()      per frame: scattered samples (pts, vals) at THIS frame's
                              EOD phase

Each frame is reconstructed on its own and the resulting images are AVERAGED (see the
recon_* method scripts). Reconstructing a single time-averaged cloud instead bakes the
scan-row sampling pattern into the image (blocky/grainy); per-frame reconstruction lets
the pattern average out, matching the lab's per-frame splat mean.

Samples are scattered points (row v, col u, intensity) on an upsampled grid of shape
(n_y, n_x); the reconstruction grid is (fy, fx) = grid downsampled by `up`. Feed a
frame's (pts, vals) + Grid.centres() to any interpolator.
"""
import copy
import json

import numpy as np
import tifffile


# Lab defaults; a splat_params.json overrides the keys it specifies (see load_params).
DEFAULT_PARAMS = {
    "preprocessing": {"drop_lines": 1, "n_frames": None},
    "splatting": {
        "eod_n_spots": 9,
        "eod_amplitude": -5.5 / 180,
        "eod_phase_rad": [np.pi / 3.5, -np.pi / 3.5],
        "reso_phase_shift_px": [0, 0],
        "reso_temporal_fill_fraction": 0.73,
        "scan_aspect": 2.0,
        "splat_sigma_px": 0.8,
        "splat_grid_upsample_factor": 2,
        "eod_intensity_correction": True,
        "impute_missing": True,
    },
}


def load_params(path):
    """Load splat_params.json merged over DEFAULT_PARAMS (faithful to lab load_params).

    `path` may be a filename, a dict, or None (use defaults). Unknown keys in the file
    are dropped so a stray field can't silently change the model.
    """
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
    for key in list(user.keys()):                      # keep only known top-level keys
        if key not in params:
            del user[key]
        elif isinstance(user[key], dict) and isinstance(params[key], dict):
            for sk in list(user[key].keys()):          # ... and known sub-keys
                if sk not in params[key]:
                    del user[key][sk]
    merge(params, user)
    s = params["splatting"]
    for f in ("eod_phase_rad", "reso_phase_shift_px"):
        if isinstance(s.get(f), list):
            s[f] = tuple(s[f])
    return params


def osc_matched_filt(x, w=None, phase_shift=0.0):
    """Single-tone matched filter used to demodulate the EOD oscillation on a line.

    Estimates the dominant frequency `w` (parabolic-interpolated FFT peak) on the first
    call, then reuses it for every subsequent line so all lines share one EOD frequency.
    Returns (fitted_cosine, w).
    """
    x = np.asarray(x, float)
    N = x.size
    if N == 0:
        return x, w
    n = np.arange(N)
    with np.errstate(invalid="ignore"):
        x0 = x - np.mean(x)
    win = np.hanning(N)
    if w is None:
        X = np.fft.rfft(x0 * win)
        mag = np.abs(X)
        k = int(np.argmax(mag[1:]) + 1)
        delta = 0.0
        if 1 <= k < (mag.size - 1):                    # parabolic peak refinement
            a, b, c = mag[k - 1], mag[k], mag[k + 1]
            denom = (a - 2.0 * b + c)
            if abs(denom) > 1e-24:
                delta = float(np.clip(0.5 * (a - c) / denom, -0.5, 0.5))
        w = 2.0 * np.pi * (k + delta) / N
    Xw = np.dot(x0 * win, np.exp(-1j * w * n))
    win_sum = float(np.sum(win))
    if win_sum <= 0:
        return np.zeros_like(x0), w
    A = (2.0 / win_sum) * np.abs(Xw)
    phi = np.angle(Xw)
    return A * np.cos(w * n + phi + phase_shift), w


def read_window(path, start, end):
    """Frames [start, end) from an interleaved ScanImage tif -> (N, 2, n_lines, n_line).

    Pages alternate between the two channels (imaging, EOD-position), so frame f uses
    pages 2f and 2f+1. Returned float32 with axis order (frame, channel, line, sample).
    """
    with tifffile.TiffFile(path) as tf:
        n = len(tf.pages)
        keys = list(range(max(0, 2 * start), min(2 * end, n - (n % 2))))
        arr = tf.asarray(key=keys)
    return arr.reshape(arr.shape[0] // 2, 2, *arr.shape[1:]).astype(np.float32)


def build_scan_model(P, n_lines, n_line):
    """Static part of the sample geometry (identical for every frame).

    The resonant mirror sweeps x sinusoidally in time, so uniform-in-time samples land
    non-uniformly in x. This returns, for every (line, sample):
        sm[...,0] = base row  v0   (no EOD offset yet)
        sm[...,1] = column    u
    plus the upsampled grid size (n_y, n_x), upsample factor, and EOD amplitude/phase.
    """
    s = P["splatting"]
    up = s["splat_grid_upsample_factor"]
    n_y = int(n_lines * s["eod_n_spots"] * up)
    n_x = int(n_y * s["scan_aspect"])
    n_modeled = int(n_line / s["reso_temporal_fill_fraction"])
    n_blank = n_modeled - n_line
    n_total = int(n_lines * n_modeled)
    fillw = np.sin(s["reso_temporal_fill_fraction"] * np.pi / 2)
    t = np.arange(n_total)
    y = np.linspace(0, n_y, n_total)
    x = np.cos(np.pi / n_modeled * t) / fillw          # resonant sinusoid, time-uniform t
    x = (x + 1.0) / 2.0 * n_x                           # -> column in [0, n_x]
    rps = s["reso_phase_shift_px"]
    odd = (np.arange(n_line) + n_blank / 2 - rps[0]).astype(int)
    even = (np.arange(n_line) + n_blank / 2 + rps[1]).astype(int)
    sm = np.zeros((n_lines, n_line, 2), np.float32)
    for i in range(n_lines):
        m = even if i % 2 == 0 else odd                # bidirectional resonant scan
        sm[i, :, 0] = y[m + i * n_modeled]
        sm[i, :, 1] = x[m + i * n_modeled]
    return sm, n_y, n_x, up, float(s["eod_amplitude"]) * n_y, tuple(s["eod_phase_rad"])


def positions(frame, sm, eod_amp_px, eod_phase):
    """Decode one frame into scattered samples (v, u, value).

    The EOD electrode channel (frame[1]) carries a fast oscillation that super-resolves
    the slow-scan (y) axis: matched-filtering it per line gives a sub-pixel vertical
    offset added to the base row v0. Even/odd lines are scanned in opposite directions,
    so odd lines are reversed. Returns arrays shaped (n_lines, n_line).
    """
    v = sm[:, :, 0].astype(np.float32, copy=True)
    u = sm[:, :, 1]
    s = np.empty(v.shape, np.float32)
    freq = None
    for i in range(frame.shape[1]):
        le = frame[1, i, :]
        le, freq = osc_matched_filt(le, freq, phase_shift=eod_phase[i % 2])
        le = (le - le.min()) / (le.max() - le.min() + 1e-12) - 0.5   # normalize to [-0.5, 0.5]
        le = (eod_amp_px * le).astype(np.float32)                     # -> vertical px offset
        if i % 2 == 0:
            v[i, :] += le
            s[i, :] = frame[0, i, :]
        else:                                          # odd lines scanned right-to-left
            v[i, :] += le[::-1]
            s[i, :] = frame[0, i, ::-1]
    return v, u, s


class Grid:
    """Reconstruction-grid geometry (upsampled scan grid -> final image)."""

    def __init__(self, n_y, n_x, up):
        self.n_y, self.n_x, self.up = n_y, n_x, up
        self.fy, self.fx = n_y // up, n_x // up        # final (downsampled) image shape

    def centres(self):
        """(Q, 2) coordinates of every reconstruction-cell centre, in upsampled px.

        These are the query points every interpolator estimates a value at. Cell centres
        sit at (i+0.5)*up so the final image aligns with the lab's downsample-by-`up`.
        """
        gy = (np.arange(self.fy) + 0.5) * self.up
        gx = (np.arange(self.fx) + 0.5) * self.up
        GY, GX = np.meshgrid(gy, gx, indexing="ij")
        return np.column_stack([GY.ravel(), GX.ravel()]).astype(np.float64)


def load(raw_tif, params, nframes):
    """Read `nframes` from the raw tif and build the scan geometry once.

    Returns
    -------
    series : (N, 2, n_lines, n_line) float32   raw frames, warm-up lines already dropped
    model  : (sm, eod_amp_px, eod_phase)       pass to frame_cloud() for each frame
    grid   : Grid                              reconstruction-grid geometry
    """
    P = load_params(params) if not isinstance(params, dict) else params
    series = read_window(raw_tif, 0, nframes)
    dl = P["preprocessing"]["drop_lines"]
    if dl > 0:                                          # drop warm-up scan lines
        series = series[:, :, dl:, :]
    _, _, n_lines, n_line = series.shape
    sm, n_y, n_x, up, eod_amp_px, eod_phase = build_scan_model(P, n_lines, n_line)
    return series, (sm, eod_amp_px, eod_phase), Grid(n_y, n_x, up)


def frame_cloud(frame, model):
    """Decode ONE frame into its scattered sample cloud.

    Positions come from THIS frame's own EOD phase -- that is the whole point of
    per-frame reconstruction: each frame samples slightly different sub-pixel positions,
    so averaging the per-frame reconstructed images washes out the scan-row sampling
    pattern that a single time-averaged cloud would bake into the mean image.

    Returns
    -------
    pts  : (N, 2) float64   sample positions (row v, col u) in upsampled-grid px
    vals : (N,)  float64    sample intensity
    """
    sm, eod_amp_px, eod_phase = model
    v, u, s = positions(frame, sm, eod_amp_px, eod_phase)
    return (np.column_stack([v.ravel(), u.ravel()]).astype(np.float64),
            s.ravel().astype(np.float64))

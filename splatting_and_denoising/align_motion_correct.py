#!/usr/bin/env python3
"""
Combined align + motion-correct for a splatted 2-photon TIFF stack.

Runs BOTH lab stages in sequence on one stack:
  1. rigid_align_series   (reconstruction.py lines 188-225)   — integer-pixel phase-correlation
  2. align_series         (adaptive-motion-correction.ipynb)  — iterative subpixel + Kalman-RTS

Lab logic is copied VERBATIM from the two extracted scripts; only the I/O wrapper is new.

CLI:  python align_motion_correct.py <input.tif> --out <output.tif> [options]
API:  from align_motion_correct import run; run("in.tif", "out.tif", **params)
"""

import argparse
import numpy as np
import scipy.signal
import scipy.ndimage
import tifffile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# ── FFT backend: pyfftw > numpy (pyfftw is optional) ──────────────────────────
try:
    import pyfftw
    from pyfftw.interfaces.numpy_fft import fft2 as fftw2, ifft2 as ifftw2
    pyfftw.interfaces.cache.enable()
    def _empty_aligned(shape, dtype):  return _empty_aligned(shape, dtype)
    def _zeros_aligned(shape, dtype):  return _zeros_aligned(shape, dtype)
    def _fft2_plan(arr, **kw):         return pyfftw.builders.fft2(arr, threads=4, planner_effort='FFTW_MEASURE', overwrite_input=True, **kw)
    def _ifft2_plan(arr, **kw):        return pyfftw.builders.ifft2(arr, threads=4, planner_effort='FFTW_MEASURE', overwrite_input=True, **kw)
    _HAS_FFTW = True
    print("[amc] FFT backend: pyfftw")
except ImportError:
    from numpy.fft import fft2 as fftw2, ifft2 as ifftw2
    def _empty_aligned(shape, dtype):  return np.empty(shape, dtype=dtype)
    def _zeros_aligned(shape, dtype):  return np.zeros(shape, dtype=dtype)
    # builders not needed — np.fft.fft2 / ifft2 are called directly with the array
    def _fft2_plan(arr, **kw):         return np.fft.fft2
    def _ifft2_plan(arr, **kw):        return np.fft.ifft2
    _HAS_FFTW = False
    print("[amc] FFT backend: numpy.fft (pyfftw not installed)")

# ── GPU backend: CuPy (CUDA) > MPS (Apple Silicon) > CPU ─────────────────────
try:
    import cupy
    cupy.cuda.Device(0).use()
    cupy.zeros(1)
    _GPU = 'cupy'
    print("[amc] GPU backend: cupy/CUDA")
except Exception:
    try:
        import torch as _torch
        if _torch.backends.mps.is_available():
            import torch
            _MPS = torch.device('mps')
            _GPU = 'mps'
            print("[amc] GPU backend: MPS (Apple Silicon)")
        else:
            raise RuntimeError("MPS not available")
    except Exception:
        _GPU = 'cpu'
        print("[amc] GPU backend: CPU (numpy)")

# ── numba / cv2 (optional) ────────────────────────────────────────────────────
try:
    import numba
    _HAS_NUMBA = True
except ImportError:
    _HAS_NUMBA = False
    print("[amc] numba not installed — JIT helpers will run in pure Python")

try:
    import cv2
    _HAS_CV2 = True
except ImportError:
    _HAS_CV2 = False



# ============================================================================
# STAGE 1 — align.py  (reconstruction.py::rigid_align_series, lines 188-225)
# ============================================================================

def gauss2d(N, sigma, fftshift=True):
    x = np.linspace(-N / 2, N / 2, N)
    fx, fy = np.meshgrid(x, x)
    r = np.sqrt(fx**2 + fy**2)
    gaussian = np.exp(-(r**2) / (2 * sigma**2))
    if fftshift:
        gaussian = np.fft.fftshift(gaussian)
    return gaussian


def crop2sq(a, n):
    h, w = a.shape[:2]
    if n < 1:
        n = np.minimum(h, w)
    top = (h - n) // 2
    left = (w - n) // 2
    return a[top:top+n, left:left+n]


def hann2d(n, m):
    win = np.outer(np.hanning(n), np.hanning(m))
    mx = float(win.max()) if win.size else 0.0
    if mx <= 0:
        return win
    return win / mx


# ── Lab function verbatim from reconstruction.py lines 188-225 ───────────────────────────────


def rigid_align_series(series, median_filter=2, filter_sigma=0.5, window=None, max_shift=6) -> None:
    assert series.ndim == 3
    N = np.min(series.shape[1:])
    # N = 1 << (int(np.min(series.shape[1:])).bit_length() - 1)  # Largest power of 2 smaller than smallest image dimension
    if window == 'hanning':
        window = hann2d(N, N)
    else:
        window = np.ones((N, N))
    filt = gauss2d(N, sigma=int(N * filter_sigma))
    B = _empty_aligned((N, N), 'complex64')
    c = _empty_aligned((N, N), 'complex64')
    A = fftw2(crop2sq(np.median(series[:median_filter, :, :], axis=0), N) * window) * filt
    shifts = np.zeros((series.shape[0] - median_filter, 2), dtype=int)
    for _i, i in enumerate(range(median_filter, series.shape[0])):
        B[:] = fftw2(
            crop2sq(
                np.median(
                    series[i: i + median_filter, :, :],
                    axis=0
                ), N
            ) * window
        ) * filt
        c[:] = ifftw2((A * np.conj(B)) / (np.abs(A * np.conj(B)) + 1E-32))
        peak = np.unravel_index(np.argmax(np.abs(c)), (N, N))
        # peak_value = np.abs(c)[peak] / np.median(np.abs(c))
        dy = peak[0] if peak[0] < N // 2 else peak[0] - N
        dx = peak[1] if peak[1] < N // 2 else peak[1] - N
        shifts[_i, :] = [dx, dy]
    # Clamp shifts to max_shift and lowpass
    shifts[shifts > max_shift] = max_shift
    shifts[shifts < -max_shift] = -max_shift
    shifts[:, 0] = scipy.signal.medfilt(shifts[:, 0], median_filter // 2).astype(int)
    shifts[:, 1] = scipy.signal.medfilt(shifts[:, 1], median_filter // 2).astype(int)
    plt.figure('mot')
    plt.plot(shifts[:, 0])
    plt.plot(shifts[:, 1])
    for _i, i in enumerate(range(median_filter, series.shape[0])):
        series[i, :, :] = np.roll(series[i, :, :], shift=(shifts[_i, 0], shifts[_i, 1]))

# ============================================================================
# STAGE 2 — motion_correct.py  (adaptive-motion-correction.ipynb Cell 0 + Cell 6)
# ============================================================================

def crop(arr, new_shape):
    if arr.shape == new_shape:
        return arr
    if arr.ndim != 2:
        raise ValueError("Input must be a 2D array")
    h, w = arr.shape
    new_h, new_w = new_shape
    if new_h > h or new_w > w:
        raise ValueError("Crop size must be <= original size")
    start_row = (h - new_h) // 2
    start_col = (w - new_w) // 2
    return arr[start_row:start_row + new_h,
               start_col:start_col + new_w]


def grouped_z_mean(x, N):
    """
    Downsample a (t, i, j) array by factor N along time,
    averaging every N consecutive frames.

    Parameters
    ----------
    x : np.ndarray
        Input array of shape (t, i, j)
    N : int
        Downsampling factor

    Returns
    -------
    np.ndarray
        Downsampled array of shape (t//N, i, j)
    """
    t, i, j = x.shape
    if t % N != 0:
        raise ValueError("t must be divisible by N")
    return x.reshape(t // N, N, i, j).mean(axis=1)


def shift_subpixel(img, dx, dy, border_value=0, interpolation=cv2.INTER_CUBIC):
    return cv2.warpAffine(
        img,
        np.array([[1, 0, dx],
                  [0, 1, dy]], dtype=np.float32),
        (img.shape[1], img.shape[0]),
        flags=interpolation,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=border_value,
    )


class FFTShiftPlan:

    def __init__(self, shape):
        self.shape = shape
        fy = np.fft.fftfreq(shape[0]).astype(np.float32)[:, None]
        fx = np.fft.fftfreq(shape[1]).astype(np.float32)[None, :]
        self._fy = fy
        self._fx = fx
        if _GPU == 'cupy':
            self._a = cupy.zeros(shape, dtype=cupy.complex64)
            self._C = cupy.zeros(shape, dtype=cupy.complex64)
            self._fft = cupy.fft.fft2
            self._ifft = cupy.fft.ifft2
            self._fy = cupy.asarray(self._fy)
            self._fx = cupy.asarray(self._fx)
        else:
            self._a = _zeros_aligned(shape, 'complex64')
            self._C = _zeros_aligned(shape, 'complex64')
            self._fft = _fft2_plan(self._a)
            self._ifft = _ifft2_plan(self._C)

    def __call__(self, image: np.ndarray, dx: float, dy: float) -> np.ndarray:
        if image.shape != self.shape:
            raise ValueError(f"Input shape {image.shape} does not match plan shape {self.shape}.")
        is_real = np.isrealobj(image)
        if _GPU == 'cupy':
            self._a.set(np.asarray(image, dtype=np.complex64))
            phase_arg = self._fy * np.float32(dy) + self._fx * np.float32(dx)
            phase = cupy.exp((-2j * np.pi * phase_arg).astype(cupy.complex64))
            cupy.multiply(self._fft(self._a), phase, out=self._C)
            shifted = self._ifft(self._C).get()
        else:
            self._a[:] = np.asarray(image, dtype=np.complex64)
            phase_arg = self._fy * np.float32(dy) + self._fx * np.float32(dx)
            phase = np.exp((-2j * np.pi * phase_arg).astype(np.complex64)).astype(np.complex64, copy=False)
            np.multiply(self._fft(), phase, out=self._C)
            shifted = self._ifft()

        if is_real:
            return shifted.real.astype(image.dtype, copy=False)
        return shifted.astype(image.dtype, copy=False)


def plan_fftshift(shape) -> callable:
    return FFTShiftPlan(shape)


def shift_subpixel_fft(image: np.ndarray, dx: float, dy: float) -> np.ndarray:
    ny, nx = image.shape
    fy = np.fft.fftfreq(ny)[:, None]   # column vector
    fx = np.fft.fftfreq(nx)[None, :]   # row vector
    phase = np.exp(-2j * np.pi * (fy * dy + fx * dx))
    shifted_fft = np.fft.fft2(image) * phase
    shifted = np.fft.ifft2(shifted_fft)
    if np.isrealobj(image):
        return shifted.real
    return shifted


def kalman_filter_elastic_2d(
        measurements,
        dt,
        process_var,
        measurement_var,
        k=0.0,
        damping=0.0
    ):
    n = len(measurements)
    if n == 0:
        return np.zeros((0, 2), dtype=np.float64)

    measurement_var = np.asarray(measurement_var, dtype=np.float64)

    F = np.array([
        [1.0, 0.0, dt,  0.0],
        [0.0, 1.0, 0.0, dt ],
        [-k * dt, 0.0, 1.0 - damping * dt, 0.0],
        [0.0, -k * dt, 0.0, 1.0 - damping * dt]
    ], dtype=np.float64)

    H = np.array([
        [1.0, 0.0, 0.0, 0.0],
        [0.0, 1.0, 0.0, 0.0]
    ], dtype=np.float64)

    q1 = process_var * np.array([
        [dt**4 / 4.0, dt**3 / 2.0],
        [dt**3 / 2.0, dt**2]
    ], dtype=np.float64)

    Q = np.array([
        [q1[0, 0], 0.0,      q1[0, 1], 0.0],
        [0.0,      q1[0, 0], 0.0,      q1[0, 1]],
        [q1[1, 0], 0.0,      q1[1, 1], 0.0],
        [0.0,      q1[1, 0], 0.0,      q1[1, 1]]
    ], dtype=np.float64)

    xs = np.zeros((n, 4, 1), dtype=np.float64)
    Ps = np.zeros((n, 4, 4), dtype=np.float64)
    x_preds = np.zeros((n, 4, 1), dtype=np.float64)
    P_preds = np.zeros((n, 4, 4), dtype=np.float64)

    x = np.array([[measurements[0][0]],
                  [measurements[0][1]],
                  [0.0],
                  [0.0]], dtype=np.float64)
    P = np.diag([1.0, 1.0, 10.0, 10.0]).astype(np.float64)

    I4 = np.eye(4, dtype=np.float64)

    for i in range(n):
        x_pred = F @ x
        P_pred = F @ P @ F.T + Q
        P_pred = 0.5 * (P_pred + P_pred.T)

        z = np.array([[measurements[i][0]],
                      [measurements[i][1]]], dtype=np.float64)

        if measurement_var.ndim == 0:
            R = float(measurement_var) * np.eye(2, dtype=np.float64)
        else:
            R = float(measurement_var[i]) * np.eye(2, dtype=np.float64)

        y = z - H @ x_pred
        S = H @ P_pred @ H.T + R
        S = 0.5 * (S + S.T)

        K = np.linalg.solve(S, H @ P_pred).T

        x = x_pred + K @ y

        IKH = I4 - K @ H
        P = IKH @ P_pred @ IKH.T + K @ R @ K.T
        P = 0.5 * (P + P.T)

        x_preds[i] = x_pred
        P_preds[i] = P_pred
        xs[i] = x
        Ps[i] = P

    x_s = xs.copy()
    P_s = Ps.copy()
    for i in range(n - 2, -1, -1):
        P_pred_next = P_preds[i + 1]
        C = np.linalg.solve(P_pred_next.T, (Ps[i] @ F.T).T).T

        x_s[i] = xs[i] + C @ (x_s[i + 1] - x_preds[i + 1])
        P_s[i] = Ps[i] + C @ (P_s[i + 1] - P_pred_next) @ C.T
        P_s[i] = 0.5 * (P_s[i] + P_s[i].T)

    return x_s[:, :2, 0]


class FFTCorrPlan:

    def __init__(self, shape):
        self.shape = shape
        self._window = np.outer(np.hanning(shape[0]).astype(np.float32), np.hanning(shape[1]).astype(np.float32))
        fy = np.fft.fftfreq(self.shape[0]).astype(np.float32)
        fx = np.fft.fftfreq(self.shape[1]).astype(np.float32)
        FX, FY = np.meshgrid(fx, fy)
        self._fr = np.sqrt(FX * FX + FY * FY)
        self._lp = np.ones(shape, dtype=np.float32)
        self._cutoff = None  # Cache the cutoff to avoid redundant filter construction if unchanged
        if _GPU == 'cupy':
            self._a = cupy.zeros(shape, dtype=cupy.complex64)
            self._b = cupy.zeros(shape, dtype=cupy.complex64)
            self._C = cupy.zeros(shape, dtype=cupy.complex64)
            self._fft_a = cupy.fft.fft2
            self._fft_b = cupy.fft.fft2
            self._ifft_c = cupy.fft.ifft2
            # Upload window and filter to GPU
            self._window = cupy.asarray(self._window)
            self._lp = cupy.asarray(self._lp)
        else:
            self._a = _zeros_aligned(shape, 'complex64')
            self._b = _zeros_aligned(shape, 'complex64')
            self._C = _zeros_aligned(shape, 'complex64')
            self._fft_a = _fft2_plan(self._a)
            self._fft_b = _fft2_plan(self._b)
            self._ifft_c = _ifft2_plan(self._C)

    def __call__(self, a: np.ndarray, b: np.ndarray, cutoff_cyc_per_px=1/3, peak_radius=2):

        if a.shape != self.shape or b.shape != self.shape:
            raise ValueError(f"Input shapes {a.shape} and {b.shape} do not match plan shape {self.shape}.")
        H, W = self.shape
        if _GPU == 'cupy':
            self._a.set((a - a.mean()).astype(np.complex64))
            self._b.set((b - b.mean()).astype(np.complex64))
            self._a *= self._window
            self._b *= self._window
            A = self._fft_a(self._a)
            B = self._fft_b(self._b)
            # A and B are on GPU
        else:  # FFTW
            self._a[:] = ((a - a.mean()) * self._window)
            self._b[:] = ((b - b.mean()) * self._window)
            A = self._fft_a()
            B = self._fft_b()
        if cutoff_cyc_per_px is not None:
            if self._cutoff != cutoff_cyc_per_px:
                self._cutoff = cutoff_cyc_per_px
                if not (0.0 < cutoff_cyc_per_px <= 0.5):
                    raise ValueError("cutoff_cyc_per_px must be in (0, 0.5].")
                transition = 0.25 * cutoff_cyc_per_px
                passband = max(0.0, cutoff_cyc_per_px - transition)
                lp = np.ones_like(self._fr, dtype=np.float32)
                lp[self._fr >= cutoff_cyc_per_px] = 0.0
                mask = (self._fr > passband) & (self._fr < cutoff_cyc_per_px)
                lp[mask] = 0.5 * (
                    1.0 + np.cos(
                        np.pi * (self._fr[mask] - passband) / (cutoff_cyc_per_px - passband)
                    )
                )
                if _GPU == 'cupy':
                    self._lp.set(lp)
                else:
                    self._lp[:] = lp
            # Lowpass filter in frequency domain
            if _GPU == 'cupy':
                A *= self._lp
                B *= self._lp
            else:
                A *= self._lp
                B *= self._lp
        # Inverse to obtain correlation surface
        if _GPU == 'cupy':
            cupy.multiply(A, cupy.conj(B), out=self._C)
            c = self._ifft_c(self._C).get()  # Download for peak finding
        else:
            self._C[:] = A * np.conj(B)
            c = self._ifft_c()
        mag = np.real(c)
        # Find and mask out the peak for background estimation, centroid localization
        peak = np.unravel_index(np.argmax(mag), mag.shape)
        peak_val = mag[peak]
        bg_mask = np.ones((H, W), dtype=bool)
        y0, x0 = peak
        y1 = max(0, y0 - peak_radius)
        y2 = min(H, y0 + peak_radius + 1)
        x1 = max(0, x0 - peak_radius)
        x2 = min(W, x0 + peak_radius + 1)
        bg_mask[y1:y2, x1:x2] = False
        bg = mag[bg_mask]
        bg_mean = np.mean(bg)
        bg_std = np.std(bg)
        if bg_std <= 1e-12:
            pbr = 0.0
        else:
            pbr = (peak_val - bg_mean) / bg_std
        # Measurement variance estimated based on peak-background-ratio
        var = 1.0 / (pbr**2 + 1e-6)
        if peak_radius > 0:
            cy, cx = peak_centroid2d(mag, peak[0], peak[1], radius=peak_radius)
            dy = cy if cy < (H / 2.0) else cy - H
            dx = cx if cx < (W / 2.0) else cx - W
            return mag, (dx, dy), var
        else:
            dy = peak[0] if peak[0] < H // 2 else peak[0] - H
            dx = peak[1] if peak[1] < W // 2 else peak[1] - W
            return mag, (dx, dy), var


def plan_fftcorr(shape) -> callable:
    return FFTCorrPlan(shape)


@numba.njit(fastmath=True, cache=True)
def peak_centroid2d(im, peak_y, peak_x, radius=2):
    """Subpixel peak estimate via local center-of-mass around the argmax.
    Works on circular correlation surfaces by wrapping indices.
    Returns (y, x) in the *unshifted* index convention (same as argmax).
    """
    h, w = im.shape
    min_val = im[peak_y, peak_x]
    for oy in range(-radius, radius + 1):
        y = (peak_y + oy) % h
        for ox in range(-radius, radius + 1):
            x = (peak_x + ox) % w
            v = im[y, x]
            if v < min_val:
                min_val = v
    wsum = 0.0
    dy_sum = 0.0
    dx_sum = 0.0
    for oy in range(-radius, radius + 1):
        y = (peak_y + oy) % h
        for ox in range(-radius, radius + 1):
            x = (peak_x + ox) % w
            wgt = im[y, x] - min_val
            if wgt > 0.0:
                wsum += wgt
                dy_sum += wgt * oy
                dx_sum += wgt * ox

    if wsum == 0.0:
        return float(peak_y), float(peak_x)
    return float(peak_y) + dy_sum / wsum, float(peak_x) + dx_sum / wsum


# -- Below are utility functions not implicated in the motion correction algorithm ---------------


@numba.njit(fastmath=True, cache=True)
def pearson2d_dot(a, b):
    ar = a.ravel()
    br = b.ravel()
    n = ar.size
    mu_a = ar.mean()
    mu_b = br.mean()
    var_a = 0.0
    var_b = 0.0
    for i in range(n):
        da = ar[i] - mu_a
        db = br[i] - mu_b
        var_a += da * da
        var_b += db * db
    sigma_a = (var_a / n) ** 0.5
    sigma_b = (var_b / n) ** 0.5
    if sigma_a == 0.0 or sigma_b == 0.0:
        return 0.0
    s = 0.0
    inv_a = 1.0 / sigma_a
    inv_b = 1.0 / sigma_b
    for i in range(n):
        s += (ar[i] - mu_a) * inv_a * (br[i] - mu_b) * inv_b
    return s / n


def n_most_similar(series, n):
    template = np.mean(series, axis=0)
    r = np.zeros(series.shape[0])
    for i in range(series.shape[0]):
        r[i] = pearson2d_dot(series[i, :, :], template)
    indices = np.argsort(r)[-n:]
    return series[indices, :, :], indices


# ── Lab function verbatim from archive/adaptive-motion-correction.ipynb Cell 6 ───────────────


def align_series(
        series,
        peak_radius=2,  # Radius around the correlation peak to use for subpixel centroid localization (in pixels)
        crop_to=None,  # Crop series to this shape (centered). Can be dramatically faster for radix-2 valued dimensions
        Q=0.00001,  # Process variance for Kalman filter (tuning for filter temperature)
        k=0.0,  # Elasticity parameter for Kalman filter (0 = constant velocity, >0 adds spring force to mean position)
        damping=0.0,  # Damping factor for Kalman filter (0 = no damping, >0 adds resistance to motion)
        dt=1.0,  # Time step for Kalman filter
        init_cutoff_cyc_per_px=0.125,  # Initial LPF cutoff for coarse alignment (in cycles/pixel)
        prefilt_sigma=0.0,  # Optional Gaussian pre-filtering to improve SNR before alignment (in pixels)
        max_iterations=10,  # Maximum number of iterations for refinement of reference
        max_shift_px=20.0,  # Clamps shifts to this maximum (in pixels) to prevent outliers from dominating
        stop_threshold_px=0.33,  # Convergence criterion: stop if all shifts are below this (in pixels)
        subtract_mean=False,  # Whether to subtract mean from each frame before alignment to suppress fixed pattern noise
        save_all=False
):
    """Align series in place using iterative registration with state-space filtering of shifts."""
    work_series = series.copy()  # Registration is performed on a twin. todo: memmap support
    n_frames = series.shape[0]
    og_frame_shape = series.shape[1:]
    if crop_to is not None:
        frame_shape = crop_to
    else:
        frame_shape = og_frame_shape

    # Allocate arrays for results
    shifts = np.zeros((n_frames, 2), dtype=np.float32)
    variances = np.zeros(n_frames, dtype=np.float32)

    iteration = 0
    cutoff = init_cutoff_cyc_per_px
    shifts_per_iter = []
    variances_per_iter = []
    refs_per_iter = []

    # Plan the Fourier domain operations
    fft_corr = plan_fftcorr(frame_shape)
    fft_shift = plan_fftshift(og_frame_shape)

    if subtract_mean:
        print('Subtracting mean frame from each frame to suppress fixed pattern noise...')
        work_series -= work_series.mean(axis=0)

    if prefilt_sigma > 0.0:
        print('Applying Gaussian pre-filter with sigma={:.2f} pixels...'.format(prefilt_sigma))
        work_series = scipy.ndimage.gaussian_filter(work_series, sigma=(prefilt_sigma, 0.0, 0.0))

    while iteration < max_iterations:
        ref = work_series.mean(axis=0)
        print(f'Iteration {iteration + 1}/{max_iterations}...')
        for t in range(n_frames):
            _, (dx, dy), var = fft_corr(
                crop(work_series[t], frame_shape), crop(ref, frame_shape),
                cutoff_cyc_per_px=cutoff, peak_radius=peak_radius
            )
            shifts[t] = [dx, dy]
            variances[t] = var
        # Filter the shifts
        print('Filtering shifts...')
        filtered_shifts = kalman_filter_elastic_2d(
            shifts, dt=dt, process_var=Q, measurement_var=variances,
            k=k, damping=damping
        )
        # Apply the shifts with cv subpixel translation and update the reference
        print('Applying shifts and updating reference...')
        filtered_shifts = np.clip(filtered_shifts, -max_shift_px, max_shift_px)
        for t in range(n_frames):
            # Apply shifts to both the working copy and the original series for next iteration and final output
            work_series[t] = fft_shift(work_series[t], dx=-filtered_shifts[t, 0], dy=-filtered_shifts[t, 1])
            series[t] = fft_shift(series[t], dx=-filtered_shifts[t, 0], dy=-filtered_shifts[t, 1])
        # Decrease spatial filter cutoff for finer alignment in next iteration
        cutoff /= 0.5
        if cutoff > 0.5:
            cutoff = 0.5
        iteration += 1
        if save_all:
            shifts_per_iter.append(filtered_shifts.copy())
            variances_per_iter.append(variances.copy())
            refs_per_iter.append(ref.copy())
        if np.max(np.abs(filtered_shifts)) < stop_threshold_px:
            print('Converged.')
            break
    if save_all:
        return shifts_per_iter, variances_per_iter, refs_per_iter
    return shifts, variances, ref

# ============================================================================
# Public API — run BOTH stages in sequence
# ============================================================================


def run(in_path: str, out_path: str,
        align_params: dict = None,
        moco_params: dict = None,
        skip_align: bool = False,
        skip_moco: bool = False) -> str:
    """Load a splatted stack, run rigid align then subpixel motion correction,
    write the result. Both stages modify the stack in place (verbatim lab behaviour)."""
    align_params = dict(align_params or {})
    moco_params  = dict(moco_params or {})

    series = tifffile.imread(in_path)
    assert series.ndim == 3, f"Expected (T, Y, X), got shape {series.shape}"
    orig_dtype = series.dtype
    T, Y, X = series.shape

    # Stage 1 — rigid align operates in the native dtype (uses np.roll)
    if not skip_align:
        rigid_align_series(series, **align_params)

    # Stage 2 — subpixel motion correction operates in float32
    series = series.astype(np.float32)
    if not skip_moco:
        align_series(series, **moco_params)

    tifffile.imwrite(out_path, series.astype(orig_dtype), contiguous=True)
    return (f"align+moco: {T}x{Y}x{X} {orig_dtype} -> {out_path}  "
            f"(align={'skip' if skip_align else 'on'}, "
            f"moco={'skip' if skip_moco else 'on'})")


# ============================================================================
# CLI
# ============================================================================


def main():
    p = argparse.ArgumentParser(description="Combined align + motion-correct for a splatted 2p TIFF stack")
    p.add_argument("input", help="Input TIFF path (splatted stack, (T,Y,X))")
    p.add_argument("--out", required=True, help="Output TIFF path")

    # stage toggles
    p.add_argument("--skip-align", action="store_true", help="skip stage 1 (rigid align)")
    p.add_argument("--skip-moco",  action="store_true", help="skip stage 2 (subpixel motion correction)")

    # ---- stage 1: rigid align ----
    g1 = p.add_argument_group("stage 1 — rigid align")
    g1.add_argument("--median-filter", type=int, default=2, metavar="N",
                    help="Frames to median for reference/current (default 2)")
    g1.add_argument("--filter-sigma", type=float, default=0.5, metavar="S",
                    help="Frequency-domain Gaussian sigma as fraction of N (default 0.5)")
    g1.add_argument("--window", choices=["hanning", "none"], default="none",
                    help="Spatial window type (default none)")
    g1.add_argument("--max-shift", type=int, default=6, metavar="PX",
                    help="Maximum allowed integer shift in pixels (default 6)")

    # ---- stage 2: subpixel motion correction ----
    g2 = p.add_argument_group("stage 2 — subpixel motion correction")
    g2.add_argument("--peak-radius", type=int, default=2, metavar="PX",
                    help="Subpixel centroid radius around correlation peak (default 2)")
    g2.add_argument("--crop-to", type=int, nargs=2, metavar=("H", "W"), default=None,
                    help="Crop frames to H W before correlation (optional)")
    g2.add_argument("--Q", type=float, default=0.00001, metavar="F",
                    help="Kalman process variance (default 1e-5)")
    g2.add_argument("--k", type=float, default=0.0, metavar="F",
                    help="Kalman elasticity (default 0.0)")
    g2.add_argument("--damping", type=float, default=0.0, metavar="F",
                    help="Kalman velocity damping (default 0.0)")
    g2.add_argument("--dt", type=float, default=1.0, metavar="F",
                    help="Kalman time step (default 1.0)")
    g2.add_argument("--init-cutoff", type=float, default=0.125, metavar="F",
                    dest="init_cutoff_cyc_per_px",
                    help="Initial LPF cutoff cycles/px (default 0.125)")
    g2.add_argument("--prefilt-sigma", type=float, default=0.0, metavar="F",
                    help="Gaussian pre-filter sigma in pixels (default 0.0 = off)")
    g2.add_argument("--max-iterations", type=int, default=10, metavar="N",
                    help="Maximum alignment iterations (default 10)")
    g2.add_argument("--max-shift-px", type=float, default=20.0, metavar="F",
                    help="Maximum subpixel shift clamp in pixels (default 20.0)")
    g2.add_argument("--stop-threshold-px", type=float, default=0.33, metavar="F",
                    help="Convergence threshold in pixels (default 0.33)")
    g2.add_argument("--subtract-mean", action="store_true",
                    help="Subtract mean frame before alignment")

    args = p.parse_args()

    align_params = dict(
        median_filter=args.median_filter,
        filter_sigma=args.filter_sigma,
        window=("hanning" if args.window == "hanning" else None),
        max_shift=args.max_shift,
    )
    moco_params = dict(
        peak_radius=args.peak_radius,
        crop_to=(tuple(args.crop_to) if args.crop_to is not None else None),
        Q=args.Q, k=args.k, damping=args.damping, dt=args.dt,
        init_cutoff_cyc_per_px=args.init_cutoff_cyc_per_px,
        prefilt_sigma=args.prefilt_sigma,
        max_iterations=args.max_iterations,
        max_shift_px=args.max_shift_px,
        stop_threshold_px=args.stop_threshold_px,
        subtract_mean=args.subtract_mean,
    )
    print(run(args.input, args.out,
              align_params=align_params, moco_params=moco_params,
              skip_align=args.skip_align, skip_moco=args.skip_moco))


if __name__ == "__main__":
    main()

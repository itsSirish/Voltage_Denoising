#!/usr/bin/env python3
"""splat_and_reconstruct.py - splat raw EOD-accelerated 2p TIF -> splatted.tif

Single self-contained file. All code from utils.py and splatting.py is
integrated verbatim — nothing is reimplemented.

Usage:
    python splat_and_reconstruct.py \
        /scratch/sd5963/.../vis-...-_00001.tif \
        --out ./run016_out/trial_00011
"""

import copy
import gc
import json
import multiprocessing
import os
import tempfile
import time
import warnings
from typing import Callable, Optional

import matplotlib.pyplot as plt
import numpy as np
import scipy.ndimage
import scipy.spatial
import tifffile

DEFAULT_PARAMS_PATH = "/splat_params.json"


# ============================================================
# from utils.py (verbatim)
# ============================================================

def read_big_tiff(path, n_frames=None):
    """Reads a big TIFF file and returns it as a NumPy array."""
    tif = tifffile.TiffFile(path)
    frame_shape = tif.pages[0].shape
    n_pages = len(tif.pages)
    if n_frames is not None:
        n_pages = min(n_pages, n_frames)
    arr = np.zeros((n_pages, *frame_shape), dtype=tif.pages[0].dtype)
    for page in tif.pages[:n_pages]:
        arr[page.index, :, :] = page.asarray()
    return arr


def load_ojami_tiff(path, n_frames=None, verbose=False):
    start = time.time()
    if n_frames is not None:
        n_frames = n_frames * 2  # Account for interleaved channels
    im = read_big_tiff(path, n_frames=n_frames)
    n_frames = im.shape[0]
    if verbose:
        print('Loaded', path, 'dtype', im.dtype, 'shape', im.shape,
              'in', str(time.time() - start)[0:5], 's')
    if len(im.shape) == 3:
        if im.shape[0] % 2 != 0:
            raise ValueError(
                "Number of frames (t) must be even to split interleaved channels. "
                "Was the EOD position recorded correctly?")
        t, x, y = im.shape
        im = im.reshape(t // 2, 2, x, y)
        if verbose:
            print('Reshaped image to', im.shape)
    elif len(im.shape) == 2:
        raise ValueError(
            "Frames of the input appear to be 2D. "
            "Expected a series with interleaved PMT/EOD channels or (t, 2, x, y).")
    return im


def osc_matched_filt(x, w=None, phase_shift=0.0):
    x = np.asarray(x, dtype=float)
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
        if 1 <= k < (mag.size - 1):
            a, b, c = mag[k - 1], mag[k], mag[k + 1]
            denom = (a - 2.0 * b + c)
            if abs(denom) > 1e-24:
                delta = 0.5 * (a - c) / denom
                delta = float(np.clip(delta, -0.5, 0.5))
        w = 2.0 * np.pi * (k + delta) / N
    Xw = np.dot(x0 * win, np.exp(-1j * w * n))
    win_sum = float(np.sum(win))
    if win_sum <= 0:
        return np.zeros_like(x0), w
    A = (2.0 / win_sum) * np.abs(Xw)
    phi = np.angle(Xw)
    y = A * np.cos(w * n + phi + phase_shift)
    return y, w


def bias_correction(A, B, eps=1e-12, n_bins=256, mode="both", min_count=50):
    """Removes dependence of A on B by estimating position-dependent statistics."""
    A = np.asarray(A)
    B = np.asarray(B)
    if A.size == 0:
        return A
    if A.shape != B.shape:
        raise ValueError("A and B must have the same shape")
    Af = A.ravel().astype(np.float64, copy=False)
    Bf = B.ravel().astype(np.float64, copy=False)
    finite = np.isfinite(Af) & np.isfinite(Bf)
    if not np.any(finite):
        return np.array(A, copy=True)
    A_valid = Af[finite]
    B_valid = Bf[finite]
    global_mean = float(A_valid.mean())
    global_std  = float(A_valid.std())
    if not np.isfinite(global_mean):
        return np.array(A, copy=True)
    if mode == "both" and (not np.isfinite(global_std) or global_std <= float(eps)):
        mode = "add"
    bmin = float(B_valid.min())
    bmax = float(B_valid.max())
    if (not np.isfinite(bmin)) or (not np.isfinite(bmax)) or ((bmax - bmin) <= float(eps)):
        return np.array(A, copy=True)
    t     = (B_valid - bmin) / (bmax - bmin)
    idx   = np.floor(t * n_bins).astype(np.int64)
    idx   = np.clip(idx, 0, n_bins - 1)
    counts = np.bincount(idx, minlength=n_bins).astype(np.float64)
    sumA   = np.bincount(idx, weights=A_valid, minlength=n_bins).astype(np.float64)
    mu     = np.full(n_bins, np.nan, dtype=np.float64)
    ok     = counts >= float(min_count)
    mu[ok] = sumA[ok] / counts[ok]
    if mode == "both":
        sumA2  = np.bincount(idx, weights=A_valid * A_valid, minlength=n_bins).astype(np.float64)
        var    = np.full(n_bins, np.nan, dtype=np.float64)
        var[ok] = (sumA2[ok] / counts[ok]) - mu[ok] * mu[ok]
        var    = np.maximum(var, float(eps))
        sigma  = np.sqrt(var)
        sigma[~ok] = np.nan
    else:
        sigma = None
    x = np.arange(n_bins, dtype=np.float64)
    good_mu = np.isfinite(mu)
    if np.count_nonzero(good_mu) < 2:
        return np.array(A, copy=True)
    mu = np.interp(x, x[good_mu], mu[good_mu])
    if mode == "both":
        good_s = np.isfinite(sigma) & (sigma > float(eps))
        if np.count_nonzero(good_s) < 2:
            mode = "add"
        else:
            sigma = np.interp(x, x[good_s], sigma[good_s])
            sigma = np.maximum(sigma, float(eps))
    out      = np.array(A, copy=True) if np.issubdtype(A.dtype, np.floating) else A.astype(np.float32, copy=True)
    out_flat = out.ravel().astype(np.float64, copy=False)
    finite_B = np.isfinite(Bf)
    if np.any(finite_B):
        t_all   = (Bf[finite_B] - bmin) / (bmax - bmin)
        idx_all = np.floor(t_all * n_bins).astype(np.int64)
        idx_all = np.clip(idx_all, 0, n_bins - 1)
        a       = out_flat[finite_B]
        if mode == "mul":
            denom = np.maximum(mu[idx_all], float(eps))
            a     = a * (global_mean / denom)
        elif mode == "add":
            a = a - (mu[idx_all] - global_mean)
        elif mode == "both":
            a = (a - mu[idx_all]) * (global_std / sigma[idx_all]) + global_mean
        else:
            raise ValueError(f"Unknown mode {mode!r}. Use 'mul', 'add', or 'both'.")
        out_flat[finite_B] = a
    return out


def hann2d(n, m):
    win = np.outer(np.hanning(n), np.hanning(m))
    mx  = float(win.max()) if win.size else 0.0
    if mx <= 0:
        return win
    return win / mx


# ============================================================
# from splatting.py (verbatim)
# ============================================================

DEFAULT_PARAMS = {
    "preprocessing": {
        "drop_lines": 1,
        "n_frames": None,
    },
    "splatting": {
        "eod_n_spots": 9,
        "eod_amplitude": -5.5 / 180,
        "eod_phase_rad": [np.pi / 3.5, -np.pi / 3.5],
        "reso_phase_shift_px": [-0, 0],
        "reso_temporal_fill_fraction": 0.73,
        "scan_aspect": 2.0,
        "splat_sigma_px": 0.8,
        "kernel_type": "gauss",
        "kernel_beta": 8.0,
        "splat_grid_upsample_factor": 2,
        "eod_intensity_correction": True,
        "impute_missing": True,
        "use_multiprocessing": True,
    },
}


def _release_memmap(mm):
    if mm is None:
        return
    try:
        mm.flush()
    except Exception:
        pass
    try:
        m = getattr(mm, '_mmap', None)
        if m is not None:
            m.close()
    except Exception:
        pass
    try:
        del mm
        gc.collect()
    except Exception:
        pass


def _safe_unlink(path):
    try:
        if path and os.path.exists(path):
            os.unlink(path)
    except Exception as e:
        warnings.warn(f'Failed to unlink tempfile {path}: {e}')


def impute_with_gaussian(frame: np.ndarray, mask: np.ndarray, inplace=True) -> np.ndarray:
    """Replace pixels where mask == True with Gaussian noise whose mean and std are estimated from pixels where mask == False"""
    if not inplace:
        out = frame.copy()
    else:
        out = frame
    valid = ~mask
    valid_values = frame[valid]
    if valid_values.size == 0:
        raise ValueError("No valid pixels! Cannot impute")
    mu    = valid_values.mean()
    sigma = valid_values.std()
    if sigma == 0:
        sigma = 1e-8
    n_missing = mask.sum()
    noise = np.random.normal(mu, sigma, size=n_missing)
    out[mask] = noise
    return out


def impute_with_ckdtree(frame: np.ndarray, mask: np.ndarray, inplace=True) -> np.ndarray:
    """Replace pixels where mask == True with nearest neighbor interpolation from pixels where mask == False"""
    if not inplace:
        out = frame.copy()
    else:
        out = frame
    valid        = ~mask
    valid_coords = np.column_stack(np.nonzero(valid))
    valid_values = frame[valid]
    if valid_values.size == 0:
        raise ValueError("No valid pixels! Cannot impute")
    tree           = scipy.spatial.cKDTree(valid_coords)
    missing_coords = np.column_stack(np.nonzero(mask))
    _, nearest_idx = tree.query(missing_coords)
    out[mask]      = valid_values[nearest_idx]
    return out


def load_params(splat_params_path) -> dict:
    """Load parameters from JSON and merge with DEFAULT_PARAMS"""
    def _deep_merge(dst: dict, src: dict) -> dict:
        for key, value in src.items():
            if isinstance(value, dict) and isinstance(dst.get(key), dict):
                _deep_merge(dst[key], value)
            else:
                dst[key] = value
        return dst
    params = copy.deepcopy(DEFAULT_PARAMS)
    if splat_params_path is None:
        user_params = {}
    elif isinstance(splat_params_path, (str, os.PathLike)):
        with open(splat_params_path, 'r') as f:
            user_params = json.load(f)
    elif isinstance(splat_params_path, dict):
        user_params = splat_params_path
    else:
        raise TypeError(f"splat_params_path must be a path to JSON, a dict, or None; got {type(splat_params_path)!r}")
    if not isinstance(user_params, dict):
        raise ValueError("Top-level JSON must be an object/dict")
    for key in list(user_params.keys()):
        if key not in params:
            del user_params[key]
        elif isinstance(user_params[key], dict) and isinstance(params[key], dict):
            for sub_key in list(user_params[key].keys()):
                if sub_key not in params[key]:
                    del user_params[key][sub_key]
    _deep_merge(params, user_params)
    splat = params.get("splatting", {})
    if isinstance(splat.get("eod_phase_rad"), list):
        splat["eod_phase_rad"] = tuple(splat["eod_phase_rad"])
    if isinstance(splat.get("reso_phase_shift_px"), list):
        splat["reso_phase_shift_px"] = tuple(splat["reso_phase_shift_px"])
    return params


# apply post-bincount accumulation kernel — all families, in-place on 2D float arr.
# width_px = sigma for gauss; half-width radius for every other family.
def _apply_kernel(arr, kernel_type, width_px, upsample, beta=8.0):
    import math
    w  = float(width_px) * upsample        # effective width in upsampled grid pixels
    kt = (kernel_type or "gauss").lower()

    if kt == "nearest" or w < 1e-6:
        return                              # no-op: raw bincount

    if kt == "gauss":
        scipy.ndimage.gaussian_filter(arr, sigma=w, output=arr)
        return

    # jinc is radial (non-separable) → 2D kernel + fftconvolve
    if kt == "jinc":
        from scipy.special import j1
        from scipy.signal import fftconvolve
        r = max(1, int(math.ceil(w)))
        ax = np.arange(-r, r + 1, dtype=np.float64)
        xx, yy = np.meshgrid(ax, ax)
        rr = np.sqrt(xx ** 2 + yy ** 2) / w * np.pi
        k2 = np.where(rr < 1e-8, 1.0, 2.0 * j1(rr) / (rr + 1e-30))
        k2 = np.maximum(k2, 0.0)
        if k2.sum() < 1e-12: k2[:] = 1.0
        k2 /= k2.sum()
        arr[:] = fftconvolve(arr, k2, mode="same").astype(arr.dtype, copy=False)
        return

    # separable families: build a 1D kernel, convolve along both axes
    r = max(1, int(math.ceil(w)))
    x = np.arange(-r, r + 1, dtype=np.float64)
    if kt in ("tri", "triangular", "bartlett"):
        k1 = np.maximum(0.0, 1.0 - np.abs(x) / w)
    elif kt == "box":
        k1 = (np.abs(x) <= w).astype(np.float64)
    elif kt == "kaiser":
        k1 = np.i0(beta * np.sqrt(np.maximum(1 - (x / r) ** 2, 0))) / np.i0(beta)
    elif kt in ("epan", "epanechnikov"):
        u  = x / w
        k1 = np.maximum(0.0, 0.75 * (1.0 - u ** 2))
    else:
        raise ValueError(f"Unknown kernel_type {kernel_type!r}. Use: "
                         "nearest | gauss | box | tri | kaiser | epan | jinc")
    if k1.sum() < 1e-12: k1[:] = 1.0
    k1 /= k1.sum()
    scipy.ndimage.convolve1d(arr, k1, axis=0, output=arr)
    scipy.ndimage.convolve1d(arr, k1, axis=1, output=arr)


def _splat_frame(
    frame: np.ndarray,
    dst: np.ndarray,
    scan_model: np.ndarray,
    eod_amplitude_px: float,
    eod_phase_rad: tuple,
    splat_sigma_px: float,
    splat_grid_upsample_factor: int,
    impute_missing: bool = True,
    kernel_type: str = "gauss",
    kernel_beta: float = 8.0,
):
    v        = scan_model[:, :, 0].astype(np.float32, copy=True)
    u        = scan_model[:, :, 1].astype(np.float32, copy=False)
    s        = np.empty(v.shape, dtype=np.float32)
    eod_freq = None
    for i in range(frame.shape[1]):
        line_s   = frame[0, i, :]
        line_eod = frame[1, i, :]
        line_eod, eod_freq = osc_matched_filt(line_eod, eod_freq, phase_shift=eod_phase_rad[int(i % 2)])
        line_eod = (line_eod - line_eod.min()) / (line_eod.max() - line_eod.min()) - 0.5
        line_eod = (eod_amplitude_px * line_eod).astype(np.float32, copy=False)
        if i % 2 == 0:
            v[i, :] += line_eod
            s[i, :]  = line_s
        else:
            v[i, :] += line_eod[::-1]
            s[i, :]  = line_s[::-1]
    n_y, n_x = dst.shape
    ii  = np.clip(v, 0, n_y - 1).astype(np.int32, copy=False)
    jj  = np.clip(u, 0, n_x - 1).astype(np.int32, copy=False)
    idx = (ii.ravel().astype(np.int64, copy=False) * np.int64(n_x) +
           jj.ravel().astype(np.int64, copy=False))
    weights     = s.ravel().astype(np.float32, copy=False)
    numerator   = np.bincount(idx, weights=weights, minlength=n_y * n_x).reshape(n_y, n_x).astype(np.float32, copy=False)
    denominator = np.bincount(idx, minlength=n_y * n_x).reshape(n_y, n_x).astype(np.float32, copy=False)
    _apply_kernel(numerator,   kernel_type, splat_sigma_px, splat_grid_upsample_factor, kernel_beta)
    _apply_kernel(denominator, kernel_type, splat_sigma_px, splat_grid_upsample_factor, kernel_beta)
    if impute_missing:
        impute_mask = denominator == 0
    np.divide(numerator, np.maximum(denominator, 1e-18), out=dst)
    if impute_missing:
        impute_with_ckdtree(dst, impute_mask, inplace=True)
    if splat_grid_upsample_factor > 1:
        final_n_y = n_y // splat_grid_upsample_factor
        final_n_x = n_x // splat_grid_upsample_factor
        dst[:final_n_y, :final_n_x] = scipy.ndimage.zoom(
            dst, zoom=1/splat_grid_upsample_factor, order=1)[:final_n_y, :final_n_x]


_progress = None


def _init_splat_worker(progress):
    global _progress
    _progress = progress


def _splat_worker(chunk, input_mm_path, input_shape, input_dtype,
                  output_mm_path, output_shape, output_dtype, splat_args):
    mm_in  = np.memmap(input_mm_path,  shape=input_shape,  dtype=input_dtype,  mode='r+')
    mm_out = np.memmap(output_mm_path, shape=output_shape, dtype=output_dtype, mode='r+')
    for i in chunk:
        _splat_frame(mm_in[i], mm_out[i], **splat_args)
        with _progress.get_lock():
            _progress.value += 1
    mm_in.flush()
    mm_out.flush()


def splat_series(
    output_path: str,
    series: np.ndarray,
    eod_n_spots: int,
    eod_amplitude: float,
    eod_phase_rad,
    reso_phase_shift_px,
    reso_temporal_fill_fraction: float,
    scan_aspect: float,
    eod_intensity_correction,
    splat_grid_upsample_factor: int,
    splat_sigma_px: float,
    impute_missing: bool = False,
    kernel_type: str = "gauss",
    kernel_beta: float = 8.0,
    use_multiprocessing=True,
    save_preview=False,
    save_tiff=True,
    progress_callback: Optional[Callable[[int, int], None]] = None,
    progress_interval_s: float = 0.2,
    verbose: bool = False,
):
    tmp_out_path = None
    tmp_in_path  = None
    input_buffer = None
    mm_out       = None
    try:
        input_dtype = np.dtype(series.dtype)
        series      = np.asarray(series, dtype=np.float32)
        n_frames    = series.shape[0]
        n_lines     = series.shape[2]
        n_line      = series.shape[3]
        n_y         = int(n_lines * eod_n_spots * splat_grid_upsample_factor)
        n_x         = int(n_y * scan_aspect)
        n_modeled_line        = int(n_line / reso_temporal_fill_fraction)
        n_blanked             = n_modeled_line - n_line
        n_total               = int(n_lines * n_modeled_line)
        spatial_fill_fraction = np.sin(reso_temporal_fill_fraction * np.pi / 2)
        t = np.arange(n_total)
        y = np.linspace(0, n_y, n_total)
        x = np.cos(np.pi / n_modeled_line * t) / spatial_fill_fraction
        x = (x + 1.0) / 2.0 * n_x
        eod_amplitude_px = eod_amplitude * n_y
        odd_mask  = (np.arange(n_line) + n_blanked / 2 - reso_phase_shift_px[0]).astype(int)
        even_mask = (np.arange(n_line) + n_blanked / 2 + reso_phase_shift_px[1]).astype(int)
        scan_model = np.zeros((n_lines, n_line, 2), dtype=np.float32)
        for i in range(n_lines):
            if i % 2 == 0:
                scan_model[i, :, 0] = y[even_mask + i * n_modeled_line]
                scan_model[i, :, 1] = x[even_mask + i * n_modeled_line]
            else:
                scan_model[i, :, 0] = y[odd_mask + i * n_modeled_line]
                scan_model[i, :, 1] = x[odd_mask + i * n_modeled_line]
        if eod_intensity_correction:
            if verbose:
                print("Removing multiplicative and additive dependence of signal on EOD scan position...", end='\r')
            series[:, 0, :, :] = bias_correction(
                series[:, 0, :, :].flatten(),
                series[:, 1, :, :].flatten(),
                eps=1e-2
            ).reshape(series[:, 0, :, :].shape)
            if verbose:
                print('...Done.')
        mm_out_shape = (n_frames, n_y, n_x)
        tmp_out      = tempfile.NamedTemporaryFile('w+', delete=False)
        tmp_out_path = tmp_out.name
        tmp_out.close()
        mm_out = np.memmap(tmp_out_path, dtype=np.float32, mode='w+', shape=mm_out_shape)
        splat_args = {
            "scan_model":                scan_model,
            "eod_amplitude_px":          eod_amplitude_px,
            "eod_phase_rad":             eod_phase_rad,
            "splat_sigma_px":            splat_sigma_px,
            "splat_grid_upsample_factor": splat_grid_upsample_factor,
            "impute_missing":            bool(impute_missing),
            "kernel_type":               kernel_type,
            "kernel_beta":               float(kernel_beta),
        }
        start = time.time()
        if use_multiprocessing and n_frames > 1:
            mm_in_shape  = series.shape
            tmp_in       = tempfile.NamedTemporaryFile('w+', delete=False)
            tmp_in_path  = tmp_in.name
            tmp_in.close()
            input_buffer = np.memmap(tmp_in_path, dtype=np.float32, mode='w+', shape=mm_in_shape)
            input_buffer[:] = series[:]
            input_buffer.flush()
            n_processes = int(np.minimum(0.042 * np.power(n_frames, 0.658) + 2, os.cpu_count()))
            chunks      = [range(i * (n_frames // n_processes),
                                 (i + 1) * (n_frames // n_processes) if i < n_processes - 1 else n_frames)
                           for i in range(n_processes)]
            if verbose:
                print(f"Using multiprocessing with {n_processes} processes to splat {n_frames} frames...")
            input_args  = (tmp_in_path, mm_in_shape, np.float32)
            output_args = (tmp_out_path, mm_out_shape, np.float32)
            mp_context  = multiprocessing.get_context('spawn')
            progress    = mp_context.Value('i', 0)
            with mp_context.Pool(processes=n_processes, initializer=_init_splat_worker,
                                 initargs=(progress,)) as pool:
                results = pool.starmap_async(
                    _splat_worker,
                    [(chunk, *input_args, *output_args, splat_args) for chunk in chunks])
                if verbose or progress_callback is not None:
                    last_emit = 0.0
                    while not results.ready():
                        with progress.get_lock():
                            completed = int(progress.value)
                        now = time.time()
                        if progress_callback is not None and (now - last_emit) >= float(progress_interval_s):
                            progress_callback(completed, n_frames)
                            last_emit = now
                        if verbose:
                            rate = completed / (now - start) if completed > 0 else 0
                            print(f"Splatted {completed}/{n_frames} frames at {rate:.2f} fps", end='\r')
                        if completed >= n_frames:
                            break
                        time.sleep(0.05)
                results.get()
            if progress_callback is not None:
                progress_callback(n_frames, n_frames)
        else:
            for i in range(n_frames):
                _splat_frame(frame=series[i, :, :, :], dst=mm_out[i, :, :], **splat_args)
                if progress_callback is not None:
                    progress_callback(i + 1, n_frames)
                if verbose:
                    elapsed = time.time() - start
                    rate    = (i + 1) / elapsed
                    print(f"Splatted frame {i+1}/{n_frames} rate: {rate:.2f} fps", end='\r')
            if progress_callback is not None:
                progress_callback(n_frames, n_frames)
        dst_series = mm_out[:n_frames,
                            :n_y // splat_grid_upsample_factor,
                            :n_x // splat_grid_upsample_factor]
        elapsed = time.time() - start
        if verbose:
            print(f'Finished splatting {n_frames} frames in {elapsed:.2f} seconds.')
        if save_preview:
            plt.imsave(os.path.splitext(output_path)[0] + '_preview.png',
                       dst_series.mean(axis=0), cmap='gray')
        if save_tiff:
            out_dt = input_dtype
            if np.issubdtype(out_dt, np.integer):
                info = np.iinfo(out_dt)
                with tifffile.TiffWriter(output_path, bigtiff=True) as tw:
                    for i in range(dst_series.shape[0]):
                        frame = dst_series[i]
                        frame = np.rint(frame)
                        frame = np.clip(frame, info.min, info.max)
                        tw.write(frame.astype(out_dt, copy=False), contiguous=True)
            else:
                tifffile.imwrite(output_path, dst_series.astype(out_dt, copy=False), dtype=out_dt)
            return None
        out    = np.array(dst_series, copy=True)
        out_dt = input_dtype
        if np.issubdtype(out_dt, np.integer):
            info = np.iinfo(out_dt)
            out  = np.rint(out)
            out  = np.clip(out, info.min, info.max)
            return out.astype(out_dt, copy=False)
        return out.astype(out_dt, copy=False)
    finally:
        _release_memmap(input_buffer)
        _release_memmap(mm_out)
        _safe_unlink(tmp_in_path)
        _safe_unlink(tmp_out_path)


def _process_series(output_path: str, series: np.ndarray, params: dict,
                    save_preview=False, verbose=False):
    if params["preprocessing"]["drop_lines"] > 0:
        series = series[:, :, params["preprocessing"]["drop_lines"]:, :]
    if params["preprocessing"]["n_frames"] is not None:
        series = series[:params["preprocessing"]["n_frames"], :, :, :]
    return splat_series(output_path, series, **params["splatting"],
                        save_preview=save_preview, verbose=verbose)


# ============================================================
# CLI
# ============================================================

# load raw, run lab splat algorithm exactly, write splatted.tif
def main():
    import argparse
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("raw",          help="path to raw interleaved .tif")
    ap.add_argument("--params",     default=DEFAULT_PARAMS_PATH)
    ap.add_argument("--out",        default="./run016_out/trial_00011")
    ap.add_argument("--max-frames", type=int, default=0, help="0 = all frames")
    ap.add_argument("--no-mp",      action="store_true", help="disable multiprocessing")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    params = load_params(args.params)
    if args.max_frames:
        params["preprocessing"]["n_frames"] = args.max_frames
    if args.no_mp:
        params["splatting"]["use_multiprocessing"] = False

    out_tif = os.path.join(args.out, "splatted.tif")
    print(f"loading: {args.raw}")
    t0     = time.time()
    series = load_ojami_tiff(args.raw, n_frames=params["preprocessing"]["n_frames"],
                             verbose=True)
    print(f"  loaded {series.shape} in {time.time()-t0:.1f}s")
    print(f"splatting -> {out_tif}")
    _process_series(out_tif, series, params, save_preview=True, verbose=True)
    print("DONE:", os.path.abspath(args.out))


if __name__ == "__main__":
    main()

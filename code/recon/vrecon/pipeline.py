"""pipeline.py — run a reconstruction over a whole acquisition, in parallel.

Two entry points, both driven by the same worker pool:

    recon_mean(...)   -> {method: mean image}     temporal mean; the structural/anatomy image
    recon_stack(...)  -> (F, oy, ox) memmap       the full reconstructed movie, one method

The raw series is staged into a memmap so the worker processes share it instead of each
receiving a multi-GB copy. Frames are dealt round-robin across workers (`chunks`), so a slow
frame doesn't strand a core.

NOTE ON FRAME COUNT: everything here defaults to ALL frames. The metrics and archive/code/figures_old in this
repo are full-length (2200 frames for acq00050, 4400 for 3p5) — a subsampled recon has a
different noise floor and is not comparable to them. `--frames N` exists for smoke tests.
"""
import multiprocessing as mp
import os
import tempfile
import time

import numpy as np

from . import splatting as S
from .geometry import build_scan_model
from .methods import REGISTRY, recon_one

_W = {}


def load_series(raw, params, frames=0, verbose=True):
    """Raw .tif + params -> (series, scan model, grid sizes, splat params).

    Returns (series, sm, n_y, n_x, oy, ox, p) where series is (F, 2, n_lines, n_line):
    channel 0 = fluorescence, channel 1 = the EOD monitor.
    """
    par = S.load_params(params)
    p = par["splatting"]
    drop = par["preprocessing"]["drop_lines"]
    nf = frames if frames and frames > 0 else None
    series = S.load_ojami_tiff(raw, n_frames=nf, verbose=verbose)
    series = np.ascontiguousarray(series[:, :, drop:, :], dtype=np.float32)
    _, _, n_lines, n_line = series.shape
    up = p["splat_grid_upsample_factor"]
    sm, n_y, n_x = build_scan_model(n_lines, n_line, p)
    return series, sm, n_y, n_x, n_y // up, n_x // up, p


def _stage(series):
    """Put the series in a temp memmap so workers share one copy."""
    tmp = tempfile.NamedTemporaryFile(suffix=".dat", delete=False)
    tmp.close()
    mm = np.memmap(tmp.name, dtype=np.float32, mode="w+", shape=series.shape)
    mm[:] = series[:]
    mm.flush()
    return tmp.name, tuple(series.shape)


def _chunks(n_frames, procs):
    c = [list(range(i, n_frames, procs)) for i in range(procs)]
    return [x for x in c if x]


# ------------------------------------------------------------------- mean image
def _init_mean(mm_path, mm_shape, sm, n_y, n_x, p, oy, ox, methods, overrides, dedup):
    _W.update(dict(mm=np.memmap(mm_path, dtype=np.float32, mode="r", shape=mm_shape),
                   sm=sm, n_y=n_y, n_x=n_x, p=p, oy=oy, ox=ox,
                   methods=methods, overrides=overrides, dedup=dedup))


def _work_mean(idx):
    sums = {m: None for m in _W["methods"]}
    for f in idx:
        rec = recon_one(_W["mm"][f], _W["sm"], _W["n_y"], _W["n_x"], _W["p"],
                        _W["oy"], _W["ox"], _W["methods"],
                        overrides=_W["overrides"], dedup_samples=_W["dedup"])
        for m, img in rec.items():
            sums[m] = img.astype(np.float64) if sums[m] is None else sums[m] + img
    return len(idx), sums


def recon_mean(raw, params, methods, frames=0, procs=None, overrides=None,
               dedup=True, verbose=True):
    """Temporal-mean reconstruction for each method -> ({method: image}, n_frames)."""
    procs = procs or max(1, (os.cpu_count() or 2) - 1)
    for m in methods:
        if m not in REGISTRY:
            raise KeyError(f"unknown method {m!r}; known: {sorted(REGISTRY)}")
    series, sm, n_y, n_x, oy, ox, p = load_series(raw, params, frames, verbose)
    n_frames = series.shape[0]
    if verbose:
        print(f"frames={n_frames}  fine={n_y}x{n_x}  output={oy}x{ox}  procs={procs}")
        print(f"methods: {methods}")
    mm_path, mm_shape = _stage(series)
    del series
    sums = {m: None for m in methods}
    done, t0 = 0, time.time()
    ctx = mp.get_context("spawn")
    init = (mm_path, mm_shape, sm, n_y, n_x, p, oy, ox, methods, overrides or {}, dedup)
    try:
        with ctx.Pool(procs, initializer=_init_mean, initargs=init) as pool:
            for nc, part in pool.imap_unordered(_work_mean, _chunks(n_frames, procs)):
                done += nc
                for m in methods:
                    sums[m] = part[m] if sums[m] is None else sums[m] + part[m]
                if verbose:
                    print(f"  {done}/{n_frames}  ({done/(time.time()-t0):.1f} fps)", end="\r")
    finally:
        S._safe_unlink(mm_path)
    if verbose:
        print()
    return {m: (sums[m] / n_frames).astype(np.float32) for m in methods}, n_frames


# ------------------------------------------------------------------- full movie
def _init_stack(mm_path, mm_shape, mov_path, sm, n_y, n_x, p, oy, ox, method, overrides, dedup):
    _W.update(dict(mm=np.memmap(mm_path, dtype=np.float32, mode="r", shape=mm_shape),
                   mov=np.memmap(mov_path, dtype=np.float32, mode="r+",
                                 shape=(mm_shape[0], oy, ox)),
                   sm=sm, n_y=n_y, n_x=n_x, p=p, oy=oy, ox=ox,
                   method=method, overrides=overrides, dedup=dedup))


def _work_stack(idx):
    m = _W["method"]
    for f in idx:
        rec = recon_one(_W["mm"][f], _W["sm"], _W["n_y"], _W["n_x"], _W["p"],
                        _W["oy"], _W["ox"], [m],
                        overrides=_W["overrides"], dedup_samples=_W["dedup"])
        _W["mov"][f] = rec[m]
    _W["mov"].flush()
    return len(idx)


def recon_stack(raw, params, method, out_path, frames=0, procs=None, overrides=None,
                dedup=True, verbose=True):
    """Reconstruct EVERY frame with one method -> (F, oy, ox) float32 memmap at `out_path`.

    Written straight to disk: a full 2200-frame recon at 150x382 is ~500 MB, and several of
    them at once will not fit in RAM on a login node.
    """
    procs = procs or max(1, (os.cpu_count() or 2) - 1)
    if method not in REGISTRY:
        raise KeyError(f"unknown method {method!r}; known: {sorted(REGISTRY)}")
    series, sm, n_y, n_x, oy, ox, p = load_series(raw, params, frames, verbose)
    n_frames = series.shape[0]
    if verbose:
        print(f"frames={n_frames}  output={oy}x{ox}  procs={procs}  method={method}")
    mm_path, mm_shape = _stage(series)
    del series
    mov = np.memmap(out_path, dtype=np.float32, mode="w+", shape=(n_frames, oy, ox))
    del mov                                  # workers reopen it r+
    done, t0 = 0, time.time()
    ctx = mp.get_context("spawn")
    init = (mm_path, mm_shape, out_path, sm, n_y, n_x, p, oy, ox, method,
            overrides or {}, dedup)
    try:
        with ctx.Pool(procs, initializer=_init_stack, initargs=init) as pool:
            for nc in pool.imap_unordered(_work_stack, _chunks(n_frames, procs)):
                done += nc
                if verbose:
                    print(f"  {done}/{n_frames}  ({done/(time.time()-t0):.1f} fps)", end="\r")
    finally:
        S._safe_unlink(mm_path)
    if verbose:
        print()
    return np.memmap(out_path, dtype=np.float32, mode="r", shape=(n_frames, oy, ox))

"""
Noise-characterization GATE for blind-spot denoising.

Blind-spot nets (SUPPORT, and our planned MAE-ST center-tube ViT) assume the
NOISE is zero-mean and ~independent across the blind-spot radius in space and
time. Splatting (3x upsample, Gaussian sigma=0.25px) + warp/registration can
correlate noise spatially, which silently caps how much a blind-spot net can
recover. This script measures, for each recon stage:

  (1) temporal noise whiteness  - lag-1..k autocorr of the per-pixel temporal
      difference (white noise -> ACF ~ -0.5 at lag1 from differencing, ~0 after)
  (2) spatial noise correlation - 2D autocorr of the temporal-difference frames
      (static anatomy cancels in the time-diff, leaving mostly noise). Reports
      normalized corr at radial lags 1,2,3 px. Large lag1/lag2 => splat-smeared
      noise => smaller usable blind spot.

Reads only a bounded subset of frames to stay under the 3GB login cgroup cap.
"""
import os, glob, sys
import numpy as np
import tifffile

DATA = "/scratch/sd5963/voltage_denoising_2026/data"
ACQ = 11
NFRAMES = 400          # bounded read
STAGES = {
    "splatted":           f"*_{ACQ:05d}_splatted.tif",
    "aligned_to_session": f"*_{ACQ:05d}_splatted_aligned_to_session.tif",
}

def find(pat):
    g = [x for x in glob.glob(os.path.join(DATA, pat)) if os.path.getsize(x) > 1e5]
    return sorted(g)[0] if g else None

def radial_autocorr_2d(diff):
    """Mean over time of normalized 2D spatial autocorr at small lags.
    diff: (T,Y,X) temporal-difference stack (noise-dominated)."""
    # per-frame zero-mean
    d = diff - diff.mean(axis=(1, 2), keepdims=True)
    var = (d * d).mean(axis=(1, 2))                       # (T,)
    var[var == 0] = np.nan
    def lagcorr(dy, dx):
        a = d[:, max(dy,0):d.shape[1]+min(dy,0), max(dx,0):d.shape[2]+min(dx,0)]
        b = d[:, max(-dy,0):d.shape[1]+min(-dy,0), max(-dx,0):d.shape[2]+min(-dx,0)]
        c = (a * b).mean(axis=(1, 2)) / var
        return np.nanmean(c)
    out = {}
    out["lag0"]  = 1.0
    out["lag1_x"] = lagcorr(0, 1)
    out["lag1_y"] = lagcorr(1, 0)
    out["lag2_x"] = lagcorr(0, 2)
    out["lag2_y"] = lagcorr(2, 0)
    out["lag3_x"] = lagcorr(0, 3)
    return out

def temporal_whiteness(stack, npix=2000):
    """lag-1..4 autocorr of per-pixel temporal difference, averaged over a
    random-but-deterministic pixel sample. White noise after differencing has
    lag1 ~ -0.5 (the differencing signature), lag>=2 ~ 0."""
    T, Y, X = stack.shape
    ys = np.linspace(5, Y-6, 50).astype(int)
    xs = np.linspace(5, X-6, 40).astype(int)
    px = stack[:, ys][:, :, xs].reshape(T, -1).astype(np.float64)  # (T, P)
    d = np.diff(px, axis=0)                                         # (T-1, P)
    d = d - d.mean(axis=0, keepdims=True)
    var = (d * d).mean(axis=0)
    var[var == 0] = np.nan
    acf = {}
    for k in (1, 2, 3, 4):
        c = (d[k:] * d[:-k]).mean(axis=0) / var
        acf[f"lag{k}"] = np.nanmean(c)
    return acf

print(f"acq {ACQ:05d}, reading first {NFRAMES} frames per stage\n")
for stage, pat in STAGES.items():
    src = find(pat)
    if not src:
        print(f"[{stage}] NOT FOUND ({pat})"); continue
    with tifffile.TiffFile(src) as t:
        shp = t.series[0].shape; dt = t.series[0].dtype
    stack = tifffile.imread(src, key=range(0, min(NFRAMES, shp[0]))).astype(np.float32)
    diff = np.diff(stack, axis=0)            # noise-dominated
    print(f"=== {stage} ===  full {shp} {dt}; using {stack.shape}")
    print(f"  intensity: mean={stack.mean():.2f}  std={stack.std():.2f}")
    print(f"  time-diff std (noise proxy): {diff.std():.3f}")
    tw = temporal_whiteness(stack)
    print(f"  TEMPORAL diff-ACF: lag1={tw['lag1']:+.3f} lag2={tw['lag2']:+.3f} "
          f"lag3={tw['lag3']:+.3f} lag4={tw['lag4']:+.3f}")
    print(f"      (white->lag1~-0.5, lag2..~0;  excess at lag>=2 = temporally-correlated noise/signal)")
    sc = radial_autocorr_2d(diff)
    print(f"  SPATIAL noise-ACF: lag1_x={sc['lag1_x']:+.3f} lag1_y={sc['lag1_y']:+.3f} "
          f"lag2_x={sc['lag2_x']:+.3f} lag2_y={sc['lag2_y']:+.3f} lag3_x={sc['lag3_x']:+.3f}")
    print(f"      (independent noise->~0 at all lags; large lag1/lag2 = splat-correlated -> need bigger blind spot)\n")
    del stack, diff

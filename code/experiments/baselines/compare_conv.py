"""2026-11-13: DeepVID / CellMincer acq 17 outputs are not memory-mappable and DeepVID drops 7 frames. Find each movie's frame lag
against raw by correlating hand-ROI traces (lags -10..10), write an uncompressed 4400-frame float32 copy aligned to raw
(frames without a prediction are filled with raw), so the one-ruler and the extra metrics index the same events."""
import sys, json, numpy as np, tifffile
R = '/scratch/vsp7230/Voltage_Denoising/'; E = R + ''; O = E + 'experiments/new_runs/baselines_compare/conv/'
import os; os.makedirs(O, exist_ok=True)
raw = tifffile.imread(R + 'data/run12/recon/recon_00017_adaptive_yfloor.tif').astype(np.float32)
hand = tifffile.imread(R + 'data/run12/masks/hand_masks.tif') > 0
def tr(m): return np.stack([m[:, h].mean(1) for h in hand])
def hp(x): from scipy.ndimage import median_filter; return x - median_filter(x, size=(1, 51), mode='nearest')
rt = hp(tr(raw)); info = {}
for name, p in (('deepvid', E + 'diagnosis_20260911/deepvid/denoised_00017.tif'), ('cellmincer', E + 'cellmincer_run12/cellmincer_ref80k/denoised_00017.tif')):
    m = tifffile.imread(p).astype(np.float32); T = len(m); mt = hp(tr(m)); best = None
    for lag in range(-10, 11):           # movie frame i  <->  raw frame i + lag
        a0, a1 = max(0, -lag), min(T, len(raw) - lag)
        c = np.mean([np.corrcoef(mt[r, a0:a1], rt[r, a0 + lag:a1 + lag])[0, 1] for r in (5, 7, 8, 15)])
        if best is None or c > best[1]: best = (lag, float(c))
    lag = best[0]; out = raw.copy(); a0, a1 = max(0, -lag), min(T, len(raw) - lag); out[a0 + lag:a1 + lag] = m[a0:a1]
    tifffile.imwrite(O + f'{name}_00017_aligned.tif', out); info[name] = dict(frames=T, lag=lag, corr=round(best[1], 3)); print(name, info[name], flush=True)
json.dump(info, open(O + 'align.json', 'w'), indent=1)

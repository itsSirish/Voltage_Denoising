"""Mask-free, data-derived footprints for the cell terms (replaces hand/Cellpose masks).
Spike-band NMF on RAW training movies (acq 17 is never used):
  hp = x - (31-frame running mean) per pixel; 2x2 spatial binning; per-pixel robust sigma; V = max(hp - 2 sigma, 0)  (only supra-noise
  fast positive excursions, i.e. spike-band co-activity); NMF V ~ W H (frames x K, K x pixels) with an L1 penalty on H (sparse maps).
Each spatial map H_k: smoothed 1 px, normalised to its max, support = values > THR, area filter, upsampled x2.
Writes footprints_roistack.tif (K x 180 x 468 uint8 support) and footprints_weights.tif (float32, weights normalised to sum 1 per footprint),
plus a figure and per-hand-ROI overlap stats.  usage: nmf_footprints.py K THR ACQ[,ACQ...] OUTDIR [SIG=1.5] [Z=3]
v2: the binned spike-band movie is Gaussian-smoothed in space (SIG binned px) BEFORE the per-pixel z threshold, so spatially
coherent events (spikes) survive and pixel noise does not (v1 thresholded raw per-pixel noise and found speckle)."""
import sys, os, json, time, numpy as np, tifffile
from scipy.ndimage import uniform_filter1d, gaussian_filter, label, binary_dilation
from sklearn.decomposition import NMF
K, THR, ACQS, OUT = int(sys.argv[1]), float(sys.argv[2]), sys.argv[3].split(','), sys.argv[4]
SIG = float(sys.argv[5]) if len(sys.argv) > 5 else 1.5; Z = float(sys.argv[6]) if len(sys.argv) > 6 else 3.0
R = '/scratch/vsp7230/Voltage_Denoising/'; D = R + 'data/run12/recon/'
assert '00017' not in ACQS, 'acq 17 is the held-out test recording'
os.makedirs(OUT, exist_ok=True); t0 = time.time(); blocks = []
for a in ACQS:
    m = np.asarray(tifffile.imread(D + f'recon_{a}_adaptive_yfloor.tif'), np.float32); T, H, W = m.shape
    hp = m - uniform_filter1d(m, 31, axis=0, mode='nearest'); del m
    hb = hp[:, :H // 2 * 2, :W // 2 * 2].reshape(T, H // 2, 2, W // 2, 2).mean((2, 4)); del hp
    hb = gaussian_filter(hb, (0, SIG, SIG))
    sd = 1.4826 * np.median(np.abs(hb - np.median(hb, 0)), 0) + 1e-6
    blocks.append(np.maximum(hb - Z * sd, 0).astype(np.float32).reshape(T, -1)); print(a, 'prepared', round(time.time() - t0), 's', flush=True)
V = np.concatenate(blocks); del blocks; hb_shape = (H // 2, W // 2)
print('V', V.shape, 'nonzero frac', round(float((V > 0).mean()), 4), flush=True)
nmf = NMF(n_components=K, init='nndsvda', alpha_H=1e-3, l1_ratio=1.0, max_iter=400, tol=1e-4, random_state=0)
Wt = nmf.fit_transform(V); Hs = nmf.components_; print('NMF done', round(time.time() - t0), 's, iters', nmf.n_iter_, flush=True)
sup, wts, info = [], [], []
for k in range(K):
    mk = gaussian_filter(Hs[k].reshape(hb_shape), 1.0); mk = mk / (mk.max() + 1e-12)
    s = mk > THR; area = int(s.sum())
    if area < 15 or area > 900: info.append(dict(k=k, kept=False, area_binned=area)); continue
    up = lambda a: np.kron(a, np.ones((2, 2)))[:H, :W] if a.shape[0] * 2 >= H else np.pad(np.kron(a, np.ones((2, 2))), ((0, H - a.shape[0] * 2), (0, W - a.shape[1] * 2)))
    S = up(s.astype(np.float32)) > 0.5; Wk = up(mk * s).astype(np.float32); Wk /= Wk.sum()
    sup.append(S); wts.append(Wk); info.append(dict(k=k, kept=True, area_px=int(S.sum()), n_pieces=int(label(s)[1])))
sup, wts = np.array(sup, np.uint8), np.array(wts, np.float32)
tifffile.imwrite(OUT + '/footprints_roistack.tif', sup); tifffile.imwrite(OUT + '/footprints_weights.tif', wts)
hand = tifffile.imread(R + 'data/run12/masks/hand_masks.tif') > 0
iou = []
for r, hm in enumerate(hand):
    best = max(((float((hm & (f > 0)).sum() / ((hm | (f > 0)).sum() + 1e-9)), j) for j, f in enumerate(sup)), default=(0.0, -1))
    iou.append(dict(hand_roi=r, best_iou=round(best[0], 3), footprint=best[1]))
cover = float((sup.any(0) & hand.any(0)).sum() / hand.any(0).sum())
json.dump(dict(K=K, thr=THR, sig=SIG, z=Z, acqs=ACQS, kept=int(len(sup)), hand_cover=round(cover, 3), hand_iou=iou, comps=info, seconds=round(time.time() - t0)), open(OUT + '/footprints.json', 'w'), indent=1)
print('kept', len(sup), 'of', K, '| fraction of hand-ROI pixels covered', round(cover, 3), '| median best IoU', np.median([d['best_iou'] for d in iou]), flush=True)
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
mean = np.asarray(tifffile.memmap(D + f'recon_{ACQS[0]}_adaptive_yfloor.tif', mode='r')[::25], np.float32).mean(0)
fig, ax = plt.subplots(1, 2, figsize=(14, 3.4), dpi=130)
for a in ax: a.imshow(mean, cmap='gray', vmax=np.percentile(mean, 99.5)); a.axis('off')
cols = plt.cm.tab20(np.linspace(0, 1, max(len(sup), 1)))
for j, f in enumerate(sup): ax[0].contour(f, [0.5], colors=[cols[j % 20]], linewidths=0.8)
for hm in hand: ax[1].contour(hm, [0.5], colors=['#E0B040'], linewidths=0.8)
ax[0].set_title(f'NMF spike-band footprints ({len(sup)}), no masks used', fontsize=10); ax[1].set_title('hand-drawn ROIs (for comparison only)', fontsize=10)
fig.tight_layout(); fig.savefig(OUT + '/footprints.png'); print('done', round(time.time() - t0), 's')

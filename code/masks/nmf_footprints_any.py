"""Mask-free, data-derived footprints for the cell terms (replaces hand/Cellpose masks).
Spike-band NMF on RAW training movies (acq 17 is never used):
  hp = x - (31-frame running mean) per pixel; 2x2 spatial binning; per-pixel robust sigma; V = max(hp - 2 sigma, 0)  (only supra-noise
  fast positive excursions, i.e. spike-band co-activity); NMF V ~ W H (frames x K, K x pixels) with an L1 penalty on H (sparse maps).
Each spatial map H_k: smoothed 1 px, normalised to its max, support = values > THR, area filter, upsampled x2.
Writes footprints_roistack.tif (K x 180 x 468 uint8 support) and footprints_weights.tif (float32, weights normalised to sum 1 per footprint),
plus a figure and per-hand-ROI overlap stats.  usage: nmf_footprints_any.py K THR ACQ[,ACQ...] OUTDIR SIG Z DATADIR FILEPAT TESTACQ ROISTACK|none
(any dataset: FILEPAT like recon_{acq}_adaptive.tif; TESTACQ is refused as a training source unless it is the only recording; border footprints dropped inside)
v2: the binned spike-band movie is Gaussian-smoothed in space (SIG binned px) BEFORE the per-pixel z threshold, so spatially
coherent events (spikes) survive and pixel noise does not (v1 thresholded raw per-pixel noise and found speckle)."""
import sys, os, json, time, numpy as np, tifffile
from scipy.ndimage import uniform_filter1d, gaussian_filter, label, binary_dilation
from sklearn.decomposition import NMF
K, THR, ACQS, OUT = int(sys.argv[1]), float(sys.argv[2]), sys.argv[3].split(','), sys.argv[4]
SIG, Z, D, PAT, TEST, ROIS = float(sys.argv[5]), float(sys.argv[6]), sys.argv[7].rstrip('/') + '/', sys.argv[8], sys.argv[9], sys.argv[10]
R = '/scratch/vsp7230/Voltage_Denoising/'
assert TEST not in ACQS or len(ACQS) == 1, 'the held-out test recording is not a training source'
os.makedirs(OUT, exist_ok=True); t0 = time.time(); blocks = []
for a in ACQS:
    m = np.asarray(tifffile.imread(D + PAT.format(acq=a)), np.float32); T, H, W = m.shape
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
    def up(a):
        k2 = np.kron(a, np.ones((2, 2))); k2 = np.pad(k2, ((0, max(0, H - k2.shape[0])), (0, max(0, W - k2.shape[1])))); return k2[:H, :W]
    S = up(s.astype(np.float32)) > 0.5; Wk = up(mk * s).astype(np.float32); Wk /= Wk.sum()
    sup.append(S); wts.append(Wk); info.append(dict(k=k, kept=True, area_px=int(S.sum()), n_pieces=int(label(s)[1])))
sup, wts = np.array(sup, np.uint8), np.array(wts, np.float32)
edge = np.zeros((H, W), bool); edge[:8] = edge[-8:] = True; edge[:, :8] = edge[:, -8:] = True
keep = [j for j in range(len(sup)) if (sup[j].astype(bool) & edge).sum() / max(sup[j].sum(), 1) < 0.15]
print('border footprints dropped:', len(sup) - len(keep), flush=True); sup, wts = sup[keep], wts[keep]
tifffile.imwrite(OUT + '/footprints_roistack.tif', sup); tifffile.imwrite(OUT + '/footprints_weights.tif', wts)
hand = (tifffile.imread(ROIS) > 0) if ROIS != 'none' else np.zeros((0, H, W), bool)   # evaluation only, never used to build or select footprints
iou = []
for r, hm in enumerate(hand):
    best = max(((float((hm & (f > 0)).sum() / ((hm | (f > 0)).sum() + 1e-9)), j) for j, f in enumerate(sup)), default=(0.0, -1))
    iou.append(dict(hand_roi=r, best_iou=round(best[0], 3), footprint=best[1]))
cover = float((sup.any(0) & hand.any(0)).sum() / max(hand.any(0).sum(), 1))
json.dump(dict(K=K, thr=THR, sig=SIG, z=Z, acqs=ACQS, kept=int(len(sup)), hand_cover=round(cover, 3), hand_iou=iou, comps=info, seconds=round(time.time() - t0)), open(OUT + '/footprints.json', 'w'), indent=1)
print('kept', len(sup), 'of', K, '| fraction of hand-ROI pixels covered', round(cover, 3), '| median best IoU', (np.median([d['best_iou'] for d in iou]) if iou else None), flush=True)
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
mean = np.asarray(tifffile.memmap(D + PAT.format(acq=ACQS[0]), mode='r')[::25], np.float32).mean(0)
fig, ax = plt.subplots(1, 2, figsize=(14, 3.4), dpi=130)
for a in ax: a.imshow(mean, cmap='gray', vmax=np.percentile(mean, 99.5)); a.axis('off')
cols = plt.cm.tab20(np.linspace(0, 1, max(len(sup), 1)))
for j, f in enumerate(sup): ax[0].contour(f, [0.5], colors=[cols[j % 20]], linewidths=0.8)
for hm in hand: ax[1].contour(hm, [0.5], colors=['#E0B040'], linewidths=0.8)
ax[0].set_title(f'NMF spike-band footprints ({len(sup)}), no masks used', fontsize=10); ax[1].set_title('hand-drawn ROIs (for comparison only)', fontsize=10)
fig.tight_layout(); fig.savefig(OUT + '/footprints.png'); print('done', round(time.time() - t0), 's')

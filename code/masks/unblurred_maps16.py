"""unblurred_maps.py with ALL 16 training recordings (acq 17 untouched), streamed: accumulate X'X and X'Y per recording,
so noise in each unblurred map drops ~sqrt(8) vs the 2-recording test. Same definitions otherwise."""
import numpy as np, tifffile
from scipy.ndimage import uniform_filter1d, gaussian_filter
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
R = '/scratch/vsp7230/Voltage_Denoising/'; FD = R + 'archive/experiments/4_cell_masks/2026-10-30_nmf_footprints/outputs/v2_K30_s2.5_noedge/'
S = tifffile.imread(FD + 'footprints_roistack.tif') > 0; Wt = tifffile.imread(FD + 'footprints_weights.tif'); K, H, W = S.shape
Wb = Wt.reshape(K, H // 2, 2, W // 2, 2).sum((2, 4)); XtX = np.zeros((K + 1, K + 1)); XtY = np.zeros((K + 1, H * W)); Xs = []
for i in range(1, 17):
    a = f'{i:05d}'; m = np.asarray(tifffile.imread(R + f'data/run12/recon/recon_{a}_adaptive_yfloor.tif'), np.float32)
    hp = m - uniform_filter1d(m, 31, axis=0, mode='nearest'); del m
    hb = hp.reshape(len(hp), H // 2, 2, W // 2, 2).mean((2, 4)); g = gaussian_filter(hb, (0, 2.5, 2.5)); del hb
    sd = 1.4826 * np.median(np.abs(g - np.median(g, 0)), 0); v = np.maximum(g - 3 * sd, 0); del g
    X = np.einsum('kyx,tyx->tk', Wb, v); del v; Xs.append(X.std(0))
    Xa = np.c_[X, np.ones(len(X))]; XtX += Xa.T @ Xa; XtY += Xa.T @ hp.reshape(len(hp), -1).astype(np.float64); print(a, 'done', flush=True)
coef = np.linalg.solve(XtX, XtY); M = np.maximum(coef[:K], 0).reshape(K, H, W).astype(np.float32); np.save('unblurred_maps16.npy', M)
mean = tifffile.memmap(R + 'data/run12/recon/recon_00016_adaptive_yfloor.tif', mode='r')[::25].astype(np.float32).mean(0)
show = [8, 9, 3, 2, 5, 0]
fig, ax = plt.subplots(len(show), 4, figsize=(13, 2.0 * len(show)), dpi=140)
for r, j in enumerate(show):
    ys, xs = np.nonzero(S[j]); cy, cx = int(ys.mean()), int(xs.mean()); y0, x0 = max(0, cy - 45), max(0, cx - 70); cr = (slice(y0, y0 + 90), slice(x0, x0 + 140))
    mj = M[j][cr]; ax[r, 0].imshow(mean[cr], cmap='gray'); ax[r, 1].imshow(np.where(S[j], Wt[j], 0)[cr], cmap='viridis')
    ax[r, 2].imshow(mj, cmap='magma', vmin=0, vmax=np.percentile(mj, 99.7)); ax[r, 3].imshow(gaussian_filter(mj, 1.0), cmap='magma', vmin=0, vmax=np.percentile(gaussian_filter(mj, 1.0), 99.7))
    for c in range(4): ax[r, c].axis('off')
    if r == 0:
        for c, s in enumerate(['average image', 'NMF footprint (blurred 5 px)', 'map from UNBLURRED movie, 16 recordings', 'same, display-smoothed 1 px']): ax[r, c].set_title(s, fontsize=9)
fig.tight_layout(); fig.savefig('unblurred_maps16.png'); print('saved')

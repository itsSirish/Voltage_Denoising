"""Per-ROI spike counts in each Run12 acq with the SAME detector the training sampler uses
(constrained_event._event_flags: ROI-mean trace, 91-frame median high-pass, peaks > 5 sigma, distance 4),
plus ROI centroids/areas and pairwise overlap, to pick the in-domain ROI and the nested ROI orders."""
import json, sys, numpy as np, tifffile
from scipy.ndimage import median_filter, center_of_mass
from scipy.signal import find_peaks
D = "/scratch/vsp7230/Voltage_Denoising/data/run12/recon"
M = "/scratch/vsp7230/Voltage_Denoising/data/run12/masks/hand_masks.tif"
out = sys.argv[1]
masks = tifffile.imread(M) > 0
w = masks.reshape(masks.shape[0], -1).astype(np.float32); w /= np.maximum(w.sum(1, keepdims=True), 1)
res = {"roi_area": masks.reshape(masks.shape[0], -1).sum(1).tolist(),
       "roi_centroid_yx": [list(map(float, center_of_mass(m))) for m in masks],
       "overlap_px": (masks.reshape(len(masks), -1).astype(np.int32) @ masks.reshape(len(masks), -1).T.astype(np.int32)).tolist(),
       "counts": {}, "traces_file": out.replace(".json", "_traces.npz")}
tr_all = {}
for a in range(1, 18):
    p = f"{D}/recon_{a:05d}_adaptive_yfloor.tif"
    with tifffile.TiffFile(p) as tf:
        n = len(tf.pages); tr = np.empty((len(masks), n), np.float32)
        for s in range(0, n, 256):
            e = min(n, s + 256); ch = tf.asarray(key=range(s, e)).astype(np.float32)
            tr[:, s:e] = (ch.reshape(e - s, -1) @ w.T).T
    tr_all[f"{a:05d}"] = tr
    band = tr - median_filter(tr, size=(1, 91), mode="nearest")
    sig = 1.4826 * np.median(np.abs(band - np.median(band, 1, keepdims=True)), 1) + 1e-6
    res["counts"][f"{a:05d}"] = [int(len(find_peaks(band[r], height=5.0 * sig[r], distance=4)[0])) for r in range(len(band))]
    print(a, res["counts"][f"{a:05d}"], flush=True)
np.savez_compressed(res["traces_file"], **tr_all)
json.dump(res, open(out, "w"), indent=1)
print("DONE")

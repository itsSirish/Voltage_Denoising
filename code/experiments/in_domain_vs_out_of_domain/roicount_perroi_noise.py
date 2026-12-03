"""Per-ROI noise for the ROI-count ablation on held-out Run12 acq 17 (2026-11-01).

score_one_ruler gives per-ROI amplitude but only one pooled cell sigma, and that pooled sigma
rises 39 -> 95 as more ROIs get cell terms. This splits it per hand ROI so a trained ROI can be
compared with the same ROI held out:
  pix_sigma    successive-difference MAD sigma of the pixels inside the ROI (one-ruler cell-sigma
               estimator, restricted to one ROI)
  trace_sigma  MAD sigma of the 51-frame high-passed ROI-mean trace at frames > 15 from any
               one-ruler event of that ROI (what an event height is compared against)
usage: perroi_noise.py OUT.json name=movie.tif ...   (raw added automatically)
"""
import sys, json, numpy as np, tifffile
from scipy.ndimage import median_filter

R = "/scratch/vsp7230/Voltage_Denoising/"
RAW = R + "data/run12/recon/recon_00017_adaptive_yfloor.tif"
roi = tifffile.imread(R + "data/run12/masks/hand_masks.tif") > 0
ev = json.load(open(R + "data/reference_events/oneruler_00017.json"))["events_per_roi"]
movies = [("raw", RAW)] + [tuple(a.split("=", 1)) for a in sys.argv[2:]]
nR = len(roi)
W = np.stack([m.ravel() / m.sum() for m in roi]).astype(np.float32)
mad = lambda a, ax=None: 1.4826 * np.median(np.abs(a - np.median(a, ax, keepdims=True)), ax)
res = {"events_per_roi": [len(e) for e in ev], "movies": {}}
for name, path in movies:
    mv = tifffile.memmap(path, mode="r"); n = mv.shape[0]
    tr = np.empty((nR, n), np.float32); dsum = [[] for _ in range(nR)]
    for a in range(0, n, 400):
        b = min(n, a + 400); x = np.asarray(mv[a:b], np.float32)
        tr[:, a:b] = (x.reshape(b - a, -1) @ W.T).T
        d = np.diff(x[:40], axis=0)                     # 39 successive diffs per 400-frame chunk
        for r in range(nR):
            dsum[r].append(d[:, roi[r]].ravel())
    hp = tr - median_filter(tr, size=(1, 51), mode="nearest")
    out = []
    for r in range(nR):
        busy = np.zeros(n, bool)
        for t in ev[r]:
            busy[max(0, t - 15):t + 16] = True
        busy[:30] = busy[-30:] = True
        dd = np.concatenate(dsum[r])
        out.append(dict(pix_sigma=float(mad(dd) / np.sqrt(2)), trace_sigma=float(mad(hp[r][~busy]))))
    res["movies"][name] = out
    print(name, " ".join(f"{r}:{o['pix_sigma']:.0f}/{o['trace_sigma']:.1f}" for r, o in enumerate(out)), flush=True)
    json.dump(res, open(sys.argv[1], "w"), indent=1)

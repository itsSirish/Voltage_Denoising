"""Mask-free footprint filter: keep a footprint only if, in the TRAINING-recordings mean image, it is >= MINC (default 1.20) times as bright as
a thin ring around it (2-6 px outside, excluding other footprints). Removes footprints placed where no cell is visible, which the model fills
with flat disks (the 'blobs' seen 2026-10-30). usage: cell_filter.py SRC_DIR DST_DIR DATADIR FILEPAT ACQ[,ACQ..] [MINC]"""
import sys, os, json, numpy as np, tifffile
from scipy.ndimage import binary_dilation
src, dst, D, PAT, ACQS = sys.argv[1], sys.argv[2], sys.argv[3].rstrip('/') + '/', sys.argv[4], sys.argv[5].split(','); MINC = float(sys.argv[6]) if len(sys.argv) > 6 else 1.2
assert not os.path.exists(dst + '/footprints_roistack.tif'), 'refusing to overwrite'
os.makedirs(dst, exist_ok=True)
S = tifffile.imread(src + '/footprints_roistack.tif') > 0; Wt = tifffile.imread(src + '/footprints_weights.tif')
mean = np.mean([np.asarray(tifffile.memmap(D + PAT.format(acq=a), mode='r')[::50], np.float32).mean(0) for a in ACQS], 0)
allfp = S.any(0); con = []
for s in S:
    ring = binary_dilation(s, iterations=6) & ~binary_dilation(s, iterations=2) & ~allfp
    con.append(float(mean[s].mean() / max(mean[ring].mean(), 1e-6)) if ring.any() else 0.0)
keep = [j for j, c in enumerate(con) if c >= MINC]
tifffile.imwrite(dst + '/footprints_roistack.tif', S[keep].astype(np.uint8)); tifffile.imwrite(dst + '/footprints_weights.tif', Wt[keep])
lw = src + '/footprints_labweights_acq16.tif'
if os.path.exists(lw): tifffile.imwrite(dst + '/footprints_labweights_acq16.tif', tifffile.imread(lw)[keep])
json.dump(dict(source=src, min_contrast=MINC, contrast=[round(c, 3) for c in con], kept=keep, dropped=[j for j in range(len(S)) if j not in keep]), open(dst + '/filter.json', 'w'), indent=1)
print(os.path.basename(dst), 'kept', len(keep), 'of', len(S), 'dropped', [j for j in range(len(S)) if j not in keep], 'contrasts', [round(c, 2) for c in con])

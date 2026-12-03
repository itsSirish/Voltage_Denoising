"""Dendrite-capable + merged footprints for ANY dataset (2026-11-11), the same three steps as the Run12 / 880 sets of 11-01..11-03
(code/masks/unblurred_maps16.py + dendrite/dend_footprints.py + ablate_20261101/merge_footprints.py,
archive/experiments/4_cell_masks/2026-11-03_880hz_more_footprints/scripts/dend_sets.py), with every training recording of the dataset streamed:
  1. unblurred maps: time course of each NMF footprint on the blurred, 2x2-binned, 3-sigma-thresholded fast band (31-frame high-pass),
     then least squares of the FULL-RESOLUTION fast band on those time courses (+ intercept), accumulated X'X / X'Y over recordings.
  2. support: map smoothed 1 px, z vs pixels > 40 px from the source, keep z > 4, 8-connected (through 1-px gaps) to the source's
     footprint. Sources = the cell-filtered ones (FILTER_DIR/filter.json 'kept').
  3. merge: union footprints overlapping > 20% of the smaller one (merge_footprints.py, unchanged).
Odd frame sizes: binning uses the even crop [:H//2*2, :W//2*2] exactly as nmf_footprints_any.py.
usage: fp_any.py OUTDIR NMF_DIR FILTER_DIR DATADIR FILEPAT ACQ[,ACQ..]"""
import sys, os, json, subprocess, numpy as np, tifffile
from scipy.ndimage import uniform_filter1d, gaussian_filter, binary_dilation, distance_transform_edt, label

R = "/scratch/vsp7230/Voltage_Denoising/"
OUT, FD, FL, DD = [a.rstrip("/") + "/" for a in sys.argv[1:5]]
PAT, ACQS = sys.argv[5], sys.argv[6].split(",")
Z = 4.0
os.makedirs(OUT, exist_ok=True)
S = tifffile.imread(FD + "footprints_roistack.tif") > 0
Wt = tifffile.imread(FD + "footprints_weights.tif").astype(np.float32)
K, H, W = S.shape
H2, W2 = H // 2 * 2, W // 2 * 2
kept = json.load(open(FL + "filter.json"))["kept"]
print("sources", K, "cell-filtered", len(kept), kept, "frame", (H, W), flush=True)

mp = OUT + "unblurred_maps.npy"
if not os.path.exists(mp):
    Wb = Wt[:, :H2, :W2].reshape(K, H2 // 2, 2, W2 // 2, 2).sum((2, 4))
    XtX = np.zeros((K + 1, K + 1)); XtY = np.zeros((K + 1, H * W))
    for a in ACQS:
        m = np.asarray(tifffile.imread(DD + PAT.format(acq=a)), np.float32)
        assert m.shape[1:] == (H, W), (m.shape, H, W)
        T = len(m)
        hp = m - uniform_filter1d(m, 31, axis=0, mode="nearest"); del m
        hb = hp[:, :H2, :W2].reshape(T, H2 // 2, 2, W2 // 2, 2).mean((2, 4))
        g = gaussian_filter(hb, (0, 2.5, 2.5)); del hb
        sd = 1.4826 * np.median(np.abs(g - np.median(g, 0)), 0)
        v = np.maximum(g - 3 * sd, 0); del g
        X = np.einsum("kyx,tyx->tk", Wb, v); del v
        Xa = np.c_[X, np.ones(T)]
        XtX += Xa.T @ Xa
        for i in range(0, T, 400):                       # chunked so the float64 copy stays small
            XtY += Xa[i:i + 400].T @ hp[i:i + 400].reshape(-1, H * W).astype(np.float64)
        del hp
        print(a, "accumulated", T, "frames", flush=True)
    coef = np.linalg.solve(XtX, XtY)
    M = np.maximum(coef[:K], 0).reshape(K, H, W).astype(np.float32)
    np.save(mp, M)
    print("unblurred maps", M.shape, flush=True)
M = np.load(mp)

D = OUT + "dend_z4/"; os.makedirs(D, exist_ok=True)
sup, wts, info = [], [], []
for k in kept:
    sm = gaussian_filter(M[k], 1.0)
    far = distance_transform_edt(~S[k]) > 40
    z = (sm - sm[far].mean()) / (sm[far].std() + 1e-12)
    cand = z > Z
    lab, _ = label(binary_dilation(cand), structure=np.ones((3, 3)))
    ids = np.unique(lab[S[k] & cand]); ids = ids[ids > 0]
    s = cand & np.isin(lab, ids)
    if s.sum() == 0:                                     # nothing above z inside the old footprint: keep it unchanged
        s = S[k].copy(); sm = np.where(s, Wt[k], 0)
    w = np.where(s, sm, 0).astype(np.float32); w /= w.sum()
    sup.append(s); wts.append(w)
    info.append(dict(src=int(k), area_old=int(S[k].sum()), area_new=int(s.sum()), outside_old=int((s & ~S[k]).sum()),
                     far_from_old_8px=int((s & (distance_transform_edt(~S[k]) > 8)).sum())))
    print(info[-1], flush=True)
tifffile.imwrite(D + "footprints_roistack.tif", np.stack(sup).astype(np.uint8))
tifffile.imwrite(D + "footprints_weights.tif", np.stack(wts))
json.dump(dict(Z=Z, sources=kept, info=info, base=FD, acqs=ACQS), open(D + "footprints.json", "w"), indent=1)

MD = OUT + "dend_z4_merged/"; os.makedirs(MD, exist_ok=True)
subprocess.run([sys.executable, R + "code/masks/merge_footprints.py", D, MD], check=True)
n9 = len(tifffile.imread(MD + "footprints_roistack.tif"))
json.dump(dict(after_border=K, cell=len(kept), dend=len(sup), merged=n9), open(OUT + "counts.json", "w"))
print("counts after_border", K, "cell", len(kept), "dend", len(sup), "merged", n9, flush=True)
print("DONE", flush=True)

"""Footprints that can include dendrites: keep the NMF time courses (when each source fires), but draw each map from the
UNBLURRED full-resolution movie (unblurred_maps16.npy: least squares of the fast band of all 16 training recordings on those
time courses) and decide membership by STATISTICS, not by "25% of the peak" (which cut every thin, dimmer process):
  sm   = map smoothed 1 px
  z    = (sm - mean_far) / sd_far        noise level from pixels > 40 px from the source (noise only there)
  keep = z > Z, 8-connected (through 1-px gaps) to the source's original footprint;  isolated specks dropped
No shape, size or brightness rule; no masks. Weights = sm inside the support, sum 1. Sources = the cell-filtered ones.
usage: dend_footprints.py Z OUTDIR"""
import sys, os, json, numpy as np, tifffile
from scipy.ndimage import gaussian_filter, binary_dilation, distance_transform_edt, label
R = "/scratch/vsp7230/Voltage_Denoising/"; E = R + "experiments/new_runs/footprints_nmf/"
Z, OUT = float(sys.argv[1]), sys.argv[2]; os.makedirs(OUT, exist_ok=True)
M = np.load(R + "experiments/new_runs/footprints_nmf/unblurred_maps16.npy")
S = tifffile.imread(E + "v2_K30_s2.5_noedge/footprints_roistack.tif") > 0
kept = json.load(open(E + "run12_K30_s2.5_cellonly/filter.json"))["kept"]
sup, wts, info = [], [], []
for k in kept:
    sm = gaussian_filter(M[k], 1.0)
    far = distance_transform_edt(~S[k]) > 40
    z = (sm - sm[far].mean()) / sm[far].std()
    cand = z > Z
    lab, _ = label(binary_dilation(cand), structure=np.ones((3, 3)))
    ids = np.unique(lab[S[k] & cand]); ids = ids[ids > 0]
    s = cand & np.isin(lab, ids)
    w = np.where(s, sm, 0).astype(np.float32); w /= w.sum()
    sup.append(s); wts.append(w)
    info.append(dict(src=int(k), area_old=int(S[k].sum()), area_new=int(s.sum()), outside_old=int((s & ~S[k]).sum()),
                     far_from_old_8px=int((s & (distance_transform_edt(~S[k]) > 8)).sum())))
    print(info[-1], flush=True)
tifffile.imwrite(OUT + "/footprints_roistack.tif", np.stack(sup).astype(np.uint8))
tifffile.imwrite(OUT + "/footprints_weights.tif", np.stack(wts))
json.dump(dict(Z=Z, sources=kept, info=info), open(OUT + "/footprints.json", "w"), indent=1)

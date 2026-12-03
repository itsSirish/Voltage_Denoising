"""Dendrite-capable footprints for the 880 Hz V1 recording (acq 00003), same recipe as Run12 run12_dend_z4 + the overlap merge (2026-11-02).
  1. unblurred maps (as code/masks/unblurred_maps16.py, one recording instead of 16): time course of each existing NMF
     footprint (v1_880_K30_s2.5) from the blurred, 2x2-binned, 3-sigma-thresholded fast band (31-frame high-pass, as the NMF used); then least
     squares of the FULL-RESOLUTION fast band on those time courses -> one unblurred map per source.
  2. support (as code/masks/dend_footprints.py): map smoothed 1 px, z vs pixels > 40 px from the source, keep z > 4,
     8-connected (through 1-px gaps) to the source's original footprint. Sources = the cell-contrast-filtered ones (v1_880_K30_s2.5_cellonly).
  3. merge (as code/masks/merge_footprints.py): union footprints overlapping > 20% of the smaller one; weights summed, renormalised.
No hand masks anywhere; the 880 hand roistack is only drawn on the figure for orientation.
usage: dend880_footprints.py OUTROOT"""
import sys, os, json, subprocess, numpy as np, tifffile
from scipy.ndimage import uniform_filter1d, gaussian_filter, binary_dilation, distance_transform_edt, label
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = "/scratch/vsp7230/Voltage_Denoising/"; E = R + "experiments/new_runs/footprints_nmf/"
OUT = sys.argv[1].rstrip("/") + "/"; Z = 4.0
MOV = R + "data/v1_rates/recon/recon_00003_adaptive.tif"
FD = E + "v1_880_K30_s2.5/"
S = tifffile.imread(FD + "footprints_roistack.tif") > 0; Wt = tifffile.imread(FD + "footprints_weights.tif").astype(np.float32); K, H, W = S.shape
kept = json.load(open(E + "v1_880_K30_s2.5_cellonly/filter.json"))["kept"]

# ---- 1. unblurred maps ----
mp = OUT + "unblurred_maps.npy"
if not os.path.exists(mp):
    m = np.asarray(tifffile.imread(MOV), np.float32); T = len(m)
    hp = m - uniform_filter1d(m, 31, axis=0, mode="nearest"); del m
    hb = hp.reshape(T, H // 2, 2, W // 2, 2).mean((2, 4)); g = gaussian_filter(hb, (0, 2.5, 2.5)); del hb
    sd = 1.4826 * np.median(np.abs(g - np.median(g, 0)), 0); v = np.maximum(g - 3 * sd, 0); del g
    Wb = Wt.reshape(K, H // 2, 2, W // 2, 2).sum((2, 4))
    X = np.einsum("kyx,tyx->tk", Wb, v); del v
    Xa = np.c_[X, np.ones(T)]
    coef = np.linalg.solve(Xa.T @ Xa, Xa.T @ hp.reshape(T, -1).astype(np.float64))
    M = np.maximum(coef[:K], 0).reshape(K, H, W).astype(np.float32); np.save(mp, M); del hp
    print("unblurred maps", M.shape, flush=True)
M = np.load(mp)

# ---- 2. dendrite-capable support ----
D = OUT + "v1_880_dend_z4/"; os.makedirs(D, exist_ok=True)
sup, wts, info = [], [], []
for k in kept:
    sm = gaussian_filter(M[k], 1.0)
    far = distance_transform_edt(~S[k]) > 40
    z = (sm - sm[far].mean()) / sm[far].std()
    cand = z > Z
    lab, _ = label(binary_dilation(cand), structure=np.ones((3, 3)))
    ids = np.unique(lab[S[k] & cand]); ids = ids[ids > 0]
    s = cand & np.isin(lab, ids)
    if s.sum() == 0:                         # nothing above z inside the old footprint: keep the old footprint unchanged
        s = S[k].copy(); sm = np.where(s, Wt[k], 0)
    w = np.where(s, sm, 0).astype(np.float32); w /= w.sum()
    sup.append(s); wts.append(w)
    info.append(dict(src=int(k), area_old=int(S[k].sum()), area_new=int(s.sum()), outside_old=int((s & ~S[k]).sum()),
                     far_from_old_8px=int((s & (distance_transform_edt(~S[k]) > 8)).sum())))
    print(info[-1], flush=True)
tifffile.imwrite(D + "footprints_roistack.tif", np.stack(sup).astype(np.uint8))
tifffile.imwrite(D + "footprints_weights.tif", np.stack(wts))
json.dump(dict(Z=Z, sources=kept, info=info, base=FD), open(D + "footprints.json", "w"), indent=1)

# ---- 3. merge overlapping footprints ----
MD = OUT + "v1_880_dend_z4_merged/"; os.makedirs(MD, exist_ok=True)
subprocess.run([sys.executable, R + "code/masks/merge_footprints.py", D.rstrip("/"), MD.rstrip("/")], check=True)

# ---- figure: mean image | old blob footprints | dendrite supports | merged ----
mean = np.asarray(tifffile.memmap(MOV, mode="r")[::25], np.float32).mean(0)
hand = tifffile.imread(R + "data/v1_rates/masks/hand_masks_880Hz_00003.tif") > 0
mer = tifffile.imread(MD + "footprints_roistack.tif") > 0
def lab_img(stack):
    o = np.zeros((H, W)); [o.__setitem__(s, i + 1) for i, s in enumerate(stack)]; return np.ma.masked_equal(o, 0)
fig, ax = plt.subplots(4, 1, figsize=(10, 9.5), dpi=130)
ax[0].imshow(mean, cmap="gray"); ax[0].contour(hand.any(0), [0.5], colors="#eda100", linewidths=0.6); ax[0].set_title("880 Hz acq 3 mean (yellow = hand ROIs, display only)", fontsize=9)
for a, st, t in ((ax[1], S[kept], f"NMF footprints, blurred 5 px ({len(kept)} cell-filtered)"), (ax[2], np.stack(sup), "dendrite-capable support, z > 4 on the unblurred map"),
                 (ax[3], mer, f"after merging overlaps > 20% ({len(sup)} -> {len(mer)})")):
    a.imshow(mean, cmap="gray"); a.imshow(lab_img(st), cmap="tab10", alpha=0.55, interpolation="nearest"); a.set_title(t, fontsize=9)
for a in ax: a.axis("off")
fig.tight_layout(); fig.savefig(OUT + "footprints_880_dend.png"); print("saved", OUT + "footprints_880_dend.png")

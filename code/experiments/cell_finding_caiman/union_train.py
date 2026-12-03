"""Pool per-acquisition CNMF-E components of the 16 training recordings into one footprint set with CaImAn's own multisession
registration (caiman.base.rois.register_multisession: IoU distance + Hungarian matching, thresh_cost .7, max_dist 10; align_flag False
because the movies are already session-aligned). Input set per acquisition = SRC (e.g. accepted_border) from cnmfe_fit.py.
Each union component's map = mean of its matched per-acquisition maps (each scaled to max 1); support = 0.9-energy contour
(norm_nrg <= 0.9), weights = map on the support, sum 1. Writes sets by reproducibility: found in >= 1, 2, 3, 4 acquisitions.
usage: union_train.py CNMFE_TRAIN_DIR SRC OUTDIR"""
import sys, os, json, glob, numpy as np, tifffile
from caiman.base.rois import register_multisession, norm_nrg

SRC_DIR, SRC, OUT = sys.argv[1].rstrip('/'), sys.argv[2], sys.argv[3]
os.makedirs(OUT, exist_ok=True)
runs = sorted(glob.glob(SRC_DIR + '/acq000*_g5_B'))
As, names = [], []
for r in runs:
    d = json.load(open(r + '/cnmfe.json')); z = np.load(r + '/cnmfe.npz'); A = z['A']; dims = tuple(int(x) for x in z['dims'])
    keep = {'all': list(range(d['K'])), 'accepted': d['accepted'], 'all_border': d['border_kept'],
            'accepted_border': [k for k in d['accepted'] if k in d['border_kept']]}[SRC]
    As.append(A[:, keep]); names.append(os.path.basename(r)); print(names[-1], 'K', d['K'], SRC, len(keep), flush=True)
H, W = dims
A_u, assign, match = register_multisession([a.copy() for a in As], dims, align_flag=False)
n_u = A_u.shape[1]; nses = (~np.isnan(assign)).sum(1)
maps = np.zeros((n_u, H * W), np.float32)
for i in range(n_u):
    for s in range(len(As)):
        if not np.isnan(assign[i, s]):
            a = As[s][:, int(assign[i, s])]; maps[i] += a / max(a.max(), 1e-12)
    maps[i] /= nses[i]
S_all, W_all = [], []
for i in range(n_u):
    a = maps[i]; nz = a > 0; b = np.ones_like(a); b[nz] = norm_nrg(a[nz]); s = (b <= 0.9) & nz
    S2 = s.reshape(dims, order='F'); w = np.where(S2, a.reshape(dims, order='F'), 0).astype(np.float32); w /= max(w.sum(), 1e-12)
    S_all.append(S2); W_all.append(w)
S_all = np.array(S_all, np.uint8).reshape(-1, H, W); W_all = np.array(W_all, np.float32).reshape(-1, H, W)
counts = {}
for m in (1, 2, 3, 4):
    ix = [i for i in range(n_u) if nses[i] >= m]; counts[f'rep{m}'] = len(ix)
    tifffile.imwrite(f'{OUT}/roistack_rep{m}.tif', S_all[ix].astype(np.uint8).reshape(-1, H, W))
    tifffile.imwrite(f'{OUT}/weights_rep{m}.tif', W_all[ix].reshape(-1, H, W))
np.savez_compressed(OUT + '/union.npz', maps=maps, assignments=assign, n_sessions=nses)
json.dump(dict(src=SRC, runs=names, per_acq=[int(a.shape[1]) for a in As], n_union=int(n_u), n_sessions=nses.astype(int).tolist(),
               counts=counts), open(OUT + '/union.json', 'w'), indent=1)
print('union', n_u, 'per-acq', [a.shape[1] for a in As], 'reproducibility counts', counts, flush=True)

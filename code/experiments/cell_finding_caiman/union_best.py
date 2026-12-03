"""Phase 3: training footprints in OUR format for the best setting of every tool, and the acq-17 sets.
Per-recording tools (CNMF-E raw, CNMF-E high-passed, CNMF raw, VolPy per recording): accepted components of acq 1-16 pooled with
caiman.base.rois.register_multisession (align_flag False: session-aligned movies; thresh_cost .7, max_dist 10 defaults);
pooled map = mean of matched per-recording maps (each scaled to max 1); sets repN = found in >= N recordings.
Concatenation (10x-averaged acq 1-16, raw-input tools): its accepted components directly. VolPy joint summary: masks at the best
(blur, confidence, size). Support = CaImAn 0.9-energy contour (binary masks: the mask); weights = map on the support, sum 1.
For each tool the training set reported as 'best' is the variant with the best hand-ROI key (oracle, generous to the tool).
usage: union_best.py EXPDIR"""
import sys, os, json, glob, numpy as np, tifffile, scipy.sparse as sp
from caiman.base.rois import register_multisession, norm_nrg
E = sys.argv[1].rstrip('/') + '/'; H, W = 180, 468; dims = (H, W)
hand = tifffile.imread('/scratch/vsp7230/Voltage_Denoising/data/run12/masks/hand_masks.tif') > 0; SPK = [0, 4, 5, 6, 7, 8, 15, 17]
best = json.load(open(E + 'sweep_best.json')); FO = E + 'footprints/'; os.makedirs(FO, exist_ok=True)


def score(S):
    n = len(S)
    if n == 0: return dict(K=0, covered=[], iou30=[], spiking_iou30=[], extra=0, span2=0, median_best_iou=0.0)
    S = S.astype(bool); inter = (S.reshape(n, 1, -1) & hand.reshape(1, len(hand), -1)).sum(2); ha = hand.reshape(len(hand), -1).sum(1)
    ar = S.reshape(n, -1).sum(1); cov = inter / ha[None]; iou = inter / (ar[:, None] + ha[None] - inter); i3 = [int(r) for r in range(len(hand)) if iou[:, r].max() >= .3]
    return dict(K=n, covered=[int(r) for r in range(len(hand)) if cov[:, r].max() >= .2], iou30=i3, spiking_iou30=[r for r in SPK if r in i3],
                extra=int(sum((cov[k] < .2).all() for k in range(n))), span2=int(sum((cov[k] >= .2).sum() >= 2 for k in range(n))),
                median_best_iou=round(float(np.median(iou.max(0))), 3))


def fp_from_maps(M):                                     # M: (P, K) F-order pixel maps -> support + weights (K, H, W)
    S, Wt = [], []
    for k in range(M.shape[1]):
        a = np.asarray(M[:, k]).ravel().astype(np.float64); nz = a > 0
        if nz.sum() == 0: continue
        b = np.ones_like(a); b[nz] = norm_nrg(a[nz]); s = (b <= 0.9) & nz
        s = s if s.any() else nz; s2 = s.reshape(dims, order='F'); w = np.where(s2, a.reshape(dims, order='F'), 0)
        S.append(s2); Wt.append((w / w.sum()).astype(np.float32))
    return np.array(S, np.uint8).reshape(-1, H, W), np.array(Wt, np.float32).reshape(-1, H, W)


def write(name, S, Wt, info):
    d = FO + name + '/'; os.makedirs(d, exist_ok=True)
    tifffile.imwrite(d + 'footprints_roistack.tif', S.astype(np.uint8)); tifffile.imwrite(d + 'footprints_weights.tif', Wt.astype(np.float32))
    sc = score(S); json.dump(dict(info, score=sc), open(d + 'info.json', 'w'), indent=1); return sc


def volpy_masks(path, conf, size):
    z = np.load(path); shp = tuple(z['shape']); m = np.unpackbits(z['masks'], axis=-1)[..., :shp[-1]].reshape(shp).astype(bool)
    lo, hi = {'5-22': (5, 22), '5-30': (5, 30), 'any': (0, 1e9)}[size]
    sel = (z['scores'] >= conf) & (z['area'] > lo ** 2) & (z['area'] < hi ** 2); return m[sel]


summary = {}


def pool(As_all, tool, sfx, reps, res):
    As = [x for x in As_all if x.shape[1] > 0]           # register_ROIs cannot take a session with no components
    if len(As) >= 2:
        Au, assign, _ = register_multisession([x.copy() for x in As], dims, align_flag=False)
        nses = (~np.isnan(assign)).sum(1); maps = np.zeros((H * W, Au.shape[1]), np.float32)
        for i in range(Au.shape[1]):
            for s_ in range(len(As)):
                if not np.isnan(assign[i, s_]):
                    x = As[s_][:, int(assign[i, s_])]; maps[:, i] += x / max(x.max(), 1e-12)
            maps[:, i] /= nses[i]
    elif len(As) == 1:
        maps = As[0] / np.maximum(As[0].max(0, keepdims=True), 1e-12); nses = np.ones(As[0].shape[1], int)
    else:
        maps = np.zeros((H * W, 0), np.float32); nses = np.zeros(0, int)
    As = As_all
    for rep in reps:
        ix = np.where(nses >= rep)[0]; S, Wt = fp_from_maps(maps[:, ix])
        res[f'union{sfx}_rep{rep}'] = write(f'train_{tool}_union{sfx}_rep{rep}', S, Wt, dict(tool=tool, source=f'per-recording fits acq 1-16, found in >= {rep}',
                                                                                          components=sfx or '_accepted', per_recording=[int(x.shape[1]) for x in As]))


for tool in ['cnmfe_raw', 'cnmfe_hp', 'cnmf_raw', 'volpy']:
    if tool not in best: continue
    res = {}
    for cs, sfx, reps in ([('accepted', '', (1, 2, 3, 4))] if tool == 'volpy' else [('accepted', '', (1, 2, 3, 4)), ('all', '_noeval', (2, 3, 4))]):
        As = []
        for a in range(1, 18):
            if tool == 'volpy':
                b = best['volpy']['best']; p = E + f"volpy/acq{a:05d}_blur{int(b['blur'])}/mrcnn_all.npz"
                if not os.path.exists(p): continue
                m = volpy_masks(p, b['conf'], b['size'])
                A = np.stack([mm.ravel(order='F') for mm in m], 1).astype(np.float32) if len(m) else np.zeros((H * W, 0), np.float32)
            else:
                d = E + f'p2/{tool}/acq{a:05d}/'
                if not os.path.exists(d + 'fit.json'): continue
                f = json.load(open(d + 'fit.json')); ix = (f['accepted'].get('accepted') or []) if cs == 'accepted' else list(range(f['K']))
                A = sp.load_npz(d + 'A.npz').tocsc()[:, ix].toarray().astype(np.float32)
            if a == 17:
                S, Wt = fp_from_maps(A); res[f'acq17{sfx}'] = write(f'acq17_{tool}{sfx}', S, Wt, dict(tool=tool, source='acq 17 alone', components=cs))
            else:
                As.append(A)
        if len(As) >= 2: pool(As, tool, sfx, reps, res)
        if tool != 'volpy':
            d = E + f'p2/{tool}/concat_tavg10/'
            if os.path.exists(d + 'fit.json'):
                f = json.load(open(d + 'fit.json')); ix = (f['accepted'].get('accepted') or []) if cs == 'accepted' else list(range(f['K']))
                S, Wt = fp_from_maps(sp.load_npz(d + 'A.npz').tocsc()[:, ix].toarray())
                res[f'concat_tavg10{sfx}'] = write(f'train_{tool}_concat_tavg10{sfx}', S, Wt, dict(tool=tool, source='acq 1-16 concatenated, 10x averaged', components=cs))
            cands = []                                   # small sweep run directly on the concatenation (sweep_concat/), best by the same key
            for fj in sorted(glob.glob(E + f'sweep_concat/{tool}/*/fit.json')):
                f = json.load(open(fj)); ix = (f['accepted'].get('accepted') or []) if cs == 'accepted' else list(range(f['K']))
                S, Wt = fp_from_maps(sp.load_npz(os.path.dirname(fj) + '/A.npz').tocsc()[:, ix].toarray()); sc = score(S)
                cands.append(((len(sc['iou30']), len(sc['covered']), sc['K'] > 0, -sc['extra'], -sc['K']), os.path.basename(os.path.dirname(fj)), S, Wt))
            if cands:
                kb, nm, S, Wt = max(cands, key=lambda c: c[0])
                res[f'concat_sweepbest{sfx}'] = write(f'train_{tool}_concat_sweepbest{sfx}', S, Wt, dict(tool=tool, components=cs, setting=nm,
                    source=f'acq 1-16 concatenated, 10x averaged; best of {len(cands)} settings run on the concatenation'))
    if tool == 'volpy':
        b = best['volpy']['best']; m = volpy_masks(E + f"volpy/train_joint_blur{int(b['blur'])}/mrcnn_all.npz", b['conf'], b['size'])
        Wt = m.astype(np.float32) / np.maximum(m.reshape(len(m), H * W).sum(1), 1)[:, None, None]
        res['joint_summary'] = write('train_volpy_joint', m, Wt, dict(tool=tool, source='joint 16-recording summary', setting=b))
        md = volpy_masks(E + 'volpy/train_joint_blur0/mrcnn_all.npz', 0.7, '5-22'); Wd = md.astype(np.float32) / np.maximum(md.reshape(len(md), H * W).sum(1), 1)[:, None, None]
        summary['volpy_demo'] = write('train_volpy_joint_demo', md, Wd, dict(tool=tool, source='joint 16-recording summary, demo setting (no blur, conf .7, size 5-22)'))
    tr = {k: v for k, v in res.items() if not k.startswith('acq17')}
    bk = max(tr, key=lambda k: (len(tr[k]['iou30']), len(tr[k]['covered']), tr[k]['K'] > 0, -tr[k]['extra'], -tr[k]['K'])) if tr else None
    summary[tool] = dict(variants=res, best_training_variant=bk)
    print(tool, {k: (v['K'], len(v['covered']), len(v['iou30']), v['extra']) for k, v in res.items()}, 'best', bk, flush=True)
json.dump(summary, open(E + 'union_best.json', 'w'), indent=1)

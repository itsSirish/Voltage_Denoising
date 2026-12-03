"""STEP 1 — same input, different solver. CaImAn CNMF (1.13.2) on EXACTLY the input of our spike-band NMF:
  V = max(blur2.5(bin2x2(x - 31-frame running mean)) - 3 sigma_pixel, 0) for training acq 1-16, concatenated: 70,400 frames x 90 x 234
  (code copied line for line from code/masks/nmf_footprints.py, SIG 2.5, Z 3; that NMF = v2_K30_t0.25_s2.5_z3, whose
  H / W are archive/experiments/6_explainers/2026-11-11_nmf_films/outputs/nmf_math_20261111/{H_final,W_final}.npy, verified to reproduce the saved footprints).
CNMF settings (CaImAn's whole-field recipe, demos/general/demo_caiman_basic.py: fit without patches, then evaluate_components):
  method_init greedy_roi, K 30 (= our NMF), gSig = G binned px (cells 15-25 raw px = 7.5-12.5 binned px across), rf None, p 0
  (no AR calcium dynamics), merge_thr 0.8 (CNMFParams default), nb = NB background components (default 1), ssub/tsub 1, fr 440,
  decay_time 0.004 s. Evaluation: (a) none; (b) evaluate_components min_SNR 2, rval_thr .85, use_cnn False (demo_pipeline values);
  (c) the same with CaImAn's CNN classifier (min_cnn_thr .99, cnn_lowest .1, demo_pipeline values).
Each map -> footprint with OUR NMF rule (nmf_footprints.py): smooth 1 binned px, / max, support > .25, area 15-900 binned px, x2 upsampling;
then our border rule (nmf_footprints_any.py: drop if >= 15% of the support is within 8 px of the edge).
Comparison with our NMF H (same K, same V): Hungarian matching on map correlation; per pair map corr, support IoU (binned), and the
correlation of the time courses (CNMF C vs NMF W over all 70,400 frames).
usage: cnmf_V.py OUTDIR VARIANT[,VARIANT..] NPROC     VARIANT = g<gSig>_nb<nb>, e.g. g4_nb1"""
import sys, os, json, time, numpy as np, tifffile
from scipy.ndimage import uniform_filter1d, gaussian_filter
from scipy.optimize import linear_sum_assignment
import caiman as cm
from caiman.source_extraction import cnmf
from caiman.source_extraction.cnmf import params as cparams
from caiman.paths import memmap_frames_filename

OUT, VARS, NPROC = sys.argv[1].rstrip('/') + '/', sys.argv[2].split(','), int(sys.argv[3])
R = '/scratch/vsp7230/Voltage_Denoising/'; D = R + 'data/run12/recon/'
TMP = os.environ['TMPDIR']; os.makedirs(OUT, exist_ok=True); t0 = time.time()
SIG, Z, H, W = 2.5, 3.0, 180, 468; Hb, Wb = H // 2, W // 2; T = 16 * 4400
fn = memmap_frames_filename(os.path.join(TMP, 'Vbin'), (Hb, Wb), T, 'C')
Yw = np.memmap(fn, mode='w+', dtype=np.float32, shape=(Hb * Wb, T), order='C')
nz = 0
for i in range(16):
    a = f'{i + 1:05d}'
    m = np.asarray(tifffile.imread(D + f'recon_{a}_adaptive_yfloor.tif'), np.float32); Ta = len(m)
    hp = m - uniform_filter1d(m, 31, axis=0, mode='nearest'); del m
    hb = hp[:, :H // 2 * 2, :W // 2 * 2].reshape(Ta, H // 2, 2, W // 2, 2).mean((2, 4)); del hp
    hb = gaussian_filter(hb, (0, SIG, SIG))
    sd = 1.4826 * np.median(np.abs(hb - np.median(hb, 0)), 0) + 1e-6
    v = np.maximum(hb - Z * sd, 0).astype(np.float32); nz += int((v > 0).sum())
    Yw[:, i * 4400:(i + 1) * 4400] = v.transpose(0, 2, 1).reshape(Ta, -1).T      # CaImAn pixel index = F-order over (Hb, Wb)
    print(a, 'V block written', round(time.time() - t0), 's', flush=True)
Yw.flush(); del Yw
print('V', (T, Hb, Wb), 'nonzero frac', round(nz / (T * Hb * Wb), 5), flush=True)
Yr, dims, T = cm.load_memmap(fn); images = np.reshape(Yr.T, [T] + list(dims), order='F')

Hn = np.load(R + 'archive/experiments/6_explainers/2026-11-11_nmf_films/outputs/nmf_math_20261111/H_final.npy')          # (30, Hb*Wb), C-order maps
Wn = np.load(R + 'archive/experiments/6_explainers/2026-11-11_nmf_films/outputs/nmf_math_20261111/W_final.npy')          # (70400, 30)
hand = tifffile.imread(R + 'data/run12/masks/hand_masks.tif') > 0
SPK = [0, 4, 5, 6, 7, 8, 15, 17]


def up(a):
    k2 = np.kron(a, np.ones((2, 2))); k2 = np.pad(k2, ((0, max(0, H - k2.shape[0])), (0, max(0, W - k2.shape[1])))); return k2[:H, :W]


def to_fp(maps):                                         # our NMF map -> footprint rule (+ border flag)
    S, Wt, keep, sup_b = [], [], [], []
    edge = np.zeros((H, W), bool); edge[:8] = edge[-8:] = True; edge[:, :8] = edge[:, -8:] = True
    for k, mp in enumerate(maps):
        mk = gaussian_filter(mp, 1.0); mk = mk / (mk.max() + 1e-12); s = mk > 0.25; sup_b.append(s)
        if s.sum() < 15 or s.sum() > 900: continue
        Sk = up(s.astype(np.float32)) > 0.5; Wk = up(mk * s).astype(np.float32); Wk /= Wk.sum()
        S.append(Sk); Wt.append(Wk); keep.append(dict(k=k, border_ok=bool((Sk & edge).sum() / max(Sk.sum(), 1) < 0.15)))
    return np.array(S, np.uint8).reshape(-1, H, W), np.array(Wt, np.float32).reshape(-1, H, W), keep, np.array(sup_b)


def score(S):
    S = S.astype(bool); K = len(S)
    if K == 0: return dict(K=0, covered=[], iou30=[], spiking_iou30=[], extra=0)
    inter = (S.reshape(K, 1, -1) & hand.reshape(1, len(hand), -1)).sum(2); ha = hand.reshape(len(hand), -1).sum(1); ar = S.reshape(K, -1).sum(1)
    cov = inter / ha[None]; iou = inter / (ar[:, None] + ha[None] - inter)
    covd = [int(r) for r in range(len(hand)) if cov[:, r].max() >= .2]; i3 = [int(r) for r in range(len(hand)) if iou[:, r].max() >= .3]
    return dict(K=K, covered=covd, iou30=i3, spiking_iou30=[r for r in SPK if r in i3], extra=int(sum((cov[k] < .2).all() for k in range(K))),
                span2=[int(k) for k in range(K) if (cov[k] >= .2).sum() >= 2], median_best_iou=round(float(np.median(iou.max(0))), 3))


def write(name, S, Wt):
    d = OUT + name + '/'; os.makedirs(d, exist_ok=True)
    tifffile.imwrite(d + 'footprints_roistack.tif', S.astype(np.uint8))
    tifffile.imwrite(d + 'footprints_weights.tif', Wt.astype(np.float32))


# reference: our NMF H through the same rule (must reproduce v2_K30_t0.25_s2.5_z3 = 29 kept, 16 after border)
Sn, Wtn, keepn, supn = to_fp(Hn.reshape(-1, Hb, Wb))
bn = [i for i, k in enumerate(keepn) if k['border_ok']]
write('nmf_H_rawmaps', Sn, Wtn); write('nmf_H_border', Sn[bn], Wtn[bn])
summary = dict(V_shape=[T, Hb, Wb], nmf=dict(kept=len(Sn), border=len(bn), score_rawmaps=score(Sn), score_border=score(Sn[bn])))
print('NMF H reference: kept', len(Sn), 'border', len(bn), summary['nmf']['score_border'], flush=True)

c, dview, n_processes = cm.cluster.setup_cluster(backend='multiprocessing', n_processes=NPROC)
for var in VARS:
    g = int(var.split('_')[0][1:]); nb = int(var.split('_')[1][2:]); tv = time.time()
    pd = {'fr': 440, 'decay_time': 0.004, 'p': 0, 'nb': nb, 'K': 30, 'gSig': (g, g), 'method_init': 'greedy_roi', 'rf': None,
          'stride': None, 'merge_thr': 0.8, 'ssub': 1, 'tsub': 1, 'only_init': False}
    opts = cparams.CNMFParams(params_dict=pd)
    cnm = cnmf.CNMF(n_processes, params=opts, dview=dview); cnm.fit(images)    # fit() returns None in 1.13
    est = cnm.estimates; A = est.A.tocsc(); K = A.shape[1]; C = np.asarray(est.C, np.float32)
    maps = np.stack([A[:, k].toarray().ravel().reshape((Hb, Wb), order='F') for k in range(K)]).astype(np.float32)
    print(var, 'CNMF components', K, round(time.time() - tv), 's', flush=True)
    acc = {}
    for qn, q in [('eval', {'min_SNR': 2, 'rval_thr': 0.85, 'use_cnn': False}),
                  ('eval_cnn', {'min_SNR': 2, 'rval_thr': 0.85, 'use_cnn': True, 'min_cnn_thr': 0.99, 'cnn_lowest': 0.1})]:
        try:
            cnm.params.set('quality', q); est.evaluate_components(images, cnm.params, dview=dview); acc[qn] = [int(i) for i in est.idx_components]
        except Exception as e:
            print(var, qn, 'failed:', repr(e)[:300], flush=True); acc[qn] = None
    print(var, 'accepted', {k: (len(v) if v is not None else None) for k, v in acc.items()}, flush=True)
    # match to NMF H (same K)
    a = maps.reshape(K, -1); a = a / (np.linalg.norm(a, axis=1, keepdims=True) + 1e-12)
    h = Hn / (np.linalg.norm(Hn, axis=1, keepdims=True) + 1e-12); corr = a @ h.T
    r_, c_ = linear_sum_assignment(-corr)
    S, Wt, keep, supc = to_fp(maps)
    Cz = (C - C.mean(1, keepdims=True)) / (C.std(1, keepdims=True) + 1e-12); Wz = (Wn - Wn.mean(0)) / (Wn.std(0) + 1e-12)
    pairs = []
    for i, j in zip(r_, c_):
        inter = (supc[i] & supn[j]).sum(); uni = (supc[i] | supn[j]).sum()
        pairs.append(dict(cnmf=int(i), nmf=int(j), map_corr=round(float(corr[i, j]), 3), support_iou=round(float(inter / max(uni, 1)), 3),
                          time_corr=round(float((Cz[i] * Wz[:, j]).mean()), 3)))
    pairs.sort(key=lambda p: -p['map_corr'])
    kk = [x['k'] for x in keep]; b = [i for i, x in enumerate(keep) if x['border_ok']]
    sets = {'rawmaps': list(range(len(S))), 'border': b}
    for qn, ix in acc.items():
        if ix is not None:
            sets[qn] = [i for i, k in enumerate(kk) if k in ix]; sets[qn + '_border'] = [i for i in sets[qn] if i in b]
    res = dict(variant=var, params=pd, K=K, accepted=acc, pairs=pairs, n_pairs_corr_ge_0p8=sum(p['map_corr'] >= .8 for p in pairs),
               n_pairs_corr_ge_0p5=sum(p['map_corr'] >= .5 for p in pairs), median_pair_corr=round(float(np.median([p['map_corr'] for p in pairs])), 3),
               median_pair_iou=round(float(np.median([p['support_iou'] for p in pairs])), 3),
               median_pair_time_corr=round(float(np.median([p['time_corr'] for p in pairs])), 3),
               kept_components=kk, sets={n: dict(n=len(ix), score=score(S[ix])) for n, ix in sets.items()}, seconds=round(time.time() - tv))
    for n, ix in sets.items(): write(f'cnmfV_{var}_{n}', S[ix], Wt[ix])
    np.save(OUT + f'cnmfV_{var}_maps.npy', maps); np.save(OUT + f'cnmfV_{var}_C.npy', C)
    json.dump(res, open(OUT + f'cnmfV_{var}.json', 'w'), indent=1)
    summary[var] = {k: res[k] for k in ['K', 'n_pairs_corr_ge_0p8', 'n_pairs_corr_ge_0p5', 'median_pair_corr', 'median_pair_iou', 'median_pair_time_corr']}
    summary[var]['sets'] = res['sets']
    print(var, json.dumps(summary[var]), flush=True)
json.dump(summary, open(OUT + 'summary.json', 'w'), indent=1)
cm.stop_server(dview=dview); os.remove(fn)
print('DONE', round(time.time() - t0), 's', flush=True)

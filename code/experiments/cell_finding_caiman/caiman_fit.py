"""STEP 2 — off-the-shelf CaImAn source extraction with each tool's DOCUMENTED pipeline (CaImAn 1.13.2), one setting per call.
Parameter sources (files in /scratch/vsp7230/miniconda3/envs/caiman/share/caiman/demos/general/):
  CNMF-E = params_demo_pipeline_cnmfE.json + demo_pipeline_cnmfE.py: method_init corr_pnr, K None, gSig 3 / gSiz 13 (we sweep gSig with
    gSiz = 4 gSig + 1 as in the demo), ssub 1, tsub 2, nb 0, min_corr .8, min_pnr 10 (swept), normalize_init False, center_psf True,
    ssub_B 2, ring_size_factor 1.4, p 1, oasis, update_background_components True, rf 40, stride 20, only_init True, nb_patch 0,
    low_rank_background None, del_duplicates True, merge_thr .7; fit, then evaluate_components min_SNR 2.5, rval_thr .85, use_cnn False.
  CNMF = params_demo_pipeline.json + demo_pipeline.py: greedy_roi, K 4 per patch (swept), gSig 4 (swept), rolling_sum True, ssub 2, tsub 2,
    nb 2, p 1, rf 15, stride 6, only_init True, merge_thr .85; fit, refit (as the demo), evaluate_components min_SNR 2, rval_thr .85,
    use_cnn True, min_cnn_thr .99, cnn_lowest .1 (also reported without the CNN).
  fr = 440 / TAVG (data), decay_time .4 (demo) on RAW input. On the HIGH-PASSED input (x - 31-frame running mean, our spike band) the
  calcium settings are replaced by voltage ones: p 0, decay_time .004, tsub 1 (2x temporal averaging would halve 1-2-frame spikes).
Movies: one recording, or several concatenated after TAVG-frame averaging (TAVG 10 -> 44 Hz; only used on the raw input).
Footprints: CaImAn's 0.9-energy contour (norm_nrg <= .9, as get_contours); scored against the hand ROIs (scoring only).
usage: caiman_fit.py OUTDIR cnmf|cnmfe raw|hp MOVIE[,MOVIE..] TAVG GSIG P1 P2    (cnmfe: P1 min_corr, P2 min_pnr; cnmf: P1 K per patch)"""
import sys, os, json, time, numpy as np, tifffile, scipy.sparse as sp
from scipy.ndimage import uniform_filter1d
import caiman as cm
from caiman.source_extraction import cnmf
from caiman.source_extraction.cnmf import params as cparams
from caiman.paths import memmap_frames_filename
from caiman.base.rois import norm_nrg

OUT, METHOD, INP, MOVS, TAVG, G = sys.argv[1].rstrip('/') + '/', sys.argv[2], sys.argv[3], sys.argv[4].split(','), int(sys.argv[5]), int(sys.argv[6])
P1, P2 = sys.argv[7], sys.argv[8]
if os.path.exists(OUT + 'fit.json'): print('ALREADY_DONE', OUT); sys.exit(0)
R = '/scratch/vsp7230/Voltage_Denoising/'; TMP = os.environ['TMPDIR']; os.makedirs(OUT, exist_ok=True); t0 = time.time()
H, W = 180, 468
blocks = []
for mv in MOVS:
    m = np.asarray(tifffile.imread(mv), np.float32)
    if INP == 'hp': m = m - uniform_filter1d(m, 31, axis=0, mode='nearest')
    if TAVG > 1: m = m[:len(m) // TAVG * TAVG].reshape(-1, TAVG, H, W).mean(1)
    blocks.append(m)
T = sum(len(b) for b in blocks)
fn = memmap_frames_filename(os.path.join(TMP, f'Y{os.getpid()}'), (H, W), T, 'C')
Y = np.memmap(fn, mode='w+', dtype=np.float32, shape=(H * W, T), order='C'); t = 0
for b in blocks: Y[:, t:t + len(b)] = b.transpose(0, 2, 1).reshape(len(b), -1).T; t += len(b)
Y.flush(); del Y, blocks
Yr, dims, T = cm.load_memmap(fn); images = np.reshape(Yr.T, [T] + list(dims), order='F')
fr = 440.0 / TAVG; volt = INP == 'hp'
if METHOD == 'cnmfe':
    pd = {'fr': fr, 'decay_time': 0.004 if volt else 0.4, 'method_init': 'corr_pnr', 'K': None, 'gSig': (G, G), 'gSiz': (4 * G + 1, 4 * G + 1),
          'ssub': 1, 'tsub': 1 if volt else 2, 'nb': 0, 'min_corr': float(P1), 'min_pnr': float(P2), 'normalize_init': False, 'center_psf': True,
          'ssub_B': 2, 'ring_size_factor': 1.4, 'p': 0 if volt else 1, 'method_deconvolution': 'oasis', 'update_background_components': True,
          'rf': 40, 'stride': 20, 'only_init': True, 'nb_patch': 0, 'low_rank_background': None, 'del_duplicates': True, 'merge_thr': 0.7,
          'border_pix': 0}
    quals = [('accepted', {'min_SNR': 2.5, 'rval_thr': 0.85, 'use_cnn': False})]
else:
    pd = {'fr': fr, 'decay_time': 0.004 if volt else 0.4, 'nb': 2, 'K': int(P1), 'gSig': (G, G), 'method_init': 'greedy_roi', 'rolling_sum': True,
          'ssub': 2, 'tsub': 1 if volt else 2, 'p': 0 if volt else 1, 'rf': 15, 'stride': 6, 'only_init': True, 'merge_thr': 0.85}
    quals = [('accepted', {'min_SNR': 2, 'rval_thr': 0.85, 'use_cnn': True, 'min_cnn_thr': 0.99, 'cnn_lowest': 0.1}),
             ('accepted_nocnn', {'min_SNR': 2, 'rval_thr': 0.85, 'use_cnn': False})]
opts = cparams.CNMFParams(params_dict=pd)
cnm = cnmf.CNMF(n_processes=1, dview=None, params=opts)
cnm.fit(images)                                          # fit() returns None in CaImAn 1.13 (in place)
if METHOD == 'cnmf' and cnm.estimates.A.shape[1] > 0:
    cnm = cnm.refit(images, dview=None)
est = cnm.estimates; A = est.A.tocsc(); K = A.shape[1]
print('components', K, round(time.time() - t0), 's', flush=True)
acc = {}
for qn, q in quals:
    if K == 0: acc[qn] = []; continue
    try:
        cnm.params.set('quality', q); est.evaluate_components(images, cnm.params, dview=None); acc[qn] = [int(i) for i in est.idx_components]
    except Exception as e:
        print(qn, 'failed:', repr(e)[:300], flush=True); acc[qn] = None
hand = tifffile.imread(R + 'data/run12/masks/hand_masks.tif') > 0; SPK = [0, 4, 5, 6, 7, 8, 15, 17]
S = np.zeros((K, H, W), bool)
for k in range(K):
    a = A[:, k].toarray().ravel(); nzk = a > 0
    if nzk.sum() == 0: continue
    b = np.ones_like(a); b[nzk] = norm_nrg(a[nzk]); s = (b <= 0.9) & nzk
    S[k] = (s if s.any() else nzk).reshape((H, W), order='F')


def score(ix):
    Sk = S[ix]; n = len(Sk)
    if n == 0: return dict(K=0, covered=[], iou30=[], spiking_iou30=[], extra=0, span2=[], median_best_iou=0.0)
    inter = (Sk.reshape(n, 1, -1) & hand.reshape(1, len(hand), -1)).sum(2); ha = hand.reshape(len(hand), -1).sum(1); ar = Sk.reshape(n, -1).sum(1)
    cov = inter / ha[None]; iou = inter / (ar[:, None] + ha[None] - inter)
    i3 = [int(r) for r in range(len(hand)) if iou[:, r].max() >= .3]
    return dict(K=n, covered=[int(r) for r in range(len(hand)) if cov[:, r].max() >= .2], iou30=i3, spiking_iou30=[r for r in SPK if r in i3],
                extra=int(sum((cov[k] < .2).all() for k in range(n))), span2=[int(ix[k]) for k in range(n) if (cov[k] >= .2).sum() >= 2],
                median_best_iou=round(float(np.median(iou.max(0))), 3))


sets = {'all': list(range(K))}
for qn, ix in acc.items():
    if ix is not None: sets[qn] = ix
sp.save_npz(OUT + 'A.npz', A.astype(np.float32))
json.dump(dict(method=METHOD, input=INP, movies=MOVS, tavg=TAVG, T=int(T), params=pd, K=K, accepted=acc,
               scores={n: score(ix) for n, ix in sets.items()}, seconds=round(time.time() - t0)), open(OUT + 'fit.json', 'w'), indent=1)
os.remove(fn)
print('scores', {n: (len(ix), score(ix)['iou30']) for n, ix in sets.items()}, 'DONE', round(time.time() - t0), 's', flush=True)

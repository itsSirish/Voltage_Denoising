"""CaImAn CNMF-E (1.13.2, off the shelf) on ONE high-passed voltage movie -> footprints in our format.
Input: movie x (T, 180, 468); hp = x - 31-frame running mean (same spike band as our NMF), written to a C-order CaImAn memmap on $TMPDIR.
CNMF-E settings (CaImAn CNMF-E demo values except where voltage needs otherwise):
  method_init corr_pnr, center_psf True, gSig = GSIG (kernel ksize = gSiz = 4 gSig + 1 ~ cell diameter), ring_size_factor 1.4, ssub_B 2,
  nb 0 (ring background), merge_thr .7, init_iter 2, rf None (whole 180 x 468 field in one piece: small field, no patch seams),
  p 0 (no calcium AR dynamics: voltage spikes last 1-2 frames), decay_time 0.004 s (-> 2-sample exceptionality window in
  evaluate_components). min_corr / min_pnr: a number, or a rule computed on this movie's own CNMF-E seed images (same kernel, FFT noise
  and 2-noise Cn as init_neurons_corr_pnr): cnP50 = median of Cn; pnrP99 = 99th percentile of PNR; nullmax = max PNR of the
  sign-flipped movie (spikes point up, so -hp has noise but no spikes); interior pixels (16 px margin) only.
Quality: evaluate_components with min_SNR 3, rval_thr .85, use_cnn False (CNMF-E demo values).
Footprint: A_k support = pixels inside CaImAn's 0.9-energy contour (norm_nrg <= 0.9, as caiman.utils.visualization.get_contours),
  weights = A_k on the support normalised to sum 1. Sets: all / accepted, each also with our border rule (drop if >= 15% of the support
  lies within 8 px of the frame edge, as nmf_footprints_any.py).
usage: cnmfe_fit.py OUTDIR MOVIE GSIG MIN_CORR MIN_PNR"""
import sys, os, json, time, numpy as np, tifffile
from scipy.ndimage import uniform_filter1d
import caiman as cm
from caiman.source_extraction import cnmf
from caiman.source_extraction.cnmf import params as cparams
from caiman.base.rois import norm_nrg
from caiman.summary_images import local_correlations_fft
from caiman.source_extraction.cnmf.pre_processing import get_noise_fft
import cv2


def seed_images(hp, gSig):                               # = init_neurons_corr_pnr's PNR and Cn (thresh_init 2)
    ksize = 4 * gSig + 1
    psf = cv2.getGaussianKernel(ksize, gSig, cv2.CV_32F).dot(cv2.getGaussianKernel(ksize, gSig, cv2.CV_32F).T)
    nz = psf >= psf[0].max(); psf -= psf[nz].mean(); psf[~nz] = 0
    f = np.empty_like(hp)
    for i, im in enumerate(hp): f[i] = cv2.filter2D(im, -1, psf, borderType=1)
    f -= f.mean(0)
    noise = get_noise_fft(f.T, noise_method='mean')[0].T
    pnr = f.max(0) / noise
    f[f < 2 * noise] = 0
    return local_correlations_fft(f, swap_dim=False), pnr

OUT, MOV, GSIG, MINC, MINP = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4], sys.argv[5]
os.makedirs(OUT, exist_ok=True); t0 = time.time(); TMP = os.environ.get('TMPDIR', '/tmp')
m = np.asarray(tifffile.imread(MOV), np.float32); T, H, W = m.shape
hp = m - uniform_filter1d(m, 31, axis=0, mode='nearest'); del m
cn, pnr = seed_images(hp, GSIG); pnr_null = seed_images(-hp, GSIG)[1]; I = (slice(16, -16), slice(16, -16))
rules = dict(cnP50=float(np.percentile(cn[I], 50)), pnrP99=float(np.percentile(pnr[I], 99)), nullmax=float(pnr_null[I].max()))
MINC = rules[MINC] if MINC in rules else float(MINC); MINP = rules[MINP] if MINP in rules else float(MINP)
print('seed-image rules', {k: round(v, 3) for k, v in rules.items()}, '-> min_corr', round(MINC, 3), 'min_pnr', round(MINP, 3), flush=True)
tag = os.path.basename(OUT.rstrip('/'))
tif = os.path.join(TMP, f'hp_{tag}.tif'); tifffile.imwrite(tif, hp, bigtiff=True); del hp
fn = cm.save_memmap([tif], base_name=os.path.join(TMP, f'hp_{tag}_'), order='C', border_to_0=0); os.remove(tif)
Yr, dims, T = cm.load_memmap(fn); images = np.reshape(Yr.T, [T] + list(dims), order='F')
print('memmap', fn, dims, T, round(time.time() - t0), 's', flush=True)

pd = {'fr': 440, 'decay_time': 0.004, 'method_init': 'corr_pnr', 'K': None, 'gSig': (GSIG, GSIG), 'gSiz': (4 * GSIG + 1, 4 * GSIG + 1),
      'center_psf': True, 'min_corr': MINC, 'min_pnr': MINP, 'normalize_init': False, 'ring_size_factor': 1.4, 'ssub_B': 2, 'nb': 0,
      'init_iter': 2, 'p': 0, 'merge_thr': 0.7, 'rf': None, 'stride': None, 'only_init': True, 'low_rank_background': None,
      'nb_patch': 0, 'method_deconvolution': 'oasis', 'update_background_components': True, 'del_duplicates': True,
      'border_pix': 0, 'tsub': 1, 'ssub': 1}
opts = cparams.CNMFParams(params_dict=pd)
cnm = cnmf.CNMF(n_processes=1, dview=None, params=opts)
cnm.fit(images)
est = cnm.estimates; A = est.A.tocsc(); K = A.shape[1]
print('CNMF-E components', K, round(time.time() - t0), 's', flush=True)
acc = list(range(K))
if K:
    cnm.params.set('quality', {'min_SNR': 3, 'rval_thr': 0.85, 'use_cnn': False})
    try:
        est.evaluate_components(images, cnm.params, dview=None); acc = [int(i) for i in est.idx_components]
        snr = [round(float(s), 2) for s in est.SNR_comp]; rv = [round(float(r), 3) for r in est.r_values]
    except Exception as e:
        print('evaluate_components failed:', repr(e), flush=True); snr, rv = [], []
else:
    snr, rv = [], []
print('accepted', len(acc), 'of', K, flush=True)

S_all, W_all = [], []
for k in range(K):
    a = A[:, k].toarray().ravel(); nz = a > 0
    b = np.ones_like(a); b[nz] = norm_nrg(a[nz])
    s = (b <= 0.9) & nz
    if s.sum() == 0: s = nz
    S2 = s.reshape(dims, order='F'); w = np.where(S2, a.reshape(dims, order='F'), 0).astype(np.float32); w /= w.sum()
    S_all.append(S2); W_all.append(w)
S_all = np.array(S_all, np.uint8).reshape(-1, H, W); W_all = np.array(W_all, np.float32).reshape(-1, H, W)
edge = np.zeros((H, W), bool); edge[:8] = edge[-8:] = True; edge[:, :8] = edge[:, -8:] = True
inner = [k for k in range(K) if (S_all[k].astype(bool) & edge).sum() / max(S_all[k].sum(), 1) < 0.15]
sets = {'all': list(range(K)), 'accepted': acc, 'all_border': inner, 'accepted_border': [k for k in acc if k in inner]}
for n, ix in sets.items():
    tifffile.imwrite(f'{OUT}/roistack_{n}.tif', S_all[ix].astype(np.uint8).reshape(-1, H, W))
    tifffile.imwrite(f'{OUT}/weights_{n}.tif', W_all[ix].astype(np.float32).reshape(-1, H, W))
np.savez_compressed(OUT + '/cnmfe.npz', A=A.toarray().astype(np.float32), C=est.C.astype(np.float32),
                    YrA=(est.YrA.astype(np.float32) if est.YrA is not None else np.zeros(0)), dims=np.array(dims))
np.savez_compressed(OUT + '/seed_images.npz', cn=cn, pnr=pnr, pnr_null=pnr_null)
json.dump(dict(movie=MOV, rules=rules, min_corr=MINC, min_pnr=MINP, params=pd, K=K, accepted=acc, SNR=snr, r_values=rv, border_kept=inner,
               counts={n: len(ix) for n, ix in sets.items()}, seconds=round(time.time() - t0)), open(OUT + '/cnmfe.json', 'w'), indent=1)
os.remove(fn)
print('counts', {n: len(ix) for n, ix in sets.items()}, 'DONE', round(time.time() - t0), 's', flush=True)

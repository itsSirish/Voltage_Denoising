"""VolPy segmentation (CaImAn 1.13.2, off the shelf) + CNMF-E seed images, for one SET of movies.
VolPy recipe = caiman/demos/general/demo_pipeline_voltage_imaging.py, unchanged:
  img  = mean_image(movie, window=1000), z-scored
  Cn   = local_correlations_movie_offline(movie, fr, window=4 s, stride=4 s, winSize_baseline=1 s, remove_baseline=True,
         gaussian_blur=False).max(over windows), z-scored
  summary = [img, img, Cn] -> Mask R-CNN (mrcnn_epoch_100.pt, DETECTION_MIN_CONFIDENCE 0.7) -> masks with sqrt(area) in (5, 22).
  (The demo calls utils.mrcnn_inference(...), which in 1.13.2 is the low-level model function with another signature; the wrapper it
  means is utils.mrcnn_inference_pytorch, called here. A replica of that wrapper also keeps the scores and unfiltered masks.)
  Several movies (training acq 1-16): mean image = mean of the per-movie means, Cn = max over all windows of all movies.
CNMF-E seed images (diagnostic, used to choose min_corr / min_pnr without hand masks): the movie is high-passed exactly like our NMF
  (x - 31-frame running mean); filtered with CaImAn's centred Gaussian kernel (gSig, ksize 4 gSig + 1), PNR = max / FFT noise,
  Cn = local correlation of the filtered movie with values < 2 noise set to 0 (= init_neurons_corr_pnr, thresh_init 2).
  Null: the same on the sign-flipped movie (-hp): spikes point up in Run12, so -hp has the noise but not the spikes.
usage: volpy_summ.py OUTDIR FR GSIG MOVIE[,MOVIE...]"""
import sys, os, json, time, numpy as np, tifffile, cv2, torch, torchvision
from scipy.ndimage import uniform_filter1d
import caiman
from caiman.summary_images import local_correlations_movie_offline, mean_image, local_correlations_fft
from caiman.source_extraction.cnmf.pre_processing import get_noise_fft
from caiman.source_extraction.volpy import utils as vutils
from caiman.source_extraction.volpy.mrcnn.model import get_model_instance_segmentation
from caiman.source_extraction.volpy.mrcnn.utils import data_transform
from caiman.utils.utils import download_model
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt

OUT, FR, GSIG, MOVS = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), sys.argv[4].split(',')
os.makedirs(OUT, exist_ok=True); t0 = time.time()
print('caiman', caiman.__version__, 'torch', torch.__version__, 'movies', len(MOVS), flush=True)


def seed_images(hp, gSig):
    ksize = 4 * gSig + 1
    psf = cv2.getGaussianKernel(ksize, gSig, cv2.CV_32F).dot(cv2.getGaussianKernel(ksize, gSig, cv2.CV_32F).T)
    nz = psf >= psf[0].max(); psf -= psf[nz].mean(); psf[~nz] = 0
    f = np.empty_like(hp)
    for i, im in enumerate(hp): f[i] = cv2.filter2D(im, -1, psf, borderType=1)
    f -= f.mean(0)
    noise = get_noise_fft(f.T, noise_method='mean')[0].T
    pnr = f.max(0) / noise
    f[f < 2 * noise] = 0
    cn = local_correlations_fft(f, swap_dim=False)
    return cn.astype(np.float32), pnr.astype(np.float32)


means, cws, cn_s, pnr_s, cnN_s, pnrN_s = [], [], [], [], [], []
for mv in MOVS:
    means.append(np.asarray(mean_image(mv, window=1000)))
    cws.append(np.asarray(local_correlations_movie_offline(mv, fr=FR, window=int(FR * 4), stride=int(FR * 4), winSize_baseline=int(FR),
                                                           remove_baseline=True, gaussian_blur=False)))
    m = np.asarray(tifffile.imread(mv), np.float32)
    hp = m - uniform_filter1d(m, 31, axis=0, mode='nearest'); del m
    c, p = seed_images(hp, GSIG); cn_s.append(c); pnr_s.append(p)
    c, p = seed_images(-hp, GSIG); cnN_s.append(c); pnrN_s.append(p); del hp
    print(os.path.basename(mv), 'windows', cws[-1].shape[0], round(time.time() - t0), 's', flush=True)
img = np.mean(means, 0); Cn = np.concatenate(cws).max(0)
np.savez_compressed(OUT + '/summary.npz', mean=img, corr=Cn, corr_windows=np.concatenate(cws), cnmfe_cn=np.array(cn_s), cnmfe_pnr=np.array(pnr_s),
                    cnmfe_cn_null=np.array(cnN_s), cnmfe_pnr_null=np.array(pnrN_s), movies=np.array(MOVS))
img_z = (img - img.mean()) / img.std(); cn_z = (Cn - Cn.mean()) / Cn.std()
summary = np.stack([img_z, img_z, cn_z], 0).astype(np.float32)
tifffile.imwrite(OUT + '/summary_images.tif', summary)

# ---- Mask R-CNN (VolPy)
md = os.path.join(caiman.paths.caiman_datadir(), 'model'); os.makedirs(md, exist_ok=True)
w = download_model('mask_rcnn'); print('weights', w, os.path.getsize(w), flush=True)
H, W = img.shape
ROIs = vutils.mrcnn_inference_pytorch(img=summary.transpose([1, 2, 0]), size_range=[5, 22], weights_path=w, display_result=False)
ROIs = np.asarray(ROIs).reshape(-1, H, W).astype(np.uint8)
model = get_model_instance_segmentation(num_classes=2); model.load_state_dict(torch.load(w, map_location='cpu')); model.eval()
x = torchvision.tv_tensors.Image(torch.from_numpy(summary.transpose([1, 2, 0]).copy()).permute(2, 0, 1) / 255.0)
with torch.no_grad(): pred = model([data_transform(train=False)(x)])[0]
scores = pred['scores'].numpy(); masks = (0.5 + pred['masks'][:, 0].numpy()).astype(np.uint8)
area = masks.reshape(len(masks), -1).sum(1)
np.savez_compressed(OUT + '/mrcnn_all.npz', masks=masks, scores=scores, area=area)
sel = {'demo': (scores >= 0.7) & (area > 5 ** 2) & (area < 22 ** 2), 'conf07_any_size': scores >= 0.7, 'conf05_s5_30': (scores >= 0.5) & (area > 25) & (area < 900)}
info = dict(n_official=int(len(ROIs)), n_detections_all=int(len(scores)), scores=[round(float(s), 3) for s in scores], area=area.tolist())
for name, s in sel.items():
    S = masks[s]; tifffile.imwrite(OUT + f'/roistack_{name}.tif', S.astype(np.uint8))
    Wt = S.astype(np.float32); Wt /= np.maximum(Wt.reshape(len(Wt), -1).sum(1), 1)[:, None, None]
    tifffile.imwrite(OUT + f'/weights_{name}.tif', Wt.astype(np.float32)); info['n_' + name] = int(s.sum())
assert info['n_demo'] == info['n_official'], (info['n_demo'], info['n_official'])
json.dump(info, open(OUT + '/mrcnn.json', 'w'), indent=1)
print('Mask R-CNN official', len(ROIs), '| all detections', len(scores), '| demo filter', info['n_demo'], '| conf .5 size 5-30', info['n_conf05_s5_30'], flush=True)

fig, ax = plt.subplots(4, 2, figsize=(14, 7.5), dpi=120)
pnr_m, pnrN_m, cn_m, cnN_m = np.max(pnr_s, 0), np.max(pnrN_s, 0), np.max(cn_s, 0), np.max(cnN_s, 0)
for a_, im, t in [(ax[0, 0], img, 'VolPy mean image'), (ax[0, 1], Cn, 'VolPy corr image (max over 4 s windows)'),
                  (ax[1, 0], pnr_m, f'CNMF-E PNR (gSig {GSIG}, high-passed)'), (ax[1, 1], pnrN_m, 'PNR null (sign-flipped)'),
                  (ax[2, 0], cn_m, 'CNMF-E Cn (thr 2 noise)'), (ax[2, 1], cnN_m, 'Cn null (sign-flipped)')]:
    a_.imshow(im, cmap='gray', vmin=np.percentile(im, 1), vmax=np.percentile(im, 99.7)); a_.set_title(t, fontsize=8); a_.axis('off')
ax[3, 0].hist(pnr_m.ravel(), 200, alpha=.6, label='PNR'); ax[3, 0].hist(pnrN_m.ravel(), 200, alpha=.6, label='null'); ax[3, 0].legend(fontsize=7); ax[3, 0].set_yscale('log')
ax[3, 1].hist(cn_m.ravel(), 200, alpha=.6, label='Cn'); ax[3, 1].hist(cnN_m.ravel(), 200, alpha=.6, label='null'); ax[3, 1].legend(fontsize=7); ax[3, 1].set_yscale('log')
for S in masks[sel['demo']]: ax[0, 1].contour(S, [0.5], colors=['#FF3EC8'], linewidths=0.7)
fig.tight_layout(); fig.savefig(OUT + '/summary.png'); plt.close(fig)
q = lambda a, p: round(float(np.percentile(a[16:-16, 16:-16], p)), 3)
json.dump(dict(gSig=GSIG, pnr_p50=q(pnr_m, 50), pnr_p99=q(pnr_m, 99), pnr_max=q(pnr_m, 100), pnr_null_p99=q(pnrN_m, 99), pnr_null_p999=q(pnrN_m, 99.9),
               pnr_null_max=q(pnrN_m, 100), cn_p50=q(cn_m, 50), cn_p99=q(cn_m, 99), cn_null_p50=q(cnN_m, 50), cn_null_p99=q(cnN_m, 99),
               cn_null_p999=q(cnN_m, 99.9), cn_null_max=q(cnN_m, 100), seconds=round(time.time() - t0)), open(OUT + '/seed_stats.json', 'w'), indent=1)
print('DONE', round(time.time() - t0), 's', flush=True)

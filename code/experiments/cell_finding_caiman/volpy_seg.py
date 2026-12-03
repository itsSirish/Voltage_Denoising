"""STEP 2 — VolPy segmentation (CaImAn 1.13.2) exactly as demos/general/demo_pipeline_voltage_imaging.py, with its documented knobs swept:
  summary = [mean_image(window 1000), same, local_correlations_movie_offline(window 4 s, stride 4 s, winSize_baseline 1 s,
  remove_baseline True, gaussian_blur BLUR).max over windows], each z-scored; Mask R-CNN (mrcnn_epoch_100.pt) via
  utils.mrcnn_inference_pytorch (confidence .7, size_range [5, 22] in the demo). The demo's comment on gaussian_blur: "Use gaussian
  blur when there is too much noise in the video" -> both settings run. All detections are kept with their scores, and the
  confidence threshold / size range are swept afterwards (conf .1-.9; size [5,22] demo, [5,30] our cell size, none).
  Several movies (training acq 1-16): mean image = mean of per-movie means, corr = max over all windows of all movies.
usage: volpy_seg.py OUTDIR BLUR(0|1) MOVIE[,MOVIE..]"""
import sys, os, json, time, numpy as np, tifffile, torch, torchvision
import caiman
from caiman.summary_images import local_correlations_movie_offline, mean_image
from caiman.source_extraction.volpy import utils as vutils
from caiman.source_extraction.volpy.mrcnn.model import get_model_instance_segmentation
from caiman.source_extraction.volpy.mrcnn.utils import data_transform
from caiman.utils.utils import download_model

OUT, BLUR, MOVS = sys.argv[1].rstrip('/') + '/', bool(int(sys.argv[2])), sys.argv[3].split(',')
if os.path.exists(OUT + 'volpy.json'): print('ALREADY_DONE', OUT); sys.exit(0)
os.makedirs(OUT, exist_ok=True); t0 = time.time(); FR = 440
means, cws = [], []
for mv in MOVS:
    means.append(np.asarray(mean_image(mv, window=1000)))
    cws.append(np.asarray(local_correlations_movie_offline(mv, fr=FR, window=FR * 4, stride=FR * 4, winSize_baseline=FR, remove_baseline=True,
                                                           gaussian_blur=BLUR)))
img = np.mean(means, 0); Cn = np.concatenate(cws).max(0)
img_z = (img - img.mean()) / img.std(); cn_z = (Cn - Cn.mean()) / Cn.std()
summary = np.stack([img_z, img_z, cn_z], 0).astype(np.float32)
np.savez_compressed(OUT + 'summary.npz', mean=img.astype(np.float32), corr=Cn.astype(np.float32))
w = download_model('mask_rcnn'); H, W = img.shape
try:      # the official wrapper squeezes a single detection to 2-D and then fails; the replica below is used for all numbers
    ROIs = np.asarray(vutils.mrcnn_inference_pytorch(img=summary.transpose([1, 2, 0]), size_range=[5, 22], weights_path=w, display_result=False))
    n_official = int(len(ROIs.reshape(-1, H, W))) if ROIs.size else 0
except Exception as e:
    print('official wrapper failed:', repr(e)[:200], flush=True); n_official = None
model = get_model_instance_segmentation(num_classes=2); model.load_state_dict(torch.load(w, map_location='cpu')); model.eval()
x = torchvision.tv_tensors.Image(torch.from_numpy(summary.transpose([1, 2, 0]).copy()).permute(2, 0, 1) / 255.0)
with torch.no_grad(): pred = model([data_transform(train=False)(x)])[0]
scores = pred['scores'].numpy(); masks = (0.5 + pred['masks'][:, 0].numpy()).astype(np.uint8); area = masks.reshape(len(masks), -1).sum(1)
np.savez_compressed(OUT + 'mrcnn_all.npz', masks=np.packbits(masks.astype(bool), axis=-1), scores=scores, area=area, shape=np.array(masks.shape))
hand = tifffile.imread('/scratch/vsp7230/Voltage_Denoising/data/run12/masks/hand_masks.tif') > 0; SPK = [0, 4, 5, 6, 7, 8, 15, 17]


def score(Sk):
    n = len(Sk)
    if n == 0: return dict(K=0, covered=[], iou30=[], spiking_iou30=[], extra=0)
    Sk = Sk.astype(bool); inter = (Sk.reshape(n, 1, -1) & hand.reshape(1, len(hand), -1)).sum(2); ha = hand.reshape(len(hand), -1).sum(1)
    ar = Sk.reshape(n, -1).sum(1); cov = inter / ha[None]; iou = inter / (ar[:, None] + ha[None] - inter)
    i3 = [int(r) for r in range(len(hand)) if iou[:, r].max() >= .3]
    return dict(K=n, covered=[int(r) for r in range(len(hand)) if cov[:, r].max() >= .2], iou30=i3, spiking_iou30=[r for r in SPK if r in i3],
                extra=int(sum((cov[k] < .2).all() for k in range(n))))


sweep = []
for conf in [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]:
    for sname, lo, hi in [('5-22', 5, 22), ('5-30', 5, 30), ('any', 0, 1e9)]:
        sel = (scores >= conf) & (area > lo ** 2) & (area < hi ** 2)
        sweep.append(dict(conf=conf, size=sname, **score(masks[sel])))
demo = [s for s in sweep if s['conf'] == 0.7 and s['size'] == '5-22'][0]
assert n_official is None or demo['K'] == n_official, (demo['K'], n_official)
json.dump(dict(movies=MOVS, blur=BLUR, n_official=n_official, n_detections=int(len(scores)), scores=[round(float(s), 3) for s in scores],
               area=area.tolist(), sweep=sweep, seconds=round(time.time() - t0)), open(OUT + 'volpy.json', 'w'), indent=1)
print('blur', BLUR, 'detections', len(scores), 'demo', n_official, 'best', max(sweep, key=lambda s: (len(s['iou30']), len(s['covered']), -s['extra'])),
      round(time.time() - t0), 's', flush=True)

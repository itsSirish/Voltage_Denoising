"""Per-recording automatic ROI masks: Cellpose cyto3 on THIS recording's own mean image, background-corrected
(mean - gaussian(mean,15), the variant autobg used). Codex's auto_roi_20260925 settings: diameter auto, flow 0.4, cellprob 0.0, min_size 15."""
import os, sys, json, numpy as np, tifffile
from pathlib import Path
from scipy.ndimage import gaussian_filter
ROOT = Path('/scratch/vsp7230/Voltage_Denoising')
sys.path.insert(0, str(ROOT / '.cache/cellpose3_20260925'))
os.environ['CELLPOSE_LOCAL_MODELS_PATH'] = str(ROOT / '.cache/cellpose3_weights_20260925')
from cellpose import models
OUT = ROOT / 'experiments/new_runs/cellpose_masks'
JOBS = {'run12_00017': ROOT / 'data/run12/recon/recon_00017_adaptive_yfloor.tif',
        'run11_00017': ROOT / 'data/run11/recon/recon_00017_adaptive.tif',
        'run16_00017': ROOT / 'data/run16/recon/recon_00017_adaptive_yfloor.tif'}
model = models.Cellpose(gpu=False, model_type='cyto3'); rep = {}
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from skimage.segmentation import find_boundaries
for name, path in JOBS.items():
    mv = tifffile.memmap(path, mode='r'); tot = np.zeros(mv.shape[1:], np.float64)
    for s in range(0, len(mv), 128): tot += np.asarray(mv[s:s + 128], np.float32).sum(0, dtype=np.float64)
    mean = (tot / len(mv)).astype(np.float32); tifffile.imwrite(OUT / f'{name}_mean.tif', mean)
    labels, _, _, diam = model.eval(mean - gaussian_filter(mean, 15), channels=[0, 0], diameter=None, flow_threshold=0.4, cellprob_threshold=0.0, min_size=15)
    ids = np.unique(labels); ids = ids[ids > 0]; masks = np.asarray([labels == i for i in ids], np.uint8)
    tifffile.imwrite(OUT / f'{name}_bgcorr_roistack.tif', masks)
    rep[name] = dict(source=str(path), frames=int(len(mv)), shape=list(mv.shape[1:]), cells=int(len(ids)), diameter=float(np.asarray(diam).mean()))
    print(name, rep[name], flush=True)
    lo, hi = np.percentile(mean, [1, 99.5]); fig, ax = plt.subplots(figsize=(14, 5)); ax.imshow(mean, cmap='gray', vmin=lo, vmax=hi)
    rgba = np.zeros((*mean.shape, 4)); rgba[find_boundaries(labels)] = [0, 1, 0, 1]; ax.imshow(rgba)
    ax.set_title(f'{name}: {len(ids)} automatic cells (cyto3, own mean, bg-corrected)'); ax.axis('off')
    fig.savefig(OUT / f'{name}_overlay.png', dpi=110, bbox_inches='tight'); plt.close(fig)
(OUT / 'RESULTS.json').write_text(json.dumps(rep, indent=1))

"""Extract the small real-data pieces used by make_figure_architecture.py (run12 held-out acq 17):
raw and denoised (NMF co-firing DenCell) frame crops, mean image, hand / NMF / Cellpose masks, ROI traces.
Output: presentation/figure/data/figure_architecture_data.npz"""
import json, numpy as np, tifffile
R = '/scratch/vsp7230/Voltage_Denoising/'
RAW = R + 'data/run12/recon/recon_00017_adaptive_yfloor.tif'
DEN = R + 'experiments/hand_vs_nmf_vs_no_masks/denoised_run12_acq17_nmf_cofiring_masks.tif'
M = R + 'data/run12/masks/'
ev = json.load(open(R + 'data/reference_events/oneruler_00017.json'))['events_per_roi']
def info(p):
    with tifffile.TiffFile(p) as tf: return len(tf.pages), tf.pages[0].shape, tf.series[0].shape, tf.pages[0].dtype
for p in (RAW, DEN): print(p, info(p))
def frames(p, idx): return np.stack([tifffile.imread(p, key=int(i)) for i in idx]).astype(np.float32)
hand = tifffile.imread(M + 'hand_masks.tif'); nmf = tifffile.imread(M + 'nmf_cofiring_footprints.tif'); cp = tifffile.imread(M + 'cellpose_masks.tif')
print('hand', hand.shape, hand.dtype, 'nmf', nmf.shape, nmf.dtype, 'cp', cp.shape, cp.dtype, cp.max())
if hand.ndim == 2: hand = np.stack([hand == k for k in range(1, int(hand.max()) + 1)])
hand = hand > 0
H, W = hand.shape[1:]
def fit(a):  # crop a (…,h,w) centred to H, W if it was padded
    h, w = a.shape[-2:]; dy, dx = (h - H) // 2, (w - W) // 2
    return a[..., dy:dy + H, dx:dx + W] if (dy > 0 or dx > 0) else a
T = info(RAW)[0]
t0, t1 = 1520, 1700
win = np.arange(t0, t1)
raw_w, den_w = fit(frames(RAW, win)), fit(frames(DEN, win))
meanimg = fit(frames(RAW, np.arange(0, T, 10))).mean(0)
# crop around ROIs 7 and 15
ys, xs = np.where(hand[7] | hand[15]); cy, cx = int(ys.mean()), int(xs.mean()); S = 96
y0, x0 = int(np.clip(cy - S // 2, 0, H - S)), int(np.clip(cx - S // 2, 0, W - S))
sl = (slice(y0, y0 + S), slice(x0, x0 + S))
def hp(tr, k=51):
    from scipy.ndimage import median_filter
    return tr - median_filter(tr, size=k, mode='nearest')
tr_raw = np.stack([hp(raw_w[:, hand[r]].mean(1)) for r in range(len(hand))])
tr_den = np.stack([hp(den_w[:, hand[r]].mean(1)) for r in range(len(hand))])
ev_win = [[e - t0 for e in e_ if t0 <= e < t1] for e_ in ev]
print('crop', y0, x0, 'events in window', {r: e for r, e in enumerate(ev_win) if e})
np.savez_compressed(R + 'presentation/figure/data/figure_architecture_data.npz',
    raw=raw_w[:, sl[0], sl[1]], den=den_w[:, sl[0], sl[1]], t0=t0, mean=meanimg[sl], hand=hand[:, sl[0], sl[1]],
    nmf=fit(nmf)[..., sl[0], sl[1]], cp=fit(cp)[..., sl[0], sl[1]], tr_raw=tr_raw, tr_den=tr_den,
    ev=np.array(json.dumps(ev_win)), crop=np.array([y0, x0, S]))
print('PREP_DONE')

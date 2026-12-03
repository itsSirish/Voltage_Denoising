"""Fair spike-shape fidelity + noise, one ruler for every movie (Run12 acq 17, hand ROIs with >=2 raw 5-sigma events).
splitcorr: corr(method event-avg dF map from events A, raw map from events B), A/B = odd/even events, both directions,
           inside the 4-px dilated ROI. Copying raw noise cannot raise it (noise in A and B is independent).
rim: mean dF(rim, mask minus 3-px erosion) / mean dF(interior), all events.   bg: successive-difference MAD x1.4826/sqrt2,
pixels outside all ROIs dilated 8 px, frames 200..1200.   usage: rim2.py out.json name=path[@offset] ..."""
import sys, json, numpy as np, tifffile
from scipy.ndimage import binary_erosion, binary_dilation
R = '/scratch/vsp7230/Voltage_Denoising/'; E = R + ''
ev = json.load(open(E + 'archive/results/noroi_20261023_leftovers/oneruler_00017.json'))['events_per_roi']
hand = tifffile.imread(R + 'data/run12/masks/hand_masks.tif') > 0
rois = [r for r, e in enumerate(ev) if len(e) >= 2]
bgm = ~binary_dilation(hand.any(0), iterations=8)
class Pages:
    def __init__(s, p): s.tf = tifffile.TiffFile(p); s.shape = (len(s.tf.pages),) + s.tf.pages[0].shape
    def __getitem__(s, sl): return np.stack([s.tf.pages[i].asarray() for i in range(*sl.indices(s.shape[0]))])
def load(p):
    try: a = tifffile.memmap(p, mode='r')
    except ValueError: a = Pages(p)
    H, W = a.shape[1:]; return a, (H - 180) // 2, (W - 468) // 2, (4400 - a.shape[0]) // 2
def dmap(a, oy, ox, o, t):
    st = np.asarray(a[t - o - 30:t - o + 31], np.float32)[:, oy:oy + 180, ox:ox + 468]
    return st[30] - np.median(np.concatenate([st[:25], st[36:]]), 0)
REF = R + 'data/run12/recon/recon_00017_adaptive_yfloor.tif'
ra = load(REF); rawmaps = {r: [dmap(*ra, t) for t in ev[r] if 31 <= t < 4369] for r in rois}
out = json.load(open(sys.argv[1])) if len(sys.argv) > 1 and sys.argv[1].endswith('.json') and __import__('os').path.exists(sys.argv[1]) else {}
for arg in sys.argv[2:]:
    name, p = arg.split('=', 1); a, oy, ox, o = load(p)
    sc, rim = [], []
    for r in rois:
        ts = [t for t in ev[r] if 31 + o <= t < a.shape[0] + o - 31 and 31 <= t < 4369]
        mm = [dmap(a, oy, ox, o, t) for t in ts]; rm = [rawmaps[r][ev[r].index(t)] if t in ev[r] else None for t in ts]
        dil = binary_dilation(hand[r], iterations=4); A = mm[0::2]; B = mm[1::2]; RA = rm[0::2]; RB = rm[1::2]
        c = [np.corrcoef(np.mean(A, 0)[dil], np.mean(RB, 0)[dil])[0, 1], np.corrcoef(np.mean(B, 0)[dil], np.mean(RA, 0)[dil])[0, 1]]
        sc.append(float(np.mean(c)))
        m = np.mean(mm, 0); ri = hand[r] & ~binary_erosion(hand[r], iterations=3); inn = binary_erosion(hand[r], iterations=3)
        rim.append(float(m[ri].mean() / max(m[inn].mean(), 1e-6)))
    st = np.asarray(a[200 - o:1201 - o], np.float32)[:, oy:oy + 180, ox:ox + 468]
    d = np.diff(st, axis=0)[:, bgm]; bg = float(1.4826 * np.median(np.abs(d - np.median(d))) / np.sqrt(2))
    out[name] = dict(splitcorr=float(np.median(sc)), splitcorr_per_roi=dict(zip(map(str, rois), sc)), rim_median=float(np.median(rim)),
                     rim_roi7=rim[rois.index(7)], bg_sigma=bg, path=p)
    print(f"{name:42s} splitcorr {np.median(sc):.2f}  rim med {np.median(rim):.2f}  rim R7 {rim[rois.index(7)]:.2f}  bg {bg:7.1f}", flush=True)
    json.dump(out, open(sys.argv[1], 'w'), indent=1)

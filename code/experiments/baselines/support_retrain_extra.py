"""(copied 2026-11-13 from code/experiments/baselines/compare_extra.py for support_retrain_20261113; only the output path changed: $EXTRA_OUT)
2026-11-13 SUPPORT vs DenCell on Run12 held-out acq 17: spikes kept (same detector as the one-ruler, +-2 frames) and spread outside
the cell (event-locked change in a ring 3..12 px outside each hand ROI / inside; raw = reference). Handles movies that drop frames at
the ends (SUPPORT drops (61-1)/2 at each end: index t - off) and centred spatial crops, like score_one_ruler.read_masked."""
import sys, json, numpy as np, tifffile
from scipy.ndimage import binary_dilation, median_filter
R = '/scratch/vsp7230/Voltage_Denoising/'; E = R + ''
ev = json.load(open(E + 'data/reference_events/oneruler_00017.json'))['events_per_roi']
REF = R + 'data/run12/recon/recon_00017_adaptive_yfloor.tif'
hand = tifffile.imread(R + 'data/run12/masks/hand_masks.tif') > 0; ref = tifffile.memmap(REF, mode='r'); RT, H, W = ref.shape
def detect(t, k=5.0, win=51, rf=2):
    hp = t - median_filter(t, size=win, mode='nearest'); s = 1.4826 * np.median(np.abs(hp - np.median(hp))); keep = []
    if s <= 0: return keep
    for c in np.where(hp > k * s)[0]:
        lo, hi = max(0, c - rf), min(len(hp), c + rf + 1)
        if hp[c] == hp[lo:hi].max() and (not keep or c - keep[-1] > rf): keep.append(int(c))
    return keep
rois = [r for r, e in enumerate(ev) if len(e) >= 2]; reg = {}
for r in rois:
    others = binary_dilation(np.delete(hand, r, 0).any(0), iterations=2)
    reg[r] = (hand[r], binary_dilation(hand[r], iterations=12) & ~binary_dilation(hand[r], iterations=3) & ~others)
out = {}
for arg in [('raw=' + REF)] + sys.argv[1:]:
    name, path = arg.split('=', 1); m = tifffile.memmap(path, mode='r'); T, h, w = m.shape
    off = (RT - T) // 2; oy, ox = (h - H) // 2, (w - W) // 2
    fr = lambda t: np.asarray(m[t - off, oy:oy + H, ox:ox + W], np.float32)
    tr = np.stack([np.asarray(m[:, oy:oy + H, ox:ox + W][:, hk], np.float32).mean(1) for hk in hand])   # (n_roi, T)
    kept, tot = 0, 0; per = {}
    for r, es in enumerate(ev):
        if not es: continue
        d = [t + off for t in detect(tr[r].astype(np.float64))]
        k = sum(any(abs(t - x) <= 2 for x in d) for t in es if off <= t < off + T); kept += k; tot += len(es); per[r] = k
    sp = {}
    for r in rois:
        es = [t for t in ev[r] if t - 30 >= off and t < off + T]
        mp = np.mean([fr(t) - np.mean([fr(q) for q in range(t - 30, t - 4)], 0) for t in es], 0)
        ins = float(mp[reg[r][0]].mean()); sp[str(r)] = round(float(mp[reg[r][1]].mean()) / ins, 3)
    out[name] = dict(frames=T, offset=off, spikes_kept=kept, of=tot, kept_per_roi=per, spread=sp); print(name, json.dumps(out[name]), flush=True)
import os; json.dump(out, open(os.environ['EXTRA_OUT'], 'w'), indent=1); print('EXTRA_DONE')  # support_retrain_20261113: output path from $EXTRA_OUT

"""2026-11-23 generic flash metric for any dataset (same definition as explain_20261113/spread.py):
spread = event-locked dF (frame e minus mean e-30..e-5, averaged over the ROI's raw events) in a ring 3..12 px outside each hand ROI
(other hand ROIs dilated 2 px excluded) divided by dF inside the ROI; ROIs with >= 2 raw events. Events = events_per_roi from a
one-ruler JSON (detected on raw). usage: flash_any.py OUT.json REF_RAW.tif HAND_ROISTACK.tif ONERULER.json name=path [...]"""
import sys, json, os, numpy as np, tifffile
from scipy.ndimage import binary_dilation
OUTF, REF, ROIS, EVJ = sys.argv[1:5]; specs = sys.argv[5:]
ev = json.load(open(EVJ))['events_per_roi']; ref = tifffile.memmap(REF, mode='r'); T, H, W = ref.shape
hand = tifffile.imread(ROIS) > 0
if hand.shape[1:] != (H, W):
    f = np.zeros((len(hand), H, W), bool); oy, ox = (H - hand.shape[1]) // 2, (W - hand.shape[2]) // 2; f[:, oy:oy + hand.shape[1], ox:ox + hand.shape[2]] = hand; hand = f
rois = [r for r, e in enumerate(ev) if len(e) >= 2 and r < len(hand)]; reg = {}
for r in rois:
    others = binary_dilation(np.delete(hand, r, 0).any(0), iterations=2)
    reg[r] = dict(inside=hand[r], ring=binary_dilation(hand[r], iterations=12) & ~binary_dilation(hand[r], iterations=3) & ~others)
def emap(mv, t): return np.asarray(mv[t], np.float32) - np.asarray(mv[t - 30:t - 4], np.float32).mean(0)
out = {}
for spec in [f'raw={REF}'] + specs:
    name, path = spec.split('=', 1)
    if not os.path.exists(path): print('missing', name, path); continue
    mv = tifffile.memmap(path, mode='r')
    if mv.shape != ref.shape: print('shape mismatch', name, mv.shape, ref.shape); continue
    res = {}
    for r in rois:
        es = [t for t in ev[r] if 31 <= t < T - 2]
        if not es: continue
        m_ = np.mean([emap(mv, t) for t in es], 0); ins = float(m_[reg[r]['inside']].mean())
        if abs(ins) > 1e-6: res[str(r)] = round(float(m_[reg[r]['ring']].mean()) / ins, 3)
    out[name] = dict(spread_per_roi=res, spread_mean=(round(float(np.mean(list(res.values()))), 3) if res else None), n_rois=len(res))
    print(name, json.dumps(out[name]), flush=True)
json.dump(out, open(OUTF, 'w'), indent=1); print('FLASH_DONE')

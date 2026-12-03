#!/usr/bin/env python
"""2026-11-16 NMF footprints that respect activity, no hand masks used (hand ROIs only for the printed report).
Start: the 14 dendrite footprints before merging (footprints_20261030/run12_dend_z4).
1. time course per footprint on the training spike band (all 16 recordings): T_k = footprint weights (2x2-binned) . V, V = blurred,
   binned, 3-sigma-thresholded 31-frame fast band (the NMF input); events = local maxima of T_k above median + 5 robust sigma.
2. MERGE two footprints only if they overlap (> 20% of the smaller) AND co-fire: >= 50% of the smaller set's events have an event of
   the other within +-1 frame. (Old rule: overlap only.)
3. SPLIT a footprint whose pixels do not fire together: pixel x event matrix of the full-resolution fast band at its events,
   rank-2 NMF; split when the two event loadings correlate < 0.3 and both pixel groups have >= 60 px.
usage: cofire_any.py SRC_DIR OUT_DIR DATA_DIR PATTERN ACQS(comma) HAND_ROISTACK   [2026-11-23 generalised from next_20261116/cofire.py]"""
import sys, os, json, numpy as np, tifffile
from scipy.ndimage import uniform_filter1d, gaussian_filter, binary_closing, median_filter
from sklearn.decomposition import NMF
R = '/scratch/vsp7230/Voltage_Denoising/'; D = sys.argv[3].rstrip('/') + '/'; PATN = sys.argv[4]; ACQ = sys.argv[5].split(','); HANDF = sys.argv[6]
SRC, OUT = sys.argv[1].rstrip('/') + '/', sys.argv[2].rstrip('/') + '/'; os.makedirs(OUT, exist_ok=True)
S = tifffile.imread(SRC + 'footprints_roistack.tif') > 0; Wt = tifffile.imread(SRC + 'footprints_weights.tif').astype(np.float32); K, H, W = S.shape
H2, W2 = H // 2 * 2, W // 2 * 2; Wb = Wt[:, :H2, :W2].reshape(K, H2 // 2, 2, W2 // 2, 2).sum((2, 4))
Ts, hps_at = [], []; offs = 0; frames_hp = {}
def events(t, k=5.0):
    s = 1.4826 * np.median(np.abs(t - np.median(t))); s = s if s > 0 else t.std(); thr = np.median(t) + k * s; out = []
    for c in np.where(t > thr)[0]:
        if t[c] == t[max(0, c - 2):c + 3].max() and (not out or c - out[-1] > 2): out.append(int(c))
    return out
store = []      # per recording: hp movie needed later for the split step -> keep only footprint pixels at candidate frames
for a in ACQ:
    m = np.asarray(tifffile.imread(D + PATN.replace('{acq}', a)), np.float32)
    hp = m - uniform_filter1d(m, 31, axis=0, mode='nearest'); del m
    hb = hp[:, :H2, :W2].reshape(len(hp), H2 // 2, 2, W2 // 2, 2).mean((2, 4)); g = gaussian_filter(hb, (0, 2.5, 2.5)); del hb
    sd = 1.4826 * np.median(np.abs(g - np.median(g, 0)), 0); v = np.maximum(g - 3 * sd, 0); del g
    T = np.einsum('kyx,tyx->kt', Wb, v); del v
    ev = [events(T[k]) for k in range(K)]
    store.append(dict(n=len(T[0]), T=T, ev=ev, resp={k: hp[ev[k]][:, S[k]].astype(np.float32) for k in range(K)}))
    print(a, 'events', [len(e) for e in ev], flush=True); del hp
OFF = np.cumsum([0] + [st['n'] + 100 for st in store])
EV = [[e + int(OFF[r]) for r, st in enumerate(store) for e in st['ev'][k]] for k in range(K)]
def cofire(i, j):
    a, b = np.array(EV[i]), np.array(EV[j])
    if len(a) == 0 or len(b) == 0: return 0.0
    small, big = (a, b) if len(a) <= len(b) else (b, a)
    return float(np.mean([np.min(np.abs(big - e)) <= 1 for e in small]))
parent = list(range(K))
def find(x):
    while parent[x] != x: parent[x] = parent[parent[x]]; x = parent[x]
    return x
pairs = []
for i in range(K):
    for j in range(i + 1, K):
        ov = (S[i] & S[j]).sum() / max(1, min(S[i].sum(), S[j].sum()))
        if ov > 0.2:
            c = cofire(i, j); pairs.append(dict(i=i, j=j, overlap=round(float(ov), 3), cofire=round(c, 3), merged=c >= 0.5))
            if c >= 0.5: parent[find(i)] = find(j)
groups = {}
for i in range(K): groups.setdefault(find(i), []).append(i)
groups = sorted(groups.values())
final, info = [], []
for g in groups:
    sup = S[g].any(0); wt = Wt[g].sum(0) * sup
    # split test on this footprint: pixel x event responses (events of its members), rank-2 NMF
    px = np.where(sup.ravel())[0]; rows = []
    for st in store:
        for k in g:
            if len(st['ev'][k]) == 0: continue
            full = np.zeros((len(st['ev'][k]), H * W), np.float32); full[:, np.where(S[k].ravel())[0]] = st['resp'][k]
            rows.append(full[:, px])
    A = np.maximum(np.concatenate(rows), 0) if rows else np.zeros((0, len(px)))
    split = None
    if len(A) >= 20:
        nm = NMF(n_components=2, init='nndsvda', max_iter=500, random_state=0); Wl = nm.fit_transform(A); Hm = nm.components_
        r = float(np.corrcoef(Wl[:, 0], Wl[:, 1])[0, 1]) if Wl.std(0).min() > 0 else 1.0
        lab = np.argmax(Hm, 0); strong = Hm.max(0) > 0.3 * Hm.max(1)[lab]
        P = [np.zeros(H * W, bool) for _ in range(2)]
        for c in (0, 1): P[c][px[(lab == c) & strong]] = True
        P = [binary_closing(p.reshape(H, W), iterations=1) & sup for p in P]
        if r < 0.3 and min(P[0].sum(), P[1].sum()) >= 60: split = dict(r=round(r, 3), px=[int(P[0].sum()), int(P[1].sum())])
    if split:
        for p in P: final.append((p, wt * p)); info.append(dict(members=g, split=split))
    else:
        final.append((sup, wt)); info.append(dict(members=g, split=None, split_test=(round(r, 3) if len(A) >= 20 else None)))
Ms = np.stack([f[0] for f in final]).astype(np.uint8); Ws = np.stack([f[1] for f in final]).astype(np.float32); Ws /= Ws.reshape(len(Ws), -1).sum(1)[:, None, None]
tifffile.imwrite(OUT + 'footprints_roistack.tif', Ms); tifffile.imwrite(OUT + 'footprints_weights.tif', Ws)
hand = tifffile.imread(HANDF) > 0      # REPORT ONLY
try:
    if hand.shape[1:] != Ms.shape[1:]:
        _hf = np.zeros((len(hand),) + Ms.shape[1:], bool); oy, ox = (Ms.shape[1] - hand.shape[1]) // 2, (Ms.shape[2] - hand.shape[2]) // 2
        _hf[:, oy:oy + hand.shape[1], ox:ox + hand.shape[2]] = hand; hand = _hf
    rep = [[r for r, h in enumerate(hand) if (m.astype(bool) & h).sum() / max(1, h.sum()) >= 0.2] for m in Ms]
except Exception as _e:
    rep = f'report failed: {_e}'
json.dump(dict(src=SRC, n_in=K, n_out=len(final), pairs=pairs, groups=groups, footprints=info, hand_cells_report_only=rep,
               n_events=[len(e) for e in EV]), open(OUT + 'cofire.json', 'w'), indent=1)
print('pairs', json.dumps(pairs)); print('groups', groups); print('final', len(final), 'hand cells per footprint (report only):', rep)

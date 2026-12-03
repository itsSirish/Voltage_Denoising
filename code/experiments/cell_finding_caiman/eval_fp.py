"""Score footprint sets against the 19 hand-drawn Run12 ROIs (evaluation only; hand ROIs are never used to build anything).
Per set: K, hand ROIs covered (some component covers >= 20% of the ROI's pixels), fraction of hand-ROI pixels covered by the union,
median best IoU, components that cover >= 20% of two or more hand ROIs ("span two cells"), extra components (cover no hand ROI >= 20%),
the spiking-in-acq-17 hand cells found. For every component, evidence that it is a cell, measured on RAW movies (--trace):
  mean-image ring contrast (component mean / ring 2-6 px outside, other components excluded; = cell_filter.py), and spike-band events:
  uniform-support average of the 31-frame high-passed raw movie, robust z, peaks > 4.5 (>= 3 frames apart);
  event-triggered average (ETA) image of the raw spike band at those events (top-5 peaks if < 3 events) -> crops figure.
usage: eval_fp.py --out DIR --mean MOV[,MOV] [--trace MOV[,MOV]] --sets name=roistack.tif [name=...]"""
import argparse, os, json, numpy as np, tifffile
from scipy.ndimage import uniform_filter1d, binary_dilation, center_of_mass
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt

R = '/scratch/vsp7230/Voltage_Denoising/'
SPIKING17 = [0, 4, 5, 6, 7, 8, 15, 17]
ap = argparse.ArgumentParser()
ap.add_argument('--out', required=True); ap.add_argument('--mean', required=True); ap.add_argument('--trace', default='')
ap.add_argument('--sets', nargs='+', required=True); ap.add_argument('--title', default='')
ap.add_argument('--zthr', type=float, default=4.5)
a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
hand = tifffile.imread(R + 'data/run12/masks/hand_masks.tif') > 0
NH, H, W = hand.shape; harea = hand.reshape(NH, -1).sum(1); hall = hand.any(0)
sets = {}
for s in a.sets:
    n, p = s.split('=', 1); S = tifffile.imread(p) > 0
    if S.ndim == 2: S = S[None]
    if S.size == 0: S = np.zeros((0, H, W), bool)
    S = S[S.reshape(len(S), H * W).any(1)]                  # an empty set may be stored as one all-zero frame
    assert S.shape[1:] == (H, W), (p, S.shape); sets[n] = dict(path=p, S=S)
mean = np.mean([np.asarray(tifffile.memmap(m, mode='r')[::25], np.float32).mean(0) for m in a.mean.split(',')], 0)

# ---- raw spike-band evidence for every component of every set (one pass over each raw movie)
allc = [(n, j) for n in sets for j in range(len(sets[n]['S']))]
Wm = np.stack([sets[n]['S'][j].ravel().astype(np.float32) / max(sets[n]['S'][j].sum(), 1) for n, j in allc], 1) if allc else np.zeros((H * W, 0), np.float32)
nev = np.zeros(len(allc), int); peakz = np.zeros(len(allc)); eta_sum = np.zeros((len(allc), H, W), np.float32); eta_n = np.zeros(len(allc))
top = [[] for _ in allc]
if a.trace:
    for mv in a.trace.split(','):
        m = np.asarray(tifffile.imread(mv), np.float32); T = len(m)
        hp = m - uniform_filter1d(m, 31, axis=0, mode='nearest'); del m
        tr = hp.reshape(T, -1) @ Wm
        med = np.median(tr, 0); sd = 1.4826 * np.median(np.abs(tr - med), 0) + 1e-9; z = (tr - med) / sd
        for c in range(len(allc)):
            zc = z[:, c]; peakz[c] = max(peakz[c], float(zc.max()))
            idx = np.where(zc > a.zthr)[0]; ev = []
            for i in idx:
                if ev and i - ev[-1] < 3:
                    if zc[i] > zc[ev[-1]]: ev[-1] = i
                else: ev.append(i)
            nev[c] += len(ev)
            if ev: eta_sum[c] += hp[ev].sum(0); eta_n[c] += len(ev)
            o = np.argsort(zc)[::-1][:50]; keep = []
            for i in o:
                if all(abs(i - k) >= 3 for k in keep): keep.append(i)
                if len(keep) == 5: break
            top[c] += [(float(zc[i]), mv, int(i)) for i in keep]
        del hp
        print('trace pass', os.path.basename(mv), flush=True)
    for c in range(len(allc)):                         # components with < 3 events: ETA of their 5 largest peaks instead
        if eta_n[c] < 3:
            best = sorted(top[c], reverse=True)[:5]; eta_sum[c] = 0; eta_n[c] = 0
            for mv in sorted(set(b[1] for b in best)):
                fr = [b[2] for b in best if b[1] == mv]
                mm = tifffile.imread(mv).astype(np.float32)
                for f in fr:
                    lo, hi = max(0, f - 15), min(len(mm), f + 16)
                    eta_sum[c] += mm[f] - mm[lo:hi].mean(0); eta_n[c] += 1
                del mm

res = {}
cid = {k: i for i, k in enumerate(allc)}
for n, d in sets.items():
    S = d['S']; K = len(S); area = S.reshape(K, H * W).sum(1)
    inter = (S.reshape(K, 1, -1) & hand.reshape(1, NH, -1)).sum(2) if K else np.zeros((0, NH))
    cov = inter / harea[None]                           # fraction of hand ROI r covered by component k
    iou = inter / ((area[:, None] + harea[None]) - inter + 1e-9)
    covered = [int(r) for r in range(NH) if K and cov[:, r].max() >= 0.2]
    union_cov = float((S.any(0) & hall).sum() / hall.sum()) if K else 0.0
    best_iou = [float(iou[:, r].max()) if K else 0.0 for r in range(NH)]
    comps = []
    allfp = S.any(0)
    for k in range(K):
        ring = binary_dilation(S[k], iterations=6) & ~binary_dilation(S[k], iterations=2) & ~allfp
        con = float(mean[S[k]].mean() / max(mean[ring].mean(), 1e-6)) if ring.any() else 0.0
        c = cid[(n, k)]
        comps.append(dict(k=k, area=int(area[k]), covers=[int(r) for r in range(NH) if cov[k, r] >= 0.2],
                          overlaps={int(r): round(float(cov[k, r]), 2) for r in range(NH) if inter[k, r] > 0},
                          frac_in_hand=round(float((S[k] & hall).sum() / max(area[k], 1)), 3), ring_contrast=round(con, 3),
                          raw_events=int(nev[c]), raw_peak_z=round(float(peakz[c]), 2)))
    span2 = [c['k'] for c in comps if len(c['covers']) >= 2]
    extra = [c['k'] for c in comps if not c['covers']]
    res[n] = dict(path=d['path'], K=K, hand_covered=covered, n_hand_covered=len(covered), hand_pixel_cover=round(union_cov, 3),
                  median_best_iou=round(float(np.median(best_iou)), 3), best_iou=[round(x, 3) for x in best_iou],
                  span_two_cells=span2, extra=extra, n_extra=len(extra),
                  extra_touching_hand=[k for k in extra if comps[k]['frac_in_hand'] > 0],
                  spiking17_found=[r for r in SPIKING17 if r in covered], n_spiking17_found=sum(r in covered for r in SPIKING17),
                  components=comps)
    print(n, 'K', K, 'covered', len(covered), covered, 'pix', round(union_cov, 3), 'medIoU', round(float(np.median(best_iou)), 3),
          'span2', span2, 'extra', len(extra), 'spiking17', res[n]['spiking17_found'], flush=True)
json.dump(dict(trace=a.trace, mean=a.mean, zthr=a.zthr, spiking17=SPIKING17, sets=res), open(a.out + '/eval.json', 'w'), indent=1)

# ---- overlays: one panel per set (hand ROIs yellow dashed; matched components cyan, extra components magenta; numbers = index)
vmax = np.percentile(mean, 99.5); vmin = np.percentile(mean, 1)
fig, axs = plt.subplots(len(sets), 1, figsize=(14, 3.6 * len(sets)), dpi=130, squeeze=False)
for ax, (n, d) in zip(axs[:, 0], sets.items()):
    ax.imshow(mean, cmap='gray', vmin=vmin, vmax=vmax); ax.axis('off')
    for r, hm in enumerate(hand):
        ax.contour(hm, [0.5], colors=['#F2C200'], linewidths=0.9, linestyles='--')
        cy, cx = center_of_mass(hm); ax.text(cx, cy, str(r), color='#F2C200', fontsize=7, ha='center', va='center')
    rr = res[n]
    for c in rr['components']:
        col = '#FF3EC8' if c['k'] in rr['extra'] else '#38E1FF'
        ax.contour(d['S'][c['k']], [0.5], colors=[col], linewidths=1.0)
        ys, xs = np.nonzero(d['S'][c['k']]); ax.text(xs.max() + 1, ys.min(), str(c['k']), color=col, fontsize=6)
    ax.set_title(f"{n}: {rr['K']} components | hand ROIs covered {rr['n_hand_covered']}/19 | pixel cover {rr['hand_pixel_cover']:.2f} | "
                 f"median best IoU {rr['median_best_iou']:.2f} | extra {rr['n_extra']} | spiking-17 found {rr['n_spiking17_found']}/8   "
                 "(yellow dashed = hand ROIs, cyan = covers a hand ROI, magenta = extra)", fontsize=8)
if a.title: fig.suptitle(a.title, fontsize=10)
fig.tight_layout(); fig.savefig(a.out + '/overlay.png'); plt.close(fig)

# ---- crops of every component (mean image | raw spike-band ETA), extra ones flagged
for n, d in sets.items():
    rr = res[n]; K = rr['K']
    if not K: continue
    nc = min(K, 12); nr = int(np.ceil(K / nc)) * 2
    fig, axs = plt.subplots(nr, nc, figsize=(1.6 * nc, 1.7 * nr), dpi=110, squeeze=False)
    for ax in axs.ravel(): ax.axis('off')
    for k in range(K):
        c = cid[(n, k)]; cy, cx = center_of_mass(d['S'][k]); y0 = int(np.clip(cy - 28, 0, H - 56)); x0 = int(np.clip(cx - 28, 0, W - 56))
        sl = (slice(y0, y0 + 56), slice(x0, x0 + 56)); row = (k // nc) * 2; col = k % nc
        e = eta_sum[c] / max(eta_n[c], 1); es = e[sl]
        for i, (img, kw) in enumerate([(mean[sl], dict(cmap='gray', vmin=vmin, vmax=vmax)),
                                       (es, dict(cmap='magma', vmin=0, vmax=max(np.percentile(es, 99.5), 1e-6)))]):
            ax = axs[row + i, col]; ax.imshow(img, **kw)
            ax.contour(d['S'][k][sl], [0.5], colors=['#FF3EC8' if k in rr['extra'] else '#38E1FF'], linewidths=0.8)
            for hm in hand:
                if hm[sl].any(): ax.contour(hm[sl], [0.5], colors=['#F2C200'], linewidths=0.6, linestyles='--')
        cc = rr['components'][k]
        axs[row, col].set_title(f"{k}{' EXTRA' if k in rr['extra'] else ''} c{cc['ring_contrast']:.2f}", fontsize=6)
        axs[row + 1, col].set_title(f"ev {cc['raw_events']} zmax {cc['raw_peak_z']:.1f}", fontsize=6)
    fig.suptitle(f'{n}: top = mean image, bottom = raw spike-band event-triggered average (c = ring contrast, ev = raw events z>{a.zthr})', fontsize=8)
    fig.tight_layout(); fig.savefig(a.out + f'/crops_{n}.png'); plt.close(fig)
print('DONE', flush=True)

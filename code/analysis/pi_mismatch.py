"""2026-12-02 PI questions 1, 3, 4 (Shy email 2026-11-27): temporal vs spatial branch, the mismatch the fusion corrects,
and prediction error (statistics: vs truth; engineering/neuro: vs current measurement = innovation).

Per processed frame t (run12 held-out acq 00017), in ADU:
  y   = measured frame t                         (the current measurement)
  T   = temporal branch (frames t-4..t+4 without t)  -> temporal estimate of frame t
  S   = spatial branch read out as an image: least-squares linear readout of its 32 features (fitted on 300 frames
        against y; unbiased because the branch is blind to the 9x9 square around each pixel)
  D   = S - T        mismatch between the two branch estimates
  C   = fusion contribution  (output = T + C)
  nu  = y - T        innovation in the engineering sense (measurement minus prediction); only usable in training
  nuL = ring-mean of nu over 5..10 px (the part of the innovation a pixel's blind neighbourhood can see)
Noise2Self identity used for 'statistical' error without ground truth: if noise n_t(p) is independent of an estimate f(p)
(true for T, S, output: none of them sees pixel p of frame t), E[(y-f)^2] = E[(x-f)^2] + sigma^2(p).
"""
import json, numpy as np, torch, torch.nn.functional as Fnn
from scipy.ndimage import median_filter, binary_dilation
from scipy.signal import welch
from pi_common import O, dev, MAIN, load_data, build, padded_norm, windows, decompose, centroid, ring_kernel, plt_setup

plt = plt_setup()
rng = np.random.default_rng(0)
m17, hand, ev = load_data(); Tn, H0, W0 = m17.shape; NR = hand.shape[0]
union = hand.any(0)
bgm = ~binary_dilation(union, iterations=6); bgm[:12] = bgm[-12:] = False; bgm[:, :12] = bgm[:, -12:] = False
roi_id = np.full((H0, W0), -1); [roi_id.__setitem__(hand[r] & (roi_id < 0), r) for r in range(NR)]
upix = np.nonzero(union); bgall = np.nonzero(bgm); sel = rng.choice(len(bgall[0]), 3000, replace=False); bpix = (bgall[0][sel], bgall[1][sel])

# ---------------- raw ROI traces, noise, events, plateau search (no model) ----------------
roi_raw = np.stack([m17[:, hand[r]].mean(1) for r in range(NR)], 1)                    # (Tn, NR)
evset = [set(e) for e in ev]
near = np.zeros(Tn, bool)
for es in ev:
    for e in es: near[max(0, e - 25):e + 26] = True
def mad_sigma(x): return float(np.median(np.abs(np.diff(x) - np.median(np.diff(x)))) * 1.4826 / np.sqrt(2))
sig_roi = np.array([mad_sigma(roi_raw[~near, r]) for r in range(NR)])
base = np.stack([median_filter(roi_raw[:, r], 201, mode='nearest') for r in range(NR)], 1)
plateau = None
for thr in (2.0, 1.5, 1.0):
    best = None
    for r in range(NR):
        z = (median_filter(roi_raw[:, r], 7, mode='nearest') - base[:, r]) / sig_roi[r]
        on = z > thr; t = 0
        while t < Tn:
            if on[t]:
                s = t
                while t < Tn and on[t]: t += 1
                if 60 < s and t < Tn - 60 and (best is None or t - s > best[2] - best[1]): best = (r, s, t, float(z[s:t].mean()))
            t += 1
    if best is not None and best[2] - best[1] >= 8:
        plateau = dict(roi=best[0], start=best[1], end=best[2], mean_z=best[3], thr=thr); break
if plateau is None:   # fallback: highest 15-frame mean of the median-filtered z anywhere
    bz = -1e9
    for r in range(NR):
        z = (median_filter(roi_raw[:, r], 7, mode='nearest') - base[:, r]) / sig_roi[r]
        zz = np.convolve(z, np.ones(15) / 15, 'same'); zz[:60] = zz[-60:] = -1e9; t = int(zz.argmax())
        if zz[t] > bz: bz = zz[t]; plateau = dict(roi=r, start=t - 7, end=t + 8, mean_z=float(zz[t]), thr=None)
print('plateau', plateau, flush=True)
r7 = roi_raw[:, 7]
dip1 = int(1652 + np.argmin(r7[1652:1655])); dip2 = 2910
pmid = (plateau['start'] + plateau['end']) // 2
CASES = [dict(name='spike', roi=7, t=580, lo=565, hi=596, marks=[580]),
         dict(name='inter-burst dip', roi=7, t=dip1, lo=1638, hi=1670, marks=[1651, dip1, 1655]),
         dict(name='plateau', roi=plateau['roi'], t=pmid, lo=plateau['start'] - 15, hi=plateau['end'] + 15,
              marks=[plateau['start'], plateau['end'] - 1])]
EXTRA = dict(name='inter-burst dip (2nd example)', roi=7, t=dip2, lo=2896, hi=2926, marks=[2909, dip2, 2911])

# ---------------- per-pixel noise variance (2nd difference on quiet frames) ----------------
def noise_var(idx):
    X = m17[:, idx[0], idx[1]]                                         # (Tn, npix)
    d = X[1:-1] - 0.5 * (X[:-2] + X[2:]); q = ~near[1:-1]
    dq = d[q]; mad = np.median(np.abs(dq - np.median(dq, 0)), 0) * 1.4826
    return mad ** 2 / 1.5
var_u = noise_var(upix); var_b = noise_var(bpix)

# ---------------- frames to process ----------------
k = 4
FR = set(range(1300, 2324))                                            # contiguous 1024 frames (temporal PSD), incl. 1651 burst
for c in CASES + [EXTRA]: FR |= set(range(c['lo'] - 5, c['hi'] + 6))
quiet_all = [t for t in range(2 * k + 1, Tn - k - 1) if not near[t]]
FR |= set(rng.choice(quiet_all, 300, replace=False).tolist())
FR = sorted(t for t in FR if 2 * k <= t < Tn - k)
KEYF = sorted({c['t'] for c in CASES} | {580, 1651, 1655, dip1, 2911, dip2, 1640})

def run_model(exp, ck, frames, tag, store_full=True):
    m, info = build(exp, ck); P, py, px = padded_norm(m17, info); kk = info['k']; mu, sd = info['mean'], info['std']
    cs = lambda a: a[..., py:py + H0, px:px + W0]
    # equivalence check: T + C == model(window)
    W = windows(P, frames[:2], info); y, Tm, Fm, C = decompose(m, W, kk)
    with torch.no_grad(): full = m(W)
    eq = float((full - (Tm + C)).abs().max()); print(tag, 'T+C vs forward max|diff|', eq, flush=True); assert eq < 1e-3
    # ---- phase 1: linear readout S = w.F + b fitted on 300 frames (blind => unbiased) ----
    fit_t = sorted(rng.choice(frames, min(300, len(frames)), replace=False).tolist()); XtX = 0; Xty = 0
    for i in range(0, len(fit_t), 8):
        W = windows(P, fit_t[i:i + 8], info); y, Tm, Fm, C = decompose(m, W, kk)
        Fc = cs(Fm).permute(0, 2, 3, 1).reshape(-1, Fm.shape[1]); yc = cs(y).reshape(-1)
        s = torch.randint(0, Fc.shape[0], (40000,), device=Fc.device)
        X = torch.cat([Fc[s], torch.ones(len(s), 1, device=Fc.device)], 1).double(); XtX = XtX + X.T @ X; Xty = Xty + X.T @ yc[s].double()
    wS = torch.linalg.solve(XtX + 1e-6 * torch.eye(XtX.shape[0], device=XtX.device, dtype=XtX.dtype), Xty).float()
    KR, rr = ring_kernel(info['bs_radius'], info['bs_radius'] + 5)
    res = dict(frames=np.array(frames), roi={}, u={}, b={}, full={}, crops={})
    for key in ('y', 'T', 'S', 'C', 'O', 'nuL', 'yL'):
        res['roi'][key] = np.zeros((len(frames), NR), np.float32)
        res['u'][key] = np.zeros((len(frames), len(upix[0])), np.float32); res['b'][key] = np.zeros((len(frames), len(bpix[0])), np.float32)
    for i in range(0, len(frames), 8):
        ts = frames[i:i + 8]; W = windows(P, ts, info); y, Tm, Fm, C = decompose(m, W, kk)
        S = (Fm.permute(0, 2, 3, 1) @ wS[:-1] + wS[-1])[:, None]
        nuL = Fnn.conv2d(y - Tm, KR, padding=rr); yL = Fnn.conv2d(y, KR, padding=rr)
        maps = dict(y=y * sd + mu, T=Tm * sd + mu, S=S * sd + mu, C=C * sd, O=(Tm + C) * sd + mu, nuL=nuL * sd, yL=yL * sd + mu)
        for key, a in maps.items():
            a = cs(a)[:, 0].cpu().numpy()
            res['u'][key][i:i + len(ts)] = a[:, upix[0], upix[1]]; res['b'][key][i:i + len(ts)] = a[:, bpix[0], bpix[1]]
            res['roi'][key][i:i + len(ts)] = np.stack([a[:, hand[r]].mean(1) for r in range(NR)], 1)
            if store_full:
                for j, t in enumerate(ts):
                    if t in KEYF: res['full'].setdefault(t, {})[key] = a[j]
        if i % 200 == 0: print(tag, i, '/', len(frames), flush=True)
    res['wS'] = wS.cpu().numpy(); res['info'] = info
    # ---- blind-spot proof + effective kernels at ROI-7 centre (spike 1651, quiet 1640) ----
    cy, cx = centroid(hand[7]); res['kern'] = {}
    for t in (1651, 1640):
        W = windows(P, [t], info).clone().requires_grad_(True)
        o = m(W); o[0, 0, cy + py, cx + px].backward()
        res['kern'][t] = cs(W.grad[0]).cpu().numpy()                       # (2k+1, H0, W0): weight of every input pixel
    W = windows(P, [1651], info)
    with torch.no_grad():
        o0 = m(W); W2 = W.clone(); W2[0, kk, cy + py, cx + px] += 10.0; o1 = m(W2)
    res['perturb'] = cs((o1 - o0)[0, 0]).cpu().numpy() * sd; res['perturb_amount'] = 10.0 * sd
    del m; torch.cuda.empty_cache() if dev == 'cuda' else None
    return res

main = run_model(*MAIN, FR, 'main')
cfr = sorted(set(t for c in CASES + [EXTRA] for t in range(c['lo'] - 5, c['hi'] + 6) if 2 * k <= t < Tn - k) |
             set(rng.choice(quiet_all, 200, replace=False).tolist()))
try:
    caus = run_model('run12/variants/past_only/tiny_B_hand_20261101', 'model_2.pth', cfr, 'causal', store_full=False)
except Exception as e:
    print('causal failed', type(e).__name__, e, flush=True); caus = None

# ---------------- statistics ----------------
def lin(xv, yv):
    xv = np.asarray(xv, np.float64).ravel(); yv = np.asarray(yv, np.float64).ravel()
    sl = float((xv * yv).sum() / ((xv * xv).sum() + 1e-12)); r = float(np.corrcoef(xv, yv)[0, 1])
    return dict(slope_through_0=round(sl, 4), r=round(r, 4), r2=round(r * r, 4), n=int(xv.size))
def classes(res):
    fr = res['frames']; fi = {t: i for i, t in enumerate(fr)}
    uroi = roi_id[upix]
    ev_mask = np.zeros((len(fr), len(upix[0])), bool); dip_mask = np.zeros_like(ev_mask); pl_mask = np.zeros_like(ev_mask)
    for r in range(NR):
        for e in ev[r]:
            for t in (e,):
                if t in fi: ev_mask[fi[t], uroi == r] = True
    for t in (dip1, dip2):
        if t in fi: dip_mask[fi[t], uroi == 7] = True
    for t in range(plateau['start'], plateau['end']):
        if t in fi: pl_mask[fi[t], uroi == plateau['roi']] = True
    quiet_f = np.array([not near[t] for t in fr]); q_mask = np.zeros_like(ev_mask); q_mask[quiet_f] = True
    return dict(roi_spike=ev_mask, roi_dip=dip_mask, roi_plateau=pl_mask, roi_quiet=q_mask), quiet_f
def stats(res, tag):
    out = {}; cl, quiet_f = classes(res); u, b = res['u'], res['b']
    D_u = u['S'] - u['T']; nu_u = u['y'] - u['T']; D_b = b['S'] - b['T']; nu_b = b['y'] - b['T']
    out['fusion_vs_mismatch'] = {'roi_all': lin(D_u, u['C']), 'background_all': lin(D_b, b['C'])}
    for nm, mk in cl.items(): out['fusion_vs_mismatch'][nm] = lin(D_u[mk], u['C'][mk]) if mk.sum() > 20 else None
    out['fusion_vs_innovation'] = {'roi_all': lin(nu_u, u['C']), 'background_all': lin(nu_b, b['C']),
                                   'roi_spike': lin(nu_u[cl['roi_spike']], u['C'][cl['roi_spike']]) if cl['roi_spike'].sum() > 20 else None}
    out['fusion_vs_ring_innovation'] = {'roi_all': lin(u['nuL'], u['C']), 'background_all': lin(b['nuL'], b['C'])}
    # Noise2Self decomposition: E[(y-f)^2] - sigma^2 = estimated MSE vs truth
    pe = {}
    for nm, mk in list(cl.items()) + [('background_quiet', None)]:
        if nm == 'background_quiet':
            M = np.zeros_like(b['y'], bool); M[quiet_f] = True; src, var = b, var_b
        else:
            M = mk; src, var = u, var_u
        if M.sum() < 20: pe[nm] = None; continue
        V = np.broadcast_to(var[None], M.shape)[M]; row = dict(n=int(M.sum()), noise_var=round(float(V.mean()), 1))
        for f in ('T', 'S', 'O', 'yL'):
            msr = float(((src['y'] - src[f])[M] ** 2).mean()); row[f] = dict(mean_sq_residual=round(msr, 1), est_mse_vs_truth=round(msr - row['noise_var'], 1))
        pe[nm] = row
    out['prediction_error'] = pe
    # residual whiteness: correlation of the training residual y-O with the output O (quiet ROI pixels)
    M = cl['roi_quiet']; out['corr_residual_vs_output_roi_quiet'] = round(float(np.corrcoef((u['y'] - u['O'])[M], u['O'][M])[0, 1]), 4)
    return out
ST = dict(plateau=plateau, cases=CASES, dip_frames=[dip1, dip2], sigma_roi_adu=sig_roi.round(2).tolist(), n_frames=len(FR),
          readout_weights_main=main['wS'].round(4).tolist(), main=stats(main, 'main'))
if caus is not None: ST['causal'] = stats(caus, 'causal')
# temporal PSD on the contiguous block, ROI 7 and the ROIs that fire
blk = np.array([i for i, t in enumerate(main['frames']) if 1300 <= t < 2324])
psd = {}
for key in ('y', 'T', 'S', 'O', 'C'):
    f, p = welch(main['roi'][key][blk, 7] - main['roi'][key][blk, 7].mean(), fs=1.0, nperseg=256); psd[key] = p
psd['f'] = f
def hf_ratio(key): sel_ = f > 0.15; return float(psd[key][sel_].sum() / psd['y'][sel_].sum())
ST['temporal_psd_roi7_hf_power_vs_raw_(f>0.15_cyc_per_frame)'] = {k_: round(hf_ratio(k_), 4) for k_ in ('T', 'S', 'O', 'C')}
# spatial radial PSD on key frames (content region, centre crop 176x464)
def rpsd(a):
    a = a[2:-2, 2:-2] - a[2:-2, 2:-2].mean(); Fm = np.abs(np.fft.fftshift(np.fft.fft2(a))) ** 2
    hh, ww = Fm.shape; yy, xx = np.mgrid[:hh, :ww]; rr = np.hypot((yy - hh // 2) / hh, (xx - ww // 2) / ww)
    bins = np.linspace(0, 0.5, 26); idx = np.digitize(rr.ravel(), bins)
    return bins, np.array([Fm.ravel()[idx == i].mean() if (idx == i).any() else np.nan for i in range(1, len(bins))])
sp = {key: rpsd(main['full'][1640][key])[1] for key in ('y', 'T', 'S', 'O')}; sbins = rpsd(main['full'][1640]['y'])[0]
ST['spatial_psd_quiet1640_hf_power_vs_raw_(f>0.2_cyc_per_px)'] = {k_: round(float(np.nansum(sp[k_][sbins[1:] > 0.2]) / np.nansum(sp['y'][sbins[1:] > 0.2])), 4) for k_ in ('T', 'S', 'O')}
# blind spot on real data
cy, cx = centroid(hand[7]); pmap = main['perturb']; yy, xx = np.mgrid[:H0, :W0]; cheb = np.maximum(np.abs(yy - cy), np.abs(xx - cx))
ST['blindspot'] = dict(perturb_adu=round(main['perturb_amount'], 1), change_at_pixel=float(abs(pmap[cy, cx])),
                       max_change_inside_9x9=float(np.abs(pmap[cheb <= 4]).max()), max_change_outside=float(np.abs(pmap[cheb > 4]).max()))
KK = main['kern']
ST['kernel_frame_sums'] = {str(t): [round(float(g.sum()), 4) for g in KK[t]] for t in KK}
ST['kernel_centre_frame_mass_by_chebyshev_radius'] = {}
for t in KK:
    g = np.abs(KK[t][4]); tot = g.sum() + 1e-12
    ST['kernel_centre_frame_mass_by_chebyshev_radius'][str(t)] = {str(r): round(float(g[cheb <= r].sum() / tot), 4) for r in (4, 6, 8, 10, 15, 20, 30, 45, 70)}
json.dump(ST, open(O + 'mismatch.json', 'w'), indent=1, default=lambda o: o.tolist() if hasattr(o, 'tolist') else str(o))
np.savez_compressed(O + 'mismatch_traces.npz', frames=main['frames'], **{f'roi_{k_}': v for k_, v in main['roi'].items()},
                    roi_raw_all=roi_raw, **({f'causal_roi_{k_}': v for k_, v in caus['roi'].items()} if caus else {}),
                    causal_frames=caus['frames'] if caus else np.zeros(0))
print(json.dumps(ST, indent=1, default=str)[:6000], flush=True)

# ---------------- archive/code/figures_old ----------------
C_Y, C_T, C_S, C_O, C_C, C_D = '#9a9a9a', '#2171b5', '#1b9e77', '#111111', '#7b3294', '#e6550d'
def trace_fig(res, fname, title):
    fig, axs = plt.subplots(2, 3, figsize=(16, 6.4), gridspec_kw=dict(height_ratios=[1.5, 1]), sharex='col')
    fr = res['frames']; fi = {t: i for i, t in enumerate(fr)}
    for j, c in enumerate(CASES):
        ts = [t for t in range(c['lo'], c['hi']) if t in fi]; ii = [fi[t] for t in ts]; r = c['roi']; R_ = res['roi']
        a = axs[0, j]
        a.plot(ts, R_['y'][ii, r], color=C_Y, lw=1.2, marker='.', ms=4, label='measured frame y(t)')
        a.plot(ts, R_['T'][ii, r], color=C_T, lw=2, label='temporal branch T (frames t±1..4, not t)')
        a.plot(ts, R_['S'][ii, r], color=C_S, lw=1.6, ls='--', label='spatial branch S (frame t, blind 9x9)')
        a.plot(ts, R_['O'][ii, r], color=C_O, lw=2, label='output = T + C')
        for t in c['marks']: a.axvline(t, color='#f0b400', lw=0.8, ls=':')
        a.set_title(f"{c['name']} · ROI {r} · frame {c['t']}", loc='left', fontsize=11)
        if j == 0: a.set_ylabel('ROI mean (ADU)')
        b_ = axs[1, j]
        b_.axhline(0, color='k', lw=0.5)
        b_.plot(ts, R_['y'][ii, r] - R_['T'][ii, r], color=C_Y, lw=1, label='innovation y − T (needs y: training only)')
        b_.plot(ts, R_['S'][ii, r] - R_['T'][ii, r], color=C_D, lw=1.8, ls='--', label='mismatch S − T (inference)')
        b_.plot(ts, R_['C'][ii, r], color=C_C, lw=2, label='fusion correction C')
        for t in c['marks']: b_.axvline(t, color='#f0b400', lw=0.8, ls=':')
        b_.set_xlabel('frame'); j == 0 and b_.set_ylabel('ADU')
    axs[0, 0].legend(frameon=False, fontsize=8.5, loc='upper left'); axs[1, 0].legend(frameon=False, fontsize=8.5, loc='upper left')
    fig.suptitle(title, x=0.01, ha='left', fontsize=12); fig.tight_layout(); fig.savefig(O + fname, dpi=160, bbox_inches='tight'); plt.close(fig)
trace_fig(main, 'pi_cases_traces.png', 'Temporal branch vs spatial branch vs fusion at three representative events (held-out acq 00017, model hand19 stage B)')
if caus is not None: trace_fig(caus, 'pi_cases_traces_causal.png', 'Same, CAUSAL model (temporal branch sees only frames t−8..t−1: a true predictor)')
# maps at the key frame of each case
fig, axs = plt.subplots(3, 6, figsize=(16, 8.4))
for i, c in enumerate(CASES):
    t = c['t']; Fm = main['full'].get(t)
    if Fm is None: continue
    r0c, c0c = centroid(hand[c['roi']]); s = 28; sl = (slice(max(0, r0c - s), r0c + s), slice(max(0, c0c - s), c0c + s))
    lo, hi = np.percentile(Fm['O'][sl], 1), np.percentile(Fm['O'][sl], 99.7)
    D_ = Fm['S'] - Fm['T']; vm = np.abs(np.concatenate([D_[sl].ravel(), Fm['C'][sl].ravel(), (Fm['y'] - Fm['T'])[sl].ravel() * 0.35])).max()
    panels = [('measured y(t)', Fm['y'], 'gray', lo, hi), ('temporal T', Fm['T'], 'gray', lo, hi), ('spatial S', Fm['S'], 'gray', lo, hi),
              ('mismatch S − T', D_, 'RdBu_r', -vm, vm), ('fusion correction C', Fm['C'], 'RdBu_r', -vm, vm), ('output T + C', Fm['O'], 'gray', lo, hi)]
    for j, (lab, im, cm, a0, a1) in enumerate(panels):
        ax = axs[i, j]; ax.imshow(im[sl], cmap=cm, vmin=a0, vmax=a1); ax.contour(hand[c['roi']][sl], [0.5], colors='#f0b400', linewidths=0.8, linestyles='--')
        ax.set_xticks([]); ax.set_yticks([])
        if i == 0: ax.set_title(lab, fontsize=11)
    axs[i, 0].set_ylabel(f"{c['name']}\nframe {t}", fontsize=11)
fig.tight_layout(); fig.savefig(O + 'pi_cases_maps.png', dpi=150, bbox_inches='tight'); plt.close(fig)
# transfer curve
cl, quiet_f = classes(main); u, b = main['u'], main['b']
fig, axs = plt.subplots(1, 2, figsize=(13, 4.8))
for ax, (xk, xl) in zip(axs, (('D', 'mismatch S − T (ADU)'), ('nu', 'innovation y − T (ADU)'))):
    for nm, mk, src, col in (('ROI pixels, quiet frames', cl['roi_quiet'], u, '#6baed6'), ('ROI pixels, spike frames', cl['roi_spike'], u, '#c51b7d'),
                             ('background pixels', np.ones_like(b['y'], bool), b, '#999999')):
        xv = (src['S'] - src['T'])[mk] if xk == 'D' else (src['y'] - src['T'])[mk]; yv = src['C'][mk]
        if xv.size < 50: continue
        qs = np.quantile(xv, np.linspace(0.01, 0.99, 31)); idx = np.digitize(xv, qs)
        xm = [xv[idx == i].mean() for i in range(1, len(qs)) if (idx == i).sum() > 5]; ym = [yv[idx == i].mean() for i in range(1, len(qs)) if (idx == i).sum() > 5]
        L = lin(xv, yv); ax.plot(xm, ym, 'o-', color=col, ms=3.5, label=f"{nm}: slope {L['slope_through_0']:.2f}, r {L['r']:.2f}")
    ax.axhline(0, color='k', lw=0.5); ax.axvline(0, color='k', lw=0.5); lim = ax.get_xlim(); ax.plot(lim, lim, ':', color='k', lw=0.8, label='slope 1 (full correction)')
    ax.set_xlabel(xl); ax.set_ylabel('fusion correction C (ADU)'); ax.legend(frameon=False, fontsize=8.5)
axs[0].set_title('Inference: correction vs branch mismatch (binned means)', loc='left'); axs[1].set_title('Training view: correction vs innovation (binned means)', loc='left')
fig.tight_layout(); fig.savefig(O + 'pi_transfer.png', dpi=160, bbox_inches='tight'); plt.close(fig)
# PSDs
fig, axs = plt.subplots(1, 2, figsize=(13, 4.4))
for key, col, lab in (('y', C_Y, 'measured y'), ('T', C_T, 'temporal T'), ('S', C_S, 'spatial S'), ('O', C_O, 'output'), ('C', C_C, 'correction C')):
    axs[0].semilogy(psd['f'], psd[key], color=col, lw=1.8, label=lab)
axs[0].set_xlabel('temporal frequency (cycles / frame)'); axs[0].set_ylabel('power'); axs[0].set_title('ROI 7 trace, frames 1300–2323: temporal spectrum', loc='left'); axs[0].legend(frameon=False, fontsize=9)
for key, col, lab in (('y', C_Y, 'measured y'), ('T', C_T, 'temporal T'), ('S', C_S, 'spatial S'), ('O', C_O, 'output')):
    axs[1].semilogy(0.5 * (sbins[1:] + sbins[:-1]), sp[key], color=col, lw=1.8, label=lab)
axs[1].set_xlabel('spatial frequency (cycles / pixel)'); axs[1].set_title('quiet frame 1640: spatial spectrum (radial)', loc='left'); axs[1].legend(frameon=False, fontsize=9)
fig.tight_layout(); fig.savefig(O + 'pi_psd.png', dpi=160, bbox_inches='tight'); plt.close(fig)
# prediction error decomposition
pe = ST['main']['prediction_error']; names = [n for n in ('background_quiet', 'roi_quiet', 'roi_spike', 'roi_dip', 'roi_plateau') if pe.get(n)]
fig, ax = plt.subplots(figsize=(12, 4.6)); wbar = 0.2
for j, (f, col, lab) in enumerate((('T', C_T, 'temporal T'), ('S', C_S, 'spatial S'), ('yL', '#bcbddc', 'plain ring average of y (5–10 px)'), ('O', C_O, 'DenCell output'))):
    v = [max(pe[n][f]['est_mse_vs_truth'], 1) for n in names]; ax.bar(np.arange(len(names)) + (j - 1.5) * wbar, v, wbar, color=col, label=lab)
ax.set_yscale('log'); ax.set_xticks(range(len(names))); ax.set_xticklabels([f"{n.replace('_', ' ')}\n(noise σ² {pe[n]['noise_var']:.0f})" for n in names])
ax.set_ylabel('estimated error vs truth  E[(y−f)²] − σ²  (ADU², log)'); ax.legend(frameon=False, fontsize=9)
ax.set_title('Statistical prediction error, estimated without ground truth (Noise2Self identity; lower is better)', loc='left')
fig.tight_layout(); fig.savefig(O + 'pi_prederr.png', dpi=160, bbox_inches='tight'); plt.close(fig)
# blind spot + effective kernel
s = 40; y0_, x0_ = max(0, cy - s), max(0, cx - s); sl = (slice(y0_, cy + s), slice(x0_, cx + s)); mk_ = (cx - x0_, cy - y0_)
fig, axs = plt.subplots(1, 4, figsize=(17, 4.4), gridspec_kw=dict(width_ratios=[1, 1, 1, 1.3]))
vm = np.abs(pmap[sl]).max(); axs[0].imshow(pmap[sl], cmap='RdBu_r', vmin=-vm, vmax=vm); axs[0].plot(*mk_, 'k+', ms=9)
axs[0].set_title(f'+{main["perturb_amount"]:.0f} ADU at one pixel of frame t:\nchange of the output (0 at that pixel and its 9x9)', fontsize=10)
for ax, t in zip(axs[1:3], (1651, 1640)):
    g = KK[t][4][sl]; vm = np.abs(g).max() * 0.6; ax.imshow(g, cmap='PiYG', vmin=-vm, vmax=vm); ax.plot(*mk_, 'k+', ms=9)
    ax.contour(hand[7][sl], [0.5], colors='k', linewidths=0.6, linestyles='--'); ax.set_title(f'what output(+) uses from frame t itself\nframe {t} ({"spike" if t == 1651 else "quiet"})', fontsize=10)
for ax in axs[:3]: ax.set_xticks([]); ax.set_yticks([])
for t, col in ((1651, '#c51b7d'), (1640, '#6baed6')):
    axs[3].bar(np.arange(-4, 5) + (0.2 if t == 1640 else -0.2), [g.sum() for g in KK[t]], 0.4, color=col, label=f'frame {t}')
axs[3].axhline(0, color='k', lw=0.5); axs[3].set_xticks(range(-4, 5)); axs[3].set_xlabel('input frame offset (0 = frame t, seen only through the blind spot)')
axs[3].set_title('total weight per input frame', fontsize=10); axs[3].legend(frameon=False, fontsize=9)
fig.tight_layout(); fig.savefig(O + 'pi_blindspot.png', dpi=150, bbox_inches='tight'); plt.close(fig)
print('MISMATCH_DONE', flush=True)

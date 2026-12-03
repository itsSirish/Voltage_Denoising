"""2026-12-02 PI question 2: are the spatial branch's 3x3 filters degenerate moving averages, and is 3x3 enough?
Spatial branch = LaineBlindSpot: ONE stack (shared by 4 rotations) of 5 causal 3x3 convs, dilations 1,2,4,8,16, 48 channels
(layer 1: 48 filters on the raw frame), then 1x1 mixing 192 -> 64 -> 32 features, then the 1x1 fusion.
Tests:
 (a) shape statistics: DC fraction (box filter = 1), SVD rank, clusters, bias spread; trained vs untrained init vs stage A2;
 (b) FUNCTIONAL replacement with no retraining: every layer-1 kernel -> its box (mean) version; rank-1/2/3; DC removed;
     ALL layers -> box; plus single-channel knockouts of layer 1.  If the output barely moves, the shapes do not matter;
 (c) effective receptive field of the whole branch (gradient), its radial mass and spatial frequency response.
"""
import json, copy, numpy as np, torch
from pi_common import O, dev, MAIN, load_data, build, padded_norm, windows, decompose, centroid, plt_setup

plt = plt_setup()
m17, hand, ev = load_data(); Tn, H0, W0 = m17.shape; NR = hand.shape[0]; union = hand.any(0)
MODELS = [('init (untrained)', MAIN[0], None), ('stage A2 (before B)', 'run12/hand_masks/tiny_A2_20261101', 'model_best.pth'),
          ('stage B hand19 (meeting model)', *MAIN), ('stage B NMF co-firing', 'run12/nmf_masks/tiny_B_cofiring_20261101', 'model_2.pth'),
          ('stage B all-data best', 'run12/nmf_masks/tiny_B_20261123', 'model_5.pth')]

def conv_layers(m): return [m.spatial_bs.up.net[2 * i].conv for i in range(len(m.spatial_bs.up.net) // 2)]
def shape_stats(W):
    """W: (n, 9) kernels as rows."""
    n2 = (W ** 2).sum(1) + 1e-12; dc = (W.sum(1) ** 2) / (9 * n2)
    sv = np.linalg.svd(W, compute_uv=False); e = sv ** 2 / (sv ** 2).sum(); pr = float(1 / (e ** 2).sum())
    return dc, e, pr
SH = {}; KER = {}
for lab, exp, ck in MODELS:
    try:
        torch.manual_seed(0); m, info = build(exp, ck, load=ck is not None)
    except Exception as ex:
        print('skip', lab, ex, flush=True); continue
    L = conv_layers(m); W1 = L[0].weight.detach().cpu().numpy()[:, 0].reshape(-1, 9); b1 = L[0].bias.detach().cpu().numpy()
    dc, e, pr = shape_stats(W1); Wn = W1 / np.linalg.norm(W1, axis=1, keepdims=True); cos = Wn @ Wn.T
    # greedy clusters at |cos| > 0.95 (sign-insensitive shape) and > 0.95 same sign
    def nclust(M):
        left = set(range(len(M))); c = 0
        while left:
            i = left.pop(); left -= {j for j in left if M[i, j] > 0.95}; c += 1
        return c
    deep = []
    for li, conv in enumerate(L[1:], 2):
        Wd = conv.weight.detach().cpu().numpy().reshape(-1, 9); dcd, ed, prd = shape_stats(Wd)
        deep.append(dict(layer=li, dilation=int(conv.dilation[0]), dc_frac_median=round(float(np.median(dcd)), 3),
                         frac_kernels_dc_gt_0p8=round(float((dcd > 0.8).mean()), 3), svd_energy_top3=[round(float(v), 3) for v in ed[:3]], participation_ratio=round(prd, 2)))
    SH[lab] = dict(n_filters_layer1=int(W1.shape[0]), dc_frac_layer1_median=round(float(np.median(dc)), 3), dc_frac_layer1=[round(float(v), 3) for v in dc],
                   frac_layer1_dc_gt_0p8=round(float((dc > 0.8).mean()), 3), svd_energy_layer1=[round(float(v), 4) for v in e],
                   participation_ratio_layer1=round(pr, 2), n_shape_clusters_signed=nclust(cos), n_shape_clusters_unsigned=nclust(np.abs(cos)),
                   bias_layer1=[round(float(v), 4) for v in b1], kernel_sum_layer1=[round(float(v), 4) for v in W1.sum(1)], deep_layers=deep)
    KER[lab] = (W1, b1, cos, e, deep, [conv.weight.detach().cpu().numpy() for conv in L[1:]])
    print(lab, 'dc median', SH[lab]['dc_frac_layer1_median'], 'PR', SH[lab]['participation_ratio_layer1'], 'clusters', SH[lab]['n_shape_clusters_signed'], flush=True)

# ---------------- functional tests on the meeting model ----------------
m, info = build(*MAIN); P, py, px = padded_norm(m17, info); k = info['k']; sd = info['std']; mu = info['mean']
cs = lambda a: a[..., py:py + H0, px:px + W0]
r7 = m17[:, hand[7]].mean(1); dip1 = int(1652 + np.argmin(r7[1652:1655]))
PEAKS = [580, 1651, 1655, 2911]; BASE = {t: list(range(t - 11, t - 6)) for t in PEAKS}
near = np.zeros(Tn, bool)
for es in ev:
    for e_ in es: near[max(0, e_ - 25):e_ + 26] = True
rng = np.random.default_rng(1); quiet = sorted(rng.choice([t for t in range(20, Tn - 20) if not near[t]], 12, replace=False).tolist())
TF = sorted(set(PEAKS) | {dip1, 2910} | {t for v in BASE.values() for t in v} | set(quiet))
cache = {}
with torch.no_grad():
    for i in range(0, len(TF), 8):
        ts = TF[i:i + 8]; W = windows(P, ts, info); y, Tm, F, C = decompose(m, W, k)
        for j, t in enumerate(ts): cache[t] = (y[j:j + 1], Tm[j:j + 1], C[j:j + 1])
conv1 = conv_layers(m)[0]; Lall = conv_layers(m)
orig = [c.weight.detach().clone() for c in Lall]
def run_variant(frames, hook=None):
    out = {}
    h = m.spatial_bs.up.net[1].register_forward_hook(hook) if hook else None
    with torch.no_grad():
        for i in range(0, len(frames), 8):
            ts = frames[i:i + 8]; y = torch.cat([cache[t][0] for t in ts]); Tm = torch.cat([cache[t][1] for t in ts])
            C = m.spatial_fuse(torch.cat([Tm, m.spatial_bs(y)], 1))
            for j, t in enumerate(ts): out[t] = C[j:j + 1]
    if h: h.remove()
    return out
def metrics(Cv, frames):
    u = torch.from_numpy(union).to(dev); bgm = ~u
    num_u = num_b = den_u = den_b = 0.0
    for t in frames:
        c0 = cs(cache[t][2])[0, 0]; c1 = cs(Cv[t])[0, 0]
        num_u += float(((c1 - c0)[u] ** 2).sum()); den_u += float((c0[u] ** 2).sum())
        num_b += float(((c1 - c0)[bgm] ** 2).sum()); den_b += float((c0[bgm] ** 2).sum())
    res = dict(rel_change_correction_roi=round((num_u / den_u) ** 0.5, 4), rel_change_correction_bg=round((num_b / den_b) ** 0.5, 4))
    if all(t in Cv for t in PEAKS):
        h7 = torch.from_numpy(hand[7]).to(dev)
        def out_roi7(t, Cd): return float(cs(cache[t][1] + Cd[t])[0, 0][h7].mean())
        def amp(Cd): return np.array([out_roi7(t, Cd) - np.mean([out_roi7(b, Cd) for b in BASE[t]]) for t in PEAKS])
        a0 = amp({t: cache[t][2] for t in Cv}); a1 = amp(Cv)
        res['roi7_spike_height_vs_unmodified'] = [round(float(v), 3) for v in a1 / a0]; res['roi7_spike_height_mean'] = round(float(np.mean(a1 / a0)), 3)
    return res
def set_layer(i, Wnew):
    with torch.no_grad(): Lall[i].weight.copy_(Wnew)
def restore():
    with torch.no_grad():
        for c, w in zip(Lall, orig): c.weight.copy_(w)
def box(w):    # each 3x3 kernel -> its mean, same total gain
    return w.mean(dim=(-2, -1), keepdim=True).expand_as(w).clone()
def rank_r(w, r):
    sh = w.shape; M = w.reshape(sh[0], -1); U, S_, Vh = torch.linalg.svd(M, full_matrices=False)
    return (U[:, :r] * S_[:r]) @ Vh[:r] if r > 0 else torch.zeros_like(M)
FUN = {}
VAR = [('layer-1 filters -> box (moving average, same gain)', lambda: set_layer(0, box(orig[0]))),
       ('layer-1 filters -> rank 1', lambda: set_layer(0, rank_r(orig[0], 1).reshape(orig[0].shape))),
       ('layer-1 filters -> rank 2', lambda: set_layer(0, rank_r(orig[0], 2).reshape(orig[0].shape))),
       ('layer-1 filters -> rank 3', lambda: set_layer(0, rank_r(orig[0], 3).reshape(orig[0].shape))),
       ('layer-1 filters, DC removed (shape only)', lambda: set_layer(0, orig[0] - box(orig[0]))),
       ('ALL 5 layers -> box', lambda: [set_layer(i, box(orig[i])) for i in range(len(Lall))]),
       ('layers 2-5 -> box (layer 1 kept)', lambda: [set_layer(i, box(orig[i])) for i in range(1, len(Lall))])]
for name, fn in VAR:
    fn(); FUN[name] = metrics(run_variant(TF), TF); restore(); print(name, FUN[name], flush=True)
# random-init sanity: how big is a change that 'matters'? (zeroing the whole branch = rel change 1.0 by definition)
# single-channel knockouts (layer 1, all 4 rotations)
KO = []; nC = orig[0].shape[0]; KOF = sorted(set(PEAKS) | {dip1} | set(quiet[:6]) | {t for p_ in PEAKS for t in BASE[p_]})
for c in range(nC):
    def hook(mod, inp, out, c=c):
        out = out.clone(); out[:, c] = 0; return out
    r = metrics(run_variant(KOF, hook), KOF); r['channel'] = c; KO.append(r)
act = {}
def ahook(mod, inp, out): act.setdefault('a', []).append((out > 0).float().mean(dim=(0, 2, 3)).cpu())
h = m.spatial_bs.up.net[1].register_forward_hook(ahook); run_variant(quiet[:6] + PEAKS); h.remove()
frac_active = torch.stack(act['a']).mean(0).numpy()
# ---------------- effective receptive field of the spatial branch (gradient of C at ROI-7 centre wrt frame t) ----------------
cy, cx = centroid(hand[7]); RF = {}
for t in (1651, 1640):
    y = cache[t][0].clone().requires_grad_(True); Tm = cache[t][1]
    C = m.spatial_fuse(torch.cat([Tm, m.spatial_bs(y)], 1)); C[0, 0, cy + py, cx + px].backward()
    RF[t] = cs(y.grad)[0, 0].cpu().numpy()
yy, xx = np.mgrid[:H0, :W0]; cheb = np.maximum(np.abs(yy - cy), np.abs(xx - cx)); eu = np.hypot(yy - cy, xx - cx)
area7 = int(hand[7].sum()); r_eq = float(np.sqrt(area7 / np.pi))
rfst = {}
for t, g in RF.items():
    a = np.abs(g); tot = a.sum()
    cum = {str(r): round(float(a[eu <= r].sum() / tot), 4) for r in (5, 8, 10, 15, 20, 30, 45, 70)}
    r50 = float(np.interp(0.5, [a[eu <= r].sum() / tot for r in range(0, 80)], range(0, 80)))
    r90 = float(np.interp(0.9, [a[eu <= r].sum() / tot for r in range(0, 80)], range(0, 80)))
    rfst[str(t)] = dict(mass_within_radius=cum, r50_px=round(r50, 1), r90_px=round(r90, 1), weight_sum=round(float(g.sum()), 4),
                        blind_square_max_abs=float(a[cheb <= 4].max()))
OUT = dict(shape=SH, functional=FUN, knockouts=KO, layer1_frac_active=[round(float(v), 4) for v in frac_active],
           dead_channels_layer1=int((frac_active < 0.01).sum()), receptive_field=rfst, roi7_area_px=area7, roi7_equiv_radius_px=round(r_eq, 1),
           theoretical_rf=dict(rows_above_max=5 + 2 * (1 + 2 + 4 + 8 + 16), half_width=1 + 2 + 4 + 8 + 16, blind_square='9x9 (Chebyshev radius 4)'),
           frames_tested=TF, peaks=PEAKS)
json.dump(OUT, open(O + 'filters.json', 'w'), indent=1); print(json.dumps({k_: v for k_, v in OUT.items() if k_ not in ('knockouts', 'shape')}, indent=1), flush=True)
np.savez_compressed(O + 'filters_rf.npz', rf1651=RF[1651], rf1640=RF[1640])

# ---------------- archive/code/figures_old ----------------
labB = 'stage B hand19 (meeting model)'; W1, b1, cos, e, deep, Wd = KER[labB]
order = np.lexsort((-W1.sum(1), np.round(np.array(SH[labB]['dc_frac_layer1']), 1)))[::-1]
fig = plt.figure(figsize=(18, 8.2)); gs = fig.add_gridspec(4, 16, wspace=0.15, hspace=0.35)
vm = np.abs(W1).max()
for n, i in enumerate(order):
    ax = fig.add_subplot(gs[n // 12, n % 12]); ax.imshow(W1[i].reshape(3, 3), cmap='RdBu_r', vmin=-vm, vmax=vm); ax.set_xticks([]); ax.set_yticks([])
    ax.set_title(f"DC {SH[labB]['dc_frac_layer1'][i]:.2f}  b {b1[i]:+.2f}", fontsize=7)
ax = fig.add_subplot(gs[0:2, 12:16])
for lab_, col in (('init (untrained)', '#bbbbbb'), ('stage A2 (before B)', '#9ecae1'), (labB, '#08519c'), ('stage B all-data best', '#e6550d')):
    if lab_ in SH: ax.plot(range(1, 10), np.cumsum(SH[lab_]['svd_energy_layer1']), 'o-', color=col, label=f"{lab_} (PR {SH[lab_]['participation_ratio_layer1']:.1f})")
ax.set_xlabel('number of SVD components'); ax.set_ylabel('cum. energy of the 48 layer-1 filters'); ax.legend(frameon=False, fontsize=8); ax.set_ylim(0, 1.02)
ax = fig.add_subplot(gs[2:4, 12:16])
for lab_, col in (('init (untrained)', '#bbbbbb'), (labB, '#08519c')):
    if lab_ in SH: ax.hist(SH[lab_]['dc_frac_layer1'], bins=np.linspace(0, 1, 21), color=col, alpha=0.7, label=lab_)
ax.set_xlabel('DC fraction (1 = pure moving average)'); ax.set_ylabel('# layer-1 filters'); ax.legend(frameon=False, fontsize=8)
fig.suptitle('Spatial branch, layer 1: all 48 3x3 filters (sorted by DC fraction; b = bias). Box-like filters with different biases = different thresholds, not copies.', x=0.01, ha='left', fontsize=11)
fig.savefig(O + 'filters_layer1.png', dpi=150, bbox_inches='tight'); plt.close(fig)
fig, axs = plt.subplots(1, 2, figsize=(16, 4.6), gridspec_kw=dict(width_ratios=[1.3, 1]))
names = list(FUN.keys()); v = [FUN[n_]['rel_change_correction_roi'] for n_ in names]; vb = [FUN[n_]['rel_change_correction_bg'] for n_ in names]
sh_ = [FUN[n_].get('roi7_spike_height_mean', np.nan) for n_ in names]
y_ = np.arange(len(names))[::-1]; axs[0].barh(y_ + 0.2, v, 0.4, color='#7b3294', label='ROI pixels'); axs[0].barh(y_ - 0.2, vb, 0.4, color='#bbbbbb', label='background')
for yi, a_, s_ in zip(y_, v, sh_): axs[0].text(max(a_, 0) + 0.01, yi + 0.2, f'spike height kept {s_:.2f}', va='center', fontsize=8.5)
axs[0].set_yticks(y_); axs[0].set_yticklabels(names, fontsize=9); axs[0].set_xlabel('relative change of the fusion correction C  (0 = identical, 1 = as big as C itself)')
axs[0].legend(frameon=False, fontsize=9); axs[0].set_title('Replace filters, no retraining', loc='left')
ko = sorted(KO, key=lambda r: -r['rel_change_correction_roi']); kv = np.array([r['rel_change_correction_roi'] for r in ko])
axs[1].bar(range(len(kv)), kv, color='#7b3294'); axs[1].set_xlabel('layer-1 channel (sorted by effect)'); axs[1].set_ylabel('rel. change of C when this ONE channel is removed')
axs[1].set_title(f"Single-channel knockouts · {OUT['dead_channels_layer1']} dead channels (<1% active)", loc='left')
fig.tight_layout(); fig.savefig(O + 'filters_tests.png', dpi=150, bbox_inches='tight'); plt.close(fig)
fig, axs = plt.subplots(1, 3, figsize=(17, 4.6), gridspec_kw=dict(width_ratios=[1.6, 1, 1]))
s = 45; y0_, x0_ = max(0, cy - s), max(0, cx - s); g = RF[1651][y0_:cy + s, x0_:cx + s]; vm = np.abs(g).max() * 0.5
axs[0].imshow(g, cmap='PiYG', vmin=-vm, vmax=vm); axs[0].plot(cx - x0_, cy - y0_, 'k+', ms=10); axs[0].contour(hand[7][y0_:cy + s, x0_:cx + s], [0.5], colors='k', linewidths=0.7, linestyles='--')
axs[0].set_xticks([]); axs[0].set_yticks([]); axs[0].set_title('effective kernel of the whole spatial branch\n(output + at ROI 7 centre, spike frame 1651; blind 9x9 in the middle)', fontsize=10)
for t, col in ((1651, '#c51b7d'), (1640, '#6baed6')):
    a = np.abs(RF[t]); tot = a.sum(); axs[1].plot(range(80), [a[eu <= r].sum() / tot for r in range(80)], color=col, lw=2, label=f'frame {t}')
axs[1].axvline(r_eq, color='#f0b400', ls='--', label=f'ROI 7 radius ≈ {r_eq:.0f} px'); axs[1].axvline(1.5, color='k', ls=':', label='a single 3x3 filter (r 1.5)')
axs[1].set_xlabel('distance from output pixel (px)'); axs[1].set_ylabel('cumulative |weight|'); axs[1].legend(frameon=False, fontsize=8.5); axs[1].set_title('how far the branch looks', fontsize=10)
G = np.abs(np.fft.fftshift(np.fft.fft2(RF[1651], s=(256, 512)))); hh, ww = G.shape; yy2, xx2 = np.mgrid[:hh, :ww]
rr = np.hypot((yy2 - hh // 2) / hh, (xx2 - ww // 2) / ww); bins = np.linspace(0, 0.5, 26); idx = np.digitize(rr.ravel(), bins)
axs[2].plot(0.5 * (bins[1:] + bins[:-1]), [G.ravel()[idx == i].mean() for i in range(1, len(bins))], color='#08519c', lw=2)
axs[2].set_xlabel('spatial frequency (cycles / px)'); axs[2].set_ylabel('|gain|'); axs[2].set_title('frequency response (low-pass?)', fontsize=10)
fig.tight_layout(); fig.savefig(O + 'filters_rf.png', dpi=150, bbox_inches='tight'); plt.close(fig)
print('FILTERS_DONE', flush=True)

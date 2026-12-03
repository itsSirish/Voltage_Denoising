"""2026-12-02 revised system overview (Shy 2026-11-27): temporal branch -> temporal low-pass estimate T; spatial branch ->
blind spatial estimate S of frame t; FUSION is a separate stage that compares them and adds a correction C (output = T + C).
Plus training vs inference panel and the three 'prediction error' definitions.  Real crops: frame 1651 (spike), ROI 7."""
import json, numpy as np, torch
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle
from pi_common import O, MAIN, load_data, build, padded_norm, windows, decompose, centroid, plt_setup

plt = plt_setup()
m17, hand, ev = load_data(); Tn, H0, W0 = m17.shape
ST = json.load(open(O + 'mismatch.json')); wS = torch.tensor(ST['readout_weights_main'])
fvm = ST['main']['fusion_vs_mismatch']
m, info = build(*MAIN); P, py, px = padded_norm(m17, info); k = info['k']; sd, mu = info['std'], info['mean']
cy, cx = centroid(hand[7]); s = 30; sl = (slice(max(0, cy - s), cy + s), slice(max(0, cx - s), cx + s))
IM = {}
for t in (1651, 1640):
    W = windows(P, [t], info); y, Tm, F, C = decompose(m, W, k)
    S = (F.permute(0, 2, 3, 1).cpu() @ wS[:-1] + wS[-1])[:, None]
    cs = lambda a: a[0, 0, py:py + H0, px:px + W0].cpu().numpy()
    IM[t] = dict(y=cs(y) * sd + mu, T=cs(Tm) * sd + mu, S=cs(S) * sd + mu, C=cs(C) * sd, O=cs(Tm + C) * sd + mu)
    IM[t]['D'] = IM[t]['S'] - IM[t]['T']
R7 = hand[7][sl]
def crop(t, key): return IM[t][key][sl]
lo, hi = np.percentile(crop(1651, 'O'), 1), np.percentile(crop(1651, 'O'), 99.7)
dv = np.abs(np.concatenate([crop(1651, 'D').ravel(), crop(1651, 'C').ravel()])).max()

COL = dict(t='#7a6248', tf='#efe7dc', s='#5b3f99', sf='#ece6f6', f='#b35806', ff='#fdebd6', o='#222222', g='#555555')
def box(ax, x, y, w, h, fc, ec, lw=1.6, r=0.02):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f'round,pad=0.004,rounding_size={r}', fc=fc, ec=ec, lw=lw, transform=ax.transAxes))
def arrow(ax, p0, p1, c='#333', lw=1.6, ls='-'):
    ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle='-|>', mutation_scale=14, color=c, lw=lw, ls=ls, transform=ax.transAxes))
def img(fig, rect, a, cmap='gray', vmin=None, vmax=None, title=None, tc='k'):
    ax = fig.add_axes(rect); ax.imshow(a, cmap=cmap, vmin=vmin, vmax=vmax); ax.contour(R7, [0.5], colors='#f0b400', linewidths=0.7, linestyles='--')
    ax.set_xticks([]); ax.set_yticks([])
    for sp in ax.spines.values(): sp.set_visible(True); sp.set_color('#444')
    if title: ax.set_title(title, fontsize=10.5, color=tc, pad=3)
    return ax

# ======================= FIGURE 1: system overview v2 =======================
fig = plt.figure(figsize=(16, 9)); ax = fig.add_axes([0, 0, 1, 1]); ax.axis('off')
ax.text(0.5, 0.965, 'DenCell: two estimates of frame t, compared by a separate fusion stage', ha='center', fontsize=17, weight='bold')
# input strip
for i, d in enumerate(range(-4, 5)):
    x0 = 0.285 + i * 0.048; c = COL['s'] if d == 0 else COL['t']
    ax.add_patch(Rectangle((x0, 0.84), 0.04, 0.07, fc='#2b2b2b', ec=c, lw=3 if d == 0 else 1.5, transform=ax.transAxes))
    ax.text(x0 + 0.02, 0.82, 't' if d == 0 else f't{d:+d}', ha='center', va='top', fontsize=10, color=c, style='italic')
ax.text(0.27, 0.875, 'input: 9 raw frames', ha='right', va='center', fontsize=11.5)
# temporal branch box
box(ax, 0.03, 0.18, 0.28, 0.56, COL['tf'], COL['t'])
ax.text(0.045, 0.71, '(a) Temporal branch', fontsize=14, weight='bold', color=COL['t'])
ax.text(0.045, 0.665, 'space-time transformer over the 8 neighbours\n(frame t itself is never seen)', fontsize=10.5, va='top', color='#333')
img(fig, [0.075, 0.30, 0.17, 0.27], crop(1651, 'T'), vmin=lo, vmax=hi, title='T  = temporal estimate of frame t', tc=COL['t'])
ax.text(0.17, 0.235, 'a TEMPORAL low-pass:\nsmooth in time, misses\nevents confined to frame t', ha='center', fontsize=10, va='center', color=COL['t'])
arrow(ax, (0.40, 0.84), (0.20, 0.745), c=COL['t'])
# spatial branch box
box(ax, 0.36, 0.18, 0.28, 0.56, COL['sf'], COL['s'])
ax.text(0.375, 0.71, '(b) Spatial branch', fontsize=14, weight='bold', color=COL['s'])
ax.text(0.375, 0.665, 'blind-spot CNN on frame t only; each pixel\nsees its surround, never its own 9x9 square', fontsize=10.5, va='top', color='#333')
img(fig, [0.405, 0.30, 0.17, 0.27], crop(1651, 'S'), vmin=lo, vmax=hi, title='S = spatial estimate of frame t*', tc=COL['s'])
ax.text(0.50, 0.235, 'a SPATIAL low-pass of frame t:\nkeeps the event, blurs and is\nnoisier (one frame only)', ha='center', fontsize=10, va='center', color=COL['s'])
arrow(ax, (0.5, 0.835), (0.5, 0.745), c=COL['s'])
# fusion box (outside both branches)
box(ax, 0.69, 0.18, 0.28, 0.56, COL['ff'], COL['f'])
ax.text(0.705, 0.71, '(c) Fusion (separate stage)', fontsize=14, weight='bold', color=COL['f'])
ax.text(0.705, 0.665, '1x1 convs on [T, 32 spatial features]:\ncompares the two estimates per pixel', fontsize=10.5, va='top', color='#333')
img(fig, [0.700, 0.36, 0.125, 0.20], crop(1651, 'D'), cmap='RdBu_r', vmin=-dv, vmax=dv, title='mismatch S − T', tc=COL['f'])
img(fig, [0.835, 0.36, 0.125, 0.20], crop(1651, 'C'), cmap='RdBu_r', vmin=-dv, vmax=dv, title='correction C', tc=COL['f'])
kr = fvm.get('roi_spike') or fvm['roi_all']; kb = fvm['background_all']
ax.text(0.83, 0.25, f"C ≈ K·(S − T)\nK ≈ {kr['slope_through_0']:.2f} on cells at spikes (r {kr['r']:.2f})\nK ≈ {kb['slope_through_0']:.2f} on background (r {kb['r']:.2f})",
        ha='center', va='center', fontsize=10.5, color=COL['f'])
arrow(ax, (0.31, 0.60), (0.69, 0.60), c=COL['t']); arrow(ax, (0.64, 0.52), (0.69, 0.52), c=COL['s'])
ax.text(0.665, 0.615, 'T', color=COL['t'], fontsize=12, weight='bold', ha='center'); ax.text(0.665, 0.535, 'S', color=COL['s'], fontsize=12, weight='bold', ha='center')
# output
img(fig, [0.43, 0.005, 0.12, 0.155], crop(1651, 'O'), vmin=lo, vmax=hi)
ax.text(0.56, 0.085, 'output  ŷ = T + C\n(denoised frame t)', fontsize=12.5, weight='bold', va='center')
arrow(ax, (0.17, 0.18), (0.425, 0.085), c=COL['t']); arrow(ax, (0.83, 0.18), (0.555, 0.135), c=COL['f'])
ax.text(0.03, 0.035, '* S drawn as an image = least-squares read-out of the 32 spatial\n'
        'features (the fusion receives the features, not S).\n'
        'Crops: held-out acquisition 00017, frame 1651 (ROI 7 spike,\n'
        'dashed outline). Same contrast for T, S and output.', fontsize=8.5, color='#666', va='bottom')
fig.savefig(O + 'system_overview_v2.png', dpi=150); fig.savefig(O + 'system_overview_v2.svg'); plt.close(fig)

# ======================= FIGURE 2: training vs inference =======================
fig = plt.figure(figsize=(16, 8.4)); ax = fig.add_axes([0, 0, 1, 1]); ax.axis('off')
ax.text(0.5, 0.955, 'Learning phase vs inference phase', ha='center', fontsize=17, weight='bold')
for x0, ttl, fc, ec in ((0.03, 'LEARNING (training)', '#eef4fb', '#2171b5'), (0.52, 'INFERENCE (deployment)', '#f3f3f3', '#444')):
    box(ax, x0, 0.08, 0.45, 0.8, fc, ec); ax.text(x0 + 0.225, 0.84, ttl, ha='center', fontsize=15, weight='bold', color=ec)
def flow(x0, train):
    y0 = 0.72
    box(ax, x0 + 0.03, y0, 0.39, 0.07, 'white', '#888'); ax.text(x0 + 0.225, y0 + 0.035, 'window x(t−4 … t+4)', ha='center', va='center', fontsize=11.5)
    arrow(ax, (x0 + 0.225, y0), (x0 + 0.225, y0 - 0.05))
    box(ax, x0 + 0.03, y0 - 0.16, 0.39, 0.11, 'white', '#888')
    ax.text(x0 + 0.225, y0 - 0.105, 'DenCell forward pass (identical in both phases)\nT from neighbours · S from frame t with 9x9 hidden · ŷ = T + C', ha='center', va='center', fontsize=10.5)
    arrow(ax, (x0 + 0.225, y0 - 0.16), (x0 + 0.225, y0 - 0.21))
    box(ax, x0 + 0.13, y0 - 0.28, 0.19, 0.07, 'white', '#222'); ax.text(x0 + 0.225, y0 - 0.245, 'ŷ(p, t)', ha='center', va='center', fontsize=13, weight='bold')
    if train:
        box(ax, x0 + 0.03, y0 - 0.49, 0.39, 0.15, '#dbe9f6', '#2171b5')
        ax.text(x0 + 0.225, y0 - 0.415, 'loss  L = ℓ( ŷ(p,t) , y(p,t) ) + cell terms + 0.5·‖C‖²\n\ny(p,t) = the MEASURED current frame is the target.\nr = y − ŷ is the prediction error in the engineering sense.',
                ha='center', va='center', fontsize=10.2)
        arrow(ax, (x0 + 0.225, y0 - 0.28), (x0 + 0.225, y0 - 0.34), c='#2171b5')
        ax.text(x0 + 0.225, y0 - 0.56, 'gradient of L updates the weights (stages A → A2 → B)\ncell masks / footprints enter here only', ha='center', va='center', fontsize=10, color='#2171b5')
        ax.text(x0 + 0.225, 0.12, 'Why the noisy target works: y(p,t) never enters ŷ(p,t), so its noise is independent of ŷ and\n'
                'E[(y − ŷ)²] = E[(x − ŷ)²] + σ²   →  minimising the measurement error = minimising the error vs truth.', ha='center', fontsize=9.6, color='#333')
    else:
        box(ax, x0 + 0.03, y0 - 0.49, 0.39, 0.15, 'white', '#444')
        ax.text(x0 + 0.225, y0 - 0.415, 'no target, no loss, weights frozen, no masks.\ny(p,t) is NOT compared with ŷ(p,t): the only current-frame\ninformation is the spatial branch\'s view of the surround.',
                ha='center', va='center', fontsize=10.2)
        arrow(ax, (x0 + 0.225, y0 - 0.28), (x0 + 0.225, y0 - 0.34), c='#444')
        box(ax, x0 + 0.03, 0.14, 0.39, 0.12, '#fff7ec', '#b35806', lw=1.4)
        ax.text(x0 + 0.225, 0.20, 'not implemented (proposal): a Kalman-style last step using the pixel itself,\n'
                'ŷ⁺ = ŷ + K·(y − ŷ),  K = Var(ŷ error) / (Var(ŷ error) + σ²)   (Laine et al. 2019 posterior)', ha='center', va='center', fontsize=9.6, color='#b35806')
flow(0.03, True); flow(0.52, False)
fig.savefig(O + 'train_vs_infer.png', dpi=150); fig.savefig(O + 'train_vs_infer.svg'); plt.close(fig)

# ======================= FIGURE 3: three meanings of 'prediction error' =======================
fig = plt.figure(figsize=(16, 6)); ax = fig.add_axes([0, 0, 1, 1]); ax.axis('off')
ax.text(0.5, 0.93, 'Three quantities called "prediction error", and where each lives in DenCell', ha='center', fontsize=16, weight='bold')
rows = [('statistics (estimation error)', 'e = ŷ − x', 'x = clean truth (unknown on real data)', 'what we want small; estimated without truth via E[(y−ŷ)²] − σ²', '#444'),
        ('engineering / neuroscience (innovation)', 'ν = y − T', 'current MEASUREMENT minus the prediction from other frames', 'used only in TRAINING: the loss compares ŷ with y; ν is large at spikes', '#2171b5'),
        ('DenCell at inference (branch mismatch)', 'Δ = S − T', 'blind spatial estimate of frame t minus temporal estimate', 'computed at INFERENCE; fusion adds C ≈ K·Δ  (a spatially-filtered innovation)', '#b35806')]
for i, (nm, eq, what, role, c) in enumerate(rows):
    yv = 0.72 - i * 0.24; box(ax, 0.03, yv - 0.09, 0.94, 0.18, 'white', c, lw=1.8)
    ax.text(0.05, yv + 0.03, nm, fontsize=13, weight='bold', color=c, va='center'); ax.text(0.05, yv - 0.04, what, fontsize=10.5, color='#444', va='center')
    ax.text(0.45, yv, eq, fontsize=20, color=c, va='center', ha='center', family='DejaVu Serif')
    ax.text(0.56, yv, role, fontsize=10.8, color='#222', va='center', wrap=True)
fig.savefig(O + 'prediction_error_defs.png', dpi=150); plt.close(fig)
print('DIAGRAM_DONE', flush=True)

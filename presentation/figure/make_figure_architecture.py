"""DenCell overview figure (paper style, ~1/3 page): horizontal, near-monochrome blue-grey palette, Liberation Sans, no italics.
Real data (run12 held-out acq 17, from prep_figure_data.py): input frames, denoised frames (NMF co-firing DenCell),
mean image with hand / NMF / Cellpose masks, ROI traces. Schematic parts: attention, blind spot, convs, fusion.
Notation as in the explainer film: x(t-4)...x(t+4), y = x(t); y-hat LF + y-hat HF = y-hat.
Output: presentation/figure/figure_architecture.{pdf,svg,png}"""
import json, numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.colors import to_rgb
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle, Polygon, FancyArrowPatch
OUT = '/scratch/vsp7230/Voltage_Denoising/presentation/figure/'
for f in ('LiberationSans-Regular.ttf', 'LiberationSans-Bold.ttf'): font_manager.fontManager.addfont(OUT + 'fonts/' + f)
plt.rcParams.update({'font.family': 'Liberation Sans', 'pdf.fonttype': 42, 'svg.fonttype': 'none', 'axes.unicode_minus': False,
                     'mathtext.fontset': 'custom', 'mathtext.rm': 'Liberation Sans', 'mathtext.it': 'Liberation Sans',
                     'mathtext.bf': 'Liberation Sans:bold', 'mathtext.default': 'regular'})
D = np.load(OUT + 'data/figure_architecture_data.npz')
raw, den, mean, hand, nmf, cp = D['raw'], D['den'], D['mean'], D['hand'] > 0, D['nmf'] > 0, D['cp'] > 0
EV = json.loads(str(D['ev'])); TS = 131                      # frame 1651 = ROI 7 spike (index in the 1520-1700 window)
# one blue-grey family: lanes navy / steel / slate / grey, light tints; cells: muted blues and teals
TB, SB, FU, SG = '#2F4B7C', '#4F7CAC', '#4A7F8C', '#6E6E6E'
TBL, SBL, FUL, SGL = '#EDF0F6', '#EEF3F9', '#ECF3F4', '#F4F4F4'
TBM, SBM = '#B7C3D9', '#C4D6EA'
INK, MID, LIGHT, LINE = '#1A1A1A', '#5E5E5E', '#A0A0A0', '#3F3F3F'
YLF, YHF = r'$\hat{y}_{\mathrm{LF}}$', r'$\hat{y}_{\mathrm{HF}}$'
W, H = 180, 74
fig = plt.figure(figsize=(W / 25.4, H / 25.4)); ax = fig.add_axes([0, 0, 1, 1])
def box(x, y, w, h, fc, ec, lw=0.7, r=1.4, ls='-', z=1):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f'round,pad=0,rounding_size={r}', fc=fc, ec=ec, lw=lw, ls=ls, zorder=z))
def t(x, y, s, size=6.2, c=INK, w='normal', ha='center', va='center', z=8):
    ax.text(x, y, s, fontsize=size, color=c, fontweight=w, ha=ha, va=va, zorder=z)
def arrow(p0, p1, c=LINE, lw=0.6, ls='-'):
    ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle='-|>', mutation_scale=5, color=c, lw=lw, ls=ls, shrinkA=0, shrinkB=0, zorder=3))
def poly(pts, c=LINE, lw=0.6, ls='-'):
    ax.plot([p[0] for p in pts[:-1]], [p[1] for p in pts[:-1]], color=c, lw=lw, ls=ls, zorder=3, solid_capstyle='butt'); arrow(pts[-2], pts[-1], c, lw, ls)
def sq(x, y, s, fc, ec=LINE, lw=0.5, ls='-', z=4): ax.add_patch(Rectangle((x, y), s, s, fc=fc, ec=ec, lw=lw, ls=ls, zorder=z))
def norm(a, lo=1, hi=99.7):
    a0, a1 = np.percentile(a, [lo, hi]); return np.clip((a - a0) / (a1 - a0 + 1e-9), 0, 1)
def img(a, x, y, s, ec=LINE, z=5, rgb=False):
    ax.imshow(a if rgb else norm(a), cmap=None if rgb else 'gray', vmin=0, vmax=1, extent=(x, x + s, y, y + s), origin='upper',
              aspect='auto', interpolation='nearest' if a.shape[0] < 40 else 'antialiased', zorder=z)
    ax.add_patch(Rectangle((x, y), s, s, fc='none', ec=ec, lw=0.45, zorder=z + 0.1))
def stack(frames, x, y, s, d=1.2, ec=LINE):
    for i in range(len(frames) - 1, -1, -1): img(frames[i], x + i * d, y + i * d, s, ec=ec, z=5 + (len(frames) - i) * 0.2)
def slab(x, y, w, h, ec, fc_side, dx=1.6, dy=1.0):
    ax.add_patch(Polygon([[x, y + h], [x + dx, y + dy + h], [x + dx + w, y + dy + h], [x + w, y + h]], closed=True, fc=fc_side, ec=ec, lw=0.5, zorder=4))
    ax.add_patch(Polygon([[x + w, y], [x + w + dx, y + dy], [x + w + dx, y + dy + h], [x + w, y + h]], closed=True, fc=fc_side, ec=ec, lw=0.5, zorder=4))
    ax.add_patch(Rectangle((x, y), w, h, fc='white', ec=ec, lw=0.5, zorder=4.5))

# ---------------- cell colours (one per hand-drawn cell in the crop; same colour in masks and traces) ----------------
inside = [r for r in range(len(hand)) if hand[r].sum() > 40]
PAL = ['#2F6DB5', '#7FB2DE', '#5E9C8F', '#9AA6C4', '#3F5E8C', '#A9C9C2', '#6F8FBF', '#B9C8DE']
order = [7, 15] + [r for r in inside if r not in (7, 15)]
CC = {r: PAL[i % len(PAL)] for i, r in enumerate(order)}
def overlay(masks):
    base = 0.25 + 0.6 * norm(mean, 1, 99.5); rgb = np.repeat(base[..., None], 3, -1)
    cols = []
    for m in masks:
        ov = [(hand[r] & m).sum() for r in order]; c = CC[order[int(np.argmax(ov))]] if max(ov) > 0 else '#CFCFCF'
        rgb[m] = 0.35 * rgb[m] + 0.65 * np.array(to_rgb(c)); cols.append(c)
    return rgb, cols
def contours(masks, cols, x, y, s):
    for m, c in zip(masks, cols):
        ax.contour(m.astype(float), levels=[0.5], colors=[c], linewidths=0.35, extent=(x, x + s, y + s, y), zorder=6)

# ---------------- input ----------------
stack([raw[TS], raw[TS - 1], raw[TS - 2]], 2.5, 31.0, 12.0, d=1.2)
t(9.6, 28.6, 'noisy movie x', 6.0)
ax.plot([17.6, 20.0], [37.0, 37.0], color=LINE, lw=0.6, zorder=3); ax.plot([20.0, 20.0], [61.0, 12.3], color=LINE, lw=0.6, zorder=3)
arrow((20.0, 61.0), (23.0, 61.0), TB); arrow((20.0, 37.0), (23.0, 37.0), SB); arrow((20.0, 12.3), (23.0, 12.3), SG, ls=(0, (2, 1.2)))

# ---------------- lane 1: temporal branch (factorized space-time transformer) ----------------
box(23, 50.5, 92, 22, TBL, TB)
t(25.5, 70.0, 'Temporal branch', 6.8, TB, w='bold', ha='left'); t(25.5, 67.2, 'transformer, x(t) withheld', 5.6, MID, ha='left')
fz, fy, P = 8.4, 53.8, 6                                   # frame size, frame y, 6 x 6 patches of 16 px (96 px crop)
FR = [(26.0, -4), (38.4, -1), (48.4, 0), (58.4, 1), (70.8, 4)]
qr, qc = 2, 3                                              # query patch (row, col) in x(t-1)
pc = lambda x0, r, c: (x0 + (c + 0.5) * fz / P, fy + fz - (r + 0.5) * fz / P)
for x0, k in FR:
    if k == 0:
        sq(x0, fy, fz, 'white', ec=TB, ls=(0, (1.5, 1.0)))
    else:
        img(raw[TS + k], x0, fy, fz, ec=TB)
        for g in range(1, P):
            ax.plot([x0 + g * fz / P] * 2, [fy, fy + fz], color='white', lw=0.2, alpha=0.7, zorder=5.5)
            ax.plot([x0, x0 + fz], [fy + g * fz / P] * 2, color='white', lw=0.2, alpha=0.7, zorder=5.5)
        if k == -1:                                        # space: all patches of the same frame
            ax.add_patch(Rectangle((x0, fy), fz, fz, fc=TBM, ec='none', alpha=0.55, zorder=5.6))
        cx, cy = pc(x0, qr, qc)
        ax.add_patch(Rectangle((cx - fz / P / 2, cy - fz / P / 2), fz / P, fz / P, fc=TB if k == -1 else 'none', ec=TB, lw=0.6, zorder=6))
    t(x0 + fz / 2, fy - 0.7, f'x(t{k:+d})'.replace('+0', '').replace('-', '−') if k else 'x(t)', 4.6, MID, va='top')
for xd in (36.2, 68.6): t(xd, fy + fz / 2, '…', 6.0, MID)
qx, qy = pc(38.4, qr, qc)
for x0, k in FR:                                           # time: same patch, other frames
    if k in (0, -1): continue
    px, _ = pc(x0, qr, qc); d = abs(px - qx)
    ax.add_patch(FancyArrowPatch((qx, fy + fz), (px, fy + fz), arrowstyle='-', lw=0.5, color=TB, zorder=6,
                                 connectionstyle=f'arc3,rad={-np.sign(px - qx) * 4.2 / d}'))
for (r, c) in ((0, 0), (0, 5), (4, 1), (5, 4), (2, 0)):   # space: lines to other patches in the frame
    ex, ey = pc(38.4, r, c); ax.plot([qx, ex], [qy, ey], color=TB, lw=0.35, zorder=6)
# legend (labels only)
ax.add_patch(FancyArrowPatch((84.5, 67.0), (89.5, 67.0), arrowstyle='-', lw=0.5, color=TB, connectionstyle='arc3,rad=-0.5', zorder=6))
t(90.8, 67.4, 'time: same patch, all frames', 4.8, INK, ha='left')
ax.add_patch(Rectangle((85.8, 63.2), 2.2, 2.2, fc=TBM, ec=TB, lw=0.4, zorder=6))
t(90.8, 64.3, 'space: all patches, one frame', 4.8, INK, ha='left')
arrow((80.2, 58.0), (83.4, 58.0), TB)
box(83.6, 54.8, 12.4, 6.4, 'white', TB, lw=0.5, r=0.8, z=4); t(89.8, 58.0, 'decoder', 5.6)
arrow((96.0, 58.0), (99.6, 58.0), TB)
box(99.8, 54.5, 9.4, 7.0, TB, TB, lw=0.5, r=0.6, z=4); t(104.5, 58.0, YLF, 7.0, 'white')

# ---------------- lane 2: spatial branch (blind-spot CNN) ----------------
box(23, 26.5, 92, 22, SBL, SB)
t(25.5, 46.0, 'Spatial branch', 6.8, SB, w='bold', ha='left'); t(25.5, 43.2, 'blind-spot CNN on x(t)', 5.6, MID, ha='left')
img(raw[TS], 26.5, 30.0, 7.0, ec=SB); t(30.0, 28.4, 'x(t)', 5.0, MID, va='top')
arrow((34.0, 33.5), (36.0, 33.5), SB)
for k in range(4):
    xx, yy = 36.4 + (k % 2) * 4.3, 30.2 + (1 - k // 2) * 4.3
    img(np.rot90(raw[TS], k), xx, yy, 3.7, ec=SB)
    ax.add_patch(Polygon([[xx, yy + 3.7], [xx + 1.2, yy + 3.7], [xx, yy + 2.5]], closed=True, fc=SB, ec='none', zorder=6))
t(40.6, 28.4, 'rotate ×4', 5.0, MID, va='top')
arrow((45.2, 33.6), (47.3, 33.6), SB)
n, c_ = 13, 0.62; bx, by = 47.6, 29.6
for i in range(n):
    for j in range(n):
        hid = abs(i - 6) <= 4 and abs(j - 6) <= 4
        ax.add_patch(Rectangle((bx + j * c_, by + i * c_), c_, c_, fc=SB if (i == 6 and j == 6) else (SBM if hid else 'white'), ec=LIGHT, lw=0.2, zorder=4))
t(bx + n * c_ / 2, 28.4, 'hide own 9×9', 5.0, MID, va='top')
arrow((56.0, 33.6), (58.4, 33.6), SB)
for k in range(5): slab(58.8 + k * 4.4, 29.6, 2.3, 8.2, SB, SBM)
t(69.6, 28.4, '5 dilated 3×3 conv layers', 5.0, MID, va='top')
arrow((82.6, 33.6), (85.0, 33.6), SB)
for i in range(3, -1, -1): sq(85.4 + i * 0.9, 29.8 + i * 0.9, 6.0, SBM, ec=SB)
t(90.0, 28.4, '32 features', 5.0, MID, va='top')

# ---------------- lane 3: segmentation (training only), real masks ----------------
box(23, 2.5, 92, 22, SGL, SG, ls=(0, (3, 2)))
t(25.5, 22.0, 'Segmentation', 6.8, SG, w='bold', ha='left'); t(44.0, 22.0, 'training only', 5.6, MID, ha='left')
s3, y3 = 12.6, 6.0
img(mean, 26.0, y3, s3, ec=SG); t(26.0 + s3 / 2, y3 - 0.6, 'mean image', 4.8, MID, va='top')
arrow((39.2, y3 + s3 / 2), (42.4, y3 + s3 / 2), SG)
for k, (nm, ms) in enumerate((('hand-drawn', [hand[r] for r in order]), ('NMF', list(nmf)), ('Cellpose', list(cp)))):
    x0 = 42.8 + k * 14.2; rgb, cols = overlay(ms); img(rgb, x0, y3, s3, ec=SG, rgb=True); contours(ms, cols, x0, y3, s3)
    t(x0 + s3 / 2, y3 - 0.6, nm, 4.8, MID, va='top')
poly([(85.6, 12.3), (119.0, 12.3)], SG, ls=(0, (2, 1.2)))
t(102.3, 14.0, 'masks', 5.0, SG)

# ---------------- fusion, sum ----------------
poly([(109.2, 58.0), (116.0, 58.0), (116.0, 47.2), (119.0, 47.2)], TB)
poly([(91.8, 33.6), (116.0, 33.6), (116.0, 41.0), (119.0, 41.0)], SB)
box(119.0, 34.5, 20.0, 18.0, FUL, FU)
t(129.0, 50.2, 'Fusion', 6.8, FU, w='bold'); t(129.0, 47.3, '1×1 convs', 5.2, MID)
cols = [(122.2, 4), (126.4, 5), (130.6, 4), (134.8, 1)]
pts = [[(cx, y_) for y_ in (np.linspace(37.0, 44.2, nn) if nn > 1 else [40.6])] for cx, nn in cols]
for a, b in zip(pts[:-1], pts[1:]):
    for p in a:
        for q in b: ax.plot([p[0], q[0]], [p[1], q[1]], color='#A9C4CA', lw=0.25, zorder=4)
for col in pts:
    for p in col: ax.add_patch(Circle(p, 0.65, fc='white', ec=FU, lw=0.45, zorder=5))
arrow((139.0, 40.6), (145.0, 40.6), FU); t(142.0, 43.0, YHF, 6.2, FU)
ax.add_patch(Circle((147.2, 40.6), 2.1, fc='white', ec=LINE, lw=0.6, zorder=5)); t(147.2, 40.65, '+', 7.5, w='bold')
poly([(116.0, 58.0), (147.2, 58.0), (147.2, 42.7)], TB)
arrow((149.3, 40.6), (151.8, 40.6))

# ---------------- outputs (real) ----------------
box(151.8, 26.5, 26.5, 46.0, 'white', LINE)
t(165.0, 70.0, 'Output', 6.8, w='bold'); t(165.0, 66.9, r'$\hat{y} = \hat{y}_{\mathrm{LF}} + \hat{y}_{\mathrm{HF}}$', 6.0)
stack([den[TS], den[TS - 1], den[TS - 2]], 154.2, 51.0, 10.0, d=1.0)
t(167.6, 56.0, 'denoised\nmovie', 5.4, MID, ha='left')
box(153.8, 28.6, 23.0, 20.4, '#F7F7F7', LINE, lw=0.5, r=0.8, z=2)
t(165.3, 47.2, 'cell traces', 5.4, MID)
tr_raw, tr_den = D['tr_raw'], D['tr_den']
show = [15, 7] + [max((r for r in inside if r not in (7, 15) and not EV[r]), key=lambda r: hand[r].sum())]
a0, a1 = 20, 150                                          # frames 1540-1670: ROI 15 doublet, ROI 7 triplet
sc = {r: max(tr_den[r][a0:a1].max(), 1e-9) for r in show}; sc[show[2]] = sc[15]
tt = np.arange(a1 - a0); xs = 155.0 + tt / tt[-1] * 20.6
for i, r in enumerate(show):
    y0 = 41.0 - i * 4.6
    ax.plot(xs, y0 + 3.4 * tr_den[r][a0:a1] / sc[r], color=CC[r], lw=0.55, zorder=5)
    for e in EV[r]:
        if a0 <= e < a1: ax.add_patch(Polygon([[xs[e - a0] - 0.3, y0 + 4.4], [xs[e - a0] + 0.3, y0 + 4.4], [xs[e - a0], y0 + 3.85]], fc=INK, ec='none', zorder=6))
ax.plot([175.6 - 20 / 129 * 20.6, 175.6], [29.5, 29.5], color=INK, lw=0.6, zorder=6)
arrow((159.2, 50.2), (159.2, 49.2))
t(175.6 - 20 / 129 * 20.6 - 0.5, 29.6, '20 frames', 4.4, MID, ha='right')

# ---------------- loss (training only): formulas and labels ----------------
box(119.0, 2.5, 59.3, 22.0, 'white', MID, ls=(0, (3, 2)))
t(121.5, 22.0, 'Loss', 6.8, w='bold', ha='left'); t(130.0, 22.0, 'training only, y = x(t)', 5.6, MID, ha='left')
t(121.5, 17.6, r'$L = 0.85\,|\hat{y} - y| + 0.15\,(\hat{y} - y)^{2}$', 5.8, ha='left'); t(176.5, 17.6, 'pixels', 4.8, MID, ha='right')
t(121.5, 13.2, r'$\quad +\ 2\,L_{\mathrm{trace}} + L_{\mathrm{amp}}$', 5.8, ha='left'); t(176.5, 13.2, 'cells (masks)', 4.8, SG, ha='right')
t(121.5, 8.8, r'$\quad +\ 0.5\ \mathrm{mean}(\hat{y}_{\mathrm{HF}}^{\,2})$', 5.8, ha='left'); t(176.5, 8.8, YHF + ' small', 4.8, MID, ha='right')
t(121.5, 4.4, 'inference: no loss, no masks', 4.8, LIGHT, ha='left')
arrow((147.2, 38.5), (147.2, 24.5), MID, ls=(0, (2, 1.2)))
ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis('off')
for ext in ('pdf', 'svg', 'png'):
    fig.savefig(OUT + f'figure_architecture.{ext}', dpi=600 if ext == 'png' else None)
print('ARCH5_DONE')

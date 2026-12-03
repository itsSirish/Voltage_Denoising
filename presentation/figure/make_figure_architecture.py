"""DenCell overview figure (paper style, ~1/3 page): horizontal, schematic, NPG (Nature) palette, Liberation Sans, no italics.
Notation as in the explainer film: input x(t-4)...x(t+4), target y = x(t); temporal branch -> y-hat LF (low-frequency);
fusion -> y-hat HF (high-frequency); output y-hat = y-hat LF + y-hat HF.
Output: presentation/figure/figure_architecture.{pdf,svg,png}"""
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle, Polygon, FancyArrowPatch, Ellipse
OUT = '/scratch/vsp7230/Voltage_Denoising/presentation/figure/'
for f in ('LiberationSans-Regular.ttf', 'LiberationSans-Bold.ttf'): font_manager.fontManager.addfont(OUT + 'fonts/' + f)
plt.rcParams.update({'font.family': 'Liberation Sans', 'pdf.fonttype': 42, 'svg.fonttype': 'none', 'axes.unicode_minus': False,
                     'mathtext.fontset': 'custom', 'mathtext.rm': 'Liberation Sans', 'mathtext.it': 'Liberation Sans',
                     'mathtext.bf': 'Liberation Sans:bold', 'mathtext.default': 'regular'})
# NPG palette (Nature Publishing Group): navy, red, teal, brown + light tints
TB, SB, FU, SG = '#3C5488', '#E64B35', '#00A087', '#7E6148'
TBL, SBL, FUL, SGL = '#E9EDF5', '#FCECE9', '#E2F3EF', '#F3EEE9'
INK, MID, LIGHT, LINE = '#1A1A1A', '#5E5E5E', '#A0A0A0', '#3F3F3F'
G1, G2, G3 = '#E6E6E6', '#CDCDCD', '#B0B0B0'
YLF, YHF, YH = r'$\hat{y}_{\mathrm{LF}}$', r'$\hat{y}_{\mathrm{HF}}$', r'$\hat{y}$'
W, H = 180, 74
fig = plt.figure(figsize=(W / 25.4, H / 25.4)); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis('off')
def box(x, y, w, h, fc, ec, lw=0.7, r=1.4, ls='-', z=1):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f'round,pad=0,rounding_size={r}', fc=fc, ec=ec, lw=lw, ls=ls, zorder=z))
def t(x, y, s, size=6.2, c=INK, w='normal', ha='center', va='center'):
    ax.text(x, y, s, fontsize=size, color=c, fontweight=w, ha=ha, va=va, zorder=8)
def arrow(p0, p1, c=LINE, lw=0.6, ls='-'):
    ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle='-|>', mutation_scale=5, color=c, lw=lw, ls=ls, shrinkA=0, shrinkB=0, zorder=3))
def poly(pts, c=LINE, lw=0.6, ls='-'):
    ax.plot([p[0] for p in pts[:-1]], [p[1] for p in pts[:-1]], color=c, lw=lw, ls=ls, zorder=3, solid_capstyle='butt'); arrow(pts[-2], pts[-1], c, lw, ls)
def sq(x, y, s, fc=G2, ec=LINE, lw=0.5, ls='-', z=4): ax.add_patch(Rectangle((x, y), s, s, fc=fc, ec=ec, lw=lw, ls=ls, zorder=z))
def stack(x, y, s, n=3, d=1.0, fc=G2, ec=LINE):
    for i in range(n - 1, -1, -1): sq(x + i * d, y + i * d, s, fc=fc, ec=ec)
def slab(x, y, w, h, ec, fc_side, dx=1.6, dy=1.0):
    ax.add_patch(Polygon([[x, y + h], [x + dx, y + dy + h], [x + dx + w, y + dy + h], [x + w, y + h]], closed=True, fc=fc_side, ec=ec, lw=0.5, zorder=4))
    ax.add_patch(Polygon([[x + w, y], [x + w + dx, y + dy], [x + w + dx, y + dy + h], [x + w, y + h]], closed=True, fc=fc_side, ec=ec, lw=0.5, zorder=4))
    ax.add_patch(Rectangle((x, y), w, h, fc='white', ec=ec, lw=0.5, zorder=4.5))
def label(x, y, title, sub, c):
    t(x, y, title, 6.8, c, w='bold', ha='left'); t(x, y - 3.0, sub, 5.6, MID, ha='left')

# ---------------- input ----------------
stack(3.0, 31.0, 11.0, n=3, d=1.3)
t(9.8, 27.8, 'noisy movie x', 6.0); t(9.8, 25.2, '(reconstructed)', 5.2, MID)
ax.plot([17.8, 20.0], [37.0, 37.0], color=LINE, lw=0.6, zorder=3); ax.plot([20.0, 20.0], [61.0, 13.0], color=LINE, lw=0.6, zorder=3)
arrow((20.0, 61.0), (23.0, 61.0), TB); arrow((20.0, 37.0), (23.0, 37.0), SB); arrow((20.0, 13.0), (23.0, 13.0), SG, ls=(0, (2, 1.2)))

# ---------------- lane 1: temporal branch ----------------
box(23, 50.5, 92, 22, TBL, TB)
label(25.5, 70.0, 'Temporal branch', 'transformer over the neighbouring frames; x(t) withheld', TB)
fs = 2.9
for i in range(9):
    xx = 26.5 + i * (fs + 0.45)
    if i == 4: sq(xx, 55.0, fs, fc='white', ec=TB, ls=(0, (1.5, 1.0)))
    else: sq(xx, 55.0, fs, fc=G2)
t(26.5 + 4 * (fs + 0.45) + fs / 2, 53.0, 'x(t−4) … x(t+4)', 5.0, MID, va='top')
arrow((57.6, 56.5), (61.5, 56.5), TB)
tk = 2.0; gx0, gy0 = 63.0, 52.6
cx_, cy_ = gx0 + 3 * (tk + 0.9) + tk / 2, gy0 + 2 * (tk + 1.2) + tk / 2
for r in range(3):
    for c in range(7):
        xx, yy = gx0 + c * (tk + 0.9), gy0 + r * (tk + 1.2)
        ax.add_patch(Rectangle((xx, yy), tk, tk, fc=(TB if (r == 2 and c == 3) else 'white'), ec=TB, lw=0.45, zorder=5))
        if not (r == 2 and c == 3) and (c in (0, 2, 3, 4, 6) or r == 2):
            ax.add_patch(FancyArrowPatch((cx_, cy_), (xx + tk / 2, yy + tk / 2), arrowstyle='-', lw=0.3, color='#8E9CBF',
                                         connectionstyle='arc3,rad=0.25', zorder=4))
t(gx0 + 3.5 * (tk + 0.9), 62.6, 'attention over time and space', 5.2, MID)
arrow((83.6, 56.5), (88.0, 56.5), TB)
box(88.0, 53.4, 13.0, 6.6, 'white', TB, lw=0.5, r=0.8, z=4); t(94.5, 56.7, 'decoder', 5.6)
arrow((101.0, 56.7), (104.5, 56.7), TB)
box(104.6, 53.2, 8.4, 7.0, TB, TB, lw=0.5, r=0.6, z=4); t(108.8, 56.7, YLF, 7.0, 'white')
t(108.8, 63.4, 'low-\nfrequency', 4.8, TB)

# ---------------- lane 2: spatial branch ----------------
box(23, 26.5, 92, 22, SBL, SB)
label(25.5, 46.0, 'Spatial branch', 'blind-spot CNN on the current frame x(t)', SB)
sq(26.5, 30.0, 6.0, fc=G2); t(29.5, 28.4, 'x(t)', 5.0, MID, va='top')
arrow((33.2, 33.0), (35.6, 33.0), SB)
for k, ang in enumerate((0, 90, 180, 270)):
    xx, yy = 36.0 + (k % 2) * 4.4, 30.2 + (k // 2) * 4.4
    sq(xx, yy, 3.6, fc=G2, lw=0.4)
    mx, my = {0: (xx, yy + 3.6), 90: (xx + 3.6, yy + 3.6), 180: (xx + 3.6, yy), 270: (xx, yy)}[ang]
    ax.add_patch(Polygon([[mx, my], [mx + (1.2 if mx == xx else -1.2), my], [mx, my + (1.2 if my == yy else -1.2)]], closed=True, fc=SB, ec='none', zorder=5))
t(40.2, 28.4, 'rotate ×4', 5.0, MID, va='top')
arrow((44.8, 33.6), (47.3, 33.6), SB)
n, c_ = 13, 0.62; bx, by = 47.6, 29.6
for i in range(n):
    for j in range(n):
        hid = abs(i - 6) <= 4 and abs(j - 6) <= 4
        fc = INK if (i == 6 and j == 6) else ('#F2B7AC' if hid else 'white')
        ax.add_patch(Rectangle((bx + j * c_, by + i * c_), c_, c_, fc=fc, ec=LIGHT, lw=0.2, zorder=4))
t(bx + n * c_ / 2, 28.4, 'hide own 9×9', 5.0, MID, va='top')
arrow((56.0, 33.6), (58.4, 33.6), SB)
for k in range(5): slab(58.8 + k * 4.4, 29.6, 2.3, 8.2, SB, '#F6C9C1')
t(69.6, 28.4, '5 dilated 3×3 conv layers', 5.0, MID, va='top')
arrow((82.6, 33.6), (85.0, 33.6), SB)
stack(85.4, 29.8, 6.0, n=4, d=0.9, fc='#F6C9C1', ec=SB)
t(90.0, 28.4, '32 features', 5.0, MID, va='top')

# ---------------- lane 3: segmentation (training only) ----------------
box(23, 2.5, 92, 22, SGL, SG, ls=(0, (3, 2)))
label(25.5, 22.0, 'Segmentation', 'cell masks, one of three kinds; training only', SG)
sq(27.0, 6.4, 8.6, fc=G1)
cells = [(29.2, 8.8), (32.3, 8.2), (30.9, 11.6), (34.0, 12.4), (28.5, 13.0)]
for (ex, ey) in cells: ax.add_patch(Ellipse((ex, ey), 2.1, 1.8, fc=G3, ec='none', zorder=5))
t(31.3, 5.6, 'mean image', 4.8, MID, va='top')
arrow((36.2, 10.7), (40.6, 10.7), SG)
kinds = [('hand-drawn', dict(fc='none', ec=SG, lw=0.7)), ('NMF', dict(fc='#D9C9B6', ec='none', lw=0)), ('Cellpose', dict(fc='none', ec=SG, lw=0.6, ls=(0, (1.2, 0.8))))]
for k, (nm, sty) in enumerate(kinds):
    x0 = 41.0 + k * 11.5; sq(x0, 6.4, 8.6, fc='white', ec=SG)
    for (ex, ey) in cells:
        e = Ellipse((ex - 27.0 + x0 + (0.2 if nm == 'NMF' else 0), ey + (0.15 if nm == 'NMF' else 0)), 2.3 if nm != 'NMF' else 2.6, 2.0 if nm != 'NMF' else 2.3, zorder=5, **sty)
        ax.add_patch(e)
    t(x0 + 4.3, 5.6, nm, 4.8, MID, va='top')
t(84.0, 12.6, 'used only by the', 5.2, MID, ha='left'); t(84.0, 9.6, 'cell terms and the', 5.2, MID, ha='left'); t(84.0, 6.6, 'spike-window sampler', 5.2, MID, ha='left')

# ---------------- fusion, sum ----------------
poly([(113.0, 56.7), (116.0, 56.7), (116.0, 47.2), (119.0, 47.2)], TB)
poly([(92.3, 33.6), (116.0, 33.6), (116.0, 41.0), (119.0, 41.0)], SB)
box(119.0, 34.5, 22.0, 18.0, FUL, FU)
t(130.0, 50.2, 'Fusion', 6.8, FU, w='bold'); t(130.0, 47.2, 'per pixel', 5.4, MID)
cols = [(122.6, 4), (127.2, 5), (131.8, 4), (136.4, 1)]
pts = [[(cx, y_) for y_ in (np.linspace(37.0, 44.2, nn) if nn > 1 else [40.6])] for cx, nn in cols]
for a, b in zip(pts[:-1], pts[1:]):
    for p in a:
        for q in b: ax.plot([p[0], q[0]], [p[1], q[1]], color='#8CCFC2', lw=0.25, zorder=4)
for col in pts:
    for p in col: ax.add_patch(Circle(p, 0.65, fc='white', ec=FU, lw=0.45, zorder=5))
arrow((141.0, 40.6), (144.4, 40.6), FU); t(142.7, 37.6, YHF, 6.2, FU)
ax.add_patch(Circle((146.6, 40.6), 2.2, fc='white', ec=LINE, lw=0.6, zorder=5)); t(146.6, 40.65, '+', 7.5, w='bold')
poly([(116.0, 56.7), (146.6, 56.7), (146.6, 42.8)], TB)
arrow((148.8, 40.6), (151.8, 40.6))

# ---------------- outputs ----------------
box(151.8, 26.5, 26.5, 46.0, 'white', LINE)
t(165.0, 70.0, 'Output', 6.8, w='bold'); t(165.0, 66.9, r'$\hat{y} = \hat{y}_{\mathrm{LF}} + \hat{y}_{\mathrm{HF}}$', 6.0)
stack(155.0, 52.0, 9.0, n=3, d=1.1, fc=G2); t(168.0, 57.0, 'denoised\nmovie', 5.4, MID, ha='left')
box(154.8, 29.0, 21.0, 19.0, '#F5F5F5', LINE, lw=0.5, r=0.8, z=2)
t(165.3, 45.8, 'cell traces', 5.6, MID)
tt = np.linspace(0, 1, 300)
for i, sp in enumerate(([0.28, 0.71], [0.15, 0.52, 0.86], [0.40, 0.63])):
    y0 = 39.4 - i * 4.4; tr = 0.1 * np.sin(2 * np.pi * 9 * tt + i)
    for s_ in sp: tr = tr + 2.6 * np.exp(-((tt - s_) / 0.006) ** 2)
    ax.plot(156.4 + tt * 17.8, y0 + tr, color=INK, lw=0.45, zorder=5)
arrow((159.6, 51.0), (159.6, 48.1))

# ---------------- loss (training only) ----------------
box(119.0, 2.5, 59.3, 22.0, 'white', MID, ls=(0, (3, 2)))
t(121.5, 22.0, 'Loss', 6.8, w='bold', ha='left'); t(121.5, 19.0, 'training only; target y = x(t), no clean data needed', 5.4, MID, ha='left')
t(121.5, 14.2, r'pixel term:  $\hat{y}$ vs y, pixel by pixel', 5.6, ha='left')
t(121.5, 10.6, 'cell terms:  cell traces and spike heights', 5.6, ha='left')
t(121.5, 7.0, r'+ price on $\hat{y}_{\mathrm{HF}}$ (keeps it small)', 5.6, ha='left')
t(121.5, 3.9, 'inference: same pass, no loss, no masks', 5.0, LIGHT, ha='left')
arrow((146.6, 38.4), (146.6, 24.5), MID, ls=(0, (2, 1.2)))
poly([(115.0, 10.6), (119.0, 10.6)], SG, ls=(0, (2, 1.2)))
for ext in ('pdf', 'svg', 'png'):
    fig.savefig(OUT + f'figure_architecture.{ext}', dpi=600 if ext == 'png' else None)
print('ARCH4_DONE')

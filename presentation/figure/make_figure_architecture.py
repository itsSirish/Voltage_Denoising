"""DenCell overview figure (paper style, ~1/3 page): horizontal, grayscale, schematic (no real data), Liberation Sans, no italics.
Lanes: temporal branch (tokens + attention), spatial branch (rotations + dilated conv slabs + blind spot), segmentation
(training only); fusion (per-pixel network) -> T + C -> outputs (denoised movie, trace extraction); loss box (training only).
Output: presentation/figure/figure_architecture.{pdf,svg,png}"""
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle, Polygon, FancyArrowPatch, Ellipse
OUT = '/scratch/vsp7230/Voltage_Denoising/presentation/figure/'
for f in ('LiberationSans-Regular.ttf', 'LiberationSans-Bold.ttf'): font_manager.fontManager.addfont(OUT + 'fonts/' + f)
plt.rcParams.update({'font.family': 'Liberation Sans', 'pdf.fonttype': 42, 'svg.fonttype': 'none', 'axes.unicode_minus': False})
INK, MID, LIGHT, LINE = '#1A1A1A', '#5E5E5E', '#9C9C9C', '#3F3F3F'
BOX, F1, F2, F3 = '#F2F2F2', '#E3E3E3', '#CFCFCF', '#B4B4B4'
W, H = 180, 74
fig = plt.figure(figsize=(W / 25.4, H / 25.4)); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis('off')
def box(x, y, w, h, fc=BOX, ec=LINE, lw=0.6, r=1.4, ls='-', z=1):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f'round,pad=0,rounding_size={r}', fc=fc, ec=ec, lw=lw, ls=ls, zorder=z))
def t(x, y, s, size=6.2, c=INK, w='normal', ha='center', va='center'):
    ax.text(x, y, s, fontsize=size, color=c, fontweight=w, ha=ha, va=va, zorder=8)
def arrow(p0, p1, c=LINE, lw=0.6, ls='-', rad=0.0):
    ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle='-|>', mutation_scale=5, color=c, lw=lw, ls=ls, shrinkA=0, shrinkB=0,
                                 connectionstyle=f'arc3,rad={rad}', zorder=3))
def poly(pts, c=LINE, lw=0.6, ls='-'):
    ax.plot([p[0] for p in pts[:-1]], [p[1] for p in pts[:-1]], color=c, lw=lw, ls=ls, zorder=3, solid_capstyle='butt'); arrow(pts[-2], pts[-1], c, lw, ls)
def sq(x, y, s, fc=F2, ec=LINE, lw=0.5, ls='-', z=4): ax.add_patch(Rectangle((x, y), s, s, fc=fc, ec=ec, lw=lw, ls=ls, zorder=z))
def stack(x, y, s, n=3, d=1.0, fc=F2):
    for i in range(n - 1, -1, -1): sq(x + i * d, y + i * d, s, fc=fc)
def slab(x, y, w, h, dx=1.6, dy=1.0):
    ax.add_patch(Polygon([[x, y], [x + dx, y + dy], [x + dx, y + dy + h], [x, y + h]], closed=True, fc='white', ec=LINE, lw=0.5, zorder=4))
    ax.add_patch(Polygon([[x, y + h], [x + dx, y + dy + h], [x + dx + w, y + dy + h], [x + w, y + h]], closed=True, fc=F1, ec=LINE, lw=0.5, zorder=4))
    ax.add_patch(Polygon([[x + w, y], [x + w + dx, y + dy], [x + w + dx, y + dy + h], [x + w, y + h]], closed=True, fc=F2, ec=LINE, lw=0.5, zorder=4))
    ax.add_patch(Rectangle((x, y), w, h, fc='white', ec=LINE, lw=0.5, zorder=4.5))
def label(x, y, title, sub=None):
    t(x, y, title, 6.8, w='bold', ha='left')
    if sub: t(x, y - 3.0, sub, 5.6, MID, ha='left')

# ---------------- input ----------------
stack(3.0, 31.0, 11.0, n=3, d=1.3)
t(9.8, 27.8, 'noisy movie x', 6.0); t(9.8, 25.2, '(reconstructed)', 5.2, MID)
ax.plot([17.8, 20.0], [37.0, 37.0], color=LINE, lw=0.6, zorder=3); ax.plot([20.0, 20.0], [61.0, 13.0], color=LINE, lw=0.6, zorder=3)
for yy in (61.0, 37.0): arrow((20.0, yy), (23.0, yy))
arrow((20.0, 13.0), (23.0, 13.0), MID, ls=(0, (2, 1.2)))

# ---------------- lane 1: temporal branch ----------------
box(23, 50.5, 92, 22)
label(25.5, 70.0, 'Temporal branch', 'transformer; frame t withheld')
fs = 2.9
for i in range(9):
    xx = 26.5 + i * (fs + 0.45)
    if i == 4: sq(xx, 55.0, fs, fc='white', ec=MID, ls=(0, (1.5, 1.0)))
    else: sq(xx, 55.0, fs, fc=F2)
t(26.5 + 4 * (fs + 0.45) + fs / 2, 53.2, 't', 5.2, MID)
arrow((57.6, 56.5), (61.5, 56.5))
tk = 2.0; gx0, gy0 = 63.0, 52.6
cx_, cy_ = gx0 + 3 * (tk + 0.9) + tk / 2, gy0 + 2 * (tk + 1.2) + tk / 2
for r in range(3):
    for c in range(7):
        xx, yy = gx0 + c * (tk + 0.9), gy0 + r * (tk + 1.2)
        ax.add_patch(Rectangle((xx, yy), tk, tk, fc=(F3 if (r == 2 and c == 3) else 'white'), ec=LINE, lw=0.45, zorder=5))
        if not (r == 2 and c == 3) and (c in (0, 2, 3, 4, 6) or r == 2):
            ax.add_patch(FancyArrowPatch((cx_, cy_), (xx + tk / 2, yy + tk / 2), arrowstyle='-', lw=0.3, color=LIGHT,
                                         connectionstyle='arc3,rad=0.25', zorder=4))
t(gx0 + 3.5 * (tk + 0.9), 62.6, 'attention over time and space', 5.2, MID)
arrow((83.6, 56.5), (88.0, 56.5))
box(88.0, 53.4, 14.0, 6.6, fc=F1, ec=LINE, lw=0.5, r=0.8, z=4); t(95.0, 56.7, 'decoder', 5.6)
arrow((102.0, 56.7), (105.5, 56.7))
sq(105.6, 53.6, 6.2, fc=F2); t(108.7, 56.7, 'T', 6.6, w='bold')

# ---------------- lane 2: spatial branch ----------------
box(23, 26.5, 92, 22)
label(25.5, 46.0, 'Spatial branch', 'blind-spot CNN on frame t')
sq(26.5, 30.0, 6.0, fc=F2); t(29.5, 28.4, 'frame t', 5.0, MID, va='top')
arrow((33.2, 33.0), (36.0, 33.0))
for k, ang in enumerate((0, 90, 180, 270)):
    xx, yy = 36.5 + (k % 2) * 4.4, 30.2 + (k // 2) * 4.4
    sq(xx, yy, 3.6, fc=F2, lw=0.4)
    mx, my = {0: (xx, yy + 3.6), 90: (xx + 3.6, yy + 3.6), 180: (xx + 3.6, yy), 270: (xx, yy)}[ang]
    ax.add_patch(Polygon([[mx, my], [mx + (1.2 if mx == xx else -1.2), my], [mx, my + (1.2 if my == yy else -1.2)]], closed=True, fc=INK, ec='none', zorder=5))
t(40.7, 28.4, 'rotate ×4', 5.0, MID, va='top')
arrow((45.6, 33.6), (48.5, 33.6))
for k in range(5): slab(49.0 + k * 4.6, 29.6, 2.4, 8.2)
t(60.0, 28.4, '5 dilated 3×3 conv layers', 5.0, MID, va='top')
arrow((73.4, 33.6), (76.0, 33.6))
stack(76.5, 29.8, 6.0, n=4, d=0.9, fc=F2)
t(81.0, 28.4, '32 features', 5.0, MID, va='top')
n, c_ = 13, 0.58; bx, by = 90.4, 29.8
for i in range(n):
    for j in range(n):
        hid = abs(i - 6) <= 4 and abs(j - 6) <= 4
        fc = INK if (i == 6 and j == 6) else (F3 if hid else 'white')
        ax.add_patch(Rectangle((bx + j * c_, by + i * c_), c_, c_, fc=fc, ec=LIGHT, lw=0.2, zorder=4))
t(bx + n * c_ / 2, 28.4, 'own 9×9 hidden', 5.0, MID, va='top')
arrow((99.0, 33.6), (105.5, 33.6))
sq(105.6, 30.5, 6.2, fc=F2); t(108.7, 33.6, 'F', 6.6, w='bold')

# ---------------- lane 3: segmentation (training only) ----------------
box(23, 2.5, 92, 22, fc='white', ec=MID, ls=(0, (3, 2)))
label(25.5, 22.0, 'Segmentation', 'cell masks: hand-drawn, NMF or Cellpose; training only')
sq(27.0, 4.6, 10.0, fc=F1)
for (ex, ey) in [(29.5, 7.2), (33.0, 6.6), (31.4, 10.6), (35.0, 11.4), (28.6, 12.0)]:
    ax.add_patch(Ellipse((ex, ey), 2.4, 2.0, fc=F3, ec='none', zorder=5))
arrow((38.0, 9.6), (44.0, 9.6))
sq(44.5, 4.6, 10.0, fc='white')
for (ex, ey) in [(47.0, 7.2), (50.5, 6.6), (48.9, 10.6), (52.5, 11.4), (46.1, 12.0)]:
    ax.add_patch(Ellipse((ex, ey), 2.4, 2.0, fc='none', ec=INK, lw=0.6, zorder=5))
t(57.0, 9.6, 'masks', 6.0, ha='left')

# ---------------- fusion, sum ----------------
poly([(112.0, 56.7), (116.0, 56.7), (116.0, 47.2), (119.0, 47.2)])
poly([(112.0, 33.6), (116.0, 33.6), (116.0, 41.0), (119.0, 41.0)])
box(119.0, 34.5, 22.0, 18.0)
t(130.0, 50.2, 'Fusion', 6.8, w='bold'); t(130.0, 47.2, 'per pixel', 5.4, MID)
cols = [(122.6, 4), (127.2, 5), (131.8, 4), (136.4, 1)]
pts = [[(cx, y_) for y_ in (np.linspace(37.0, 44.2, nn) if nn > 1 else [40.6])] for cx, nn in cols]
for a, b in zip(pts[:-1], pts[1:]):
    for p in a:
        for q in b: ax.plot([p[0], q[0]], [p[1], q[1]], color=LIGHT, lw=0.25, zorder=4)
for col in pts:
    for p in col: ax.add_patch(Circle(p, 0.65, fc='white', ec=LINE, lw=0.45, zorder=5))
arrow((141.0, 40.6), (144.4, 40.6)); t(142.7, 42.6, 'C', 6.2, w='bold')
ax.add_patch(Circle((146.6, 40.6), 2.2, fc='white', ec=LINE, lw=0.6, zorder=5)); t(146.6, 40.65, '+', 7.5, w='bold')
poly([(116.0, 56.7), (146.6, 56.7), (146.6, 42.8)])
arrow((148.8, 40.6), (151.8, 40.6))

# ---------------- outputs ----------------
box(151.8, 26.5, 26.5, 46.0, fc='white', ec=LINE)
t(165.0, 70.0, 'Outputs', 6.8, w='bold')
stack(155.0, 54.0, 9.0, n=3, d=1.1, fc=F2); t(168.0, 59.0, 'denoised\nmovie', 5.4, MID, ha='left')
box(154.8, 29.0, 21.0, 19.5, fc=BOX, ec=LINE, lw=0.5, r=0.8, z=2)
t(165.3, 46.2, 'cell traces', 5.6, MID)
tt = np.linspace(0, 1, 300)
for i, sp in enumerate(([0.28, 0.71], [0.15, 0.52, 0.86], [0.40, 0.63])):
    y0 = 39.6 - i * 4.4; tr = 0.1 * np.sin(2 * np.pi * 9 * tt + i)
    for s_ in sp: tr = tr + 2.6 * np.exp(-((tt - s_) / 0.006) ** 2)
    ax.plot(156.4 + tt * 17.8, y0 + tr, color=INK, lw=0.45, zorder=5)
arrow((159.6, 53.0), (159.6, 48.6))

# ---------------- loss (training only) ----------------
box(119.0, 2.5, 59.3, 22.0, fc='white', ec=MID, ls=(0, (3, 2)))
t(121.5, 22.0, 'Loss', 6.8, w='bold', ha='left'); t(121.5, 19.0, 'training only; no clean data needed', 5.6, MID, ha='left')
t(121.5, 13.6, 'pixel term: output vs the noisy frame x(t)', 5.6, ha='left')
t(121.5, 9.6, 'cell terms: cell traces and spike heights', 5.6, ha='left')
t(121.5, 5.6, 'inference uses neither the loss nor the masks', 5.2, LIGHT, ha='left')
arrow((146.6, 38.4), (146.6, 24.5), MID, ls=(0, (2, 1.2)))
poly([(115.0, 9.6), (119.0, 9.6)], MID, ls=(0, (2, 1.2)))
for ext in ('pdf', 'svg', 'png'):
    fig.savefig(OUT + f'figure_architecture.{ext}', dpi=600 if ext == 'png' else None)
print('ARCH3_DONE')

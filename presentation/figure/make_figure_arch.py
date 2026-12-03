"""DenCell architecture diagram (paper style): vertical, minimal, greyscale with muted accents. No data needed.
Output: presentation/figure/figure_architecture.{pdf,svg,png}"""
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle, FancyArrowPatch
plt.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['Arial', 'Helvetica', 'Liberation Sans', 'DejaVu Sans'],
                     'pdf.fonttype': 42, 'svg.fonttype': 'none', 'mathtext.default': 'it'})
OUT = '/scratch/vsp7230/Voltage_Denoising/presentation/figure/'
INK, GREY, LINE, FILL, FRAME = '#1E1E1E', '#6E6E6E', '#4D4D4D', '#F3F3F3', '#D6D6D6'
TB, SB = '#1F5A96', '#A4431C'          # muted blue (temporal), muted rust (spatial) for headers and arrows only
W, H = 110, 150
fig = plt.figure(figsize=(W / 25.4, H / 25.4)); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis('off')

def box(x, y, w, h, fc=FILL, ec=LINE, lw=0.7, r=1.8, ls='-'):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f'round,pad=0,rounding_size={r}', fc=fc, ec=ec, lw=lw, ls=ls, zorder=1))
def t(x, y, s, size=7, c=INK, w='normal', ha='center', va='center', st='normal'):
    ax.text(x, y, s, fontsize=size, color=c, fontweight=w, ha=ha, va=va, fontstyle=st, zorder=5)
def frame(x, y, s, label='', dashed=False, fc=FRAME, size=5.8):
    ax.add_patch(Rectangle((x, y), s, s, fc='white' if dashed else fc, ec=GREY if dashed else LINE, lw=0.6,
                           ls=(0, (2, 1.4)) if dashed else '-', zorder=3))
    if label: t(x + s / 2, y + s / 2, label, size, GREY if dashed else INK, st='italic')
def stack(x, y, s, label, n=3, d=1.2):
    for i in range(n - 1, -1, -1): frame(x + i * d, y + i * d, s, label if i == 0 else '')
def arrow(p0, p1, c=LINE, lw=0.75, ls='-', rad=0.0):
    ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle='-|>', mutation_scale=6, color=c, lw=lw, ls=ls, shrinkA=0, shrinkB=0,
                                 connectionstyle=f'arc3,rad={rad}', zorder=2))
def path(pts, c=LINE, lw=0.75, ls='-'):
    xs, ys = zip(*pts[:-1]); ax.plot(list(xs) + [pts[-2][0]], list(ys) + [pts[-2][1]], color=c, lw=lw, ls=ls, zorder=2, solid_capstyle='butt')
    arrow(pts[-2], pts[-1], c, lw, ls)

# ---- input window ----
t(W / 2, 146, 'Input window', 7.5, w='bold')
fs, gap = 9.5, 2.2; labels = ['t − 4', '…', 't', '…', 't + 4']; x0 = W / 2 - (5 * fs + 4 * gap) / 2
for i, lab in enumerate(labels):
    xx = x0 + i * (fs + gap)
    if lab == '…': t(xx + fs / 2, 134.5 + fs / 2, '…', 8, GREY)
    else: frame(xx, 134.5, fs, lab, size=6.2)
t(W / 2, 131.2, 'noisy frames  x(t − 4) … x(t + 4)', 6.2, GREY)
xc_t = x0 + 2 * (fs + gap) + fs / 2

# ---- branches ----
path([(W / 2, 129), (W / 2, 126), (28.5, 126), (28.5, 120.5)], TB)
path([(W / 2, 126), (81.5, 126), (81.5, 120.5)], SB)
t(27, 123.4, 'frames t ± 1…4', 5.8, TB, ha='right')
t(83, 123.4, 'frame t', 5.8, SB, ha='left')
# temporal
box(4, 84, 49, 36.5)
t(28.5, 116.2, 'Temporal branch', 7.5, TB, w='bold'); t(28.5, 112.3, 'transformer over 8 neighbouring frames', 5.8, GREY)
s_ = 4.3
for i in range(9):
    frame(8.6 + i * (s_ + 0.55), 100, s_, 't' if i == 4 else '', dashed=(i == 4), size=5)
t(28.5, 97.0, 'frame t withheld', 5.8, GREY, st='italic')
t(28.5, 89.0, 'T', 8, TB, st='italic'); t(28.5, 86.3, 'temporal estimate', 5.6, GREY)
# spatial
box(57, 84, 49, 36.5)
t(81.5, 116.2, 'Spatial branch', 7.5, SB, w='bold'); t(81.5, 112.3, 'blind-spot CNN on frame t', 5.8, GREY)
n, c_ = 11, 1.05; gx, gy = 81.5 - n * c_ / 2, 97.6
for i in range(n):
    for j in range(n):
        hid = abs(i - 5) <= 4 and abs(j - 5) <= 4
        if abs(i - 5) <= 4 and abs(j - 5) <= 4 and not (i == 5 and j == 5) and not hid: pass
        fc = '#3A3A3A' if (i == 5 and j == 5) else ('#CFCFCF' if hid else 'white')
        ax.add_patch(Rectangle((gx + j * c_, gy + i * c_), c_, c_, fc=fc, ec='#B5B5B5', lw=0.2, zorder=3))
t(81.5, 95.3, 'own 9 × 9 neighbourhood hidden', 5.8, GREY, st='italic')
t(81.5, 89.0, 'F', 8, SB, st='italic'); t(81.5, 86.3, 'spatial features', 5.6, GREY)

# ---- fusion ----
arrow((28.5, 84), (40, 74.5), TB); arrow((81.5, 84), (70, 74.5), SB)
box(30, 60, 50, 14.5)
t(55, 70.0, 'Fusion', 7.5, w='bold'); t(55, 66.0, 'per-pixel network compares T with F', 5.8, GREY); t(55, 62.6, 'and outputs a correction C', 5.8, GREY)
# ---- sum and output ----
ax.add_patch(Circle((55, 50), 2.8, fc='white', ec=LINE, lw=0.8, zorder=4)); t(55, 50.1, '+', 9, w='bold')
arrow((55, 60), (55, 52.8)); t(57, 56.3, 'C', 7, st='italic', ha='left')
path([(28.5, 84), (12, 84), (12, 50), (52.2, 50)], TB); t(13.5, 52, 'T', 7, TB, st='italic', ha='left')
arrow((55, 47.2), (55, 42))
frame(49, 30, 12, 'ŷ', size=7.5)
t(64, 37.5, 'denoised frame', 6.5, ha='left'); t(64, 34.0, 'ŷ = T + C', 6.5, ha='left', st='italic')

# ---- training only ----
box(4, 3, 102, 23, fc='white', ec=GREY, lw=0.7, ls=(0, (3, 2)))
t(8, 23.2, 'Training only', 6.8, w='bold', ha='left')
ax.add_patch(Circle((55, 13.5), 4.2, fc=FILL, ec=LINE, lw=0.8, zorder=4)); t(55, 13.6, 'ℒ', 9, st='normal')
arrow((55, 30), (55, 17.7))
frame(13, 9.5, 8, 'x(t)', size=5.8); t(17, 6.5, 'noisy target', 5.6, GREY)
arrow((21.5, 13.5), (50.8, 13.5))
t(33, 16.0, 'pixel term', 5.6, GREY)
for i, lab in enumerate(['hand', 'NMF', 'Cellpose']):
    xx = 72 + i * 10.5; frame(xx, 11, 7.5, '', fc='#E7E7E7'); t(xx + 3.75, 8.2, lab, 5.4, GREY)
t(87.8, 21.0, 'cell masks', 6.0)
arrow((71.5, 14.8), (59.2, 14.0), GREY, ls=(0, (2, 1.4))); t(65.5, 16.9, 'cell terms', 5.6, GREY)

for ext in ('pdf', 'svg', 'png'):
    fig.savefig(OUT + f'figure_architecture.{ext}', dpi=600 if ext == 'png' else None)
print('ARCH_DONE')

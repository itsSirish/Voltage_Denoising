"""Figure 1 v3 (journal schematic, 180 x 100 mm): minimal text, icons + real data thumbnails.
Real data: run12 held-out acquisition 17, ROI 7 spike at frame 1651; model run12/hand_masks/tiny_B_20261101."""
import sys, json, numpy as np, torch, tifffile
from scipy.ndimage import binary_erosion
sys.path.insert(0, '/scratch/vsp7230/Voltage_Denoising/code/analysis')
from pi_common import R, MAIN, load_data, build, padded_norm, windows, decompose, centroid
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle, Polygon, FancyArrowPatch
plt.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['Arial', 'Helvetica', 'Liberation Sans', 'DejaVu Sans'],
                     'pdf.fonttype': 42, 'svg.fonttype': 'none', 'mathtext.default': 'it'})
OUT = R + 'presentation/figure/'
TB, SB, FU, INK, GREY = '#0072B2', '#D55E00', '#6A51A3', '#1F1F1F', '#7A7A7A'
TBL, SBL, FUL = '#E6F0F7', '#FBEDE4', '#EEEAF5'

# ---------------- data ----------------
m17, hand, ev = load_data(); Tn, H0, W0 = m17.shape
m, info = build(*MAIN); P, py, px = padded_norm(m17, info); k = info['k']; sd, mu = info['std'], info['mean']
t0 = 1651; cy, cx = centroid(hand[7]); s = 22
crop = lambda a: a[cy - s:cy + s, cx - s:cx + s]
cs = lambda a, j=0: a[j, :, py:py + H0, px:px + W0].cpu().numpy()
FR = list(range(t0 - 4, t0 + 5))
y, T, F, C = decompose(m, windows(P, FR, info), k)
j0 = FR.index(t0)
Tim = crop(cs(T, j0)[0] * sd + mu); Cim = crop(cs(C, j0)[0] * sd); Oim = {t: crop(cs(T + C, j)[0] * sd + mu) for j, t in enumerate(FR)}
RAW = {t: crop(m17[t]) for t in range(t0 - 6, t0 + 7)}
Fm = cs(F, j0); var = Fm[:, cy - s:cy + s, cx - s:cx + s].var((1, 2)); feats = [crop(Fm[c]) for c in np.argsort(-var)[:3]]
mean_img = m17[::10].mean(0)
def outline(masks, color):
    b = crop(mean_img); lo, hi = np.percentile(b, 1), np.percentile(b, 99.5); g = np.clip((b - lo) / (hi - lo), 0, 1)
    rgb = np.stack([g] * 3, -1) * 0.9; col = np.array(matplotlib.colors.to_rgb(color))
    for mk in masks:
        mk = crop(mk) > 0
        if mk.sum() > 4: rgb[mk & ~binary_erosion(mk)] = col
    return rgb
def stack(p):
    a = tifffile.imread(p); return a if a.ndim == 3 else np.stack([a == v for v in np.unique(a) if v != 0])
MASKS = [outline(hand, '#F0C000'),
         outline(stack(R + 'data/run12/masks/nmf_cofiring_footprints.tif'), '#009E73'),
         outline(stack(R + 'data/run12/masks/cellpose_masks.tif'), '#56B4E9')]
rlo, rhi = np.percentile(RAW[t0], 1), np.percentile(RAW[t0], 99.6)
olo, ohi = np.percentile(Oim[t0], 1), np.percentile(Oim[t0], 99.7)
cv = np.abs(Cim).max()

# ---------------- canvas (mm) ----------------
Wm, Hm = 180, 100
fig = plt.figure(figsize=(Wm / 25.4, Hm / 25.4)); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, Wm); ax.set_ylim(0, Hm); ax.axis('off')
def rbox(x, y, w, h, fc, ec, lw=0.6, r=1.5, z=1, ls='-'):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f'round,pad=0,rounding_size={r}', fc=fc, ec=ec, lw=lw, zorder=z, ls=ls))
def t(x, y, s, size=6.5, c=INK, w='normal', ha='center', va='center', st='normal', z=6):
    ax.text(x, y, s, fontsize=size, color=c, fontweight=w, ha=ha, va=va, fontstyle=st, zorder=z)
def im(a, x, y, w, h, cmap='gray', vmin=None, vmax=None, ec='#4A4A4A', lw=0.4, z=3):
    ax.imshow(a, extent=[x, x + w, y, y + h], cmap=cmap, vmin=vmin, vmax=vmax, interpolation='bilinear', aspect='auto', zorder=z)
    ax.add_patch(Rectangle((x, y), w, h, fc='none', ec=ec, lw=lw, zorder=z + 0.5))
def arr(p0, p1, c=INK, lw=0.7, ls='-', rad=0.0, z=2):
    ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle='-|>', mutation_scale=5.5, color=c, lw=lw, ls=ls, connectionstyle=f'arc3,rad={rad}', shrinkA=0, shrinkB=0, zorder=z))
def line(xs, ys, c=INK, lw=0.7, ls='-', z=2): ax.plot(xs, ys, color=c, lw=lw, ls=ls, zorder=z, solid_capstyle='round')
def letter(x, y, L): t(x, y, L, 9, w='bold', ha='left', va='top')

# ================= a: architecture =================
letter(0.5, 99.5, 'a')
# input movie stack
for i in range(4, -1, -1):
    im(RAW[t0 - 2 + i], 4 + i * 1.5, 61 + i * 1.5, 15, 15, vmin=rlo, vmax=rhi, lw=0.35)
t(13.5, 57.5, 'noisy movie', 6.5); t(13.5, 54.5, '$x$', 7.5, st='italic')
line([26, 29], [72, 72]); line([29, 29], [86, 64])
# ---- temporal path ----
arr((29, 86), (33, 86), TB)
fw, gap = 3.0, 0.45
for i, tt in enumerate(range(t0 - 4, t0 + 5)):
    xx = 33.5 + i * (fw + gap)
    if tt == t0:
        ax.add_patch(Rectangle((xx, 84.5), fw, fw, fc='white', ec=TB, lw=0.5, ls=(0, (1.5, 1)), zorder=3))
    else:
        im(RAW[tt], xx, 84.5, fw, fw, vmin=rlo, vmax=rhi, lw=0.3)
t(33.5 + 4 * (fw + gap) + fw / 2, 82.3, '$t$', 6.5, TB)
t(33.5 + 4.5 * (fw + gap), 91, 'frames $t-4 … t+4$, $t$ withheld', 6, TB)
arr((64.5, 86), (69, 86), TB)
# transformer block: three token layers with attention arcs
rbox(69, 74, 22, 22.5, TBL, TB, lw=0.7)
for L in range(3):
    yy = 76.5 + L * 5
    for q in range(6):
        ax.add_patch(Rectangle((72 + q * 2.8, yy), 2.0, 2.0, fc=TB if (L == 2 and q == 2) else 'white', ec=TB, lw=0.4, zorder=4, alpha=1))
    if L < 2:
        for q in range(6):
            line([73 + 2 * 2.8, 73 + q * 2.8], [yy + 5, yy + 2.0], c=TB, lw=0.25, z=3)
t(80, 94.3, 'Transformer', 6.5, TB, w='bold')
arr((91, 86), (96, 86), TB)
im(Tim, 96, 79, 14, 14, vmin=olo, vmax=ohi, ec=TB, lw=0.6); t(103, 95.3, '$T$', 7.5, TB, st='italic')
# ---- spatial path ----
arr((29, 64), (33, 64), SB)
im(RAW[t0], 33.5, 57.5, 13, 13, vmin=rlo, vmax=rhi, ec=SB, lw=0.6); t(40, 54.5, '$x(t)$', 6.5, SB)
arr((47, 64), (52, 64), SB)
# CNN block: four slabs in perspective + blind-spot badge
rbox(52, 54, 39, 17.5, SBL, SB, lw=0.7)
for L in range(4):
    x0 = 56 + L * 6.2; hgt = 9.3 - L * 0.4
    ax.add_patch(Polygon([[x0, 57.5], [x0 + 3.2, 59.0], [x0 + 3.2, 59.0 + hgt], [x0, 57.5 + hgt]], closed=True, fc='white', ec=SB, lw=0.5, zorder=4))
    if L < 3: arr((x0 + 3.6, 64.5), (x0 + 5.8, 64.5), SB, lw=0.45)
gx, gy, n, c_ = 82.5, 59.5, 7, 1.0
for i in range(n):
    for j in range(n):
        hidden = abs(i - 3) <= 1 and abs(j - 3) <= 1
        ax.add_patch(Rectangle((gx + j * c_, gy + i * c_), c_, c_, fc=('#5A5A5A' if (i == 3 and j == 3) else ('#C9C9C9' if hidden else 'white')), ec=SB, lw=0.18, zorder=4))
t(86, 57.3, 'blind spot', 5.3, SB)
t(71.5, 69.6, 'Blind-spot CNN', 6.5, SB, w='bold')
arr((91, 64), (96, 64), SB)
for i, fm in enumerate(feats[::-1]):
    im(fm, 96 + i * 1.6, 58 + i * 1.6, 11, 11, cmap='magma', ec=SB, lw=0.4)
t(103, 54.5, 'features', 6.0, SB)
# ---- fusion ----
arr((110.5, 86), (118.5, 77.5), TB, rad=-0.25); arr((112, 65), (118.5, 71), SB, rad=0.25)
ax.add_patch(Circle((122, 74), 4.2, fc=FUL, ec=FU, lw=0.8, zorder=4)); t(122, 74, 'Fusion', 5.6, FU, w='bold')
arr((126.2, 74), (130.5, 74), FU)
im(Cim, 130.5, 67.5, 13, 13, cmap='RdBu_r', vmin=-cv, vmax=cv, ec=FU, lw=0.6); t(137, 82.6, '$C$', 7.5, FU, st='italic')
ax.add_patch(Circle((149, 74), 2.4, fc='white', ec=INK, lw=0.7, zorder=4)); t(149, 74.1, '+', 8, w='bold')
arr((143.5, 74), (146.6, 74), FU)
line([110.5, 149], [90.5, 90.5], c=TB, lw=0.6); arr((149, 90.5), (149, 76.4), TB)
arr((151.4, 74), (155, 74))
for i in range(4, -1, -1):
    im(Oim[t0 - 2 + i], 155.5 + i * 1.5, 64 + i * 1.5, 14, 14, vmin=olo, vmax=ohi, lw=0.35)
t(166.5, 60.5, 'denoised movie', 6.5); t(166.5, 57.5, '$\\hat{y} = T + C$', 7, st='italic')

# ================= b: blind spot (measured receptive field) =================
letter(0.5, 49, 'b')
rf = np.load(R + 'experiments/pi_questions/filters_rf.npz')['rf1651']
w_ = 34; rfc = np.abs(rf[cy - w_:cy + w_ + 1, cx - w_:cx + w_ + 1]); rfc = rfc / np.percentile(rfc[rfc > 0], 99)
bx0, by0, bs = 7, 5, 34
ax.imshow(np.clip(rfc, 0, 1), extent=[bx0, bx0 + bs, by0, by0 + bs], cmap='Oranges', vmin=0, vmax=1, interpolation='nearest', aspect='auto', zorder=3)
ax.add_patch(Rectangle((bx0, by0), bs, bs, fc='none', ec='#4A4A4A', lw=0.4, zorder=4))
px_ = bs / (2 * w_ + 1); cx_ = bx0 + bs / 2; cy_ = by0 + bs / 2
ax.add_patch(Rectangle((cx_ - 4.5 * px_, cy_ - 4.5 * px_), 9 * px_, 9 * px_, fc='none', ec=INK, lw=0.6, ls=(0, (1.5, 1)), zorder=5))
ax.add_patch(Rectangle((cx_ - 0.5 * px_, cy_ - 0.5 * px_), px_, px_, fc=INK, ec=INK, lw=0.3, zorder=5))
yy7, xx7 = np.nonzero(hand[7][cy - w_:cy + w_ + 1, cx - w_:cx + w_ + 1])
t(bx0 + bs / 2, 44.6, 'what one output pixel uses', 6.2)
t(bx0 + bs / 2, 41.6, 'from frame $t$ (dotted: own 9 × 9, never seen)', 5.6)
t(bx0 + bs / 2, 2.3, 'measured weights (held-out data)', 5.4, GREY)

# ================= c: self-supervised training =================
letter(48, 49, 'c')
im(Oim[t0], 55, 24, 13, 13, vmin=olo, vmax=ohi); t(61.5, 39.5, '$\\hat{y}(t)$', 6.8, st='italic')
im(RAW[t0], 55, 6, 13, 13, vmin=rlo, vmax=rhi); t(61.5, 21.0, '$x(t)$  noisy target', 6.2)
ax.add_patch(Circle((79, 21.5), 4.0, fc='#F2F2F2', ec=INK, lw=0.7, zorder=4)); t(79, 21.6, '$\\mathcal{L}$', 9)
arr((68.5, 30.5), (75.6, 23.6)); arr((68.5, 12.5), (75.6, 19.4))
for i, rgb in enumerate(MASKS):
    im(rgb, 88 + i * 9.5, 30, 8.5, 8.5, ec='#7A7A7A')
t(102, 41.5, 'cell masks (training only)', 6.0)
t(92.2, 28.3, 'hand', 5.3, GREY); t(101.7, 28.3, 'NMF', 5.3, GREY); t(111.2, 28.3, 'Cellpose', 5.3, GREY)
arr((101.5, 27.0), (83.3, 22.5), GREY, ls=(0, (2, 1.2)), rad=0.15)
t(98, 14.5, 'pixel term + cell terms', 6.0)
t(98, 10.5, 'no clean data needed', 5.6, GREY, st='italic')

# ================= d: result filmstrip =================
letter(120, 49, 'd')
fs, fg = 9.3, 0.55; x0 = 130
for i, dt in enumerate(range(-2, 3)):
    xx = x0 + i * (fs + fg)
    im(RAW[t0 + dt], xx, 25, fs, fs, vmin=rlo, vmax=rhi, lw=0.3)
    im(Oim[t0 + dt], xx, 12.5, fs, fs, vmin=olo, vmax=ohi, lw=0.3)
    t(xx + fs / 2, 37.4, f'{dt:+d}' if dt else '$t$', 5.6, GREY)
t(128.8, 29.65, 'raw', 6.2, ha='right'); t(128.8, 17.15, 'DenCell', 6.2, ha='right')
line([x0, x0 + 5 * fs + 4 * fg], [10.6, 10.6], c=GREY, lw=0.5); t(x0 + (5 * fs + 4 * fg) / 2, 8.4, 'frames (2.3 ms apart)', 5.6, GREY)
t(x0 + (5 * fs + 4 * fg) / 2, 43.5, 'one spike, held-out recording', 6.0)

for ext in ('pdf', 'svg', 'png'):
    fig.savefig(OUT + f'figure1_v3.{ext}', dpi=600 if ext == 'png' else None)
print('FIG_V3_DONE')

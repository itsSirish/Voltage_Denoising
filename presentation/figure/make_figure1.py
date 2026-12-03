"""Figure 1 (journal, 180 x 205 mm): DenCell overview. Vertical flow (from the August 'approach_vertical' figure) with the
senior's pipeline elements (acquisition strip, masks feeding only the loss, outputs), and the PI's corrections (fusion is a
separate stage comparing T with the spatial estimate S). Real data: run12 held-out acquisition 17, frame 1651 (ROI 7 spike),
model run12/hand_masks/tiny_B_20261101. Run as a Slurm job (CPU)."""
import sys, json, numpy as np, torch, tifffile
from scipy.ndimage import binary_erosion
sys.path.insert(0, '/scratch/vsp7230/Voltage_Denoising/code/analysis')
from pi_common import R, O, MAIN, load_data, build, padded_norm, windows, decompose, centroid
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle
plt.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['Arial', 'Helvetica', 'Liberation Sans', 'DejaVu Sans'],
                     'pdf.fonttype': 42, 'svg.fonttype': 'none', 'mathtext.default': 'regular'})
OUT = R + 'presentation/figure/'
TB, SB, FU, INK, GREY, FILL = '#2B63A6', '#C51B7D', '#6A3D9A', '#222222', '#6B6B6B', '#F4F4F2'

# ---------------- data ----------------
m17, hand, ev = load_data(); Tn, H0, W0 = m17.shape
m, info = build(*MAIN); P, py, px = padded_norm(m17, info); k = info['k']; sd, mu = info['std'], info['mean']
wS = torch.tensor(json.load(open(O + 'mismatch.json'))['readout_weights_main'])
t0 = 1651; cy, cx = centroid(hand[7]); s = 26
crop = lambda a: a[max(0, cy - s):cy + s, max(0, cx - s):cx + s]
cs = lambda a: a[0, 0, py:py + H0, px:px + W0].cpu().numpy()
y, T, F, C = decompose(m, windows(P, [t0], info), k)
S = (F.permute(0, 2, 3, 1).cpu() @ wS[:-1] + wS[-1])[:, None]
IM = dict(T=crop(cs(T) * sd + mu), S=crop(cs(S) * sd + mu), C=crop(cs(C) * sd), O=crop(cs(T + C) * sd + mu))
IM['D'] = IM['S'] - IM['T']
RAW = [crop(m17[t0 + d]) for d in range(-4, 5)]
mi = m17[::10].mean(0); mm = np.where(hand[7], mi, -np.inf); by, bx = np.unravel_index(np.argmax(mm), mm.shape)
PATCH = (slice(by - 1, by + 2), slice(bx - 1, bx + 2))
fr = list(range(1626, 1681)); tr_raw = m17[fr][:, PATCH[0], PATCH[1]].mean((1, 2)); tr_den = []
for i in range(0, len(fr), 8):
    ts = fr[i:i + 8]; y_, T_, F_, C_ = decompose(m, windows(P, ts, info), k)
    o = ((T_ + C_)[:, 0, py:py + H0, px:px + W0].cpu().numpy() * sd + mu); tr_den += list(o[:, PATCH[0], PATCH[1]].mean((1, 2)))
tr_den = np.array(tr_den)
mean_img = m17[::10].mean(0); r0, r1, c0, c1 = max(0, cy - 70), min(H0, cy + 70), max(0, cx - 110), min(W0, cx + 110)
def outline_rgb(masks, color):
    base = mean_img[r0:r1, c0:c1]; lo, hi = np.percentile(base, 1), np.percentile(base, 99.5)
    g = np.clip((base - lo) / (hi - lo), 0, 1); rgb = np.stack([g, g, g], -1) * 0.85
    col = np.array(matplotlib.colors.to_rgb(color))
    for mk in masks:
        mk = mk[r0:r1, c0:c1] > 0
        if mk.sum() < 5: continue
        edge = mk & ~binary_erosion(mk, iterations=1); rgb[edge] = col
    return rgb
def load_stack(p):
    a = tifffile.imread(p); return a if a.ndim == 3 else np.stack([a == v for v in np.unique(a) if v != 0])
MASKS = [('hand-drawn', outline_rgb(hand, '#FFC20A')),
         ('NMF co-firing', outline_rgb(load_stack(R + 'data/run12/masks/nmf_cofiring_footprints.tif'), '#40B0A6')),
         ('Cellpose', outline_rgb(load_stack(R + 'data/run12/masks/cellpose_masks.tif'), '#E66100'))]

# ---------------- drawing helpers (millimetre coordinates) ----------------
Wmm, Hmm = 180, 205
fig = plt.figure(figsize=(Wmm / 25.4, Hmm / 25.4)); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, Wmm); ax.set_ylim(0, Hmm); ax.axis('off')
def box(x, y, w, h, fc=FILL, ec='#9A9A9A', lw=0.6, r=1.6, z=1, ls='-'):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f'round,pad=0,rounding_size={r}', fc=fc, ec=ec, lw=lw, zorder=z, ls=ls))
def tx(x, y, s, size=6.5, w='normal', c=INK, ha='left', va='top', st='normal', z=5):
    ax.text(x, y, s, fontsize=size, fontweight=w, color=c, ha=ha, va=va, fontstyle=st, zorder=z, linespacing=1.25)
def img(a, x, y, w, h, cmap='gray', vmin=None, vmax=None, ec='#555555', z=3):
    ax.imshow(a, extent=[x, x + w, y, y + h], cmap=cmap, vmin=vmin, vmax=vmax, interpolation='bilinear', aspect='auto', zorder=z)
    ax.add_patch(Rectangle((x, y), w, h, fc='none', ec=ec, lw=0.5, zorder=z + 1))
def arrow(pts, c=INK, lw=0.7, head=True, ls='-'):
    pts = np.array(pts, float)
    if len(pts) > 2: ax.plot(pts[:-1, 0], pts[:-1, 1], color=c, lw=lw, zorder=2, ls=ls, solid_capstyle='butt')
    ax.annotate('', xy=pts[-1], xytext=pts[-2], arrowprops=dict(arrowstyle='-|>' if head else '-', color=c, lw=lw, shrinkA=0, shrinkB=0, mutation_scale=5, ls=ls), zorder=2)
def letter(x, y, L): tx(x, y, L, size=9, w='bold')
vlo, vhi = np.percentile(IM['O'], 1), np.percentile(IM['O'], 99.7)
rlo, rhi = np.percentile(RAW[4], 1), np.percentile(RAW[4], 99.5)
dv = np.abs(np.concatenate([IM['D'].ravel(), IM['C'].ravel()])).max()

# ---------------- a: acquisition and reconstruction ----------------
letter(1, 204, 'a'); tx(6, 204, 'Acquisition and reconstruction', 7.5, 'bold')
box(6, 179, 26, 19, fc='#FFFFFF')
rng = np.random.default_rng(3)
for kk in range(9):
    tt = np.linspace(0, 1, 34); xs = 19 + 11.5 * np.sin(2 * np.pi * tt + kk * 0.4); ys = 181 + kk * 1.9 + rng.normal(0, 0.25, len(tt))
    ax.plot(xs, ys, '.', ms=0.9, color=GREY, zorder=3)
tx(19, 177.5, 'scattered scan samples', 5.5, c=GREY, ha='center')
arrow([(33, 188.5), (41, 188.5)]); tx(37, 187.3, 'adaptive\nkernel', 5.0, c=GREY, ha='center', va='top')
for j, d in enumerate((2, 1, 0)):
    img(RAW[2 + j], 43 + j * 1.6, 179 + j * 1.6, 15, 15, vmin=rlo, vmax=rhi)
tx(62, 196, 'noisy movie x', 6.5, 'bold'); tx(62, 192.5, '440 frames s$^{-1}$; window\nx(t−4) … x(t+4) per output', 5.5, c=GREY)

box(112, 184, 66, 16, fc='#FFFFFF', ec='#BBBBBB', lw=0.5)
tx(115, 198.5, 'Notation', 6.5, 'bold')
tx(115, 194.5, 'x(t)   measured noisy frame (training target)\nT       temporal estimate (neighbours only)\nS       spatial estimate (surround only)\nC       fusion correction;   ŷ = T + C   output', 5.5, c=INK)
# ---------------- b, c: the two branches ----------------
# input split
arrow([(51, 178), (51, 172), (40, 172), (40, 168.5)], c=TB); tx(41, 171.6, '8 neighbours (t withheld)', 5.2, c=TB, va='top')
arrow([(51, 172), (126, 172), (126, 168.5)], c=SB); tx(124, 171.6, 'frame x(t) only', 5.2, c=SB, va='top', ha='right')
letter(1, 168, 'b'); box(6, 118, 79, 50, fc='#EEF3FA', ec=TB, lw=0.8)
tx(9, 166.5, 'Temporal branch', 7.5, 'bold', TB); tx(9, 162.5, 'space-time transformer over the 8 neighbouring frames;\nframe t is never seen', 5.8, c=INK)
g = 5.0
for i in range(3):
    for j in range(3):
        idx = i * 3 + j; xx, yy = 9 + j * (g + 0.5), 156 - i * (g + 0.5) - g
        if idx == 4:
            ax.add_patch(Rectangle((xx, yy), g, g, fc='#FFFFFF', ec=GREY, lw=0.6, ls=(0, (2, 1.5)), zorder=3)); tx(xx + g / 2, yy + g / 2, 't', 6, c=GREY, ha='center', va='center', st='italic')
        else: img(RAW[idx], xx, yy, g, g, vmin=rlo, vmax=rhi)
tx(27, 155.5, 'patches → tokens; attention\nacross time, then space (×2);\ndecoder paints 16 × 16 patches', 5.5, c=GREY)
img(IM['T'], 9, 119.5, 18, 18, vmin=vlo, vmax=vhi, ec=TB); tx(29, 134, 'T  temporal estimate', 6.5, 'bold', TB); tx(29, 130.5, 'smooth in time; misses\nevents confined to frame t', 5.5, c=GREY)
letter(89, 168, 'c'); box(94, 118, 80, 50, fc='#FBEFF6', ec=SB, lw=0.8)
tx(97, 166.5, 'Spatial branch', 7.5, 'bold', SB); tx(97, 162.5, 'blind-spot CNN on frame t only; each pixel\nis estimated from its surround', 5.8, c=INK)
n, cell = 13, 1.05; gx, gy = 100, 141.5
for i in range(n):
    for j in range(n):
        inside = abs(i - 6) <= 4 and abs(j - 6) <= 4; centre = i == 6 and j == 6
        ax.add_patch(Rectangle((gx + j * cell, gy + i * cell), cell, cell, fc=('#3A3A3A' if centre else ('#D9D9D9' if inside else '#FFFFFF')), ec='#BBBBBB', lw=0.2, zorder=3))
tx(gx + n * cell / 2, gy - 0.8, 'own 9 × 9 square hidden', 5.2, c=GREY, ha='center')
tx(114, 155.5, '48 learned 3 × 3 filters in layer 1;\n5 dilated layers (gaps 1–16 px),\nrun on 4 rotations of the frame;\nreach ≈ 50 px → 32 features per pixel', 5.5, c=GREY)
img(IM['S'], 97, 119.5, 18, 18, vmin=vlo, vmax=vhi, ec=SB); tx(117, 134, 'S  spatial estimate*', 6.5, 'bold', SB); tx(117, 130.5, 'keeps the event; blurred;\nnever uses the pixel itself', 5.5, c=GREY)

# ---------------- d: fusion (separate stage) ----------------
letter(1, 112, 'd'); box(30, 82, 120, 30, fc='#F3EFF8', ec=FU, lw=0.8)
tx(33, 110.5, 'Fusion (per pixel, separate stage)', 7.5, 'bold', FU)
tx(33, 106.5, 'a small network reads T and the 32 spatial features\nat each pixel and outputs a correction C', 5.8)
arrow([(19, 118), (19, 97), (29.5, 97)], c=TB); tx(20, 116, 'T', 6.5, 'bold', TB, va='top')
arrow([(160, 118), (160, 97), (150.5, 97)], c=SB); tx(161, 116, 'features', 6, 'bold', SB, va='top')
img(IM['D'], 33, 87, 14.5, 14.5, cmap='RdBu_r', vmin=-dv, vmax=dv, ec=FU); tx(40.25, 86.3, 'mismatch S − T', 5.3, c=GREY, ha='center')
img(IM['C'], 55, 87, 14.5, 14.5, cmap='RdBu_r', vmin=-dv, vmax=dv, ec=FU); tx(62.25, 86.3, 'correction C', 5.3, c=GREY, ha='center')
tx(78, 100, 'C ≈ K · (S − T)', 7, 'bold', FU)
tx(78, 95.5, 'K ≈ 0.70 on cells during spikes\nK ≈ 0.26 on quiet cells\nK ≈ 0.02 on background', 5.8)
tx(116, 95.5, 'measured on held-out\nacquisition 17; the gain\nis set by content', 5.5, c=GREY)

# ---------------- output ----------------
ax.add_patch(Circle((90, 76.5), 2.6, fc='#FFFFFF', ec=INK, lw=0.7, zorder=4)); tx(90, 76.6, '+', 8, 'bold', ha='center', va='center')
arrow([(90, 82), (90, 79.3)]); arrow([(19, 97), (19, 76.5), (87.2, 76.5)], c=TB)
arrow([(90, 73.8), (90, 71)])
img(IM['O'], 80, 50, 20, 20, vmin=vlo, vmax=vhi, ec=INK)
tx(66, 66, 'ŷ = T + C', 8, 'bold', ha='right'); tx(66, 61.5, 'denoised frame t', 6, c=GREY, ha='right')
letter(104, 72, 'e'); tx(109, 72, 'Output: a 3 × 3-pixel patch on the ROI 7 membrane', 6.5, 'bold')
ta = fig.add_axes([109 / Wmm, 50 / Hmm, 68 / Wmm, 18 / Hmm])
tms = (np.array(fr) - fr[0]) / 0.44
ta.plot(tms, tr_raw, color='#A8A8A8', lw=0.7); ta.plot(tms, tr_den, color=INK, lw=0.9)
ta.set_xlim(tms[0], tms[-1]); ta.axis('off')
yb = min(tr_raw.min(), tr_den.min()) - 0.08 * np.ptp(tr_raw); ta.plot([tms[-1] - 20, tms[-1]], [yb] * 2, color=INK, lw=0.8); ta.text(tms[-1] - 10, yb - 0.03 * np.ptp(tr_raw), '20 ms', fontsize=5.3, ha='center', va='top')
ta.text(tms[0], tr_raw.max(), 'raw', fontsize=5.3, color='#8A8A8A', va='top'); ta.text(tms[0] + 13, tr_raw.max(), 'DenCell', fontsize=5.3, color=INK, va='top')

# ---------------- f: training and inference ----------------
letter(1, 45, 'f'); box(6, 3.2, 118, 40.8, fc='#FFFFFF', ec='#9A9A9A')
tx(9, 43, 'Training (self-supervised: no clean data)', 7.5, 'bold')
tx(9, 38.5, 'target = the measured noisy frame x(t). Because ŷ(p) never sees x(p),\nE[(x − ŷ)²] = E[(clean − ŷ)²] + σ²: lowering the measured error lowers the true error.', 5.8)
tx(9, 29, 'L  =  ℓ(ŷ, x)  +  2 L$_{trace}$  +  L$_{amp}$  +  0.5 ‖C‖²', 7, 'bold')
tx(9, 24.5, 'ℓ = 0.85|ŷ − x| + 0.15(ŷ − x)², spike pixels up to 5×\nL$_{trace}$: cell-mean trace · L$_{amp}$: cell spike height\nstages: A temporal only → A2 + CNN (3 × 3 hidden)\n→ B + cell terms (9 × 9 hidden)', 5.5, c=GREY)
for i, (lab, rgb) in enumerate(MASKS):
    xx = 66 + i * 18.5; img(rgb, xx, 7, 17, 10.5, ec='#777777'); tx(xx + 8.5, 6.3, lab, 5.2, c=GREY, ha='center')
tx(66, 23.6, 'cell masks (one of three kinds) enter ONLY\nthe cell terms and the spike-window sampler', 5.5, c=INK)
box(128, 3.2, 49, 40.8, fc='#FFFFFF', ec='#9A9A9A'); tx(131, 43, 'Inference', 7.5, 'bold')
tx(131, 38.5, 'the same forward pass:\nno loss, no masks, no labels.\n\na pixel never influences its\nown output (+8,593 ADU at one\npixel → exactly 0 change in\nits own 9 × 9 square)', 5.8)
tx(131, 11, 'held-out acquisition 17:\nnoise 552 → 10.4 ADU; d′ 1.27 → 59.7', 5.5, c=GREY)
tx(178, 0.4, '*S drawn as a linear read-out of the 32 spatial features; the network passes the features, not S.', 4.8, c=GREY, ha='right', va='bottom')
for ext in ('pdf', 'svg', 'png'):
    fig.savefig(OUT + f'figure1_dencell.{ext}', dpi=600 if ext == 'png' else None)
print('FIG1_DONE')

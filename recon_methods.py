"""
Reconstruction-KERNEL comparison on a controlled forward model (known ground truth).

WHY synthetic-but-realistic: reproducing the lab's exact anatomical recon needs their
position-decode + EOD-demux code (eo-accelerated-2p). The raw position channel is a *folded*
sinusoid (each x visited twice per sweep), so a naive value->column map mirrors the image —
we verified that. To compare RECON KERNELS fairly you need ground truth anyway. So we:

  1. take the lab's clean time-averaged image as ground truth G (real anatomy),
  2. forward-model the resonant acquisition: sample G along rows at sinusoidally-spaced x
     (uniform-in-time -> non-uniform-in-space), keep central 71%, add photon noise,
  3. reconstruct onto a uniform grid with 4 kernels,
  4. score each against G (PSNR, SSIM) and measure how much each SPREADS noise across
     adjacent pixels (lag-1 corr) — the property that matters for SUPPORT independence.
"""
import os, glob, pickle, numpy as np, tifffile
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.interpolate import griddata
from scipy.special import i0
from skimage.metrics import peak_signal_noise_ratio as psnr
from skimage.metrics import structural_similarity as ssim

DATA = "/scratch/sd5963/voltage_denoising_2026/data"
OUT  = "/scratch/sd5963/voltage_denoising_2026/figs"
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(0)

# ---- ground truth: lab's clean mean image (high SNR via time-averaging) ----
with open(f"{DATA}/extracted.pkl", "rb") as fh: ext = pickle.load(fh)
G = np.asarray(ext["mean_im"][10], float)            # (150,382) real anatomy
G = (G - G.min()) / (G.max() - G.min())              # normalize 0..1
H, W = G.shape

# ---- forward model: resonant sinusoidal sampling of each row ---------------
FILL   = 0.71                                         # reso_temporal_fill_fraction
OVERS  = 4                                            # samples per pixel along the sweep
PHOTON = 60.0                                         # mean photons/sample (sets shot-noise level)
NS     = W * OVERS                                    # samples per line
# uniform-in-TIME phase over the kept central part of a sine sweep:
ph = np.linspace(-FILL, FILL, NS) * (np.pi / 2)       # phase in [-FILL*pi/2, +FILL*pi/2]
xsample = (np.sin(ph) / np.sin(FILL * np.pi / 2) + 1) / 2 * (W - 1)   # non-uniform x in [0,W-1]

xs_list, ys_list, vs_list = [], [], []
for y in range(H):
    # sample the true row at the non-uniform x (linear interp of ground truth)
    true_vals = np.interp(xsample, np.arange(W), G[y])
    # photon shot noise: Poisson with mean = PHOTON * intensity
    noisy = rng.poisson(np.clip(true_vals, 0, None) * PHOTON) / PHOTON
    xs_list.append(xsample); ys_list.append(np.full(NS, y)); vs_list.append(noisy)
xs = np.concatenate(xs_list); ys = np.concatenate(ys_list); vs = np.concatenate(vs_list)
print(f"forward model: {len(vs)} samples, ~{OVERS}x/px, fill={FILL}, photons={PHOTON:.0f}")
print(f"sample density: edges/center ratio = {np.diff(xsample)[0]/np.diff(xsample)[NS//2]:.2f} "
      f"(slow at edges => bunched; fast at center => sparse)")

# ============================================================= KERNELS
def m_histogram(xs, ys, vs):
    col = np.clip(np.round(xs).astype(int), 0, W - 1)
    acc = np.zeros((H, W)); cnt = np.zeros((H, W))
    np.add.at(acc, (ys, col), vs); np.add.at(cnt, (ys, col), 1.0)
    return acc / np.maximum(cnt, 1e-9)

def m_linear(xs, ys, vs):
    gy, gx = np.mgrid[0:H, 0:W]
    return np.nan_to_num(griddata(np.c_[ys, xs], vs, (gy, gx), method="linear"))

def _spread(xs, ys, vs, kern, rad):
    acc = np.zeros((H, W)); wsum = np.zeros((H, W)); base = np.round(xs).astype(int)
    for d in range(-rad, rad + 1):
        col = base + d; ok = (col >= 0) & (col < W); w = kern(col - xs)
        np.add.at(acc, (ys[ok], col[ok]), (vs * w)[ok])
        np.add.at(wsum, (ys[ok], col[ok]), w[ok])
    return acc / np.maximum(wsum, 1e-9)

def m_gaussian(xs, ys, vs, sigma=0.75):
    return _spread(xs, ys, vs, lambda u: np.exp(-0.5 * (u / sigma) ** 2), int(np.ceil(3 * sigma)))

def m_kaiser(xs, ys, vs, Wk=4, beta=9.0):
    a = Wk / 2.0
    def kb(u):
        z = np.where(np.abs(u) <= a, np.sqrt(np.maximum(0, 1 - (u / a) ** 2)), 0.0)
        return np.where(np.abs(u) <= a, i0(beta * z) / i0(beta), 0.0)
    return _spread(xs, ys, vs, kb, int(np.ceil(a)))

methods = {
    "Histogram / nearest":  m_histogram(xs, ys, vs),
    "Linear (Delaunay)":    m_linear(xs, ys, vs),
    "Gaussian splat (lab)": m_gaussian(xs, ys, vs),
    "Kaiser-Bessel + DC":   m_kaiser(xs, ys, vs),
}

def lag1(img):                                        # how much noise leaks to neighbor px
    r = (img - G); r = r - r.mean()
    return np.corrcoef(r[:, :-1].ravel(), r[:, 1:].ravel())[0, 1]

# ============================================================= PLOT
fig = plt.figure(figsize=(20, 9))
gs = fig.add_gridspec(2, 5, height_ratios=[1.3, 1])
fig.suptitle("RECON-KERNEL comparison on a controlled forward model "
             "(ground truth = lab mean image; resonant sampling + photon noise)",
             fontsize=14, weight="bold")
axg = fig.add_subplot(gs[0, 0]); axg.imshow(G, cmap="gray"); axg.set_title("GROUND TRUTH\n(lab mean image)")
axg.axis("off")
row = H // 2
summary = []
for j, (name, img) in enumerate(methods.items()):
    p = psnr(G, np.clip(img, 0, 1), data_range=1.0)
    s = ssim(G, np.clip(img, 0, 1), data_range=1.0)
    l = lag1(img); summary.append((name, p, s, l))
    a = fig.add_subplot(gs[0, j + 1]); a.imshow(np.clip(img, 0, 1), cmap="gray")
    a.set_title(f"{name}\nPSNR {p:.2f} dB | SSIM {s:.3f}\nnoise lag-1 {l:+.3f}", fontsize=9); a.axis("off")
# profile row
axp = fig.add_subplot(gs[1, :])
axp.plot(G[row], "k", lw=1.6, label="ground truth")
for name, img in methods.items():
    axp.plot(np.clip(img[row], 0, 1), lw=0.8, label=name)
axp.set_xlim(150, 260); axp.set_title(f"1-D intensity profile, row {row} (zoom) — sharpness vs noise tradeoff")
axp.set_xlabel("x (px)"); axp.set_ylabel("intensity"); axp.legend(fontsize=8, ncol=5)
plt.tight_layout(rect=[0, 0, 1, 0.94])
plt.savefig(f"{OUT}/fig9_recon_methods.png", dpi=110); plt.close()
print("saved figs/fig9_recon_methods.png\n")
print(f"{'method':24s} {'PSNR(dB)':>9s} {'SSIM':>7s} {'noise lag-1':>12s}")
for name, p, s, l in summary:
    print(f"{name:24s} {p:9.2f} {s:7.3f} {l:+12.3f}")
print("\nlag-1 closer to 0 = noise stays pixel-independent (better for SUPPORT's blind-spot assumption)")

"""
Multi-sample trace figure + reconstruction movies (GIF).
Outputs to ./figs:
  fig6_multi_samples.png      - several traces / ROIs / orientations + overlaid PSDs
  movie_recon_00011.gif       - reconstructed FOV over time (the actual neurons)
  movie_raw_vs_recon.gif      - raw scan-space vs reconstructed, side by side
"""
import os, glob, pickle
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.cm as cm
import tifffile
import imageio.v2 as iio
from scipy.signal import welch

DATA = "/scratch/sd5963/voltage_denoising_2026/data"
OUT  = "/scratch/sd5963/voltage_denoising_2026/figs"
os.makedirs(OUT, exist_ok=True)
def f(n): return os.path.join(DATA, n)

ext  = pickle.load(open(f("extracted.pkl"), "rb"))
proc = pickle.load(open(f("processed.pkl"), "rb"))
FR   = ext["frame_rate"]
traces = ext["traces"]                 # list 80 x (19,2190)
dff  = proc["dff"]                      # (10,8,19,2179)
conds= proc["stim_conditions"]         # (8,) orientations
snr  = proc["roi_snr"]
colors = cm.tab20(np.linspace(0,1,19))

# ======================================================================
# FIG 6 : MULTIPLE SAMPLES
# ======================================================================
fig = plt.figure(figsize=(16, 10))
fig.suptitle("FIG 6 — Many samples, not one: traces across ROIs / orientations + the noise floor is white for ALL of them",
             fontsize=13, weight="bold")

# (a) dF/F for 8 different ROIs, same rep & orientation, stacked
axA = fig.add_subplot(2,2,1)
rep, ori = 0, 0
tt = np.arange(dff.shape[-1]) / FR
rois_show = [0,2,4,6,8,10,14,18]
off = 0; step = 0.6
for k,r in enumerate(rois_show):
    y = dff[rep,ori,r]
    axA.plot(tt, y + off, lw=0.5, color=colors[r])
    axA.text(0.0, off, f"#{r} (SNR {snr[r]:.1f})", fontsize=7, color=colors[r], va="center", ha="right")
    off += step
axA.set_title(f"(a) dF/F of 8 ROIs  (rep {rep}, ori {conds[ori]}°)")
axA.set_xlabel("time (s)"); axA.set_yticks([]); axA.set_ylabel("dF/F (offset)")

# (b) SAME ROI across all 8 orientations (preview of tuning)
axB = fig.add_subplot(2,2,2)
r = 5  # highest-SNR ROI
off = 0; step = 0.5
for o in range(8):
    y = dff[rep,o,r]
    axB.plot(tt, y + off, lw=0.5, color=cm.viridis(o/7))
    axB.text(0.0, off, f"{conds[o]}°", fontsize=7, color=cm.viridis(o/7), va="center", ha="right")
    off += step
axB.set_title(f"(b) ROI #{r} across all 8 orientations  (rep {rep})")
axB.set_xlabel("time (s)"); axB.set_yticks([]); axB.set_ylabel("dF/F (offset)")

# (c) overlaid Welch PSDs of many raw ROI traces -> all ~flat (white)
axC = fig.add_subplot(2,2,3)
for r in range(19):
    x = traces[40][r].astype(float); x -= x.mean()
    fpx, Pxx = welch(x, fs=FR, nperseg=512)
    axC.semilogy(fpx, Pxx, lw=0.6, color=colors[r], alpha=0.7)
axC.axvspan(0,20,color="green",alpha=0.08)
axC.set_title("(c) Welch PSD of ALL 19 raw ROI traces (one acq)\n-> flat across frequency = white noise floor (not a one-ROI fluke)")
axC.set_xlabel("frequency (Hz)"); axC.set_ylabel("power")

# (d) trial-to-trial: same ROI+orientation across the 10 repeats (signal repeats, noise doesn't)
axD = fig.add_subplot(2,2,4)
r, o = 5, 2
mean_over_reps = dff[:,o,r].mean(0)
for rep_i in range(10):
    axD.plot(tt, dff[rep_i,o,r], lw=0.3, color="0.7")
axD.plot(tt, mean_over_reps, lw=1.3, color="crimson", label="mean of 10 reps")
axD.set_title(f"(d) ROI #{r}, ori {conds[o]}°: 10 single trials (grey) vs their mean (red)\naveraging beats noise -> what a denoiser must approximate from ONE trial")
axD.set_xlabel("time (s)"); axD.set_ylabel("dF/F"); axD.legend(fontsize=8)

plt.tight_layout(rect=[0,0,1,0.95])
plt.savefig(f"{OUT}/fig6_multi_samples.png", dpi=110)
plt.close()
print("saved fig6")

# ======================================================================
# MOVIES
# ======================================================================
NF = 200  # frames to animate

# reconstructed movie
recfn = sorted(g for g in glob.glob(f("*_00011_splatted_aligned_to_session.tif"))
               if os.path.getsize(g) > 1e5)[0]
with tifffile.TiffFile(recfn) as t:
    recon = t.asarray(key=range(NF))          # (NF,150,382)
# robust contrast from a global percentile
lo, hi = np.percentile(recon, [2, 99.5])
recon8 = np.clip((recon - lo)/(hi-lo), 0, 1)
recon8 = (recon8*255).astype(np.uint8)

frames = []
for i in range(NF):
    fr_img = recon8[i]
    # upscale x2 for visibility, add a thin timestamp bar via numpy
    img = np.repeat(np.repeat(fr_img, 2, 0), 2, 1)
    frames.append(img)
iio.mimsave(f"{OUT}/movie_recon_00011.gif", frames, fps=30, loop=0)
print("saved movie_recon_00011.gif", recon.shape)

# raw scan-space vs reconstructed, side by side
rawfn = sorted(g for g in glob.glob(f("*EOD-off_00011.tif")) if os.path.getsize(g) > 1e6)[0]
with tifffile.TiffFile(rawfn) as t:
    raw = t.asarray(key=range(0, NF*2)).reshape(NF,2,32,3606)
fluo = raw[:,0].astype(float)
rlo, rhi = np.percentile(fluo, [2, 99.5])
fluo8 = (np.clip((fluo-rlo)/(rhi-rlo),0,1)*255).astype(np.uint8)

# match heights: scan-space 32x3606 -> resize to 150 tall; recon 150x382
from skimage.transform import resize
combo = []
for i in range(NF):
    left  = resize(fluo8[i], (150, 382), order=0, preserve_range=True).astype(np.uint8)
    right = recon8[i]
    sep   = np.full((150, 6), 255, np.uint8)
    combo.append(np.concatenate([left, sep, right], axis=1))
iio.mimsave(f"{OUT}/movie_raw_vs_recon.gif", combo, fps=30, loop=0)
print("saved movie_raw_vs_recon.gif (left=raw scan space resized, right=reconstructed)")
print("ALL DONE ->", OUT)

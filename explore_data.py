"""
Voltage-imaging data exploration / visualization.
Produces a set of annotated PNGs in ./figs explaining the acquisition chain
and what the data looks like at each stage.
"""
import os, glob, pickle
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import tifffile

DATA = "/scratch/sd5963/voltage_denoising_2026/data"
OUT  = "/scratch/sd5963/voltage_denoising_2026/figs"
os.makedirs(OUT, exist_ok=True)

def f(name): return os.path.join(DATA, name)

# ----------------------------------------------------------------------
# Load the pickles (already-extracted traces + processed products)
# ----------------------------------------------------------------------
with open(f("extracted.pkl"), "rb") as fh: ext = pickle.load(fh)
with open(f("processed.pkl"), "rb") as fh: proc = pickle.load(fh)

FR = ext["frame_rate"]              # 440 Hz
traces = ext["traces"]             # list of 80 arrays (19, 2190)
roi_masks = ext["roi_masks"]       # (19,150,382) uint8 0/255
mean_im = ext["mean_im"][10]       # representative reconstructed mean frame (150,382)

print(f"frame rate = {FR} Hz; {len(traces)} acquisitions; {roi_masks.shape[0]} ROIs")

# ======================================================================
# FIG 1 : THE ACQUISITION CHAIN  (raw line-scan -> reconstruction)
# ======================================================================
rawfn = sorted(g for g in glob.glob(f("*EOD-off_00011.tif")) if os.path.getsize(g) > 1e6)[0]
NF = 20
with tifffile.TiffFile(rawfn) as t:
    # pages are interleaved: frame0-ch0, frame0-ch1, frame1-ch0, ...
    raw = t.asarray(key=range(0, NF * 2))           # (NF*2, 32, 3606)
raw = raw.reshape(NF, 2, 32, 3606)
# raw: (NF, 2, 32, 3606) = frame, channel(0=fluo,1=position), scanlines, samples/line
fluo = raw[:, 0]      # (NF,32,3606)
pos  = raw[:, 1]      # (NF,32,3606)

recon_movie_fn = sorted(g for g in glob.glob(f("*_00011_splatted_aligned_to_session.tif"))
                        if os.path.getsize(g) > 1e5)[0]
with tifffile.TiffFile(recon_movie_fn) as t:
    recon0 = t.asarray(key=0)              # one reconstructed frame (150,382)

fig, ax = plt.subplots(2, 2, figsize=(15, 8))
fig.suptitle("FIG 1 — Acquisition chain: raw resonant/EOD line-scan  →  reconstructed image plane", fontsize=14, weight="bold")

# (a) raw fluorescence frame in "scan space"
im = ax[0,0].imshow(fluo[0], aspect="auto", cmap="magma", vmax=np.percentile(fluo[0], 99.5))
ax[0,0].set_title("(a) RAW fluorescence, channel 0\none frame in SCAN space (32 lines x 3606 samples)")
ax[0,0].set_xlabel("sample index along scan line (sinusoidal resonant sweep)")
ax[0,0].set_ylabel("scan line")
plt.colorbar(im, ax=ax[0,0], fraction=0.025)

# (b) position / EOD channel — line profiles
for ln in range(0, 32, 6):
    ax[0,1].plot(pos[0, ln], lw=0.8, label=f"line {ln}")
ax[0,1].set_title("(b) RAW channel 1 = scanner/EOD POSITION signal\n(tells you WHERE each sample landed in space)")
ax[0,1].set_xlabel("sample index along scan line")
ax[0,1].set_ylabel("position (a.u.)")
ax[0,1].legend(fontsize=7, ncol=2)

# (c) reconstructed frame
im = ax[1,0].imshow(recon0, cmap="gray", vmax=np.percentile(recon0, 99.5))
ax[1,0].set_title("(c) RECONSTRUCTED frame after 'splatting'\n(samples gridded back to real 150x382 image plane)")
ax[1,0].set_xlabel("x (px)"); ax[1,0].set_ylabel("y (px)")
plt.colorbar(im, ax=ax[1,0], fraction=0.025)

# (d) mean image (high SNR by averaging the whole movie)
im = ax[1,1].imshow(mean_im, cmap="gray", vmax=np.percentile(mean_im, 99.5))
ax[1,1].set_title("(d) MEAN image over the whole movie\n(time-averaging beats the noise down -> anatomy visible)")
ax[1,1].set_xlabel("x (px)"); ax[1,1].set_ylabel("y (px)")
plt.colorbar(im, ax=ax[1,1], fraction=0.025)

plt.tight_layout(rect=[0,0,1,0.95])
plt.savefig(f"{OUT}/fig1_acquisition_chain.png", dpi=110)
plt.close()
print("saved fig1")

# ======================================================================
# FIG 2 : FIELD OF VIEW + the 19 ROI masks
# ======================================================================
fig, ax = plt.subplots(1, 2, figsize=(15, 4.5))
fig.suptitle("FIG 2 — Field of view and the 19 putative-neuron ROIs", fontsize=14, weight="bold")

ax[0].imshow(mean_im, cmap="gray", vmax=np.percentile(mean_im, 99.5))
ax[0].set_title("(a) mean image"); ax[0].set_xlabel("x (px)"); ax[0].set_ylabel("y (px)")

ax[1].imshow(mean_im, cmap="gray", vmax=np.percentile(mean_im, 99.5))
import matplotlib.cm as cm
colors = cm.tab20(np.linspace(0, 1, 19))
for i in range(19):
    m = roi_masks[i] > 0
    ax[1].contour(m, levels=[0.5], colors=[colors[i]], linewidths=1.2)
    ys, xs = np.where(m)
    ax[1].text(xs.mean(), ys.mean(), str(i), color="yellow", fontsize=8, ha="center", va="center", weight="bold")
ax[1].set_title("(b) 19 ROI masks overlaid (numbered)")
ax[1].set_xlabel("x (px)"); ax[1].set_ylabel("y (px)")
plt.tight_layout(rect=[0,0,1,0.93])
plt.savefig(f"{OUT}/fig2_fov_rois.png", dpi=110)
plt.close()
print("saved fig2")

# ======================================================================
# FIG 3 : RAW VOLTAGE TRACES (what the actual signal looks like)
# ======================================================================
tr = traces[40]                      # one acquisition, (19, 2190)
t_s = np.arange(tr.shape[1]) / FR     # time in seconds
fig, ax = plt.subplots(2, 1, figsize=(15, 8))
fig.suptitle("FIG 3 — Extracted ROI fluorescence traces (one acquisition, 19 neurons, ~5 s @ 440 Hz)", fontsize=14, weight="bold")

# (a) stacked traces
off = 0
step = np.nanmax([np.ptp(tr[i]) for i in range(19)]) * 0.6
for i in range(19):
    ax[0].plot(t_s, tr[i] + off, lw=0.5, color=colors[i])
    ax[0].text(-0.05, off + np.mean(tr[i]) - tr[i].mean(), f"#{i}", fontsize=7, color=colors[i], ha="right", va="center", transform=ax[0].get_yaxis_transform() if False else ax[0].transData)
    off += step
ax[0].set_title("(a) all 19 ROIs, vertically offset")
ax[0].set_xlabel("time (s)"); ax[0].set_ylabel("raw fluorescence (offset, a.u.)")

# (b) zoom on one ROI to expose noise + transients
roi = 0
ax[1].plot(t_s, tr[roi], lw=0.6, color=colors[roi])
ax[1].set_xlim(1.0, 2.0)
ax[1].set_title(f"(b) ROI #{roi} zoomed to 1 s — note the sample-to-sample noise riding on slow changes")
ax[1].set_xlabel("time (s)"); ax[1].set_ylabel("raw fluorescence (a.u.)")
plt.tight_layout(rect=[0,0,1,0.94])
plt.savefig(f"{OUT}/fig3_raw_traces.png", dpi=110)
plt.close()
print("saved fig3")

# ======================================================================
# FIG 4 : PROCESSING PRODUCTS  (detrended / dF/F / subthreshold / spikes)
# ======================================================================
dff   = proc["dff"]              # (10,8,19,2179)  reps x orient x roi x time
detr  = proc["detrended_traces"]
sub   = proc["subthreshold"]
spk   = proc["spikes"]
conds = proc["stim_conditions"]  # (8,) orientations
snr   = proc["roi_snr"]          # (19,)
rep, ori, roi = 0, 0, 0
tt = np.arange(dff.shape[-1]) / FR

fig, ax = plt.subplots(3, 1, figsize=(15, 9), sharex=True)
fig.suptitle(f"FIG 4 — Processing products  (rep {rep}, orientation {conds[ori]}°, ROI #{roi}, SNR≈{snr[roi]:.2f})", fontsize=14, weight="bold")

ax[0].plot(tt, detr[rep,ori,roi], lw=0.6, color="k")
ax[0].set_title("(a) detrended trace (slow drift removed)"); ax[0].set_ylabel("F (a.u.)")

ax[1].plot(tt, dff[rep,ori,roi], lw=0.6, color="navy")
ax[1].set_title("(b) dF/F  (fractional fluorescence change = the voltage-related signal)"); ax[1].set_ylabel("dF/F")

ax[2].plot(tt, sub[rep,ori,roi], lw=0.6, color="seagreen", label="subthreshold")
sp = spk[rep,ori,roi]
sp_t = tt[sp]
ax[2].plot(sp_t, np.full_like(sp_t, sub[rep,ori,roi].max()*1.1), "|", color="red", markersize=10, label="detected spikes")
ax[2].set_title(f"(c) subthreshold component + {sp.sum()} detected spikes")
ax[2].set_ylabel("dF/F"); ax[2].set_xlabel("time (s)"); ax[2].legend(fontsize=8)
plt.tight_layout(rect=[0,0,1,0.95])
plt.savefig(f"{OUT}/fig4_processing_products.png", dpi=110)
plt.close()
print("saved fig4")

# ======================================================================
# FIG 5 : NOISE characterisation — power spectrum of a raw trace
# ======================================================================
from scipy.signal import welch
fig, ax = plt.subplots(1, 2, figsize=(15, 4.5))
fig.suptitle("FIG 5 — Where is the signal vs noise in frequency? (motivates filtering)", fontsize=14, weight="bold")
x = traces[40][0].astype(float)
x = x - x.mean()
fpx, Pxx = welch(x, fs=FR, nperseg=512)
ax[0].semilogy(fpx, Pxx, color="darkred")
ax[0].set_title("(a) Welch PSD of a raw ROI trace")
ax[0].set_xlabel("frequency (Hz)"); ax[0].set_ylabel("power")
ax[0].axvspan(0, 20, color="green", alpha=0.1)
ax[0].text(2, Pxx.max()*0.5, "slow\n(sub-thr,\ndrift)", fontsize=8, color="green")

# histogram of sample-to-sample differences ~ noise level
d = np.diff(x)
ax[1].hist(d, bins=80, color="steelblue")
ax[1].set_title(f"(b) successive-difference histogram  (std≈{d.std():.2f} a.u.)\nproxy for high-frequency noise amplitude")
ax[1].set_xlabel("F[n] - F[n-1]"); ax[1].set_ylabel("count")
plt.tight_layout(rect=[0,0,1,0.92])
plt.savefig(f"{OUT}/fig5_noise_spectrum.png", dpi=110)
plt.close()
print("saved fig5")

print("\nAll figures written to", OUT)

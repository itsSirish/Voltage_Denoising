"""Raw | SUPPORT | ViT side-by-side denoising GIF (acq_00011, real final-ckpt outputs).
Reads ONLY a frame window so it stays under the login-node 3GB cap.
Frame alignment: SUPPORT is trimmed 30 frames each end -> SUPPORT[i] = raw[i+30].
dF/F computed per panel (per-panel display scale) so every panel is visible;
common anatomy (window temporal mean) underlaid as cell structure.
Usage: python make_clean_gif.py [S E]   (default window 600 1100)"""
import os, sys, glob, numpy as np, tifffile, imageio.v2 as imageio
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from scipy.ndimage import uniform_filter1d, gaussian_filter

OUT = "/scratch/sd5963/voltage_denoising_2026/figs"; os.makedirs(OUT, exist_ok=True)
FR = 440
x0, x1, y0, y1 = 47, 334, 1, 149          # crop black FOV border
S, E = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (600, 1100)
STEP = 2

raw_p = sorted(glob.glob("data/*00011_splatted_aligned_to_session.tif"))[0]
sup_p = "denoise/results_support_aligned_to_session/denoised_acq_00011.tif"
vit_p = "denoise/results_vit/vit_subthresh/denoised_acq_00011.tif"

def read_window(path, a, b):
    return tifffile.imread(path, key=range(a, b)).astype(np.float32)[:, y0:y1, x0:x1]

raw = read_window(raw_p, S, E)
vit = read_window(vit_p, S, E)
sup = read_window(sup_p, S - 30, E - 30)   # SUPPORT index shift
print("windows:", raw.shape, sup.shape, vit.shape)

anat = gaussian_filter(raw.mean(0), 0.6)
anat = np.clip((anat - np.percentile(anat, 60)) / (np.percentile(anat, 99.6) - np.percentile(anat, 60) + 1e-6), 0, 1)

def dff(mov):
    F0 = np.percentile(mov, 20, axis=0)
    d = uniform_filter1d((mov - F0) / (np.abs(F0) + 1e-3), 5, axis=0)
    return gaussian_filter(d, (0, 0.6, 0.6))

P = {"raw (noisy)": dff(raw), "SUPPORT (spikes)": dff(sup), "ViT (subthreshold)": dff(vit)}
sc = {k: (np.percentile(v, 50), np.percentile(v, 99.3)) for k, v in P.items()}
print("scales:", {k: (round(a, 2), round(b, 2)) for k, (a, b) in sc.items()})

def render(j):
    fig, ax = plt.subplots(1, 3, figsize=(13, 2.9))
    for a, (nm, v) in zip(ax, P.items()):
        lo, hi = sc[nm]
        img = np.clip(anat * 0.5 + np.clip((v[j] - lo) / (hi - lo), 0, 1) * 0.85, 0, 1)
        a.imshow(img, cmap="gray", vmin=0, vmax=1)
        a.set_title(nm, fontsize=12, weight="bold"); a.axis("off")
    fig.suptitle(f"Denoising — acq_00011  t={(S + j) / FR:.3f}s   (anatomy + dF/F)", fontsize=11)
    fig.tight_layout(rect=[0, 0, 1, 0.9]); fig.canvas.draw()
    b = np.asarray(fig.canvas.buffer_rgba())[..., :3].copy(); plt.close(fig); return b

frames = [render(j) for j in range(0, raw.shape[0], STEP)]
out = f"{OUT}/movie_clean_compare_00011.gif"
imageio.mimsave(out, frames, fps=18)
print("saved", out, "frames=", len(frames))

"""FULL-CHAIN denoising GIF for one acquisition: shows ALL acquisition-stage tifs
plus OUR denoised versions, in pipeline order.

  Row 1 (full width): raw line-scan  (data channel = even pages, scan space)
  Row 2: splatted | splatted_aligned | aligned_to_session (INPUT) | SUPPORT (ours) | ViT (ours)

Recon-space panels show anatomy (window temporal mean) + dF/F overlay, per-panel
display scale. Reads ONLY a frame window so it stays under the login-node 3GB cap.

Frame alignment (true frame t):
  raw line-scan data frame  = even page 2t
  splatted/aligned/to_session = page t   (all 2200, temporally co-indexed)
  SUPPORT = page t-trim   (trimmed `trim` each end)   ViT = page t
Usage: python make_chain_gif.py --acq 00011 [--S 600 --E 1000]
       [--sup PATH --vit PATH --sup_trim 30 --input_stage aligned_to_session --out PATH]
Defaults reproduce the original 3-trial chain GIF. Point --sup/--vit at the
80-trial held-out outputs to render a held-out chain."""
import os, argparse, glob, numpy as np, tifffile, imageio.v2 as imageio
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from scipy.ndimage import uniform_filter1d, gaussian_filter

OUT = "/scratch/sd5963/voltage_denoising_2026/figs"; os.makedirs(OUT, exist_ok=True)
DATA = "/scratch/sd5963/voltage_denoising_2026/data"; FR = 440
x0, x1, y0, y1 = 47, 334, 1, 149          # crop black FOV border (recon space)
STEP, LS_DS = 2, 3                          # display step; line-scan width downsample

ap = argparse.ArgumentParser()
ap.add_argument("--acq", default="00011")
ap.add_argument("--S", type=int, default=600)
ap.add_argument("--E", type=int, default=1000)
ap.add_argument("--sup", default="")
ap.add_argument("--vit", default="")
ap.add_argument("--sup_trim", type=int, default=30, help="frames trimmed each end of SUPPORT output")
ap.add_argument("--input_stage", default="aligned_to_session",
                choices=["splatted", "splatted_aligned", "aligned_to_session"],
                help="which recon stage was the model INPUT (gets the (INPUT) label)")
ap.add_argument("--out", default="")
ap.add_argument("--tag", default="", help="suffix for default output name, e.g. heldout_aligned")
opt = ap.parse_args()
ACQ, S, E = opt.acq, opt.S, opt.E
sup_p = opt.sup or f"denoise/results_support_aligned_to_session/denoised_acq_{ACQ}.tif"
vit_p = opt.vit or f"denoise/results_vit/vit_subthresh/denoised_acq_{ACQ}.tif"

def fp(pat):
    g = [x for x in glob.glob(f"{DATA}/*{ACQ}{pat}") if os.path.getsize(x) > 1e5]
    return sorted(g, key=len)[0]
ls_p   = fp(".tif")                                   # raw line-scan (shortest name)
spl_p  = fp("_splatted.tif")
ali_p  = fp("_splatted_aligned.tif")
ses_p  = fp("_splatted_aligned_to_session.tif")

def read_recon(path, a, b):
    return tifffile.imread(path, key=range(a, b)).astype(np.float32)[:, y0:y1, x0:x1]

ls = tifffile.imread(ls_p, key=range(2 * S, 2 * E, 2)).astype(np.float32)[:, :, ::LS_DS]  # data channel
spl = read_recon(spl_p, S, E)
ali = read_recon(ali_p, S, E)
ses = read_recon(ses_p, S, E)
sup = read_recon(sup_p, S - opt.sup_trim, E - opt.sup_trim)
vit = read_recon(vit_p, S, E)
print("windows:", {k: v.shape for k, v in dict(ls=ls, spl=spl, ali=ali, ses=ses, sup=sup, vit=vit).items()})

ls_lo, ls_hi = np.percentile(ls, 2), np.percentile(ls, 99.5)   # fixed line-scan scale

def dff(mov):
    F0 = np.percentile(mov, 20, axis=0)
    d = uniform_filter1d((mov - F0) / (np.abs(F0) + 1e-3), 5, axis=0)
    return gaussian_filter(d, (0, 0.6, 0.6))

def anat(mov):
    a = gaussian_filter(mov.mean(0), 0.6)
    return np.clip((a - np.percentile(a, 60)) / (np.percentile(a, 99.6) - np.percentile(a, 60) + 1e-6), 0, 1)

def lbl(stage):
    return f"{stage} (INPUT)" if stage == opt.input_stage else stage
PAN = [(lbl("splatted"), spl), (lbl("splatted_aligned"), ali), (lbl("aligned_to_session"), ses),
       ("SUPPORT (ours)", sup), ("ViT (ours)", vit)]
D = {nm: dff(m) for nm, m in PAN}
A = {nm: anat(m) for nm, m in PAN}
SC = {nm: (np.percentile(v, 50), np.percentile(v, 99.3)) for nm, v in D.items()}

def render(j):
    fig = plt.figure(figsize=(15, 5))
    gs = fig.add_gridspec(2, 5, height_ratios=[1, 2.3], hspace=0.25, wspace=0.04)
    axt = fig.add_subplot(gs[0, :])
    axt.imshow(np.clip((ls[j] - ls_lo) / (ls_hi - ls_lo), 0, 1), cmap="gray", aspect="auto", vmin=0, vmax=1)
    axt.set_title("raw line-scan  (data channel, scan space — what the sensor sees)", fontsize=11, weight="bold")
    axt.axis("off")
    for c, (nm, _) in enumerate(PAN):
        ax = fig.add_subplot(gs[1, c]); lo, hi = SC[nm]
        img = np.clip(A[nm] * 0.5 + np.clip((D[nm][j] - lo) / (hi - lo), 0, 1) * 0.85, 0, 1)
        ax.imshow(img, cmap="gray", vmin=0, vmax=1)
        ax.set_title(nm, fontsize=10, weight="bold"); ax.axis("off")
    fig.suptitle(f"Voltage-imaging pipeline + denoising — acq_{ACQ}  t={(S + j) / FR:.3f}s", fontsize=12)
    fig.tight_layout(rect=[0, 0, 1, 0.96]); fig.canvas.draw()
    b = np.asarray(fig.canvas.buffer_rgba())[..., :3].copy(); plt.close(fig); return b

frames = [render(j) for j in range(0, ses.shape[0], STEP)]
out = opt.out or f"{OUT}/movie_chain_{ACQ}{('_' + opt.tag) if opt.tag else ''}.gif"
imageio.mimsave(out, frames, fps=16)
print("saved", out, "frames=", len(frames))

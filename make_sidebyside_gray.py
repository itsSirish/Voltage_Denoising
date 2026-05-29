"""Grayscale side-by-side: Gaussian-splatted (noisy) | SUPPORT-denoised.
Shows REAL signal — ΔF = F - per-pixel temporal mean, light temporal smoothing for
visibility (a display choice, not coloring). Shared grayscale scale = fair comparison.
Thin ROI outlines mark cell locations (from masks); brightness is the actual movie signal."""
import os, sys, glob, pickle, numpy as np, tifffile, imageio.v2 as imageio
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from scipy.ndimage import uniform_filter1d

DATA="/scratch/sd5963/voltage_denoising_2026/data"; OUT="/scratch/sd5963/voltage_denoising_2026/figs"; FR=440
STILL_ONLY = "--still" in sys.argv
SMOOTH=9                                                       # temporal smoothing window (frames, ~20ms)

ext=pickle.load(open(f"{DATA}/extracted.pkl","rb")); roi=ext["roi_masks"]>0
noisy_fn=sorted(g for g in glob.glob(DATA+"/*00011_splatted_aligned_to_session.tif") if os.path.getsize(g)>1e5)[0]
noisy=tifffile.imread(noisy_fn).astype(np.float32)
den=tifffile.imread("denoise/results/support_pretrained_00011.tif").astype(np.float32)
M=30; noisy=noisy[M:M+den.shape[0]]                           # align

def prep(mov):
    dF=mov-mov.mean(0)                                        # ΔF vs per-pixel temporal mean
    return uniform_filter1d(dF,size=SMOOTH,axis=0)
dn=prep(noisy); dd=prep(den)

# active window from denoised ROI activity
tr=np.stack([dd[:,m].mean(1) for m in roi]); act=np.abs(tr).sum(0)
WIN=int(2.0*FR); s=int(np.convolve(act,np.ones(WIN),"valid").argmax()); e=s+WIN
# shared grayscale scale (robust, from BOTH so comparison is fair)
lo=np.percentile(np.concatenate([dn[s:e],dd[s:e]]),50)
hi=np.percentile(dd[s:e],99.5)
print("window %.2f-%.2fs  scale [%.1f,%.1f]"%(s/FR,e/FR,lo,hi))

def panel(ax,img,title):
    ax.imshow(img,cmap="gray",vmin=lo,vmax=hi)
    for i in range(19): ax.contour(roi[i],levels=[0.5],colors="yellow",linewidths=0.5,alpha=0.6)
    ax.set_title(title,fontsize=12,weight="bold"); ax.axis("off")

def render(fi):
    fig,ax=plt.subplots(1,2,figsize=(14,3.0))
    panel(ax[0],dn[fi],"Gaussian-splatted (noisy)")
    panel(ax[1],dd[fi],"SUPPORT-denoised")
    fig.suptitle(f"acq_00011  t={fi/FR:.3f}s   (grayscale ΔF, real signal; yellow = ROI outlines)",fontsize=10)
    fig.tight_layout(rect=[0,0,1,0.93])
    fig.canvas.draw(); buf=np.asarray(fig.canvas.buffer_rgba())[...,:3].copy(); plt.close(fig); return buf

if STILL_ONLY:
    pk=s+int(act[s:e].argmax()); imageio.imwrite(f"{OUT}/_still_sbs_gray.png",render(pk)); print("still @",pk)
else:
    gif=[render(fi) for fi in range(s,e,3)]
    imageio.mimsave(f"{OUT}/movie_sidebyside_gray.gif",gif,fps=20)
    print("saved figs/movie_sidebyside_gray.gif (%d frames)"%len(gif))

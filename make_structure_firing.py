"""image18-style 'cells + firing' movie, ALL REAL DATA:
 - anatomy = TRUE full temporal mean of the real movie -> clean bright cell rings on black
 - firing  = REAL dF/F from the denoised movie (SRDTrans), added as brightness on the cells
Cropped to valid FOV (148x287). No simulated data."""
import os, sys, glob, pickle, numpy as np, tifffile, imageio.v2 as imageio
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from scipy.ndimage import uniform_filter1d, gaussian_filter
DATA="/scratch/sd5963/voltage_denoising_2026/data"; OUT="/scratch/sd5963/voltage_denoising_2026/figs"; FR=440
STILL="--still" in sys.argv
x0,x1,y0,y1=47,334,1,149
raw=tifffile.imread(sorted(glob.glob(DATA+"/*00011_splatted_aligned_to_session.tif"))[0]).astype(np.float32)
anat=gaussian_filter(raw.mean(0)[y0:y1,x0:x1],0.6)                      # TRUE temporal mean = clean cell rings
anat=np.clip((anat-np.percentile(anat,60))/(np.percentile(anat,99.6)-np.percentile(anat,60)),0,1)
srd=tifffile.imread(glob.glob("denoise/results_srdtrans/test/**/acq_00011_*output.tif",recursive=True)[0]).astype(np.float32)[:,y0:y1,x0:x1]
roi=(np.asarray(pickle.load(open(f"{DATA}/extracted.pkl","rb"))["roi_masks"])>0)[:,y0:y1,x0:x1]
# CLEAN firing: per-ROI mask-averaged dF/F (no per-pixel grain), smoothed in time
rtr=np.stack([srd[:,m].mean(1) for m in roi]); f0=np.percentile(rtr,20,axis=1,keepdims=True)
rdff=uniform_filter1d((rtr-f0)/(np.abs(f0)+1e-3),5,axis=1)
act=np.abs(rdff).sum(0); WIN=int(2.5*FR); s=int(np.convolve(act,np.ones(WIN),"valid").argmax()); e=s+WIN
vmax=np.percentile(rdff[:,s:e],99); print("window %.2f-%.2fs vmax %.3f"%(s/FR,e/FR,vmax))

def frame(fi):
    boost=np.zeros_like(anat)
    for i,m in enumerate(roi): boost[m]=np.clip(rdff[i,fi]/vmax,0,1)    # per-cell activity (0..1)
    boost=gaussian_filter(boost,0.7)
    return np.clip(anat*(0.85 + 2.6*boost), 0, 1)                       # NATURAL anatomy brightens (multiplicative) — no filled masks

def render(fi):
    fig,ax=plt.subplots(figsize=(7.5,3.9)); ax.imshow(frame(fi),cmap="gray",vmin=0,vmax=1); ax.axis("off")
    ax.set_title(f"cells (anatomy) + firing (dF/F)   t={fi/FR:.3f}s",fontsize=9)
    fig.tight_layout(pad=0.3); fig.canvas.draw(); b=np.asarray(fig.canvas.buffer_rgba())[...,:3].copy(); plt.close(fig); return b

if STILL: imageio.imwrite(f"{OUT}/_still_structure_firing.png",render(s+int(act[s:e].argmax()))); print("still saved")
else: imageio.mimsave(f"{OUT}/movie_structure_firing.gif",[render(fi) for fi in range(s,e,3)],fps=20); print("saved movie")

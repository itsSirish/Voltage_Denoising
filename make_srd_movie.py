"""SRDTrans denoised movie — real data, light temporal+spatial smoothing for display, good
contrast, NO masks, NO mean-substitution. Cells visible; they brighten as they fire.
(Same recipe as _check_srd_quality.png, which clearly shows cell structure.)"""
import os, sys, glob, numpy as np, tifffile, imageio.v2 as imageio
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from scipy.ndimage import uniform_filter1d, gaussian_filter
DATA="/scratch/sd5963/voltage_denoising_2026/data"; OUT="/scratch/sd5963/voltage_denoising_2026/figs"; FR=440
STILL="--still" in sys.argv
x0,x1,y0,y1=47,334,1,149
srd=tifffile.imread(glob.glob("denoise/results_srdtrans/test/**/acq_00011_*output.tif",recursive=True)[0]).astype(np.float32)[:,y0:y1,x0:x1]
sm=gaussian_filter(uniform_filter1d(srd,9,axis=0),sigma=(0,0.8,0.8))   # light temporal+spatial smoothing (display)
# global contrast: background dark, cells bright
lo,hi=np.percentile(sm,60),np.percentile(sm,99.6); print("scale[%.0f,%.0f]"%(lo,hi))
def render(fi):
    fig,ax=plt.subplots(figsize=(8,4.1)); ax.imshow(np.clip((sm[fi]-lo)/(hi-lo),0,1),cmap="gray",vmin=0,vmax=1); ax.axis("off")
    ax.set_title(f"SRDTrans denoised (real data, no masks)   t={fi/FR:.3f}s",fontsize=9)
    fig.tight_layout(pad=0.3); fig.canvas.draw(); b=np.asarray(fig.canvas.buffer_rgba())[...,:3].copy(); plt.close(fig); return b
if STILL: imageio.imwrite(f"{OUT}/_still_srd_movie.png",render(1100)); print("still saved")
else: imageio.mimsave(f"{OUT}/movie_srdtrans.gif",[render(fi) for fi in range(300,1100,3)],fps=20); print("saved movie_srdtrans.gif")

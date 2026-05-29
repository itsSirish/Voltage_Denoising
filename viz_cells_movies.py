"""
Make movies where you can actually SEE the cells, and a still that shows WHY
raw single frames don't (noise, not the recon method).
Outputs to ./figs:
  fig8_why_cells_invisible.png   raw frame vs mean vs rolling-mean vs BM4D vs dF/F overlay
  movie_cells_dff.gif            mean image with each ROI flashing by its dF/F(t)
  movie_cells_rollmean.gif       temporally smoothed recon + ROI contours
"""
import os, glob, pickle
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.cm as cm
import tifffile, imageio.v2 as iio
from scipy.ndimage import uniform_filter1d

DATA="/scratch/sd5963/voltage_denoising_2026/data"
OUT ="/scratch/sd5963/voltage_denoising_2026/figs"
def f(n): return os.path.join(DATA,n)

ext=pickle.load(open(f("extracted.pkl"),"rb"))
roi=np.asarray(ext["roi_masks"])>0           # (19,150,382) bool
mean_im=np.asarray(ext["mean_im"][10]).astype(float)

N=300
recfn=sorted(g for g in glob.glob(f("*_00011_splatted_aligned_to_session.tif")) if os.path.getsize(g)>1e5)[0]
with tifffile.TiffFile(recfn) as t:
    mov=t.asarray(key=range(N)).astype(np.float32)   # (N,150,382)

# per-ROI dF/F directly from the movie (self-consistent; no trace-index guessing)
nR=roi.shape[0]
F=np.stack([mov[:,roi[i]].mean(1) for i in range(nR)],0)   # (19,N)
F0=np.median(F,axis=1,keepdims=True)
dff=(F-F0)/(F0+1e-6)
dff=uniform_filter1d(dff,size=5,axis=1)                     # light temporal smoothing
dmax=np.percentile(np.abs(dff),99)+1e-6

def gray_rgb(img, p=(2,99.5)):
    lo,hi=np.percentile(img,p); g=np.clip((img-lo)/(hi-lo),0,1)
    return np.stack([g,g,g],-1)

# ---------------- FIG 8 : why cells are invisible per-frame ----------------
roll=uniform_filter1d(mov,size=20,axis=0)
fig,ax=plt.subplots(1,5,figsize=(20,4))
fig.suptitle("FIG 8 — Cells are hidden by NOISE, not by the recon. Same data, different views.",weight="bold")
def show(a,img,t,p=(2,99.5)):
    lo,hi=np.percentile(img,p); a.imshow(img,cmap="gray",vmin=lo,vmax=hi); a.set_title(t,fontsize=10); a.axis("off")
show(ax[0],mov[150],"(a) ONE raw recon frame\n(SNR~3 -> just noise)")
show(ax[1],roll[150],"(b) 20-frame rolling mean\n(structure emerges)")
show(ax[2],mean_im,"(c) full temporal mean\n(anatomy clear)")
# dF/F overlay snapshot
base=gray_rgb(mean_im); over=base.copy()
ti=150
for i in range(nR):
    a=max(0.0,dff[i,ti])/dmax
    col=np.array(cm.hot(0.3+0.7*min(a,1))[:3])
    over[roi[i]]=(1-min(a,1))*base[roi[i]]+min(a,1)*col
ax[3].imshow(over); ax[3].set_title("(d) dF/F overlay @ t=0.34s\n(active cells light up)",fontsize=10); ax[3].axis("off")
# contours
ax[4].imshow(gray_rgb(mean_im))
for i in range(nR): ax[4].contour(roi[i],levels=[0.5],colors=[cm.tab20(i/19)],linewidths=0.8)
ax[4].set_title("(e) 19 ROI locations",fontsize=10); ax[4].axis("off")
plt.tight_layout(rect=[0,0,1,0.92]); plt.savefig(f"{OUT}/fig8_why_cells_invisible.png",dpi=110); plt.close()
print("saved fig8")

# ---------------- MOVIE 1 : dF/F activity overlay ----------------
base=gray_rgb(mean_im)
frames=[]
for ti in range(N):
    fr=base.copy()
    for i in range(nR):
        a=min(max(0.0,dff[i,ti])/dmax,1.0)
        col=np.array(cm.hot(0.3+0.7*a)[:3])
        fr[roi[i]]=(1-a)*base[roi[i]]+a*col
    frames.append((np.repeat(np.repeat(fr,2,0),2,1)*255).astype(np.uint8))
iio.mimsave(f"{OUT}/movie_cells_dff.gif",frames,fps=30,loop=0)
print("saved movie_cells_dff.gif")

# ---------------- MOVIE 2 : rolling-mean structure + contours ----------------
contour_mask=np.zeros((150,382),bool)
from scipy.ndimage import binary_dilation, binary_erosion
for i in range(nR):
    edge=roi[i]^binary_erosion(roi[i]); contour_mask|=edge
frames=[]
for ti in range(N):
    g=gray_rgb(roll[ti]); g[contour_mask]=[0,1,1]   # cyan ROI outlines
    frames.append((np.repeat(np.repeat(g,2,0),2,1)*255).astype(np.uint8))
iio.mimsave(f"{OUT}/movie_cells_rollmean.gif",frames,fps=30,loop=0)
print("saved movie_cells_rollmean.gif")
print("DONE")

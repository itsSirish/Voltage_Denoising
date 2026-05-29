"""
Classical denoising baselines on the reconstructed voltage movie.
  BM3D  : frame-by-frame 2D denoising (ignores time)
  BM4D  : spatiotemporal 3D denoising of a cropped block (uses time)
Compares against the temporal mean (high-SNR anatomical reference) and
shows a per-pixel trace before/after so you can see spikes survive.
Outputs ./figs/fig7_bm_denoising.png  and  ./figs/movie_bm4d_block.gif
"""
import os, glob, time
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import tifffile, imageio.v2 as iio
import bm3d, bm4d
from skimage.restoration import estimate_sigma

DATA="/scratch/sd5963/voltage_denoising_2026/data"
OUT ="/scratch/sd5963/voltage_denoising_2026/figs"
def f(n): return os.path.join(DATA,n)

NF=96
recfn=sorted(g for g in glob.glob(f("*_00011_splatted_aligned_to_session.tif")) if os.path.getsize(g)>1e5)[0]
with tifffile.TiffFile(recfn) as t:
    mov=t.asarray(key=range(NF)).astype(np.float32)        # (NF,150,382)
lo,hi=np.percentile(mov,[1,99.5]); mov=np.clip((mov-lo)/(hi-lo),0,1)   # normalize ~[0,1]
print("movie", mov.shape, "range", mov.min(), mov.max())

# crop a block around an active region (BM4D on full FOV*time is slow on CPU)
y0,x0,S=40,150,96
block=mov[:, y0:y0+S, x0:x0+S]                              # (NF,S,S)
sigma=float(np.median([estimate_sigma(block[i]) for i in range(0,NF,8)]))
print("estimated sigma ~", round(sigma,4))

# --- BM3D: middle frame, 2D only ---
mid=NF//2
t0=time.time(); bm3d_frame=bm3d.bm3d(block[mid], sigma_psd=sigma); print("BM3D 2D frame:", round(time.time()-t0,1),"s")

# --- BM4D: whole spatiotemporal block ---
t0=time.time(); bm4d_block=bm4d.bm4d(block, sigma_psd=sigma); print("BM4D 3D block:", round(time.time()-t0,1),"s")

ref=block.mean(0)   # temporal mean = pseudo ground-truth anatomy

# pick the most-varying pixel in the block as a "trace" probe
var=block.var(0); py,px=np.unravel_index(np.argmax(var), var.shape)
tr_raw =block[:,py,px]; tr_bm4d=bm4d_block[:,py,px]

fig,ax=plt.subplots(2,3,figsize=(16,8))
fig.suptitle(f"FIG 7 — Classical baselines on recon block (sigma~{sigma:.3f}); BM4D uses time, BM3D doesn't",
             fontsize=13,weight="bold")
def show(a,img,ttl):
    a.imshow(img,cmap="gray",vmin=0,vmax=np.percentile(ref,99.5)); a.set_title(ttl); a.axis("off")
show(ax[0,0],block[mid],"(a) raw recon frame (1 timepoint)")
show(ax[0,1],bm3d_frame,"(b) BM3D (2D, this frame only)")
show(ax[0,2],bm4d_block[mid],"(c) BM4D (3D, same frame)")
show(ax[1,0],ref,"(d) temporal MEAN (pseudo-GT anatomy)")
ax[1,1].imshow(var,cmap="magma"); ax[1,1].plot(px,py,"c+",ms=12); ax[1,1].set_title("(e) per-pixel variance + probe (+)"); ax[1,1].axis("off")
tt=np.arange(NF)/440.0
ax[1,2].plot(tt,tr_raw,lw=0.6,color="0.6",label="raw pixel")
ax[1,2].plot(tt,tr_bm4d,lw=1.1,color="crimson",label="BM4D")
ax[1,2].set_title("(f) single-pixel trace: raw vs BM4D\n(does fast structure survive?)")
ax[1,2].set_xlabel("time (s)"); ax[1,2].set_ylabel("norm. F"); ax[1,2].legend(fontsize=8)
plt.tight_layout(rect=[0,0,1,0.95]); plt.savefig(f"{OUT}/fig7_bm_denoising.png",dpi=110); plt.close()
print("saved fig7")

# side-by-side gif raw vs BM4D for the block
g=[]
for i in range(NF):
    L=(np.clip(block[i],0,np.percentile(ref,99.5))/np.percentile(ref,99.5)*255).astype(np.uint8)
    R=(np.clip(bm4d_block[i],0,np.percentile(ref,99.5))/np.percentile(ref,99.5)*255).astype(np.uint8)
    sep=np.full((S,4),255,np.uint8)
    fr=np.concatenate([L,sep,R],1); g.append(np.repeat(np.repeat(fr,3,0),3,1))
iio.mimsave(f"{OUT}/movie_bm4d_block.gif",g,fps=20,loop=0)
print("saved movie_bm4d_block.gif (left=raw, right=BM4D)")

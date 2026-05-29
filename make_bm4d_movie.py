"""BM4D denoise + movie for a given acquisition. VST+BM4D on cropped FOV window, then a
movie with light temporal smoothing + contrast (no masks, no mean). Usage: python make_bm4d_movie.py <ACQ>"""
import os, sys, glob, numpy as np, tifffile, imageio.v2 as imageio, bm4d
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from scipy.ndimage import uniform_filter1d, gaussian_filter
DATA="/scratch/sd5963/voltage_denoising_2026/data"; OUT="/scratch/sd5963/voltage_denoising_2026/figs"; FR=440
acq=sys.argv[1] if len(sys.argv)>1 else "00011"
x0,x1,y0,y1=47,334,1,149; S,E=200,560                    # 360-frame window
fn=sorted(g for g in glob.glob(DATA+f"/*{acq}_splatted_aligned_to_session.tif") if os.path.getsize(g)>1e5)[0]
blk=tifffile.imread(fn).astype(np.float32)[S:E,y0:y1,x0:x1]
print("acq",acq,"block",blk.shape)
mu=blk.mean(0); var=blk.var(0); A=np.polyfit(mu.ravel(),var.ravel(),1); gain=max(A[0],1e-3); rd=max(A[1],0)
gat=lambda x:2*np.sqrt(np.maximum(x/gain+3/8+rd/gain**2,0))
def igat(y): return gain*((y/2)**2+0.25*np.sqrt(1.5)*y**-1-11/8*y**-2+0.25*np.sqrt(1.5)*np.where(y>0,y**-3,0)-1/8-rd/gain**2)
den=igat(bm4d.bm4d(gat(blk),sigma_psd=1.0)).astype(np.float32)
tifffile.imwrite(f"denoise/results/bm4d_{acq}_crop.tif",den); print("BM4D done, noise %.1f->%.1f"%(
    np.median(np.std(np.diff(blk,axis=0),axis=0)), np.median(np.std(np.diff(den,axis=0),axis=0))))
# movie (light smoothing + contrast)
sm=gaussian_filter(uniform_filter1d(den,9,axis=0),sigma=(0,0.8,0.8)); lo,hi=np.percentile(sm,60),np.percentile(sm,99.6)
def render(fi):
    fig,ax=plt.subplots(figsize=(8,4.1)); ax.imshow(np.clip((sm[fi]-lo)/(hi-lo),0,1),cmap="gray",vmin=0,vmax=1); ax.axis("off")
    ax.set_title(f"BM4D denoised — acq_{acq} (real data, no masks)  t={(S+fi)/FR:.3f}s",fontsize=9)
    fig.tight_layout(pad=0.3); fig.canvas.draw(); b=np.asarray(fig.canvas.buffer_rgba())[...,:3].copy(); plt.close(fig); return b
imageio.mimsave(f"{OUT}/movie_bm4d_{acq}.gif",[render(fi) for fi in range(0,E-S,2)],fps=20)
print(f"saved figs/movie_bm4d_{acq}.gif")

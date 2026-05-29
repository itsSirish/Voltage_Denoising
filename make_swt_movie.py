"""ZERO-SHOT denoised MOVIE: shift-invariant wavelet thresholding (SWT k=0.3) applied
PER-PIXEL across the full 2200-frame trace, then played frame-by-frame. NO training, NO
masks, NO mean-substitution — real per-frame pixels (honest panel = contrast only).
The frontier-champion method (74% spikes / 1.47x noise on ROI traces). acq_00011, cropped FOV.
Usage: python make_swt_movie.py"""
import glob, numpy as np, tifffile, imageio.v2 as imageio, pywt
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from scipy.ndimage import uniform_filter1d, gaussian_filter
DATA="/scratch/sd5963/voltage_denoising_2026/data"; OUT="/scratch/sd5963/voltage_denoising_2026/figs"; FR=440
x0,x1,y0,y1=47,334,1,149; S,E=300,560; K=0.3; WAV="sym8"; LVL=4

raw=tifffile.imread(sorted(glob.glob(DATA+"/*00011_splatted_aligned_to_session.tif"))[0]).astype(np.float32)[:,y0:y1,x0:x1]
T,H,W=raw.shape; print("movie",raw.shape,"  SWT k=",K)

# ---- per-pixel SWT k=0.3 denoise (chunked over pixels), on the FULL trace ----
flat=raw.reshape(T,H*W).T                                  # (Npix, T)
pad=(-T)%(2**LVL); den=np.empty_like(flat)
for s in range(0,flat.shape[0],8000):
    x=flat[s:s+8000]; xp=np.pad(x,((0,0),(0,pad)),mode="reflect")
    c=pywt.swt(xp,WAV,level=LVL,axis=-1,trim_approx=True,norm=True)
    sigma=np.median(np.abs(c[-1]),axis=-1)/0.6745          # per-pixel noise std (MAD)
    lam=(K*sigma*np.sqrt(2*np.log(T)))[:,None]             # tuned (k<1) universal threshold
    out=[c[0]]+[cd*(np.abs(cd)>=lam) for cd in c[1:]]      # hard threshold (preserves amplitude)
    den[s:s+8000]=pywt.iswt(out,WAV,norm=True,axis=-1)[:,:T]
den=den.T.reshape(T,H,W).astype(np.float32)
# per-pixel temporal noise (std of frame-to-frame diff) sanity metric
nr_raw=np.median(np.std(np.diff(raw,axis=0),axis=0)); nr_den=np.median(np.std(np.diff(den,axis=0),axis=0))
print(f"per-pixel temporal noise  raw {nr_raw:.2f} -> SWT {nr_den:.2f}  ({nr_raw/nr_den:.2f}x)")
tifffile.imwrite("denoise/results/swt_00011_crop.tif",den[S:E]); print("saved denoise/results/swt_00011_crop.tif")

# ============ MOVIE 1: HONEST side-by-side raw | SWT (contrast only, real pixels) ============
P={"raw (splatted)":raw[S:E],"SWT k=0.3 (denoised)":den[S:E]}
sc={nm:(np.percentile(v,2),np.percentile(v,99.5)) for nm,v in P.items()}
def render_h(j):
    fig,ax=plt.subplots(1,2,figsize=(11,2.9))
    for a,(nm,v) in zip(ax,P.items()):
        lo,hi=sc[nm]; a.imshow(v[j],cmap="gray",vmin=lo,vmax=hi); a.set_title(nm,fontsize=11,weight="bold"); a.axis("off")
    fig.suptitle(f"HONEST zero-shot SWT denoise (real pixels, no masks/mean) — t={(S+j)/FR:.3f}s",fontsize=10)
    fig.tight_layout(rect=[0,0,1,0.9]); fig.canvas.draw()
    b=np.asarray(fig.canvas.buffer_rgba())[...,:3].copy(); plt.close(fig); return b
imageio.imwrite(f"{OUT}/_still_swt_honest.png",render_h((E-S)//2))
imageio.mimsave(f"{OUT}/movie_swt_honest.gif",[render_h(j) for j in range(0,E-S,2)],fps=18)
print("saved figs/movie_swt_honest.gif + _still_swt_honest.png")

# ============ MOVIE 2: watchable display (light temporal+spatial smooth + contrast) ============
sm=gaussian_filter(uniform_filter1d(den,9,axis=0),sigma=(0,0.8,0.8))[S:E]
lo,hi=np.percentile(sm,60),np.percentile(sm,99.6)
def render_d(fi):
    fig,ax=plt.subplots(figsize=(8,4.1)); ax.imshow(np.clip((sm[fi]-lo)/(hi-lo),0,1),cmap="gray",vmin=0,vmax=1); ax.axis("off")
    ax.set_title(f"SWT k=0.3 denoised (display: +light smoothing) — acq_00011  t={(S+fi)/FR:.3f}s",fontsize=9)
    fig.tight_layout(pad=0.3); fig.canvas.draw()
    b=np.asarray(fig.canvas.buffer_rgba())[...,:3].copy(); plt.close(fig); return b
imageio.imwrite(f"{OUT}/_still_swt_display.png",render_d((E-S)//2))
imageio.mimsave(f"{OUT}/movie_swt_display.gif",[render_d(fi) for fi in range(0,E-S,2)],fps=20)
print("saved figs/movie_swt_display.gif + _still_swt_display.png")

"""Side-by-side of the NATURAL data (no denoising methods):
  LEFT  = the data only (nothing overlaid)
  RIGHT = same data + ROI masks
Cells are made visible the natural way — a short rolling temporal average beats down the
per-frame shot noise so the real cell bodies/outlines emerge and you can watch them fire."""
import os, sys, glob, pickle, numpy as np, tifffile, imageio.v2 as imageio
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from scipy.ndimage import uniform_filter1d, gaussian_filter

DATA="/scratch/sd5963/voltage_denoising_2026/data"; OUT="/scratch/sd5963/voltage_denoising_2026/figs"; FR=440
STILL="--still" in sys.argv
ext=pickle.load(open(f"{DATA}/extracted.pkl","rb")); roi=ext["roi_masks"]>0
fn=sorted(g for g in glob.glob(DATA+"/*00011_splatted_aligned_to_session.tif") if os.path.getsize(g)>1e5)[0]
mov=tifffile.imread(fn).astype(np.float32)                       # the natural data (2200,150,382)

W=25                                                             # heavier rolling temporal avg
sm=uniform_filter1d(mov,size=W,axis=0)
sm=gaussian_filter(sm,sigma=(0,1.1,1.1))                         # light spatial smooth -> remove speckle
# crop registration-stripe fill margins to the central valid FOV (~ reference dims)
x0,x1,y0,y1=47,334,1,149
sm=sm[:,y0:y1,x0:x1]; roi=roi[:,y0:y1,x0:x1]
print("cropped FOV -> ",sm.shape[1:])
# active window with firing
tr=np.stack([mov[:,m].mean(1) for m in (ext["roi_masks"]>0)]); tr=tr-tr.mean(1,keepdims=True)
WIN=int(2.5*FR); s=int(np.convolve(np.abs(tr).sum(0),np.ones(WIN),"valid").argmax()); e=s+WIN
# high contrast: background -> black, cell bodies -> bright (like reference)
lo,hi=np.percentile(sm[s:e],70),np.percentile(sm[s:e],99.6)
print("window %.2f-%.2fs scale[%.0f,%.0f]"%(s/FR,e/FR,lo,hi))

def render(fi):
    fig,ax=plt.subplots(1,2,figsize=(14,3.0))
    ax[0].imshow(sm[fi],cmap="gray",vmin=lo,vmax=hi); ax[0].set_title("data",fontsize=12,weight="bold"); ax[0].axis("off")
    ax[1].imshow(sm[fi],cmap="gray",vmin=lo,vmax=hi)
    for i in range(19): ax[1].contour(roi[i],levels=[0.5],colors="red",linewidths=0.7)
    ax[1].set_title("data + ROI masks",fontsize=12,weight="bold"); ax[1].axis("off")
    fig.suptitle(f"acq_00011  t={fi/FR:.3f}s   (natural data, rolling-avg {W} frames)",fontsize=10)
    fig.tight_layout(rect=[0,0,1,0.92])
    fig.canvas.draw(); b=np.asarray(fig.canvas.buffer_rgba())[...,:3].copy(); plt.close(fig); return b

if STILL:
    imageio.imwrite(f"{OUT}/_still_data_vs_roi.png",render((s+e)//2)); print("still saved")
else:
    imageio.mimsave(f"{OUT}/movie_data_vs_roi.gif",[render(fi) for fi in range(s,e,3)],fps=20)
    print("saved figs/movie_data_vs_roi.gif")

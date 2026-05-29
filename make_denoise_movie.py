"""Side-by-side movie: Gaussian-splatted (noisy) vs SUPPORT-denoised, in dF/F so ROIs
flash when they spike. ROI contours overlaid; live dF/F traces with a moving time cursor.
Auto-selects the most active ~2.3 s window so there's spiking to see."""
import os, glob, pickle, numpy as np, tifffile, imageio.v2 as imageio
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import matplotlib.cm as cm

DATA="/scratch/sd5963/voltage_denoising_2026/data"; OUT="/scratch/sd5963/voltage_denoising_2026/figs"
DEN="/scratch/sd5963/voltage_denoising_2026/denoise/results/support_pretrained_00011.tif"
FR=440
with open(f"{DATA}/extracted.pkl","rb") as fh: ext=pickle.load(fh)
roi=ext["roi_masks"]>0                                  # (19,150,382) bool

noisy_fn=sorted(g for g in glob.glob(DATA+"/*00011_splatted_aligned_to_session.tif") if os.path.getsize(g)>1e5)[0]
noisy=tifffile.imread(noisy_fn).astype(np.float32)      # (2200,150,382)
den=tifffile.imread(DEN).astype(np.float32)             # (2140,150,382) = input[30:2170]
M=30                                                    # SUPPORT trims (61-1)/2 each end
noisy=noisy[M:M+den.shape[0]]                           # align
print("aligned:",noisy.shape, den.shape)

def dff(mov):                                           # per-pixel dF/F vs 20th-pct baseline
    f0=np.percentile(mov,20,axis=0); return (mov-f0)/(np.abs(f0)+1e-3)
dn=dff(noisy); dd=dff(den)

def roi_trace(mov):                                     # per-ROI mean -> dF/F trace
    tr=np.stack([mov[:,m].mean(1) for m in roi])        # (19,T)
    f0=np.percentile(tr,20,axis=1,keepdims=True); return (tr-f0)/(np.abs(f0)+1e-3)
trd=roi_trace(den)

# pick most active ~2.3s window from denoised ROI activity
WIN=int(2.3*FR); act=np.abs(trd).sum(0)
cs=np.convolve(act,np.ones(WIN),"valid"); s=int(cs.argmax()); e=s+WIN
print("active window frames %d-%d (%.2f-%.2f s)"%(s,e,s/FR,e/FR))
STEP=3; frames=range(s,e,STEP)                          # downsample for gif

# display scaling
vmaxN=np.percentile(dn[s:e],99.0); vmaxD=np.percentile(dd[s:e],99.0)
colors=cm.tab20(np.linspace(0,1,19))
show_rois=[0,5,9]                                       # 3 ROIs to trace

def contour_overlay(ax,img,vmax,title):
    ax.imshow(img,cmap="inferno",vmin=0,vmax=vmax); ax.set_title(title,fontsize=12,weight="bold")
    for i in range(19):
        ax.contour(roi[i],levels=[0.5],colors=[colors[i]],linewidths=0.7)
    ax.axis("off")

tt=np.arange(s,e)/FR
gif=[]
for fi in frames:
    fig=plt.figure(figsize=(12,6.2))
    gs=fig.add_gridspec(2,2,height_ratios=[2.4,1])
    a0=fig.add_subplot(gs[0,0]); contour_overlay(a0,dn[fi],vmaxN,"Gaussian-splatted (noisy)")
    a1=fig.add_subplot(gs[0,1]); contour_overlay(a1,dd[fi],vmaxD,"SUPPORT-denoised")
    at=fig.add_subplot(gs[1,:])
    for k,r in enumerate(show_rois):
        at.plot(tt,trd[r,s:e]+k*1.2,color=colors[r],lw=0.7)
        at.text(tt[0]-0.03,k*1.2,f"#{r}",color=colors[r],ha="right",va="center",fontsize=8)
    at.axvline(fi/FR,color="white",lw=1.2); at.axvline(fi/FR,color="k",lw=0.5,ls=":")
    at.set_xlim(tt[0],tt[-1]); at.set_yticks([]); at.set_xlabel("time (s)")
    at.set_title("SUPPORT-denoised ROI dF/F traces (cursor = current frame)",fontsize=9)
    fig.suptitle(f"acq_00011  t={fi/FR:.3f}s   (dF/F; ROIs flash when active)",fontsize=11)
    fig.tight_layout(rect=[0,0,1,0.96])
    fig.canvas.draw(); buf=np.asarray(fig.canvas.buffer_rgba())[...,:3].copy()
    gif.append(buf); plt.close(fig)
imageio.mimsave(f"{OUT}/movie_splat_vs_support.gif",gif,fps=22)
print("saved figs/movie_splat_vs_support.gif  (%d frames)"%len(gif))

"""'Neurons firing' movie: each ROI rendered as a filled blob whose brightness = its
dF/F at that instant (ROI-averaged, so per-pixel noise cancels). Cells flash when active.
Left: ROI-activity map on anatomy. Right: dF/F traces with a moving cursor.
Uses SUPPORT-denoised movie; falls back to splatted if absent."""
import os, glob, pickle, numpy as np, tifffile, imageio.v2 as imageio
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import matplotlib.cm as cm
from scipy.ndimage import uniform_filter1d

DATA="/scratch/sd5963/voltage_denoising_2026/data"; OUT="/scratch/sd5963/voltage_denoising_2026/figs"; FR=440
ext=pickle.load(open(f"{DATA}/extracted.pkl","rb")); roi=ext["roi_masks"]>0          # (19,150,382)
den=tifffile.imread("denoise/results/support_pretrained_00011.tif").astype(np.float32)
anat=den.mean(0); anat=(anat-np.percentile(anat,5))/(np.percentile(anat,99.5)-np.percentile(anat,5)); anat=np.clip(anat,0,1)

# ROI-averaged traces -> dF/F (noise cancels over the mask)
tr=np.stack([den[:,m].mean(1) for m in roi])                                          # (19,T)
F0=np.percentile(tr,20,axis=1,keepdims=True); dff=(tr-F0)/(np.abs(F0)+1e-3)
dff=uniform_filter1d(dff,size=3,axis=1)
T=den.shape[0]

# active window
act=np.abs(dff).sum(0); WIN=int(2.0*FR)
s=int(np.convolve(act,np.ones(WIN),"valid").argmax()); e=s+WIN
print("window %.2f-%.2f s"%(s/FR,e/FR))
STEP=3; frames=range(s,e,STEP)
vmax=np.percentile(dff[:,s:e],99.0); print("dff vmax",vmax)

# precompute label coords
cents=[np.argwhere(m).mean(0) for m in roi]
hot=cm.hot; tab=cm.tab20(np.linspace(0,1,19))
show=[int(i) for i in np.argsort(-dff[:,s:e].max(1))[:4]]                              # 4 most active ROIs
tt=np.arange(s,e)/FR
gif=[]
for fi in frames:
    rgb=np.stack([anat]*3,-1)*0.45                                                     # dim anatomy bg
    for i,m in enumerate(roi):
        a=np.clip(dff[i,fi]/vmax,0,1)                                                  # activity 0..1
        col=np.array(hot(0.2+0.8*a)[:3])
        rgb[m]=(1-a*0.9)*rgb[m]+(a*0.9)*col                                            # blend brighter when active
    fig=plt.figure(figsize=(13,5)); gs=fig.add_gridspec(2,1,height_ratios=[2.3,1])
    a0=fig.add_subplot(gs[0]); a0.imshow(rgb); a0.axis("off")
    a0.set_title("Neurons firing — ROI brightness = denoised dF/F (SUPPORT)",weight="bold")
    for i,(cy,cx) in enumerate(cents): a0.text(cx,cy,str(i),color="white",fontsize=6,ha="center",va="center")
    at=fig.add_subplot(gs[1])
    for k,r in enumerate(show):
        at.plot(tt,dff[r,s:e]+k*vmax*1.1,color=tab[r],lw=0.7); at.text(tt[0]-.03,k*vmax*1.1,f"#{r}",color=tab[r],ha="right",va="center",fontsize=8)
    at.axvline(fi/FR,color="k",lw=1); at.set_xlim(tt[0],tt[-1]); at.set_yticks([]); at.set_xlabel("time (s)")
    at.set_title("dF/F traces (most active ROIs)",fontsize=9)
    fig.suptitle(f"acq_00011  t={fi/FR:.3f}s",fontsize=10); fig.tight_layout(rect=[0,0,1,0.96])
    fig.canvas.draw(); gif.append(np.asarray(fig.canvas.buffer_rgba())[...,:3].copy()); plt.close(fig)
imageio.mimsave(f"{OUT}/movie_neurons_firing.gif",gif,fps=20)
print("saved figs/movie_neurons_firing.gif (%d frames)"%len(gif))

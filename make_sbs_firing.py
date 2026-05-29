"""Side-by-side neurons-firing: noisy (splatted) | denoised (SUPPORT).
Each ROI region GLOWS (grayscale white) by its dF/F at that frame — NO numbers, NO outlines,
NO color hues. Brightness = real recovered signal (ROI-mask-averaged). Shared scale = fair."""
import os, sys, glob, pickle, numpy as np, tifffile, imageio.v2 as imageio
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from scipy.ndimage import uniform_filter1d

DATA="/scratch/sd5963/voltage_denoising_2026/data"; OUT="/scratch/sd5963/voltage_denoising_2026/figs"; FR=440
STILL="--still" in sys.argv
ext=pickle.load(open(f"{DATA}/extracted.pkl","rb")); roi=ext["roi_masks"]>0
noisy_fn=sorted(g for g in glob.glob(DATA+"/*00011_splatted_aligned_to_session.tif") if os.path.getsize(g)>1e5)[0]
noisy=tifffile.imread(noisy_fn).astype(np.float32)
den=tifffile.imread("denoise/results/support_pretrained_00011.tif").astype(np.float32)
M=30; noisy=noisy[M:M+den.shape[0]]

def traces(mov):
    tr=np.stack([mov[:,m].mean(1) for m in roi]); f0=np.percentile(tr,20,axis=1,keepdims=True)
    return uniform_filter1d((tr-f0)/(np.abs(f0)+1e-3),size=3,axis=1)
tn=traces(noisy); td=traces(den)

anat=den.mean(0); anat=np.clip((anat-np.percentile(anat,5))/(np.percentile(anat,99.5)-np.percentile(anat,5)),0,1)
act=np.abs(td).sum(0); WIN=int(2.0*FR); s=int(np.convolve(act,np.ones(WIN),"valid").argmax()); e=s+WIN
vmax=np.percentile(td[:,s:e],99.0); print("window %.2f-%.2fs vmax %.2f"%(s/FR,e/FR,vmax))

def frame(tr,fi):                                   # dim grayscale anatomy + white glow per ROI
    rgb=np.stack([anat]*3,-1)*0.35
    for i,m in enumerate(roi):
        a=np.clip(tr[i,fi]/vmax,0,1); rgb[m]=np.clip(rgb[m]+a,0,1)
    return rgb

def render(fi):
    fig,ax=plt.subplots(1,2,figsize=(14,3.0))
    ax[0].imshow(frame(tn,fi)); ax[0].set_title("Gaussian-splatted (noisy)",fontsize=12,weight="bold"); ax[0].axis("off")
    ax[1].imshow(frame(td,fi)); ax[1].set_title("SUPPORT-denoised",fontsize=12,weight="bold"); ax[1].axis("off")
    fig.suptitle(f"acq_00011  t={fi/FR:.3f}s   (ROI brightness = dF/F; no markers)",fontsize=10)
    fig.tight_layout(rect=[0,0,1,0.92])
    fig.canvas.draw(); b=np.asarray(fig.canvas.buffer_rgba())[...,:3].copy(); plt.close(fig); return b

if STILL:
    pk=s+int(act[s:e].argmax()); imageio.imwrite(f"{OUT}/_still_sbs_firing.png",render(pk)); print("still @",pk)
else:
    imageio.mimsave(f"{OUT}/movie_sbs_firing.gif",[render(fi) for fi in range(s,e,3)],fps=20)
    print("saved figs/movie_sbs_firing.gif")

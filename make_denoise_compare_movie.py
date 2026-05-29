"""DENOISING comparison movie (REAL data): noisy | BM4D | SUPPORT | SRDTrans.
Common clean anatomy (true temporal mean) as cell structure + each method's OWN dF/F firing,
normalized PER PANEL (so every panel is visible). Cropped FOV, BM4D's frame window."""
import os, sys, glob, pickle, numpy as np, tifffile, imageio.v2 as imageio
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from scipy.ndimage import uniform_filter1d, gaussian_filter
DATA="/scratch/sd5963/voltage_denoising_2026/data"; OUT="/scratch/sd5963/voltage_denoising_2026/figs"; FR=440
STILL="--still" in sys.argv
x0,x1,y0,y1=47,334,1,149; S,E=300,560                      # BM4D window
raw=tifffile.imread(sorted(glob.glob(DATA+"/*00011_splatted_aligned_to_session.tif"))[0]).astype(np.float32)[:,y0:y1,x0:x1]
anat=gaussian_filter(raw.mean(0),0.6); anat=np.clip((anat-np.percentile(anat,60))/(np.percentile(anat,99.6)-np.percentile(anat,60)),0,1)
sup=tifffile.imread("denoise/results/support_trained_00011.tif").astype(np.float32)[:,y0:y1,x0:x1]
srd=tifffile.imread(glob.glob("denoise/results_srdtrans/test/**/acq_00011_*output.tif",recursive=True)[0]).astype(np.float32)[:,y0:y1,x0:x1]
bm4=tifffile.imread("denoise/results/bm4d_00011_crop.tif").astype(np.float32)        # already frames S:E
# align all to BM4D window S:E (SUPPORT trimmed 30 at start -> index shift)
def dff(mov):
    F0=np.percentile(mov,20,axis=0); d=uniform_filter1d((mov-F0)/(np.abs(F0)+1e-3),5,axis=0); return gaussian_filter(d,(0,0.6,0.6))
P={"noisy (splatted)":dff(raw)[S:E], "BM4D":dff(np.concatenate([raw[:S],bm4,raw[E:]]) if bm4.shape[0]==E-S else raw)[S:E],
   "SUPPORT (trained)":dff(sup)[S-30:E-30], "SRDTrans":dff(srd)[S:E]}
# per-panel display scale
sc={k:(np.percentile(v,50),np.percentile(v,99.3)) for k,v in P.items()}
print("frames",E-S,"| scales:",{k:(round(a,2),round(b,2)) for k,(a,b) in sc.items()})
def render(j):
    fig,ax=plt.subplots(1,4,figsize=(17,2.7))
    for a,(nm,v) in zip(ax,P.items()):
        lo,hi=sc[nm]; a.imshow(np.clip((anat*0.5)+ (np.clip((v[j]-lo)/(hi-lo),0,1))*0.85,0,1),cmap="gray",vmin=0,vmax=1)
        a.set_title(nm,fontsize=11,weight="bold"); a.axis("off")
    fig.suptitle(f"DENOISING (real data) — acq_00011  t={(S+j)/FR:.3f}s   (anatomy + each method's dF/F)",fontsize=11)
    fig.tight_layout(rect=[0,0,1,0.9]); fig.canvas.draw(); b=np.asarray(fig.canvas.buffer_rgba())[...,:3].copy(); plt.close(fig); return b
if STILL: imageio.imwrite(f"{OUT}/_still_denoise_methods.png",render((E-S)//2)); print("still saved")
else: imageio.mimsave(f"{OUT}/movie_denoise_methods.gif",[render(j) for j in range(0,E-S,2)],fps=18); print("saved movie")

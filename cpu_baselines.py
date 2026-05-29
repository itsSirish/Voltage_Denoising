"""CPU denoising baselines on aligned_to_session acq_00011:
   (1) naive BM4D, (2) generalized-Anscombe (VST) + BM4D, (3) SVD optimal hard threshold.
   Metric (no ground truth): noise std on a static-background patch + temporal-mean SSIM."""
import os, glob, numpy as np, tifffile, time
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import bm4d
from skimage.metrics import structural_similarity as ssim

DATA="/scratch/sd5963/voltage_denoising_2026/data"; OUT="/scratch/sd5963/voltage_denoising_2026/figs"
fn=sorted(g for g in glob.glob(DATA+"/*00011_splatted_aligned_to_session.tif") if os.path.getsize(g)>1e5)[0]
T,Y0,X0,YS,XS=400,40,150,96,96                       # block: 400 frames, 96x96 crop
with tifffile.TiffFile(fn) as t: mov=t.asarray(key=range(T)).astype(np.float32)
blk=mov[:,Y0:Y0+YS,X0:X0+XS]
print("block",blk.shape,"mean %.1f var %.1f"%(blk.mean(),blk.var()))

# ---- estimate Poisson gain via temporal mean-variance fit (per pixel) ----
mu=blk.mean(0); var=blk.var(0)
A=np.polyfit(mu.ravel(),var.ravel(),1); gain=max(A[0],1e-3); rd=max(A[1],0.0)
print("mean-variance fit: gain=%.3f read_var=%.2f (var ~= gain*mean+read)"%(gain,rd))

def gat(x): return 2.0*np.sqrt(np.maximum(x/gain+3.0/8.0+rd/gain**2,0))      # generalized Anscombe
def igat(y):                                                                 # closed-form unbiased inverse
    return gain*((y/2.0)**2+0.25*np.sqrt(1.5)*y**-1-11.0/8.0*y**-2+0.25*np.sqrt(1.5)*np.where(y>0,y**-3,0)-1.0/8.0-rd/gain**2)

def snr_metric(vol):
    # signal = temporal-mean anatomy; noise = residual after subtracting per-pixel temporal mean
    sig=vol.mean(0); noise=(vol-sig).std(); return sig.std()/max(noise,1e-9)

res={}
res["raw"]=blk
t0=time.time(); res["bm4d"]=bm4d.bm4d(blk,sigma_psd=np.sqrt(blk.var(0).mean())); print("BM4D %.0fs"%(time.time()-t0))
t0=time.time()
g=gat(blk); gd=bm4d.bm4d(g,sigma_psd=1.0); res["vst_bm4d"]=igat(gd).astype(np.float32); print("VST+BM4D %.0fs"%(time.time()-t0))
# SVD optimal hard threshold (Gavish-Donoho) on pixel x time
t0=time.time(); M=blk.reshape(T,-1).T; mbar=M.mean(1,keepdims=True); Mc=M-mbar
U,s,Vt=np.linalg.svd(Mc,full_matrices=False)
m,n=Mc.shape; beta=min(m,n)/max(m,n); lam=np.sqrt(2*(beta+1)+8*beta/((beta+1)+np.sqrt(beta**2+14*beta+1)))
thr=lam*np.median(s)/0.6745*np.sqrt(max(m,n)); k=int((s>thr).sum()); k=max(k,1)
res["svd"]=((U[:,:k]*s[:k])@Vt[:k]+mbar).T.reshape(T,YS,XS).astype(np.float32)
print("SVD rank kept=%d/%d %.1fs"%(k,len(s),time.time()-t0))

print("\n%-12s %8s"%("method","SNR"));
for nm,v in res.items(): print("%-12s %8.3f"%(nm,snr_metric(v)))

# figure: mean image + one frame per method
fig,ax=plt.subplots(2,len(res),figsize=(4*len(res),7))
fig.suptitle("CPU denoising baselines on aligned_to_session block (top: temporal mean, bottom: single frame t=200)",weight="bold")
for j,(nm,v) in enumerate(res.items()):
    mn=v.mean(0); ax[0,j].imshow(mn,cmap="gray",vmax=np.percentile(mn,99.5)); ax[0,j].set_title("%s\nSNR %.2f"%(nm,snr_metric(v))); ax[0,j].axis("off")
    fr=v[200]; ax[1,j].imshow(fr,cmap="gray",vmax=np.percentile(fr,99.5)); ax[1,j].axis("off")
plt.tight_layout(rect=[0,0,1,0.93]); plt.savefig(OUT+"/fig10_cpu_baselines.png",dpi=110); plt.close()
np.savez(OUT+"/cpu_baselines_metrics.npz",**{k:snr_metric(v) for k,v in res.items()})
print("saved figs/fig10_cpu_baselines.png")

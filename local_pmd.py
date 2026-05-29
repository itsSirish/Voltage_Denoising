"""Localized low-rank denoiser — the core of PMD (penalized matrix decomposition) without
the TV/spline penalties: tile the FOV into overlapping spatial patches; on each patch's
(pixels x time) matrix keep only components above the Gavish-Donoho optimal threshold;
re-tile with overlap averaging. Same block as cpu_baselines for a fair comparison."""
import os, glob, numpy as np, tifffile, time
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

DATA="/scratch/sd5963/voltage_denoising_2026/data"; OUT="/scratch/sd5963/voltage_denoising_2026/figs"
fn=sorted(g for g in glob.glob(DATA+"/*00011_splatted_aligned_to_session.tif") if os.path.getsize(g)>1e5)[0]
T,Y0,X0,YS,XS=400,40,150,96,96
with tifffile.TiffFile(fn) as t: mov=t.asarray(key=range(T)).astype(np.float32)
blk=mov[:,Y0:Y0+YS,X0:X0+XS]                              # (T,Y,X)

def gd_rank(s, m, n):                                     # Gavish-Donoho optimal hard threshold
    beta=min(m,n)/max(m,n)
    lam=np.sqrt(2*(beta+1)+8*beta/((beta+1)+np.sqrt(beta**2+14*beta+1)))
    thr=lam*np.median(s)/0.6745*np.sqrt(max(m,n))
    return max(int((s>thr).sum()),1)

P, STR = 32, 16                                           # patch size, stride (overlap)
t0=time.time()
acc=np.zeros_like(blk); wsum=np.zeros((YS,XS),np.float32)
for y in range(0,YS-P+1,STR):
    for x in range(0,XS-P+1,STR):
        patch=blk[:,y:y+P,x:x+P].reshape(T,-1)            # (T, P*P)
        M=patch.T; mb=M.mean(1,keepdims=True); Mc=M-mb    # (pix, T)
        U,s,Vt=np.linalg.svd(Mc,full_matrices=False)
        k=gd_rank(s,*Mc.shape)
        den=((U[:,:k]*s[:k])@Vt[:k]+mb).T.reshape(T,P,P)
        acc[:,y:y+P,x:x+P]+=den; wsum[y:y+P,x:x+P]+=1.0
pmd=(acc/np.maximum(wsum,1e-9)).astype(np.float32)
print("local-PMD done %.1fs, patch %d stride %d"%(time.time()-t0,P,STR))

def snr(v): sig=v.mean(0); return sig.std()/max((v-sig).std(),1e-9)
np.save(OUT+"/local_pmd_block.npy", pmd)
print("raw SNR %.3f -> local-PMD SNR %.3f"%(snr(blk),snr(pmd)))

fig,ax=plt.subplots(1,3,figsize=(13,4.5))
for a,(nm,v) in zip(ax,[("raw",blk),("local-PMD mean",pmd),("local-PMD frame t=200",pmd)]):
    im=v.mean(0) if "mean" in nm or nm=="raw" else v[200]
    a.imshow(im,cmap="gray",vmax=np.percentile(im,99.5)); a.set_title(nm); a.axis("off")
plt.tight_layout(); plt.savefig(OUT+"/fig11_local_pmd.png",dpi=110); plt.close()
print("saved figs/fig11_local_pmd.png")

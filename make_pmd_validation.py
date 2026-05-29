"""PMD (penalized matrix decomposition / local low-rank) as denoiser, added to the
noise-vs-spike comparison. Patchwise truncated-SVD with Gavish-Donoho threshold on the
cropped-FOV window, then ROI traces vs lab GT spikes."""
import glob, pickle, numpy as np, tifffile
DATA="/scratch/sd5963/voltage_denoising_2026/data"; FR=440; x0,x1,y0,y1=47,334,1,149; S,E=300,560; n=E-S
proc=pickle.load(open(f"{DATA}/processed.pkl","rb")); roi=(np.asarray(proc["roi_masks"])>0)[:,y0:y1,x0:x1]
gt=np.asarray(proc["spikes"])[1,0][:,S:E]; NR=roi.shape[0]
raw=tifffile.imread(sorted(glob.glob(DATA+"/*00011_splatted_aligned_to_session.tif"))[0]).astype(np.float32)[S:E,y0:y1,x0:x1]
def gd_rank(s,m,N):
    beta=min(m,N)/max(m,N); lam=np.sqrt(2*(beta+1)+8*beta/((beta+1)+np.sqrt(beta**2+14*beta+1)))
    return max(int((s>lam*np.median(s)/0.6745*np.sqrt(max(m,N))).sum()),1)
# local-PMD: overlapping spatial patches, low-rank truncation per patch
H,W=raw.shape[1:]; P,ST=32,16; acc=np.zeros_like(raw); wsum=np.zeros((H,W),np.float32)
for yy in range(0,H-P+1,ST):
    for xx in range(0,W-P+1,ST):
        patch=raw[:,yy:yy+P,xx:xx+P].reshape(n,-1); Mc=patch.T-patch.T.mean(1,keepdims=True)
        U,sg,Vt=np.linalg.svd(Mc,full_matrices=False); k=gd_rank(sg,*Mc.shape)
        den=((U[:,:k]*sg[:k])@Vt[:k]+patch.T.mean(1,keepdims=True)).T.reshape(n,P,P)
        acc[:,yy:yy+P,xx:xx+P]+=den; wsum[yy:yy+P,xx:xx+P]+=1
pmd=acc/np.maximum(wsum,1e-9)
print("PMD done, noise %.1f->%.1f"%(np.median(np.std(np.diff(raw,axis=0),axis=0)),np.median(np.std(np.diff(pmd,axis=0),axis=0))))
def trace(mov):
    tr=np.stack([mov[:,m].mean(1) for m in roi]); f0=np.percentile(tr,15,axis=1,keepdims=True); return (tr-f0)/(np.abs(f0)+1e-3)
for nm,mov in [("raw",raw),("PMD",pmd)]:
    tr=trace(mov); noises=[]; amps=[]
    for i in range(NR):
        sp=np.where(gt[i])[0]; q=np.ones(n,bool)
        for p in sp: q[max(0,p-3):p+4]=False
        noises.append(tr[i][q].std())
        if len(sp): amps.append(np.median([tr[i][p]-np.median(tr[i]) for p in sp]))
    print(f"{nm:6s} noise {np.median(noises):.4f} spikeAmp {np.nanmedian(amps):.4f}")
np.save("/scratch/sd5963/voltage_denoising_2026/figs/pmd_block.npy",pmd)
print("PMD block saved")

"""VALIDATION: per-ROI dF/F waveforms — raw vs BM4D vs SUPPORT vs SRDTrans — against the
lab's GROUND-TRUTH spikes (acq_00011 = rep1/orient0). All aligned to BM4D's window (frames
300-560) and cropped FOV. Shows noise reduced + spikes preserved, quantified."""
import glob, pickle, numpy as np, tifffile
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
DATA="/scratch/sd5963/voltage_denoising_2026/data"; OUT="/scratch/sd5963/voltage_denoising_2026/figs"; FR=440
x0,x1,y0,y1=47,334,1,149; S,E=300,560; n=E-S
proc=pickle.load(open(f"{DATA}/processed.pkl","rb")); roi=(np.asarray(proc["roi_masks"])>0)[:,y0:y1,x0:x1]
gt=np.asarray(proc["spikes"])[1,0][:,S:E]                         # GT spikes in window (19,260)
NR=roi.shape[0]
raw=tifffile.imread(sorted(glob.glob(DATA+"/*00011_splatted_aligned_to_session.tif"))[0]).astype(np.float32)[S:E,y0:y1,x0:x1]
sup=tifffile.imread("denoise/results/support_trained_00011.tif").astype(np.float32)[S-30:E-30,y0:y1,x0:x1]
srd=tifffile.imread(glob.glob("denoise/results_srdtrans/test/**/acq_00011_*output.tif",recursive=True)[0]).astype(np.float32)[S:E,y0:y1,x0:x1]
bm4=tifffile.imread("denoise/results/bm4d_00011_crop.tif").astype(np.float32)        # already (260,148,287)
def trace(mov):
    tr=np.stack([mov[:,m].mean(1) for m in roi]); f0=np.percentile(tr,15,axis=1,keepdims=True); return (tr-f0)/(np.abs(f0)+1e-3)
T={"raw":trace(raw),"BM4D":trace(bm4),"SUPPORT":trace(sup),"SRDTrans":trace(srd)}

print(f"{'method':10s} {'noise(quiet)':>13s} {'spikeAmp(GT)':>13s} {'noise_redux':>11s} {'spike_keep':>10s}")
res={}
for nm,tr in T.items():
    noises=[]; amps=[]
    for i in range(NR):
        sp=np.where(gt[i])[0]; quiet=np.ones(n,bool)
        for p in sp: quiet[max(0,p-3):p+4]=False
        noises.append(tr[i][quiet].std())
        if len(sp): amps.append(np.median([tr[i][p]-np.median(tr[i]) for p in sp]))
    res[nm]=(np.median(noises),np.nanmedian(amps))
for nm,(nz,amp) in res.items():
    print(f"{nm:10s} {nz:13.4f} {amp:13.4f} {res['raw'][0]/nz:10.2f}x {100*amp/res['raw'][1]:9.0f}%")

ex=np.argsort(-gt.sum(1))[:3]; col={"raw":"0.65","BM4D":"tab:green","SUPPORT":"tab:blue","SRDTrans":"tab:red"}
t=np.arange(n)/FR
fig,axs=plt.subplots(len(ex),1,figsize=(15,8),sharex=True)
for ax,i in zip(axs,ex):
    for nm in T: ax.plot(t,T[nm][i],color=col[nm],lw=0.9 if nm!="raw" else 0.6,label=nm,alpha=0.85 if nm!="raw" else 0.55)
    sp=np.where(gt[i])[0]
    ax.plot(t[sp],[ax.get_ylim()[1]*0.92]*len(sp),"k|",ms=9,label="GT spike" if i==ex[0] else "")
    ax.set_title(f"ROI #{i+1}  ({int(gt[i].sum())} GT spikes)",fontsize=10,loc="left"); ax.set_ylabel("dF/F")
    if i==ex[0]: ax.legend(fontsize=8,ncol=5,loc="upper right")
axs[-1].set_xlabel("time (s)")
fig.suptitle("VALIDATION — ROI dF/F vs ground-truth spikes (raw·BM4D·SUPPORT·SRDTrans): noise↓, spikes kept",fontsize=12,weight="bold")
fig.tight_layout(rect=[0,0,1,0.96]); fig.savefig(f"{OUT}/fig13_validation.png",dpi=130); plt.close()
print("saved figs/fig13_validation.png")

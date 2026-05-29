"""Classical filtering as denoising, validated on ROI traces vs GT spikes.
Butterworth low-pass (30/80 Hz) and band-pass (2-100 Hz), zero-phase (filtfilt).
Measures noise reduction (quiet periods) + spike amplitude retention at lab GT spikes."""
import glob, pickle, numpy as np, tifffile
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from scipy.signal import butter, filtfilt
DATA="/scratch/sd5963/voltage_denoising_2026/data"; OUT="/scratch/sd5963/voltage_denoising_2026/figs"; FR=440
proc=pickle.load(open(f"{DATA}/processed.pkl","rb")); roi=np.asarray(proc["roi_masks"])>0
gtALL=np.asarray(proc["spikes"])[1,0]                       # GT spikes (19, 2179) acq_00011
raw=tifffile.imread(sorted(glob.glob(DATA+"/*00011_splatted_aligned_to_session.tif"))[0]).astype(np.float32)
tr=np.stack([raw[:,m].mean(1) for m in roi]); f0=np.percentile(tr,15,axis=1,keepdims=True); dff=(tr-f0)/(np.abs(f0)+1e-3)
n=min(dff.shape[1],gtALL.shape[1]); dff=dff[:,:n]; gt=gtALL[:,:n]; NR=roi.shape[0]; t=np.arange(n)/FR
ny=FR/2
def lp(x,fc): b,a=butter(4,fc/ny,"low"); return filtfilt(b,a,x,axis=1)
def bp(x,lo,hi): b,a=butter(4,[lo/ny,hi/ny],"band"); return filtfilt(b,a,x,axis=1)
M={"raw":dff,"lowpass 30Hz":lp(dff,30),"lowpass 80Hz":lp(dff,80),"bandpass 2-100Hz":bp(dff,2,100)}

print(f"{'method':16s} {'noise(quiet)':>13s} {'spikeAmp(GT)':>13s} {'noise↓':>8s} {'spike%':>7s}")
base=None
for nm,x in M.items():
    noises=[]; amps=[]
    for i in range(NR):
        sp=np.where(gt[i])[0]; q=np.ones(n,bool)
        for p in sp: q[max(0,p-3):p+4]=False
        noises.append(x[i][q].std())
        if len(sp): amps.append(np.median([x[i][p]-np.median(x[i]) for p in sp]))
    nz,amp=np.median(noises),np.nanmedian(amps); base=base or (nz,amp)
    print(f"{nm:16s} {nz:13.4f} {amp:13.4f} {base[0]/nz:7.2f}x {100*amp/base[1]:6.0f}%")

ex=np.argsort(-gt.sum(1))[:3]; col={"raw":"0.6","lowpass 30Hz":"tab:orange","lowpass 80Hz":"tab:green","bandpass 2-100Hz":"tab:purple"}
c=int(np.median(np.where(gt[ex[0]])[0])); a,b=max(0,c-int(0.7*FR)),min(n,c+int(0.7*FR))
fig,axs=plt.subplots(3,1,figsize=(15,8),sharex=True)
for ax,i in zip(axs,ex):
    for nm,x in M.items(): ax.plot(t[a:b],x[i][a:b],color=col[nm],lw=0.9 if nm!="raw" else 0.6,label=nm,alpha=0.9 if nm!="raw" else 0.5)
    sp=np.where(gt[i])[0]; sp=sp[(sp>=a)&(sp<b)]
    ax.plot(t[sp],[ax.get_ylim()[1]*0.9]*len(sp),"k|",ms=9,label="GT spike" if i==ex[0] else "")
    ax.set_title(f"ROI #{i+1}",fontsize=10,loc="left"); ax.set_ylabel("dF/F")
    if i==ex[0]: ax.legend(fontsize=8,ncol=5,loc="upper right")
axs[-1].set_xlabel("time (s)")
fig.suptitle("FILTERING as denoising — Butterworth LP/BP on ROI dF/F vs GT spikes (noise↓ vs spikes kept)",fontsize=12,weight="bold")
fig.tight_layout(rect=[0,0,1,0.96]); fig.savefig(f"{OUT}/fig14_filtering.png",dpi=130); plt.close()
print("saved figs/fig14_filtering.png")

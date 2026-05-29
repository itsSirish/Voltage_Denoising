"""ZERO-SHOT denoisers (NO training): wavelet thresholding (Donoho-Johnstone) and
Savitzky-Golay, measured on the SAME framework as make_filter_validation.py
(acq_00011 ROI dF/F vs lab GT spikes). Wavelet thresholding is the textbook method
for white-noise + sparse high-freq spikes: a spike concentrates into a few large
wavelet coefficients while white noise spreads into many tiny ones -> threshold the
small ones, keep the big ones, NO temporal blurring (key at 440Hz where a spike is
only ~1-2 frames wide). Savitzky-Golay = local polynomial fit, preserves peak shape.
"""
import glob, pickle, numpy as np, tifffile, pywt
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from scipy.signal import butter, filtfilt, savgol_filter
DATA="/scratch/sd5963/voltage_denoising_2026/data"; OUT="/scratch/sd5963/voltage_denoising_2026/figs"; FR=440

# ---- data + dF/F traces (identical to make_filter_validation.py) ----
proc=pickle.load(open(f"{DATA}/processed.pkl","rb")); roi=np.asarray(proc["roi_masks"])>0
gtALL=np.asarray(proc["spikes"])[1,0]                          # GT spikes (19,2179) acq_00011
raw=tifffile.imread(sorted(glob.glob(DATA+"/*00011_splatted_aligned_to_session.tif"))[0]).astype(np.float32)
tr=np.stack([raw[:,m].mean(1) for m in roi]); f0=np.percentile(tr,15,axis=1,keepdims=True); dff=(tr-f0)/(np.abs(f0)+1e-3)
n=min(dff.shape[1],gtALL.shape[1]); dff=dff[:,:n]; gt=gtALL[:,:n]; NR=roi.shape[0]; t=np.arange(n)/FR
ny=FR/2

# ---- classical anchor (carried over) ----
def bp(x,lo,hi): b,a=butter(4,[lo/ny,hi/ny],"band"); return filtfilt(b,a,x,axis=1)

# ---- wavelet thresholding (per trace, from scratch) ----
def wav_denoise(x, wavelet="sym8", mode="soft", rule="visu", level=4):
    """1-D wavelet shrinkage. sigma from MAD of finest detail (0.6745 = MAD->std for Gaussian)."""
    N=len(x); c=pywt.wavedec(x, wavelet, level=level)
    sigma=np.median(np.abs(c[-1]))/0.6745          # robust noise std from finest detail band
    out=[c[0]]
    for cD in c[1:]:
        if rule=="visu":                            # VisuShrink: universal threshold
            lam=sigma*np.sqrt(2*np.log(N))
        else:                                       # BayesShrink: per-subband, MMSE-ish
            var_y=np.mean(cD**2); var_x=max(var_y-sigma**2,1e-12); lam=sigma**2/np.sqrt(var_x)
        out.append(pywt.threshold(cD, lam, mode=mode))
    return pywt.waverec(out, wavelet)[:N]
def wav_all(x, **kw): return np.stack([wav_denoise(r, **kw) for r in x])

# ---- shift-invariant (undecimated/stationary) wavelet thresholding ----
def swt_denoise(x, wavelet="sym8", mode="hard", level=4, kscale=1.0):
    """Stationary WT: translation-invariant, so it CANNOT shift the peak off its frame.
    kscale<1 = milder threshold (lets weak spikes through at cost of residual noise)."""
    N=len(x); pad=(-N)%(2**level); xp=np.pad(x,(0,pad),mode="reflect")
    c=pywt.swt(xp, wavelet, level=level, trim_approx=True, norm=True)  # [cA, cD_L..cD_1]
    sigma=np.median(np.abs(c[-1]))/0.6745
    lam=kscale*sigma*np.sqrt(2*np.log(N))
    out=[c[0]]+[pywt.threshold(cD,lam,mode=mode) for cD in c[1:]]
    return pywt.iswt(out, wavelet, norm=True)[:N]
def swt_all(x, **kw): return np.stack([swt_denoise(r, **kw) for r in x])

M={
 "raw":dff,
 "bandpass 2-100Hz":bp(dff,2,100),
 "wavelet visu-soft":wav_all(dff,mode="soft",rule="visu"),
 "wavelet visu-hard":wav_all(dff,mode="hard",rule="visu"),
 "wavelet bayes-soft":wav_all(dff,mode="soft",rule="bayes"),
 "wavelet bayes-hard":wav_all(dff,mode="hard",rule="bayes"),
 "SWT hard (shift-inv)":swt_all(dff,mode="hard",kscale=1.0),
 "SWT hard k=0.5":swt_all(dff,mode="hard",kscale=0.5),
 "SWT hard k=0.3":swt_all(dff,mode="hard",kscale=0.3),
 "savgol w5 p3":savgol_filter(dff,5,3,axis=1),
 "savgol w7 p4":savgol_filter(dff,7,4,axis=1),
}

# ---- metric (identical: noise in quiet windows, spike amp at GT) ----
def measure(x):
    noises=[]; amps=[]
    for i in range(NR):
        sp=np.where(gt[i])[0]; q=np.ones(n,bool)
        for p in sp: q[max(0,p-3):p+4]=False
        noises.append(x[i][q].std())
        if len(sp): amps.append(np.median([x[i][p]-np.median(x[i]) for p in sp]))
    return np.median(noises), np.nanmedian(amps)

print(f"{'method':20s} {'noise(quiet)':>13s} {'spikeAmp(GT)':>13s} {'noise↓':>8s} {'spike%':>7s}")
res={}
for nm,x in M.items():
    nz,amp=measure(x); res[nm]=(nz,amp)
    print(f"{nm:20s} {nz:13.4f} {amp:13.4f} {res['raw'][0]/nz:7.2f}x {100*amp/res['raw'][1]:6.0f}%")

# ---- waveform figure ----
ex=np.argsort(-gt.sum(1))[:3]
col={"raw":"0.6","bandpass 2-100Hz":"tab:purple","SWT hard (shift-inv)":"tab:gray",
     "SWT hard k=0.3":"tab:red","SWT hard k=0.5":"tab:orange","savgol w7 p4":"tab:green"}
show=[k for k in col]
c=int(np.median(np.where(gt[ex[0]])[0])); a,b=max(0,c-int(0.7*FR)),min(n,c+int(0.7*FR))
fig,axs=plt.subplots(3,1,figsize=(15,8),sharex=True)
for ax,i in zip(axs,ex):
    for nm in show: ax.plot(t[a:b],M[nm][i][a:b],color=col[nm],lw=0.9 if nm!="raw" else 0.6,
                            label=nm,alpha=0.9 if nm!="raw" else 0.5)
    sp=np.where(gt[i])[0]; sp=sp[(sp>=a)&(sp<b)]
    ax.plot(t[sp],[ax.get_ylim()[1]*0.9]*len(sp),"k|",ms=9,label="GT spike" if i==ex[0] else "")
    ax.set_title(f"ROI #{i+1}",fontsize=10,loc="left"); ax.set_ylabel("dF/F")
    if i==ex[0]: ax.legend(fontsize=8,ncol=6,loc="upper right")
axs[-1].set_xlabel("time (s)")
fig.suptitle("ZERO-SHOT denoising (no training): wavelet thresholding + Savitzky-Golay vs GT spikes",fontsize=12,weight="bold")
fig.tight_layout(rect=[0,0,1,0.96]); fig.savefig(f"{OUT}/fig19_zeroshot.png",dpi=130); plt.close()
print("saved figs/fig19_zeroshot.png")

# ---- landscape scatter: new (measured) + prior methods (from memory table) for context ----
prior={"VST+BM4D":(1.67,40),"lowpass 80Hz":(1.6,43),"SRDTrans":(2.9,29),"lowpass 30Hz":(2.5,15),
       "SUPPORT(under)":(2.3,12),"SVD rank-1":(4.0,1),"PMD":(11.7,1)}
fig,ax=plt.subplots(figsize=(9,6))
for nm,(nz,amp) in res.items():
    if nm=="raw": continue
    ax.scatter(res['raw'][0]/nz,100*amp/res['raw'][1],s=70,zorder=3)
    ax.annotate(nm,(res['raw'][0]/nz,100*amp/res['raw'][1]),fontsize=8,xytext=(4,4),textcoords="offset points")
for nm,(x,y) in prior.items():
    ax.scatter(x,y,s=55,marker="x",color="0.5",zorder=2)
    ax.annotate(nm,(x,y),fontsize=7,color="0.4",xytext=(4,-8),textcoords="offset points")
ax.set_xlabel("noise reduction (x)"); ax.set_ylabel("spike amplitude kept (%)")
ax.set_title("noise↓ vs spike-preservation frontier — ZERO-SHOT (o) vs prior (x)",fontsize=12,weight="bold")
ax.grid(alpha=0.3); fig.tight_layout(); fig.savefig(f"{OUT}/fig20_zeroshot_landscape.png",dpi=130); plt.close()
print("saved figs/fig20_zeroshot_landscape.png")

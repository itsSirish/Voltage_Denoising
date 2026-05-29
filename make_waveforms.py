"""ROI map + stacked CLEAN dF/F waveforms with spikes — from the lab's processed.pkl
(already detrended/filtered + spike-detected). Matches the FORCE-1s/440Hz reference."""
import pickle, numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
DATA="/scratch/sd5963/voltage_denoising_2026/data"; OUT="/scratch/sd5963/voltage_denoising_2026/figs"; FR=440
proc=pickle.load(open(f"{DATA}/processed.pkl","rb"))
dff=np.asarray(proc["dff"]); spk=np.asarray(proc["spikes"]); conds=proc["stim_conditions"]
roi=np.asarray(proc["roi_masks"])>0; mean_im=np.asarray(proc["mean_im"][9] if isinstance(proc["mean_im"],list) else proc["mean_im"])
NR=dff.shape[2]
# most active trial
tot=spk.sum(axis=(2,3)); r,o=np.unravel_index(tot.argmax(),tot.shape)
D=dff[r,o]; S=spk[r,o]; t=np.arange(D.shape[1])/FR
print("trial rep",r,"orient",conds[o],"deg, spikes",S.sum())

# anatomy (mean image), cropped to valid FOV, contrast
anat=mean_im.astype(float); x0,x1,y0,y1=47,334,1,149
A=anat[y0:y1,x0:x1]; A=np.clip((A-np.percentile(A,40))/(np.percentile(A,99.5)-np.percentile(A,40)),0,1)
cents=[np.argwhere(m).mean(0) for m in roi]
scale=np.percentile(np.abs(D),99)*2.2                                    # vertical spacing per trace

fig=plt.figure(figsize=(16,8)); gs=fig.add_gridspec(1,2,width_ratios=[1,4],wspace=0.05)
ax=fig.add_subplot(gs[0]); ax.imshow(A,cmap="gray"); ax.axis("off")
ax.set_title("FORCE-1s · 440 Hz · V1",fontsize=11,weight="bold",loc="left")
for i,(cy,cx) in enumerate(cents): ax.text(cx-x0,cy-y0,str(i+1),color="yellow",fontsize=8,ha="center",va="center",weight="bold")
ax2=fig.add_subplot(gs[1])
for i in range(NR):
    base=(NR-1-i)*scale
    ax2.plot(t, D[i]+base, lw=0.5, color="k")
    sp=np.where(S[i])[0]
    if len(sp): ax2.plot(t[sp], D[i][sp]+base+scale*0.18, "v", color="red", ms=3, mew=0)
    ax2.text(-0.06, base, f"#{i+1}", ha="right", va="center", fontsize=8)
ax2.set_xlim(0,t[-1]); ax2.set_yticks([]); ax2.set_xlabel("time (s)")
for s in ["top","right","left"]: ax2.spines[s].set_visible(False)
fig.suptitle(f"Voltage dF/F — 19 ROIs (lab-processed), trial: {conds[o]}°, {int(S.sum())} spikes (red ▾)",fontsize=13,weight="bold")
fig.savefig(f"{OUT}/fig12_waveforms.png",dpi=130,bbox_inches="tight"); plt.close()
print("saved figs/fig12_waveforms.png")

"""Standalone RAW-data movie: the genuinely raw line-scan fluorescence played over time.
A raw .tif is interleaved frame0-ch0, frame0-ch1, ... -> reshape (NF,2,32,3606);
channel 0 = fluorescence (photon counts) in SCAN space (32 scan-lines x 3606 samples).
This is the actual acquired data before any reconstruction/splatting.
Output: figs/movie_raw_00011.gif  (+ _still_raw_00011.png)"""
import os, glob, numpy as np, tifffile, imageio.v2 as imageio
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

DATA="/scratch/sd5963/voltage_denoising_2026/data"; OUT="/scratch/sd5963/voltage_denoising_2026/figs"; FR=440
os.makedirs(OUT, exist_ok=True)
NF=300                                                   # frames to animate (~0.68 s @ 440 Hz)
DS=3                                                     # downsample along the sample axis (3606 -> 1202) for size

rawfn=sorted(g for g in glob.glob(DATA+"/*EOD-off_00011.tif") if os.path.getsize(g)>1e6)[0]
print("raw file:", os.path.basename(rawfn))
with tifffile.TiffFile(rawfn) as t:
    raw=t.asarray(key=range(0, NF*2)).reshape(NF,2,32,3606)
fluo=raw[:,0].astype(np.float32)[:,:,::DS]               # (NF,32,~1202) channel-0 fluorescence
print("raw fluo block:", fluo.shape)

lo,hi=np.percentile(fluo,[2,99.5])                       # fixed display contrast (not altering data)
print("display range [%.0f, %.0f]"%(lo,hi))

def render(i):
    fig,ax=plt.subplots(figsize=(13,2.4))
    ax.imshow(fluo[i],cmap="magma",vmin=lo,vmax=hi,aspect="auto")
    ax.set_title(f"RAW line-scan fluorescence (ch0, scan space) — acq_00011  t={i/FR:.3f}s",
                 fontsize=11,weight="bold")
    ax.set_xlabel(f"sample along resonant sweep (downsampled {DS}x)"); ax.set_ylabel("scan line")
    fig.tight_layout()
    fig.canvas.draw(); b=np.asarray(fig.canvas.buffer_rgba())[...,:3].copy(); plt.close(fig); return b

imageio.imwrite(f"{OUT}/_still_raw_00011.png",render(NF//2)); print("saved _still_raw_00011.png")
imageio.mimsave(f"{OUT}/movie_raw_00011.gif",[render(i) for i in range(0,NF,2)],fps=20)
print("saved figs/movie_raw_00011.gif")

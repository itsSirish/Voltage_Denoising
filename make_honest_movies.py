"""HONEST denoising movie: the ACTUAL pixel data played frame-by-frame.
raw | BM4D | SUPPORT | SRDTrans, cropped FOV, window 300-560 (where BM4D exists).
NO masks, NO mean-substitution. Only a fixed display contrast (per panel) — that's it.
This shows the true per-frame denoising quality (noisier than any composite — that's reality)."""
import glob, numpy as np, tifffile, imageio.v2 as imageio
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
DATA="/scratch/sd5963/voltage_denoising_2026/data"; OUT="/scratch/sd5963/voltage_denoising_2026/figs"; FR=440
x0,x1,y0,y1=47,334,1,149; S,E=300,560
raw=tifffile.imread(sorted(glob.glob(DATA+"/*00011_splatted_aligned_to_session.tif"))[0]).astype(np.float32)[S:E,y0:y1,x0:x1]
sup=tifffile.imread("denoise/results/support_trained_00011.tif").astype(np.float32)[S-30:E-30,y0:y1,x0:x1]
srd=tifffile.imread(glob.glob("denoise/results_srdtrans/test/**/acq_00011_*output.tif",recursive=True)[0]).astype(np.float32)[S:E,y0:y1,x0:x1]
bm4=tifffile.imread("denoise/results/bm4d_00011_crop.tif").astype(np.float32)
P={"raw (splatted)":raw,"BM4D":bm4,"SUPPORT (trained)":sup,"SRDTrans":srd}
# fixed per-panel display range (just contrast — NOT altering the data)
sc={nm:(np.percentile(v,2),np.percentile(v,99.5)) for nm,v in P.items()}
print("frames",E-S,"ranges:",{k:(round(a),round(b)) for k,(a,b) in sc.items()})
def render(j):
    fig,ax=plt.subplots(1,4,figsize=(17,2.8))
    for a,(nm,v) in zip(ax,P.items()):
        lo,hi=sc[nm]; a.imshow(v[j],cmap="gray",vmin=lo,vmax=hi); a.set_title(nm,fontsize=11,weight="bold"); a.axis("off")
    fig.suptitle(f"HONEST per-frame denoised output (real pixels, no masks/mean) — t={(S+j)/FR:.3f}s",fontsize=11)
    fig.tight_layout(rect=[0,0,1,0.9]); fig.canvas.draw(); b=np.asarray(fig.canvas.buffer_rgba())[...,:3].copy(); plt.close(fig); return b
imageio.imwrite(f"{OUT}/_still_honest.png",render((E-S)//2))
imageio.mimsave(f"{OUT}/movie_denoise_honest.gif",[render(j) for j in range(0,E-S,2)],fps=18)
print("saved figs/movie_denoise_honest.gif + _still_honest.png")

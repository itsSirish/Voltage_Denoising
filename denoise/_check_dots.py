import numpy as np, tifffile, pickle, glob, os
DATA="/scratch/sd5963/voltage_denoising_2026/data"
ROOT="/scratch/sd5963/voltage_denoising_2026/denoise"
ACQ="00011"; S,E=600,800

def rd(p,a,b):
    with tifffile.TiffFile(p) as tf:
        n=len(tf.pages); return tf.asarray(key=range(a,b)).astype(np.float32)

spl=glob.glob(f"{DATA}/*{ACQ}_splatted.tif")[0]
inp=rd(spl,S,E)                                  # input (splatted)
sup=rd(f"{ROOT}/results_support_splatted_80/denoised_train_{ACQ}.tif",S-30,E-30)
vit=rd(f"{ROOT}/results_vit/vit_splatted_80/denoised_train_{ACQ}.tif",S,E)

ext=pickle.load(open(f"{DATA}/extracted.pkl","rb"))
roi=(ext["roi_masks"]>0).any(0)                  # union of 19 ROI masks (Y,X) bool

# crop to the same FOV the gif shows
y0,y1,x0,x1=1,149,47,334
inp,sup,vit,roi=[a[...,y0:y1,x0:x1] for a in (inp,sup,vit)]+[roi[y0:y1,x0:x1]]

def report(name,mov):
    # per-pixel temporal std = how much each pixel "flickers"
    sd=mov.std(0)
    thr=np.percentile(sd,95)                      # the brightest-flickering 5% of pixels
    hot=sd>=thr
    frac_in_roi=hot[roi].mean()                   # of ROI pixels, how many are 'hot'
    frac_bg=hot[~roi].mean()                       # of background pixels, how many are 'hot'
    # spatial: are hot pixels isolated (dots) or clustered (cells)?
    # count hot pixels whose 4-neighbors are also hot (clustered) vs isolated
    h=hot.astype(int)
    nb=np.zeros_like(h); nb[1:]+=h[:-1]; nb[:-1]+=h[1:]; nb[:,1:]+=h[:,:-1]; nb[:,:-1]+=h[:,1:]
    iso=((h==1)&(nb==0)).sum(); clust=((h==1)&(nb>=2)).sum()
    print(f"{name:9s} photons/px(mean)={mov.mean():6.1f}  hot@ROI={frac_in_roi:.3f} hot@bg={frac_bg:.3f}"
          f"  ratio(ROI/bg)={frac_in_roi/max(frac_bg,1e-9):4.1f}  isolated_dots={iso:5d} clustered={clust:5d}")

print(f"acq {ACQ}, frames {S}-{E}, FOV {inp.shape[1:]}, ROI pixels={int(roi.sum())}/{roi.size}")
for n,m in [("INPUT",inp),("SUPPORT",sup),("ViT",vit)]: report(n,m)

"""VST+BM4D on the full cropped FOV, active window — produces a real BM4D denoised movie tif."""
import glob, numpy as np, tifffile, bm4d
DATA="/scratch/sd5963/voltage_denoising_2026/data"; FR=440; x0,x1,y0,y1=47,334,1,149
raw=tifffile.imread(sorted(glob.glob(DATA+"/*00011_splatted_aligned_to_session.tif"))[0]).astype(np.float32)[:,y0:y1,x0:x1]
# active window ~250 frames (matches reference length, keeps BM4D tractable)
s,e=300,560; blk=raw[s:e]
mu=blk.mean(0); var=blk.var(0); A=np.polyfit(mu.ravel(),var.ravel(),1); gain=max(A[0],1e-3); rd=max(A[1],0)
gat=lambda x:2*np.sqrt(np.maximum(x/gain+3/8+rd/gain**2,0))
def igat(y): return gain*((y/2)**2+0.25*np.sqrt(1.5)*y**-1-11/8*y**-2+0.25*np.sqrt(1.5)*np.where(y>0,y**-3,0)-1/8-rd/gain**2)
print("VST+BM4D on",blk.shape,"gain %.2f"%gain)
den=igat(bm4d.bm4d(gat(blk),sigma_psd=1.0)).astype(np.float32)
tifffile.imwrite("/scratch/sd5963/voltage_denoising_2026/denoise/results/bm4d_00011_crop.tif",den)
print("saved bm4d_00011_crop.tif", den.shape, "frames %d-%d"%(s,e))

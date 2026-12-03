"""
Prepare SUPPORT/SRDTrans training inputs from the reconstructed movies.
Both nets read plain (T, Y, X) tiff stacks, which is exactly what the recon
files already are -- so this mostly SELECTS acquisitions, sanity-checks shape,
and writes them into clean per-stage folders. We compare BOTH stages
(decision from session): _splatted (noise ~independent) vs
_splatted_aligned_to_session (registered but spatially-correlated noise).

Usage:
  python prepare_data.py                # default: acquisitions 11,16,21 each stage
  python prepare_data.py 11 16 21 27    # custom acquisition indices
"""
import os, sys, glob, shutil
import numpy as np, tifffile

DATA="/scratch/sd5963/voltage_denoising_2026/data"
ROOT="/scratch/vsp7230/Voltage_Denoising/archive/code/baselines_other/wrappers_and_rest/data"
STAGES={"splatted":"*_{idx:05d}_splatted.tif",
        "aligned_to_session":"*_{idx:05d}_splatted_aligned_to_session.tif"}

def find(pat):
    g=[x for x in glob.glob(os.path.join(DATA,pat)) if os.path.getsize(x)>1e5]
    return sorted(g)[0] if g else None

idxs=[int(a) for a in sys.argv[1:]] or [11,16,21]
for stage,pat in STAGES.items():
    out=os.path.join(ROOT,stage); os.makedirs(out,exist_ok=True)
    for idx in idxs:
        src=find(pat.format(idx=idx))
        if not src: print(f"[{stage}] acq {idx}: NOT FOUND ({pat})"); continue
        dst=os.path.join(out,f"acq_{idx:05d}.tif")
        with tifffile.TiffFile(src) as t: shp=t.series[0].shape; dt=t.series[0].dtype
        # symlink to avoid duplicating ~0.5GB each; nets read it fine
        if os.path.islink(dst) or os.path.exists(dst): os.remove(dst)
        os.symlink(src,dst)
        print(f"[{stage}] acq {idx}: {shp} {dt}  -> {dst}")
print("\nTraining folders ready under", ROOT)
print("SUPPORT  : point --noisy_data at baselines/data/<stage>/")
print("SRDTrans : set datasets_path/datasets_folder to baselines/data/<stage>/")

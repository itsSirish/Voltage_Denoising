"""Recreate lab splats to recover per-frame shifts; align yfloor without wrapping.

New outputs only. Writes DONE only after full-frame correspondence checks pass.
"""
import argparse,hashlib,json,multiprocessing as mp,os,sys,time
from pathlib import Path
import numpy as np,tifffile
from scipy.ndimage import gaussian_filter
from skimage.registration import phase_cross_correlation
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'recon/code/recon'))
from vrecon.geometry import build_scan_model
from vrecon.methods import recon_one
from probe_alignment import shift
from audit_corpus import corr,quant,atomic_json
G={}
def init_worker(raw,lab,source,target,params):
    t=tifffile.TiffFile(raw);par=json.loads(Path(params).read_text());p=par['splatting'];drop=par['preprocessing']['drop_lines']
    shape=t.pages[0].shape;sm,ny,nx=build_scan_model(shape[0]-drop,shape[1],p)
    G.update(t=t,lab=tifffile.memmap(lab,mode='r'),source=tifffile.memmap(source,mode='r'),target=tifffile.memmap(target,mode='r+'),drop=drop,p=p,sm=sm,ny=ny,nx=nx)
def chunk(indices):
    rows=[];p=G['p'];up=p['splat_grid_upsample_factor'];H,W=G['source'].shape[1:]
    for f in indices:
        frame=np.stack([G['t'].pages[2*f+c].asarray()[G['drop']:].astype(np.float32) for c in [0,1]])
        splat=recon_one(frame,G['sm'],G['ny'],G['nx'],p,H,W,['splat'])['splat'];lab=G['lab'][f]
        dyx,_,_=phase_cross_correlation(lab-gaussian_filter(lab,3),splat-gaussian_filter(splat,3),upsample_factor=20,normalization=None)
        assert np.isfinite(dyx).all() and max(abs(dyx))<16,(f,dyx)
        reproduced=shift(splat,dyx,pad=16);quality=corr(reproduced[16:-16,16:-16],lab[16:-16,16:-16])
        result=shift(G['source'][f],dyx,pad=16);assert np.isfinite(result).all()
        G['target'][f]=result;rows.append((f,*map(float,dyx),quality))
    G['target'].flush();return rows
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--index',type=int,required=True);ap.add_argument('--workers',type=int,default=4);args=ap.parse_args()
    assert os.environ.get('SLURM_JOB_ID')
    run=['run14','run16'][args.index//17];acq=args.index%17+1;base=ROOT/'archive/data/raw_runs'/run
    raw=next(base.glob(f'*_{acq:05d}.tif'));lab=base/(raw.stem+'_splatted_aligned_to_session.tif');source=ROOT/'archive/data/raw_runs/reconstructions_yfloor065_validation'/run/(raw.stem+'_recon_adaptive_yfloor_eodclean_sy4.tif')
    out=ROOT/'results/multifov_20260917/aligned'/run/f'acq{acq:05d}';out.mkdir(parents=True,exist_ok=False)
    target=out/'aligned.partial.tif';shape=tifffile.memmap(source,mode='r').shape;assert shape[0]==4400
    m=tifffile.memmap(target,shape=shape,dtype=np.float32,bigtiff=True);del m
    results=[];start=time.time()
    with mp.get_context('spawn').Pool(args.workers,initializer=init_worker,initargs=tuple(map(str,[raw,lab,source,target,base/'splat_params.json']))) as pool:
        for rows in pool.imap_unordered(chunk,[list(range(i,min(i+32,4400))) for i in range(0,4400,32)]):
            results.extend(rows)
            if len(results)%256==0:print(run,acq,len(results),'seconds',round(time.time()-start,1),flush=True)
    results=np.asarray(sorted(results));assert np.array_equal(results[:,0],np.arange(4400))
    qualities=results[:,3];passed=bool(np.mean(qualities>=.95)>=.999)
    report=dict(session=run,acquisition=acq,job_id=os.environ['SLURM_JOB_ID'],raw=str(raw),lab_reference=str(lab),input=str(source),output=str(out/'aligned.tif'),shape=list(shape),native_frames=[0,4399],nominal_fps=440,normalization='none; ADU unchanged except spatial translation',transform='Raw-recreated splat to lab session image; same per-frame shift applied to adaptive_yfloor+sy4; 16px reflect pad, Fourier shift, crop; no temporal resampling',shift_yx_quantiles=[quant(results[:,1]),quant(results[:,2])],reproduction_corr_quantiles=quant(qualities),fraction_corr_above_095=float(np.mean(qualities>=.95)),flagged_frames=results[qualities<.95,0].astype(int).tolist(),valid_border_px=int(np.ceil(abs(results[:,1:3]).max()))+5,passed=passed,seconds=time.time()-start,script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    np.savez_compressed(out/'transforms.npz',source_frames=results[:,0].astype(int),shift_yx=results[:,1:3],splat_reproduction_correlation=qualities)
    atomic_json(out/'report.json',report)
    assert passed,'Full-movie lab correspondence failed; output quarantined as partial'
    target.replace(out/'aligned.tif');(out/'DONE').touch();print(json.dumps(report),flush=True)
if __name__=='__main__':main()

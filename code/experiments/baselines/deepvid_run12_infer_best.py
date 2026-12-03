"""Frozen-checkpoint audit and upstream best-checkpoint inference; no training."""
import copy, hashlib, json, os, sys
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import torch
import tifffile
ROOT=Path(__file__).resolve().parents[2]
RUN=ROOT/'key_results/experiments/closure_20260911/deepvid'
OUT=ROOT/'key_results/experiments/diagnosis_20260911/deepvid'
sys.path.insert(0,str(RUN/'source'))
from source.dataset_collection import DeepVIDv2Dataset
from source.network_collection import DeepVIDv2
from source.worker_collection import DeepVIDv2Worker
from source.loss_collection import loss_selector

def digest(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(2**20),b''):h.update(b)
 return h.hexdigest()
def stats(a):
 a=np.asarray(a,dtype=np.float64)
 return dict(rmse=float(np.sqrt(np.mean(a*a))),max_abs=float(np.max(np.abs(a))))
def main():
 assert os.environ.get('SLURM_JOB_ID') and torch.cuda.is_available()
 OUT.mkdir(parents=True,exist_ok=True)
 assert not (OUT/'DONE').exists()
 torch.set_num_threads(8);torch.manual_seed(20260911);np.random.seed(20260911)
 cfg=json.loads((RUN/'config.json').read_text())
 cfg.update(noisy_data_path=str(ROOT/'data/run12/recon/recon_00017_adaptive_yfloor.tif'),mode='inference',output_dir=str(OUT),output_file=str(OUT/'denoised_00017.tif'),output_dtype='float32',model_path=str(RUN/'best.ckpt'))
 args=SimpleNamespace(**cfg);ds=DeepVIDv2Dataset(args)
 best=torch.load(RUN/'best.ckpt',map_location='cpu',weights_only=False)['model']
 candidate=torch.load(RUN/'pass_14.ckpt',map_location='cpu',weights_only=False)
 assert all(torch.equal(v,candidate['model'][k]) for k,v in best.items())
 result=dict(config=cfg,checkpoint_best_matches_pass=14,source=str(RUN/'source'),input_resolved=str(Path(cfg['noisy_data_path']).resolve()),normalization=dict(mean=float(ds.local_mean),std=float(ds.local_std),detrend='Whole-movie spatial-mean quadratic, upstream'),mapping=dict(first_center=int(ds.list_samples[0]),last_center=int(ds.list_samples[-1]),count=len(ds)),channel_order=['t-3','t-2','t-1','t+1','t+2','t+3','t','edge0','edge1','edge2','edge3'],checkpoints={},qualification='Same-FOV development, no optimizer updates. Injection tests hold normalization and global edge maps fixed; conditional local response, not biological ground truth or full acquisition simulation.')
 (OUT/'config.json').write_text(json.dumps(cfg,indent=2))
 indices=np.random.default_rng(20260910).choice(len(ds),128,replace=False)
 frames=[300,578,1651,2910];xx=[]
 ds.blind_pixel_ratio=0
 for f in frames:xx.append(ds[f-3][0])
 x=torch.stack(xx).cuda()
 paths={'pass3':ROOT/'key_results/experiments/deepvidv2_reference_20260910/source/results/reference/checkpoint/checkpoint_epoch_2.ckpt','pass6':ROOT/'key_results/experiments/baseline_closure_20260910/deepvid/results/checkpoint/checkpoint_final.ckpt','pass14':RUN/'best.ckpt','pass17':RUN/'pass_17.ckpt'}
 criterion=loss_selector(args.loss_type)
 for name,path in paths.items():
  state=torch.load(path,map_location='cpu',weights_only=False)
  model=DeepVIDv2(args).cuda().eval();model.load_state_dict(state['model'],strict=True)
  row=dict(checkpoint=str(path),sha256=digest(path))
  with torch.no_grad():
   p=model(x);one=model(x[:1]);row['batch1_vs4_fp32']=stats((one-p[:1]).cpu().numpy())
   with torch.autocast('cuda',dtype=torch.float16):amp=model(x)
   row['amp_vs_fp32_normalized']=stats((amp.float()-p).cpu().numpy())
   row['output_minus_visible_center']=stats((p-x[:,6:7]).cpu().numpy())
   altered=x.clone();altered[:,6,70,280]+=1
   delta=model(altered)-p
   row['single_pixel_unit_injection_center_gain']=delta[:,0,70,280].cpu().tolist()
   # Same physical event at different input lags measures temporal spreading.
   yy,zz=torch.meshgrid(torch.arange(x.shape[-2],device='cuda'),torch.arange(x.shape[-1],device='cuda'),indexing='ij')
   profile=torch.exp(-.5*(((yy-70)/5)**2+((zz-280)/5)**2))
   response={}
   for amplitude in [.1,.3,1.]:
    gains=[]
    for channel in [0,1,2,6,3,4,5]:
     altered=x.clone();altered[:,channel]+=amplitude*profile
     d=model(altered)-p
     gains.append(((d[:,0]*profile).sum((-1,-2))/(amplitude*profile.square().sum())).cpu().tolist())
    response[str(amplitude)]=gains
   row['injected_gaussian_response_by_input_lag_minus3_to3']=response
   if name=='pass6':
    old=ROOT/'key_results/experiments/baseline_closure_20260910/deepvid/denoised_00017.tif'
    movie=tifffile.imread(old,out='memmap').squeeze()
    restored=amp.cpu().numpy()*ds.local_std+ds.local_mean+ds.trend[np.array(frames),None,None,None]
    row['saved_tiff_vs_upstream_amp_selected_frames']=stats(restored[:,0]-movie[np.array(frames)-3])
   row['weighted_l1_parameter_loss']=float(.01*sum(v.abs().sum() for k,v in model.named_parameters() if 'conv' in k))
   row['weighted_l2_parameter_loss']=float(.01*sum(v.square().sum() for k,v in model.named_parameters() if 'conv' in k))
   ds.blind_pixel_ratio=.005;np.random.seed(20260910);losses=[]
   for ix in indices:
    a,b=ds[int(ix)];losses.append(criterion(b[None].cuda(),model(a[None].cuda())).item())
   ds.blind_pixel_ratio=0
   row['fixed_masked_development_mse']=float(np.mean(losses));row['loss_per_frame']=losses
  result['checkpoints'][name]=row
  (OUT/'audit.json').write_text(json.dumps(result,indent=2));print(name,json.dumps({k:v for k,v in row.items() if k not in ['loss_per_frame','injected_gaussian_response_by_input_lag_minus3_to3']}),flush=True)
  del model,state;torch.cuda.empty_cache()
 DeepVIDv2Worker(ds,DeepVIDv2(args),args).inference()
 (OUT/'INFERENCE_COMPLETE').touch()
 (OUT/'DONE').touch()
if __name__=='__main__':main()

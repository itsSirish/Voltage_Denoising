"""Controlled continuation with original outputs preserved and fixed development checks."""
import argparse
import copy
import csv
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace
import numpy as np
import torch

ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'archive/experiments/5_baselines/2026-09-10_baseline_closure/outputs/baseline_closure_20260910'


def log(run,row):
    with (run/'continuation.jsonl').open('a') as f:f.write(json.dumps(row,default=str)+'\n')
    print(json.dumps({k:v for k,v in row.items() if 'per_' not in k},default=str),flush=True)


def deepvid():
    run=BASE/'deepvid';old=ROOT/'archive/experiments/5_baselines/2026-09_deepvid_ports/outputs/deepvidv2_reference_20260910'
    sys.path.insert(0,str(run/'source'))
    from source.dataset_collection import DeepVIDv2Dataset
    from source.network_collection import DeepVIDv2
    from source.worker_collection import DeepVIDv2Worker
    from source.loss_collection import loss_selector
    config=json.loads((old/'source/results/reference/config/config_train.json').read_text())
    config.update(output_dir=str(run/'results'),num_times_through_data=6,model_string='continuation')
    args=SimpleNamespace(**config)
    Path(args.output_dir).mkdir(exist_ok=True)
    (run/'config.json').write_text(json.dumps(config,indent=2))
    datasets=[]
    for path in args.noisy_data_paths:
        local=copy.copy(args);local.noisy_data_path=path
        datasets.append(DeepVIDv2Dataset(local));print('Loaded',path,flush=True)
    valargs=copy.copy(args);valargs.noisy_data_path=str(ROOT/'data/run12/recon/recon_00017_adaptive_yfloor.tif')
    val=DeepVIDv2Dataset(valargs)
    indices=np.random.default_rng(20260910).choice(len(val),128,replace=False)
    criterion=loss_selector(args.loss_type)
    worker=DeepVIDv2Worker(torch.utils.data.ConcatDataset(datasets),DeepVIDv2(args),args)
    ck=old/'source/results/reference/checkpoint/checkpoint_final.ckpt'
    state=torch.load(ck,map_location='cpu',weights_only=False)
    worker.model.load_state_dict(state['model']);worker.optimizer.load_state_dict(state['optimizer'])
    # Upstream saves optimizer but omits scheduler/scaler. Reconstruct the plateau
    # scheduler from its exact logged validation history; use a fresh AMP scaler.
    saved_lr=worker.optimizer.param_groups[0]['lr']
    rows=list(csv.DictReader((old/'source/results/reference/training_log.csv').open()))
    for row in rows:worker.scheduler.step(float(row['val_loss']))
    assert worker.optimizer.param_groups[0]['lr']==saved_lr
    (run/'provenance.json').write_text(json.dumps({'resumed_checkpoint':str(ck),'source':str(run/'source'),'optimizer_restored':True,'scheduler':'Replayed exact logged validation losses','amp_scaler':'Fresh: upstream does not save it','development_input':valargs.noisy_data_path,'development_source_frames':val.list_samples[indices].tolist(),'training':'Original16 acquisitions; up to3 further complete passes; original loss/regularization/LR retained','stopping':'Stop after2 consecutive completed passes with <0.5% relative development improvement, or after3 additional passes. Acquisition17 is development, not independent test.'},indent=2))
    def check(epoch):
        worker.model.eval();losses=[];saved=np.random.get_state()
        np.random.seed(20260910)
        with torch.no_grad():
            for i in indices:
                x,y=val[int(i)];p=worker.model(x[None].cuda());losses.append(criterion(y[None].cuda(),p).item())
        np.random.set_state(saved)
        assert np.isfinite(losses).all()
        mean=float(np.mean(losses));log(run,{'completed_passes':epoch+1,'development_loss':mean,'loss_per_frame':losses})
        return mean
    previous=check(2);stale=0
    for epoch in range(3,6):
        worker.train(epoch)
        current=check(epoch)
        stale=stale+1 if (previous-current)/previous<.005 else 0
        previous=current
        if stale>=2:break
    worker.callback_save_model.update(worker.model,worker.optimizer);worker.callback_save_model.save()
    (run/'TRAINING_COMPLETE').touch()
    # Use stock full-frame inference with masking disabled, preserving frame mapping.
    val.blind_pixel_ratio=0
    inferargs=copy.copy(args);inferargs.mode='inference';inferargs.model_path=str(run/'results/checkpoint/checkpoint_final.ckpt');inferargs.output_file=str(run/'denoised_00017.tif');inferargs.output_dtype='float32'
    infer=DeepVIDv2Worker(val,DeepVIDv2(inferargs),inferargs);infer.inference()
    (run/'INFERENCE_COMPLETE').touch()


def cellmincer():
    run=BASE/'cellmincer';sys.path.insert(0,str(run/'source'))
    from cellmincer.models import init_model,get_temporal_order_from_config
    from cellmincer.datasets import build_datamodule,build_ws_denoising
    from cellmincer.datasets.datasets import MovieDataset,movie_collate_fn
    old=ROOT/'experiments/5_baselines/2026-09-10_baseline_closure/outputs/baselines_denoise/cellmincer_run12_pool10_ref80k'
    initial=torch.load(old/'model/last.ckpt',map_location='cpu',weights_only=False)
    mc=initial['hyper_parameters']['model_config'];tc=initial['hyper_parameters']['train_config']
    model=init_model(mc,tc).cuda()
    model.load_state_dict(initial['state_dict'])
    optimizer=model.configure_optimizers()[0][0]
    optimizer.load_state_dict(initial['optimizer_states'][0])
    for group in optimizer.param_groups:group['lr']=1e-5
    trainpaths=[str(old/f'preproc_{a:05d}') for a in range(1,11)]
    dm=build_datamodule(trainpaths,mc,tc,1,False)
    loader=dm.train_dataloader()
    valws=build_ws_denoising(str(old/'preproc_00017'),mc,False,device=torch.device('cpu'))
    ds=MovieDataset([valws],tc['x_window'],tc['y_window'],tc['x_padding'],tc['y_padding'],get_temporal_order_from_config(mc)+tc['t_tandem']-1,64,None)
    np.random.seed(20260910);fixed=[movie_collate_fn([ds[i]]) for i in range(64)]
    np.random.seed(20260911)
    (run/'provenance.json').write_text(json.dumps({'initial_checkpoint':str(old/'model/last.ckpt'),'source':str(run/'source'),'training_preprocessing':trainpaths,'development_preprocessing':str(old/'preproc_00017'),'initial_step':80000,'learning_rate':1e-5,'optimizer':'Original Adam state retained; deliberate constant low-LR extension after original cosine reached0','stopping':'Check identical64 development masks every1000 steps; stop after2 consecutive checks with <0.5% relative improvement, maximum10000 additional updates','qualification':'Same-FOV development acquisition17; no clean GT or untouched-test claim; noROI inputs or loss.'},indent=2))
    def check(step):
        model.eval();losses=[]
        with torch.random.fork_rng(devices=[torch.cuda.current_device()]):
            with torch.no_grad():
                for i,batch0 in enumerate(fixed):
                    torch.manual_seed(20260910+i)
                    batch={k:v.cuda() if torch.is_tensor(v) else v for k,v in batch0.items()}
                    occ=model._occlude_data(batch);pred=model(occ['padded_diff'],batch['features'])
                    losses.append(model._compute_noise2self_loss(pred,occ['middle_frames'],occ['occlusion_masks'],batch['over_pivot'])['rec_loss'].item())
        assert np.isfinite(losses).all()
        mean=float(np.mean(losses));log(run,{'global_step':80000+step,'development_loss':mean,'loss_per_patch':losses})
        model.train();return mean
    def checkpoint(step):
        result=copy.copy(initial);result['state_dict']=model.state_dict();result['optimizer_states']=[optimizer.state_dict()];result['lr_schedulers']=[]
        result['global_step']=80000+step;result['epoch']=initial['epoch']+step
        result['continuation_provenance']=str(run/'provenance.json')
        path=run/f'step_{80000+step}.ckpt';torch.save(result,path);return path
    previous=check(0);stale=0;losses=[]
    for step in range(1,10001):
        batch=next(iter(loader))
        batch={k:v.cuda(non_blocking=True) if torch.is_tensor(v) else v for k,v in batch.items()}
        optimizer.zero_grad(set_to_none=True)
        occ=model._occlude_data(batch);pred=model(occ['padded_diff'],batch['features'])
        loss=model._compute_noise2self_loss(pred,occ['middle_frames'],occ['occlusion_masks'],batch['over_pivot'])['rec_loss']
        assert torch.isfinite(loss)
        loss.backward();optimizer.step();losses.append(loss.item())
        if step%100==0:
            log(run,{'global_step':80000+step,'train_loss':float(np.mean(losses)),'learning_rate':1e-5});losses=[]
        if step%1000==0:
            current=check(step);path=checkpoint(step)
            stale=stale+1 if (previous-current)/previous<.005 else 0
            previous=current
            if stale>=2:break
    (run/'final_checkpoint.txt').write_text(str(path)+'\n');(run/'TRAINING_COMPLETE').touch()
    # Inference is run by the Slurm wrapper using this frozen checkpoint.


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('method',choices=['deepvid','cellmincer']);args=ap.parse_args()
    assert os.environ.get('SLURM_JOB_ID') and torch.cuda.is_available()
    torch.set_num_threads(8)
    run=BASE/args.method
    assert not (run/'STARTED').exists(),'Inspect partial run rather than overwrite'
    (run/'STARTED').touch()
    import importlib.util as _race_import
    _race_spec = _race_import.spec_from_file_location('vd_race_guard', run/'race_guard.py')
    _race_module = _race_import.module_from_spec(_race_spec)
    _race_spec.loader.exec_module(_race_module)
    _race_module.claim(run)
    globals()[args.method]()

"""Continue the original DeepVID worker; retain complete optimizer/runtime evidence."""
import copy
import csv
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace
import numpy as np
import torch

ROOT = Path(os.environ['VD_ROOT'])
RUN = Path(os.environ['VD_RUN'])
sys.path.insert(0, str(RUN/'source'))
from source.dataset_collection import DeepVIDv2Dataset
from source.network_collection import DeepVIDv2
from source.worker_collection import DeepVIDv2Worker
from source.loss_collection import loss_selector


def main():
    assert os.environ.get('SLURM_JOB_ID') and torch.cuda.is_available()
    torch.set_num_threads(8)
    torch.manual_seed(20260911); np.random.seed(20260911)
    old = ROOT/'key_results/experiments/baseline_closure_20260910/deepvid'
    first = ROOT/'key_results/experiments/deepvidv2_reference_20260910/source/results/reference'
    config = json.loads((old/'config.json').read_text())
    config.update(output_dir=str(RUN/'results'), num_times_through_data=18, model_string='closure_passes7_18')
    args = SimpleNamespace(**config)
    Path(args.output_dir).mkdir()
    (RUN/'config.json').write_text(json.dumps(config, indent=2))
    datasets = []
    for path in args.noisy_data_paths:
        local = copy.copy(args); local.noisy_data_path = path
        datasets.append(DeepVIDv2Dataset(local)); print('Loaded', path, flush=True)
    local = copy.copy(args)
    local.noisy_data_path = str(ROOT/'data/run12/recon/recon_00017_adaptive_yfloor.tif')
    val = DeepVIDv2Dataset(local)
    indices = np.random.default_rng(20260910).choice(len(val), 128, replace=False)
    worker = DeepVIDv2Worker(torch.utils.data.ConcatDataset(datasets), DeepVIDv2(args), args)
    # Replay on the fresh optimizer BEFORE restoring its saved state, avoiding
    # applying historical LR reductions twice to the resumed optimizer.
    history = json.loads((RUN/'scheduler_history.json').read_text())
    assert history['rows'][-1]['step'] == (6*len(worker.train_dataloader)-1)//worker.batch_per_step
    for row in history['rows']:
        worker.scheduler.step(row['val_loss'])
    ckpath = old/'results/checkpoint/checkpoint_final.ckpt'
    ck = torch.load(ckpath, map_location='cpu', weights_only=False)
    expected_lr = worker.optimizer.param_groups[0]['lr']
    worker.model.load_state_dict(ck['model']); worker.optimizer.load_state_dict(ck['optimizer'])
    assert expected_lr == worker.optimizer.param_groups[0]['lr'], 'Scheduler history/LR mismatch'
    criterion = loss_selector(args.loss_type)
    def check(passes):
        worker.model.eval(); values = []; saved = np.random.get_state()
        try:
            np.random.seed(20260910)
            with torch.no_grad():
                for i in indices:
                    x, y = val[int(i)]
                    values.append(criterion(y[None].cuda(), worker.model(x[None].cuda())).item())
        finally:
            np.random.set_state(saved)
        assert np.isfinite(values).all()
        row = dict(completed_passes=passes, development_loss=float(np.mean(values)),
                   loss_per_frame=values, lr=worker.optimizer.param_groups[0]['lr'])
        with (RUN/'curves.jsonl').open('a') as f: f.write(json.dumps(row)+'\n')
        print(json.dumps({k:v for k,v in row.items() if k!='loss_per_frame'}), flush=True)
        return row['development_loss']
    previous = check(6); best = previous; best_pass = 6; stale = 0
    torch.save(ck, RUN/'best.ckpt')
    provenance = dict(initial_checkpoint=str(ckpath), optimizer_restored=True,
        scheduler_history=str(RUN/'scheduler_history.json'),
        scheduler_qualification=history['qualification'],
        initial_amp_scaler='Fresh; prior upstream checkpoint omitted it',
        training_inputs=[str(Path(p).resolve()) for p in args.noisy_data_paths],
        development_input=local.noisy_data_path, development_source_frames=val.list_samples[indices].tolist(),
        stopping='Three consecutive <0.5% relative fixed-development improvements; at most12 additional complete passes. Cap is not convergence.',
        objective='Unchanged upstream worker including L1/L2 parameter regularization',
        qualification='Same-FOV development; no ROI training/selection, clean GT, or unseen-FOV validation')
    (RUN/'provenance.json').write_text(json.dumps(provenance, indent=2))
    reason = 'pass_cap'
    for epoch in range(6, 18):
        worker.train(epoch)
        worker.logger.save()
        if worker.logger.tensorboard_writer is not None:
            worker.logger.tensorboard_writer.flush()
        score = check(epoch+1)
        worker.callback_save_model.update(worker.model, worker.optimizer)
        worker.callback_save_model.save()
        saved = dict(model=worker.model.state_dict(), optimizer=worker.optimizer.state_dict(),
                     scheduler=worker.scheduler.state_dict(), scaler=worker.scaler.state_dict(),
                     completed_passes=epoch+1, development_loss=score,
                     numpy_rng=np.random.get_state(), torch_rng=torch.get_rng_state(),
                     cuda_rng=torch.cuda.get_rng_state_all())
        torch.save(saved, RUN/f'pass_{epoch+1}.ckpt')
        if score < best:
            best = score; best_pass = epoch+1
            # Keep the upstream inference checkpoint tensor-only: its loader uses
            # torch.load's default weights_only mode. Full runtime lives in pass_N.
            torch.save({key:saved[key] for key in ('model','optimizer')}, RUN/'best.ckpt')
        relative = (previous-score)/previous
        stale = stale+1 if relative < .005 else 0
        previous = score
        if stale >= 3:
            reason = 'fixed_development_plateau'; break
    (RUN/'TRAINING_COMPLETE.json').write_text(json.dumps(dict(completed_passes=epoch+1,
        stop_reason=reason, best_pass=best_pass, best_development_loss=best,
        qualification='Plateau on noisy development proxy does not establish waveform adequacy.')))
    val.blind_pixel_ratio = 0
    inferargs = copy.copy(args)
    inferargs.mode='inference'; inferargs.model_path=str(RUN/'best.ckpt')
    inferargs.output_file=str(RUN/'denoised_00017.tif'); inferargs.output_dtype='float32'
    DeepVIDv2Worker(val, DeepVIDv2(inferargs), inferargs).inference()
    (RUN/'INFERENCE_COMPLETE').touch()


if __name__ == '__main__': main()

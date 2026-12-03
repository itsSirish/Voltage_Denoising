#!/bin/bash
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=96GB
#SBATCH --gres=gpu:1
#SBATCH --no-requeue
# support_retrain_20261113 -- one training "slot" for one blind-spot arm (twins on several accounts; first to
# get the lock trains, the others exit 0). Resumes from <run>/resume.pt, stops before the Slurm end time,
# and once TRAINING_COMPLETE exists runs inference on acq 17 for every planned checkpoint (done-files),
# then cancels this arm's still-PENDING sibling slots so the scoring job (afterany) can start.
# usage: sbatch --account=A --time=HH:MM:SS --job-name=vd_suprt_bs3 [--dependency=afterany:..] train.sbatch BS
set -euo pipefail
BS=${1:?bs}
ROOT=/scratch/vsp7230/Voltage_Denoising
J=$ROOT/code/experiments/baselines
E=$ROOT/experiments/new_runs/support_retrain
RUN=$E/bs$BS
PY=/scratch/vsp7230/miniconda3/envs/torch121/bin/python
DATA=$ROOT/data/run12/recon
REF=$DATA/recon_00017_adaptive_yfloor.tif
PLAN=$RUN/plan.json
test -s "$PLAN"
NEP=$($PY -c "import json;print(json.load(open('$PLAN'))['n_epochs'])")
KEEP=$($PY -c "import json;print(' '.join(map(str,json.load(open('$PLAN'))['eval_model_epochs'])))")
exec 9>>"$RUN/.lock"
if ! flock -n 9; then echo "$(date -Is) lock held by a twin -> exit 0"; exit 0; fi
echo "$(date -Is) job=$SLURM_JOB_ID account=$SLURM_JOB_ACCOUNT node=$(hostname) gpu=$(nvidia-smi --query-gpu=name --format=csv,noheader | head -1) lock" | tee -a "$RUN/jobs_history.txt"
export PYTHONUNBUFFERED=1 OMP_NUM_THREADS=8 MKL_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 MPLCONFIGDIR=$RUN/.mpl
if [ -e "$RUN/INFERENCE_COMPLETE" ]; then echo "arm already finished"; else
  if [ ! -e "$RUN/TRAINING_COMPLETE" ]; then
    TRAIN=()
    for i in $(seq 1 16); do a=$(printf %05d "$i"); p=$DATA/recon_${a}_adaptive_yfloor.tif; test -s "$p"; TRAIN+=("$p"); done
    END=$(squeue -h -j "$SLURM_JOB_ID" -o %e)
    DL=$(( $(date -d "$END" +%s) - 3000 ))          # keep ~50 min for inference of the planned checkpoints
    echo "slurm end $END -> training deadline $(date -d @$DL -Is)"
    cd "$J/source"
    "$PY" -u -m src.train_vd --exp_name stock --results_dir "$RUN" --noisy_data "${TRAIN[@]}" \
      --n_epochs "$NEP" --input_frames 61 --patch_size 61 128 128 --patch_interval 10 64 64 --batch_size 16 \
      --depth 5 --bs_size "$BS" "$BS" --lr 0.0005 --n_cpu 8 --logging_interval_batch 500 \
      --save_every 10 --keep_epochs $KEEP --deadline "$DL"
    cd "$ROOT"
  fi
  if [ -e "$RUN/TRAINING_COMPLETE" ]; then
    for EP in $KEEP; do
      OUT=$RUN/denoised_00017_ep${EP}.tif
      if [ -e "$OUT.done" ]; then continue; fi
      CK=$RUN/saved_models/stock/model_${EP}.pth
      test -s "$CK"
      "$PY" -u "$J/infer.py" --data_file "$REF" --model_file "$CK" --output_file "$OUT" --bs_size "$BS" "$BS" \
        --input_frames 61 --patch_size 128 128 --patch_interval 64 64 --batch_size 16 --workers 8
      date -Is > "$OUT.done"
    done
    date -Is > "$RUN/INFERENCE_COMPLETE"
    echo "INFERENCE_COMPLETE bs$BS"
  else
    echo "training not complete in this slot (deadline/stop); next slot resumes"
  fi
fi
if [ -e "$RUN/INFERENCE_COMPLETE" ] && [ -s "$J/ids_train_bs$BS.txt" ]; then
  for id in $(cat "$J/ids_train_bs$BS.txt"); do
    [ "$id" = "$SLURM_JOB_ID" ] && continue
    st=$(squeue -h -j "$id" -o %T 2>/dev/null || true)
    if [ "$st" = "PENDING" ]; then scancel "$id" && echo "cancelled pending sibling $id (arm finished)" | tee -a "$RUN/jobs_history.txt"; fi
  done
fi
echo "$(date -Is) slot end"

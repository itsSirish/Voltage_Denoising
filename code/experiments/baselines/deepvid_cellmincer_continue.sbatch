#!/bin/bash
#SBATCH --job-name=vd_baseline_continue
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --time=10:00:00
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=128GB
#SBATCH --gres=gpu:1
#SBATCH --account=torch_pr_62_tandon_priority
#SBATCH --partition=h100_tandon
#SBATCH --no-requeue
set -euo pipefail
ROOT=/scratch/vsp7230/Voltage_Denoising
PY=/scratch/vsp7230/miniconda3/envs/torch121/bin/python
METHOD=${1:?}
RUN=$ROOT/key_results/experiments/baseline_closure_20260910/$METHOD
export OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 MKL_NUM_THREADS=8 PYTHONUNBUFFERED=1
export PYTHONPATH=$RUN/source
mkdir "$RUN/.active"
trap 'rmdir "$RUN/.active"' EXIT
"$PY" "$ROOT/jobs/meeting_20260910/continue_baselines.py" "$METHOD"
cd "$ROOT"
if [ "$METHOD" = deepvid ]; then
  "$PY" jobs/meeting_20260910/evaluate.py --name deepvidv2_continued --movie "$RUN/denoised_00017.tif" --offset 3 --checkpoint "$RUN/results/checkpoint/checkpoint_final.ckpt" --note 'Original DeepVID checkpoint+optimizer continued up to3 further passes; fixed development checks; source3..4395; same FOV, not untouched test.'
else
  CK=$(cat "$RUN/final_checkpoint.txt")
  /scratch/vsp7230/miniconda3/envs/torch121/bin/cellmincer denoise -d "$ROOT/denoise/cellmincer_run12_pool10_ref80k/preproc_00017" -o "$RUN/denoised_00017" --model "$CK" --no-avi
  touch "$RUN/INFERENCE_COMPLETE"
  "$PY" jobs/meeting_20260910/evaluate.py --name cellmincer_continued --movie "$RUN/denoised_00017/denoised_tyx.tif" --checkpoint "$CK" --note 'CellMincer80k checkpoint+optimizer; bounded low-LR continuation with fixed development checks; original10-acquisition corpus; same FOV, not untouched test.'
fi

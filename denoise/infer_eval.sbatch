#!/bin/bash
#SBATCH --job-name=vd_infer_eval
#SBATCH --output=/scratch/sd5963/slurm_logs/%x.%j.out
#SBATCH --time=02:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=48GB
#SBATCH --gres=gpu:1
#SBATCH --partition=l40s_public
#SBATCH --account=torch_pr_60_tandon_advanced
#SBATCH --mail-type=END,FAIL
#SBATCH --mail-user=sd5963@nyu.edu
#SBATCH --no-requeue
# Denoise with the final SUPPORT checkpoint, then run the eval harness.
# Submit with: sbatch --dependency=afterok:<trainjob> infer_eval.sbatch [stage] [acq]
set -e
STAGE=${1:-aligned_to_session}
ACQ=${2:-00011}
ROOT=/scratch/sd5963/voltage_denoising_2026/denoise
SIF=/scratch/sd5963/containers/w2v2_cuda_cu128_np2.sif
SM=$ROOT/results_support_${STAGE}/saved_models/vd_${STAGE}
OUT=$ROOT/results_support_${STAGE}/denoised_acq_${ACQ}.tif

# pick the highest-epoch full-epoch checkpoint (model_N.pth, not _batch_)
CKPT=$(ls $SM/model_*.pth 2>/dev/null | grep -vE "_batch_" | sort -V | tail -1)
echo "[infer_eval] stage=$STAGE acq=$ACQ ckpt=$CKPT $(date -Is)"
[ -z "$CKPT" ] && { echo "no checkpoint found in $SM"; exit 1; }

singularity exec --nv "$SIF" bash -c "
  cd $ROOT && \
  python3 -u infer_support.py \
    --data_file $ROOT/data/${STAGE}/acq_${ACQ}.tif \
    --model_file $CKPT \
    --output_file $OUT \
    --mid_channels 64 128 256 512 1024 \
    --bs_size 3 --batch_size 16 && \
  echo '--- EVAL ---' && \
  python3 -u eval_denoise.py \
    --raw $ROOT/data/${STAGE}/acq_${ACQ}.tif \
    --den $OUT
"
echo "[infer_eval] DONE $(date -Is)"

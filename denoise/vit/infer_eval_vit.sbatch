#!/bin/bash
#SBATCH --job-name=vd_vit_infeval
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
# Denoise with the final ViT checkpoint, then run the shared eval harness.
# Submit: sbatch --dependency=afterok:<vit_train_job> infer_eval_vit.sbatch [acq]
set -e
ACQ=${1:-00011}
ROOT=/scratch/sd5963/voltage_denoising_2026/denoise
SIF=/scratch/sd5963/containers/w2v2_cuda_cu128_np2.sif
EXP=$ROOT/results_vit/vit_subthresh
OUT=$EXP/denoised_acq_${ACQ}.tif
CKPT=$(ls $EXP/model_*.pth 2>/dev/null | sort -V | tail -1)
echo "[vit_infeval] acq=$ACQ ckpt=$CKPT $(date -Is)"
[ -z "$CKPT" ] && { echo "no ViT checkpoint in $EXP"; exit 1; }

singularity exec --nv "$SIF" bash -c "
  cd $ROOT/vit && \
  python3 -u infer.py \
    --data_file $ROOT/data/aligned_to_session/acq_${ACQ}.tif \
    --model_file $CKPT --norm $EXP/norm.npz \
    --output_file $OUT --batch_size 32 && \
  echo '--- EVAL (NOTE: ViT is a subthreshold denoiser; spikes intentionally appear in residual) ---' && \
  cd $ROOT && python3 -u eval_denoise.py \
    --raw $ROOT/data/aligned_to_session/acq_${ACQ}.tif --den $OUT
"
echo "[vit_infeval] DONE $(date -Is)"

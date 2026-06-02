#!/bin/bash
#SBATCH --job-name=vd_support80
#SBATCH --output=/scratch/sd5963/slurm_logs/%x.%j.out
#SBATCH --time=16:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=128GB
#SBATCH --gres=gpu:1
#SBATCH --partition=l40s_public
#SBATCH --account=torch_pr_62_tandon_priority
#SBATCH --mail-type=END,FAIL
#SBATCH --mail-user=sd5963@nyu.edu
#SBATCH --no-requeue
# SUPPORT blind-spot denoiser trained on 72/80 trials (holdout 10,20,...,80).
# Reads the 72-symlink folder data80/<stage>/ via --is_folder (loads all to RAM
# ~36GB -> 128G request). Temporal patch stride widened 1->8 vs the 3-trial run
# so a single GPU can finish (1 dense epoch over 72 trials is ~190k steps).
# Gate design kept: bs_size 3 3 (1px spatial ring), patch 61 128 128.
# Usage: sbatch train_support80.sbatch <stage> [epochs]
#   stage = splatted | splatted_aligned
set -e
STAGE=${1:?need stage: splatted|splatted_aligned}
N_EPOCHS=${2:-3}
ROOT=/scratch/sd5963/voltage_denoising_2026/denoise
SIF=/scratch/sd5963/containers/w2v2_cuda_cu128_np2.sif

echo "[vd_support80] host=$(hostname) stage=$STAGE epochs=$N_EPOCHS $(date -Is)"
echo "[vd_support80] train folder: $ROOT/data80/${STAGE} ($(ls $ROOT/data80/${STAGE}/*.tif | wc -l) trials)"
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader || true

singularity exec --nv "$SIF" bash -c "
  cd $ROOT/SUPPORT && \
  python3 -u -m src.train \
    --exp_name vd_${STAGE}_80 \
    --is_folder \
    --noisy_data $ROOT/data80/${STAGE} \
    --results_dir $ROOT/results_support_${STAGE}_80 \
    --n_epochs ${N_EPOCHS} \
    --patch_size 61 128 128 \
    --patch_interval 8 64 64 \
    --bs_size 3 3 \
    --batch_size 8 \
    --checkpoint_interval 1 \
    --sample_interval 5 \
    --n_cpu 8
"
echo "[vd_support80] DONE stage=$STAGE $(date -Is)"

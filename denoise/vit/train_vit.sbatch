#!/bin/bash
#SBATCH --job-name=vd_vit
#SBATCH --output=/scratch/sd5963/slurm_logs/%x.%j.out
#SBATCH --time=06:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=64GB
#SBATCH --gres=gpu:1
#SBATCH --partition=l40s_public
#SBATCH --account=torch_pr_60_tandon_advanced
#SBATCH --mail-type=END,FAIL
#SBATCH --mail-user=sd5963@nyu.edu
#SBATCH --no-requeue
# MAE-ST center-frame (subthreshold) denoiser. Runs in the np2 container.
# Usage: sbatch train_vit.sbatch [epochs] [extra args...]
set -e
EPOCHS=${1:-25}; shift || true
ROOT=/scratch/sd5963/voltage_denoising_2026/denoise
SIF=/scratch/sd5963/containers/w2v2_cuda_cu128_np2.sif
echo "[vd_vit] host=$(hostname) epochs=$EPOCHS $(date -Is)"
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader || true
singularity exec --nv "$SIF" bash -c "
  cd $ROOT/vit && \
  python3 -u train.py --stage aligned_to_session --k 4 \
    --epochs ${EPOCHS} --batch_size 8 --lr 2e-4 --amp \
    --exp vit_subthresh --workers 8 $*
"
echo "[vd_vit] DONE $(date -Is)"

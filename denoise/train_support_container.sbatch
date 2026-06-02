#!/bin/bash
#SBATCH --job-name=vd_support
#SBATCH --output=/scratch/sd5963/slurm_logs/%x.%j.out
#SBATCH --time=08:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=48GB
#SBATCH --gres=gpu:1
#SBATCH --partition=l40s_public
#SBATCH --account=torch_pr_60_tandon_advanced
#SBATCH --mail-type=END,FAIL
#SBATCH --mail-user=sd5963@nyu.edu
#SBATCH --no-requeue
# SUPPORT blind-spot denoiser, run inside the np2 container (no conda env needed).
# Gate-derived design (denoise/noise_gate.py):
#   - spatial noise correlated only at 1px -> bs_size 3 3 (covers the ring)
#   - temporal noise white -> patch_interval z=1, thin time blind spot
#   - splatted ~= aligned_to_session noise -> default to aligned_to_session
# Usage: sbatch train_support_container.sbatch [stage] [n_epochs]
set -e
STAGE=${1:-aligned_to_session}
N_EPOCHS=${2:-30}
ROOT=/scratch/sd5963/voltage_denoising_2026/denoise
SIF=/scratch/sd5963/containers/w2v2_cuda_cu128_np2.sif

echo "[vd_support] host=$(hostname) stage=$STAGE epochs=$N_EPOCHS $(date -Is)"
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader || true

singularity exec --nv "$SIF" bash -c "
  cd $ROOT/SUPPORT && \
  python3 -u -m src.train \
    --exp_name vd_${STAGE} \
    --is_folder \
    --noisy_data $ROOT/data/${STAGE} \
    --results_dir $ROOT/results_support_${STAGE} \
    --n_epochs ${N_EPOCHS} \
    --patch_size 61 128 128 \
    --patch_interval 1 64 64 \
    --bs_size 3 3 \
    --batch_size 8 \
    --checkpoint_interval 1 \
    --sample_interval 5 \
    --n_cpu 8
"
echo "[vd_support] DONE stage=$STAGE $(date -Is)"

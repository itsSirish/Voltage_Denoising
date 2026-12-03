#!/bin/bash
#SBATCH --job-name=vd_unblur16
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --time=01:00:00
#SBATCH --cpus-per-task=16
#SBATCH --mem=64GB
#SBATCH --no-requeue
set -euo pipefail
D=/scratch/vsp7230/Voltage_Denoising/experiments/new_runs/footprints_nmf; mkdir -p $D; cd $D
[ -f unblurred_maps16.png ] && { echo ALREADY_DONE; exit 0; }; exec 9>unblur16.lock; flock -n 9 || { echo DUPLICATE; exit 0; }
export MPLCONFIGDIR=/scratch/vsp7230/Voltage_Denoising/.mplconfig_lb OMP_NUM_THREADS=16 OPENBLAS_NUM_THREADS=16 MKL_NUM_THREADS=16 PYTHONUNBUFFERED=1
/scratch/vsp7230/miniconda3/envs/torch121/bin/python -u /scratch/vsp7230/Voltage_Denoising/code/masks/unblurred_maps16.py

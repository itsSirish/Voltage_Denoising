#!/bin/bash
#SBATCH --job-name=vd_d880_fp
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --partition=cpu_short
#SBATCH --time=02:00:00
#SBATCH --cpus-per-task=16
#SBATCH --mem=64GB
#SBATCH --no-requeue
# 880 Hz dendrite-capable footprints (+ merged) for the mask-free dendrite run; see dend880_footprints.py.
set -euo pipefail
R=/scratch/vsp7230/Voltage_Denoising; O=$R/experiments/new_runs/v1_880_dendrites
export MPLCONFIGDIR=$R/.mplconfig_lb OMP_NUM_THREADS=16 OPENBLAS_NUM_THREADS=16 MKL_NUM_THREADS=16 PYTHONUNBUFFERED=1
[ -f $O/v1_880_dend_z4_merged/footprints_roistack.tif ] && { echo ALREADY_DONE; exit 0; }
/scratch/vsp7230/miniconda3/envs/torch121/bin/python -u $R/code/masks/dend880_footprints.py $O
echo ALL_DONE $(date -Is)

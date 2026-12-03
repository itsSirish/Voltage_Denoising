#!/bin/bash
#SBATCH --job-name=vd_nmf_fp
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --partition=cs
#SBATCH --time=02:00:00
#SBATCH --cpus-per-task=32
#SBATCH --mem=120GB
#SBATCH --no-requeue
# Data-derived footprints (spike-band NMF on raw training acqs 8 and 16; acq 17 held out). VD_K components, threshold VD_THR.
set -euo pipefail
ROOT=/scratch/vsp7230/Voltage_Denoising; cd $ROOT; export MPLCONFIGDIR=$ROOT/.mplconfig_lb PYTHONUNBUFFERED=1 OMP_NUM_THREADS=32 OPENBLAS_NUM_THREADS=32 MKL_NUM_THREADS=32
/scratch/vsp7230/miniconda3/envs/torch121/bin/python -u code/masks/nmf_footprints.py ${VD_K:?} ${VD_THR:?} ${VD_ACQS:-00001,00002,00003,00004,00005,00006,00007,00008,00009,00010,00011,00012,00013,00014,00015,00016} experiments/new_runs/footprints_nmf/v2_K${VD_K}_t${VD_THR}_s${VD_SIG:-1.5}_z${VD_Z:-3} ${VD_SIG:-1.5} ${VD_Z:-3}
echo ALL_DONE $(date -Is)

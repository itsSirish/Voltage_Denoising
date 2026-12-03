#!/bin/bash
#SBATCH --partition=cpu_short
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --time=05:00:00
#SBATCH --cpus-per-task=24
#SBATCH --mem=120GB
# 2026-11-23 co-firing merge + split footprints for dataset $DS (cofire_any.py; Run12 = next_20261116/footprints_cofire, symlinked)
set -euo pipefail
source /scratch/vsp7230/Voltage_Denoising/code/pipelines/recordings.sh
[ -f $FPC/footprints_roistack.tif ] && { echo ALREADY_DONE; exit 0; }
mkdir -p $FPC; export OMP_NUM_THREADS=8 PYTHONUNBUFFERED=1
/scratch/vsp7230/miniconda3/envs/torch121/bin/python -u /scratch/vsp7230/Voltage_Denoising/code/masks/cofire_any_recording.py $DENDZ $FPC $DATA "$PAT" $ACQS $ROIS
echo FP_DONE

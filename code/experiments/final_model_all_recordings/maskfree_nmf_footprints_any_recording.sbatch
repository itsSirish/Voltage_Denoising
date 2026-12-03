#!/bin/bash
#SBATCH --job-name=vd_nmf_any
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --time=01:00:00
#SBATCH --cpus-per-task=16
#SBATCH --mem=96GB
#SBATCH --no-requeue
# Footprints for dataset $DS with the FIXED Run12 settings (K 30, thr .25, sigma 2.5 binned px, z 3): nothing tuned against any masks.
set -euo pipefail
source /scratch/vsp7230/Voltage_Denoising/code/experiments/final_model_all_recordings/maskfree_datasets.sh
[ -f $FD/footprints_roistack.tif ] && { echo ALREADY_DONE; exit 0; }
mkdir -p $FD; exec 9>$FD/nmf.lock; flock -n 9 || { echo DUPLICATE; exit 0; }
export MPLCONFIGDIR=$R/.mplconfig_lb PYTHONUNBUFFERED=1 OMP_NUM_THREADS=16 OPENBLAS_NUM_THREADS=16 MKL_NUM_THREADS=16
/scratch/vsp7230/miniconda3/envs/torch121/bin/python -u $R/code/masks/nmf_footprints_any.py 30 0.25 $ACQS $FD 2.5 3 $DATA "$PAT" $TEST $ROIS
echo ALL_DONE $(date -Is)

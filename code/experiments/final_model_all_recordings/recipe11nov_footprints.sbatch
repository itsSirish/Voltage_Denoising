#!/bin/bash
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --partition=cpu_short
#SBATCH --time=04:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=48GB
#SBATCH --no-requeue
# Current-recipe footprints for dataset $DS (recipe11nov_datasets.sh): NMF K30 + border (reuse if present) -> cell filter 1.2 (reuse) -> dendrite z4 + merge (fp_any.py).
set -euo pipefail
source /scratch/vsp7230/Voltage_Denoising/code/experiments/final_model_all_recordings/recipe11nov_datasets.sh
PY=/scratch/vsp7230/miniconda3/envs/torch121/bin/python
export MPLCONFIGDIR=$R/.mplconfig_lb PYTHONUNBUFFERED=1 OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 MKL_NUM_THREADS=8
mkdir -p $FPD; exec 9>$FPD/fp.lock; flock -n 9 || { echo DUPLICATE; exit 0; }
[ -f $MERGED/footprints_roistack.tif ] && { echo ALREADY_DONE; exit 0; }
echo "START $SLURM_JOB_ID ds=$DS nmf=$NMFD cell=$CELLD $(date -Is)"
[ -f $NMFD/footprints_roistack.tif ] || $PY -u $R/code/masks/nmf_footprints_any.py 30 0.25 $ACQS $NMFD 2.5 3 $DATA "$PAT" $TEST $ROIS
[ -f $CELLD/footprints_roistack.tif ] || $PY -u $R/code/masks/cell_filter.py $NMFD $CELLD $DATA "$PAT" $ACQS 1.2
$PY -u $R/code/masks/fp_any.py $FPD $NMFD $CELLD $DATA "$PAT" $ACQS
echo ALL_DONE $(date -Is)

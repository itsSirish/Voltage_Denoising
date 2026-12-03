#!/bin/bash
#SBATCH --job-name=vd_cm_union
#SBATCH --partition=cpu_short
#SBATCH --account=torch_pr_60_tandon_advanced
#SBATCH --time=01:00:00
#SBATCH --cpus-per-task=4
#SBATCH --mem=24GB
#SBATCH --no-requeue
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
# Pool the 16 per-acquisition CNMF-E fits (training acq 1-16) with caiman register_multisession (union_train.py).
set -euo pipefail
R=/scratch/vsp7230/Voltage_Denoising
E=$R/experiments/new_runs/caiman_cell_finding/cnmfe
export CAIMAN_DATA=$R/data/caiman_models CAIMAN_TEMP=$TMPDIR/caiman_temp MPLCONFIGDIR=$TMPDIR/mpl OMP_NUM_THREADS=4
mkdir -p $CAIMAN_TEMP; cd $TMPDIR
for SRC in accepted_border all_border; do
  /scratch/vsp7230/miniconda3/envs/caiman/bin/python -I -u $R/code/experiments/cell_finding_caiman/union_train.py $E/train $SRC $E/train_union_$SRC
done
echo ALL_DONE $(date -Is)

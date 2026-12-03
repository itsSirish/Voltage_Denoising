#!/bin/bash
#SBATCH --job-name=vd_cm17_V
#SBATCH --partition=cpu_short
#SBATCH --account=torch_pr_60_tandon_advanced
#SBATCH --time=05:30:00
#SBATCH --cpus-per-task=12
#SBATCH --mem=56GB
#SBATCH --no-requeue
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
# STEP 1: CaImAn CNMF on our spike-band V (cnmf_V.py), variants run in order.
set -euo pipefail
R=/scratch/vsp7230/Voltage_Denoising
export CAIMAN_DATA=$R/data/caiman_models CAIMAN_TEMP=$TMPDIR/caiman_temp MPLCONFIGDIR=$TMPDIR/mpl NUMBA_CACHE_DIR=$TMPDIR/numba KERAS_BACKEND=torch
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2
mkdir -p $CAIMAN_TEMP; cd $TMPDIR
/scratch/vsp7230/miniconda3/envs/caiman/bin/python -I -u $R/code/experiments/cell_finding_caiman/cnmf_V.py $R/experiments/new_runs/nmf_vs_caiman/step1_cnmfV ${1:-g4_nb1,g3_nb1,g5_nb1,g4_nb0} ${2:-6}
echo ALL_DONE $(date -Is)

#!/bin/bash
#SBATCH --job-name=vd_cm_eval
#SBATCH --partition=cpu_short
#SBATCH --account=torch_pr_60_tandon_advanced
#SBATCH --time=01:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=48GB
#SBATCH --no-requeue
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
# usage: sbatch eval.sbatch OUTDIR MEAN_MOVIES TRACE_MOVIES name=roistack.tif [...]   (see eval_fp.py)
set -euo pipefail
export MPLCONFIGDIR=$TMPDIR/mpl OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 MKL_NUM_THREADS=8
OUT=$1; MEAN=$2; TR=$3; shift 3
/scratch/vsp7230/miniconda3/envs/torch121/bin/python -I -u /scratch/vsp7230/Voltage_Denoising/code/experiments/cell_finding_caiman/eval_fp.py --out $OUT --mean $MEAN --trace "$TR" --sets "$@"
echo ALL_DONE $(date -Is)

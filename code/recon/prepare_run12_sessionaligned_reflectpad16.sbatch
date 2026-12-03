#!/bin/bash
#SBATCH --job-name=vd_prep_session_pad
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/experiments/new_runs/recon/run12_alignment/logs/%x.%j.out
#SBATCH --time=02:00:00
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=48GB
#SBATCH --account=torch_pr_60_tandon_priority
#SBATCH --no-requeue
set -euo pipefail

ROOT=/scratch/vsp7230/Voltage_Denoising
EXPDIR=$ROOT/experiments/new_runs/recon/run12_alignment
PY=/scratch/vsp7230/miniconda3/envs/torch121/bin/python

export PYTHONUNBUFFERED=1
export MPLCONFIGDIR=$EXPDIR/mplconfig
mkdir -p "$EXPDIR/logs" "$MPLCONFIGDIR"

echo "[session-pad] start=$(date -Is) host=$(hostname) job=$SLURM_JOB_ID"
"$PY" -u "$EXPDIR/prepare_sessionaligned_reflectpad_data_root.py" \
  --overwrite
echo "[session-pad] DONE $(date -Is)"

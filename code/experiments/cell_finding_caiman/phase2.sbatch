#!/bin/bash
#SBATCH --job-name=vd_cm17_p2
#SBATCH --partition=cpu_short
#SBATCH --account=torch_pr_60_tandon_advanced
#SBATCH --time=04:00:00
#SBATCH --cpus-per-task=24
#SBATCH --mem=100GB
#SBATCH --no-requeue
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
# Phase 2: best setting per tool (select_best.py, oracle on acq 16) -> every recording acq 1-17 + 10x-averaged concatenation (raw tools)
# -> pooled training footprints in our format (union_best.py).
set -uo pipefail
R=/scratch/vsp7230/Voltage_Denoising; E=$R/experiments/new_runs/nmf_vs_caiman; J=$R/code/experiments/cell_finding_caiman
PY="/scratch/vsp7230/miniconda3/envs/caiman/bin/python -I -u"
export CAIMAN_DATA=$R/data/caiman_models CAIMAN_TEMP=$TMPDIR/caiman_temp MPLCONFIGDIR=$TMPDIR/mpl; mkdir -p $CAIMAN_TEMP; cd $TMPDIR
TOOLS=${1:-cnmfe_raw,cnmfe_hp,cnmf_raw,volpy}; TF=$J/tasks_phase2_${TOOLS//,/_}.txt
$PY $J/select_best.py $E $TF $TOOLS
bash $J/run_tasks.sbatch $TF ${2:-6}
cd $TMPDIR; $PY $J/union_best.py $E
echo ALL_DONE $(date -Is)

#!/bin/bash
#SBATCH --job-name=vd_cm17_final
#SBATCH --partition=cpu_short
#SBATCH --account=torch_pr_60_tandon_advanced
#SBATCH --time=01:30:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=60GB
#SBATCH --no-requeue
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
# union_best.py (pooled training footprints for every tool, incl. the concatenation sweep) -> build_manifest.py -> make_html.py
set -euo pipefail
R=/scratch/vsp7230/Voltage_Denoising; E=$R/experiments/new_runs/nmf_vs_caiman; J=$R/code/experiments/cell_finding_caiman
export CAIMAN_DATA=$R/data/caiman_models CAIMAN_TEMP=$TMPDIR/caiman_temp MPLCONFIGDIR=$TMPDIR/mpl; mkdir -p $CAIMAN_TEMP; cd $TMPDIR
/scratch/vsp7230/miniconda3/envs/caiman/bin/python -I -u $J/union_best.py $E
/scratch/vsp7230/miniconda3/envs/torch121/bin/python -I -u $J/build_manifest.py $E $E/compare_manifest.json
/scratch/vsp7230/miniconda3/envs/torch121/bin/python -I -u $J/make_html.py $E/compare_manifest.json $E/compare.html
echo ALL_DONE $(date -Is)

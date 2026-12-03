#!/bin/bash
#SBATCH --job-name=vd_cm17_html
#SBATCH --partition=cpu_short
#SBATCH --account=torch_pr_60_tandon_advanced
#SBATCH --time=00:40:00
#SBATCH --cpus-per-task=4
#SBATCH --mem=24GB
#SBATCH --no-requeue
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
# compare.html (+ compare_coverage.json) from the result JSONs and the HTML fragments in this folder.
set -euo pipefail
R=/scratch/vsp7230/Voltage_Denoising; E=$R/experiments/new_runs/nmf_vs_caiman; J=$R/code/experiments/cell_finding_caiman
export MPLCONFIGDIR=$TMPDIR/mpl
PY="/scratch/vsp7230/miniconda3/envs/torch121/bin/python -I -u"
$PY $J/build_manifest.py $E $E/compare_manifest.json
$PY $J/make_html.py $E/compare_manifest.json $E/compare.html
echo ALL_DONE $(date -Is)

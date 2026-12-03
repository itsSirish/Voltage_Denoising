#!/bin/bash
#SBATCH --job-name=vd_d880_eval
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --partition=cpu_short
#SBATCH --time=03:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=64GB
#SBATCH --no-requeue
# 880 Hz evaluation beyond the one-ruler (eval880.py): in-cell texture, per-ROI trace noise, dendrite retention, for the dend880 runs + baselines.
set -euo pipefail
R=/scratch/vsp7230/Voltage_Denoising; O=$R/experiments/new_runs/v1_880_dendrites; V=$R/archive/experiments/1_final_model/2026-10-28_v1_frame_rates/outputs
export MPLCONFIGDIR=$R/.mplconfig_lb OMP_NUM_THREADS=8 PYTHONUNBUFFERED=1
M="stageB_masks=$V/880Hz_00003_stageB_denoised.tif fs_masks=$V/fix3_20261029/880Hz_00003_fs_stageB_denoised.tif maskfree_blob=$R/experiments/new_runs/footprints_nmf/runs/maskfree_v1_880_cell/denoised_00003.tif"
for n in blob_rep4 dend_merged_rep4; do [ -f $O/runs/$n/denoised_00003.tif ] && M="$M $n=$O/runs/$n/denoised_00003.tif"; done
EVJ=$(ls $O/runs/*/oneruler.json | head -1)
/scratch/vsp7230/miniconda3/envs/torch121/bin/python -u $R/code/experiments/final_model_all_recordings/v1_880_dendrites_eval.py $O/eval880.json $EVJ $O/v1_880_dend_z4 $M
echo ALL_DONE $(date -Is)

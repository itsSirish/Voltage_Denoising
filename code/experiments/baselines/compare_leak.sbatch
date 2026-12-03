#!/bin/bash
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --partition=cpu_short
#SBATCH --time=00:20:00
#SBATCH --cpus-per-task=2
#SBATCH --mem=16GB
cd /scratch/vsp7230/Voltage_Denoising; D=archive/experiments/3_ablations/2026-11-01_tiny_pipeline_ablations/outputs/runs
/scratch/vsp7230/miniconda3/envs/torch121/bin/python -u code/experiments/baselines/compare_leak.py hand=$D/rc_k19/denoised_00017_ep2.tif nmf=$D/dend_merged_rep4/denoised_00017_ep2.tif \
  nmf_run2=$D/dend_merged_rep4_rerun/denoised_00017_ep2.tif nmf_past=$D/causal_dend_merged_rep4/denoised_00017_ep2.tif hand_past=$D/causal_hand/denoised_00017_ep2.tif

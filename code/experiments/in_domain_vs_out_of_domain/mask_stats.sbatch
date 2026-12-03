#!/bin/bash
#SBATCH --partition=cpu_short
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --time=02:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=48GB
export MPLCONFIGDIR=/scratch/vsp7230/Voltage_Denoising/.mplconfig_lb OMP_NUM_THREADS=8 PYTHONUNBUFFERED=1
/scratch/vsp7230/miniconda3/envs/torch121/bin/python -u /scratch/vsp7230/Voltage_Denoising/code/experiments/in_domain_vs_out_of_domain/mask_stats.py

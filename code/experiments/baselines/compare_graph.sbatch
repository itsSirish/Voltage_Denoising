#!/bin/bash
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --partition=cpu_short
#SBATCH --time=00:10:00
#SBATCH --cpus-per-task=1
#SBATCH --mem=4GB
MPLCONFIGDIR=/scratch/vsp7230/Voltage_Denoising/.mplconfig_lb /scratch/vsp7230/miniconda3/envs/torch121/bin/python /scratch/vsp7230/Voltage_Denoising/code/experiments/baselines/compare_graph.py

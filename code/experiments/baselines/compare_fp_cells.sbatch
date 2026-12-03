#!/bin/bash
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --partition=cpu_short
#SBATCH --time=00:10:00
#SBATCH --cpus-per-task=1
#SBATCH --mem=4GB
/scratch/vsp7230/miniconda3/envs/torch121/bin/python -u /scratch/vsp7230/Voltage_Denoising/code/experiments/baselines/compare_fp_cells.py

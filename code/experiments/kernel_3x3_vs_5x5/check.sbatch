#!/bin/bash
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --time=00:20:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=24GB
#SBATCH --no-requeue
export OMP_NUM_THREADS=8 PYTHONUNBUFFERED=1
/scratch/vsp7230/miniconda3/envs/torch121/bin/python -u /scratch/vsp7230/Voltage_Denoising/code/experiments/kernel_3x3_vs_5x5/check_blindspot_5x5.py

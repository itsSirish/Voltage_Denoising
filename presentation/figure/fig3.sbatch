#!/bin/bash
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --time=00:30:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=48GB
#SBATCH --no-requeue
export MPLCONFIGDIR=/scratch/vsp7230/Voltage_Denoising/.mplconfig_lb OMP_NUM_THREADS=8 PYTHONUNBUFFERED=1
/scratch/vsp7230/miniconda3/envs/torch121/bin/python -u /scratch/vsp7230/Voltage_Denoising/presentation/figure/make_figure1_v3.py

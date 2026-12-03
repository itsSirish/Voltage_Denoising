#!/bin/bash
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --time=00:30:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=8GB
#SBATCH --no-requeue
export MPLCONFIGDIR=/scratch/vsp7230/Voltage_Denoising/.mplconfig_lb OMP_NUM_THREADS=8 PYTHONUNBUFFERED=1
P=/scratch/vsp7230/miniconda3/envs/torch121/bin/python; F=/scratch/vsp7230/Voltage_Denoising/presentation/figure
[ -f $F/data/figure_architecture_data.npz ] || $P -u $F/prep_figure_data.py
$P -u $F/make_figure_architecture.py

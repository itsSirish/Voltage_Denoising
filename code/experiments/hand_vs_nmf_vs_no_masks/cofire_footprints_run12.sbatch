#!/bin/bash
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --partition=cpu_short
#SBATCH --time=03:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=110GB
cd /scratch/vsp7230/Voltage_Denoising; export OMP_NUM_THREADS=8 PYTHONUNBUFFERED=1
/scratch/vsp7230/miniconda3/envs/torch121/bin/python -u code/masks/cofire.py archive/experiments/4_cell_masks/2026-10-30_nmf_footprints/outputs/run12_dend_z4 experiments/new_runs/footprints_cofire/footprints_cofire

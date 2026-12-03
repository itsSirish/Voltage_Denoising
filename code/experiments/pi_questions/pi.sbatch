#!/bin/bash
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --time=02:00:00
#SBATCH --cpus-per-task=32
#SBATCH --mem=128GB
#SBATCH --no-requeue
# usage: sbatch --job-name=vd_pi_<name> [--gres=gpu:1 | --partition=cpu_short] pi.sbatch <script.py> <done-file>
O=/scratch/vsp7230/Voltage_Denoising/experiments/new_runs/pi_questions; mkdir -p $O
[ -f $O/$2 ] && { echo ALREADY_DONE; exit 0; }
exec 9>$O/$1.lock; flock -n 9 || { echo DUPLICATE; exit 0; }
scancel --name=$SLURM_JOB_NAME --state=PENDING --user=vsp7230 || true
export MPLCONFIGDIR=/scratch/vsp7230/Voltage_Denoising/.mplconfig_lb OMP_NUM_THREADS=32 PYTHONUNBUFFERED=1
cd /scratch/vsp7230/Voltage_Denoising/code/analysis
nvidia-smi -L 2>/dev/null; date
/scratch/vsp7230/miniconda3/envs/torch121/bin/python -u $1
date

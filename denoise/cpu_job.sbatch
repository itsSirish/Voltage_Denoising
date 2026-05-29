#!/bin/bash
#SBATCH --job-name=vd_cpu
#SBATCH --output=/scratch/vsp7230/slurm_logs/%x.%j.out
#SBATCH --time=01:00:00
#SBATCH --cpus-per-task=12
#SBATCH --mem=48G
#SBATCH --no-requeue
# NO --partition / NO --gres: CPU job, scheduler routes it. --account passed on command line.
set -e
echo "host=$(hostname) cpus=$(nproc)"
bash "$@"
echo "CPU JOB DONE"

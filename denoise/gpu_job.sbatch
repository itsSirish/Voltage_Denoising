#!/bin/bash
#SBATCH --job-name=vd_gpu
#SBATCH --output=/scratch/vsp7230/slurm_logs/%x.%j.out
#SBATCH --time=06:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=48GB
#SBATCH --gres=gpu:1
#SBATCH --no-requeue
# NO --partition: let the scheduler place the job on ANY eligible partition the
# account can access (specifying one restricts placement & slows scheduling).
# --account, --job-name, and per-job --time/--mem are passed on the command line.
set -e
echo "host=$(hostname) gpu=$(nvidia-smi --query-gpu=name,memory.total --format=csv,noheader 2>/dev/null)"
echo "RUNNER: $@"
bash "$@"
echo "JOB DONE"

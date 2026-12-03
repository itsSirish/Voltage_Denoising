#!/bin/bash
#SBATCH --job-name=vd_bench
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --time=02:00:00
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=48GB
#SBATCH --gres=gpu:1
#SBATCH --no-requeue
# Real-time speed benchmark (bench_realtime.py). One JSON per GPU type.
set -euo pipefail
R=/scratch/vsp7230/Voltage_Denoising; PY=/scratch/vsp7230/miniconda3/envs/torch121/bin/python
G=$(nvidia-smi --query-gpu=name --format=csv,noheader | head -1 | tr ' ' '_')
O=$R/experiments/new_runs/realtime; mkdir -p $O
echo "START $SLURM_JOB_ID $(hostname -s) $G $(date -Is)"
PYTHONUNBUFFERED=1 "$PY" -u $R/code/experiments/causal_past_only/bench_realtime.py $O/bench_${G}_${VD_BENCH_STAGE:-all}.json
echo ALL_DONE $(date -Is)

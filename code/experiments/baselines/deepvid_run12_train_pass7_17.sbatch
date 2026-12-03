#!/bin/bash
#SBATCH --job-name=vd_deepvid_close
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --time=12:00:00
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=128GB
#SBATCH --gres=gpu:1
#SBATCH --account=torch_pr_62_tandon_priority
#SBATCH --partition=h100_tandon
#SBATCH --no-requeue
set -euo pipefail
export VD_ROOT=/scratch/vsp7230/Voltage_Denoising
export VD_RUN=$VD_ROOT/key_results/experiments/closure_20260911/deepvid
export PATH=/scratch/vsp7230/miniconda3/envs/torch121/bin:$PATH
export PYTHONPATH=$VD_RUN/source
export PYTHONUNBUFFERED=1 OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 MKL_NUM_THREADS=8
mkdir "$VD_RUN/.active"
trap 'rmdir "$VD_RUN/.active"' EXIT
test ! -e "$VD_RUN/STARTED"
date -Is > "$VD_RUN/STARTED"
python "$VD_RUN/driver.py"
python "$VD_ROOT/jobs/meeting_20260910/evaluate.py" --name deepvidv2_closure --movie "$VD_RUN/denoised_00017.tif" --offset 3 --checkpoint "$VD_RUN/best.ckpt" --note 'Original DeepVID architecture/objective; optimizer restored after6passes; up to12 additional passes with fixed-development plateau checks; see TRAINING_COMPLETE.json for actual stopping reason.'

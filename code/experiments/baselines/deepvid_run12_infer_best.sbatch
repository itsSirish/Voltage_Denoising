#!/bin/bash
#SBATCH --job-name=vd_dv_diagnose
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --time=04:00:00
#SBATCH --ntasks=1
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=40GB
#SBATCH --gres=gpu:1
#SBATCH --account=torch_pr_60_tandon_priority
#SBATCH --no-requeue
set -euo pipefail
export VD_ROOT=/scratch/vsp7230/Voltage_Denoising
export PATH=/scratch/vsp7230/miniconda3/envs/torch121/bin:$PATH
export PYTHONUNBUFFERED=1 OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 MKL_NUM_THREADS=8
python "$VD_ROOT/code/experiments/baselines/deepvid_run12_infer_best.py"
python "$VD_ROOT/jobs/meeting_20260910/evaluate.py" --name deepvidv2_closure --movie "$VD_ROOT/key_results/experiments/diagnosis_20260911/deepvid/denoised_00017.tif" --offset 3 --checkpoint "$VD_ROOT/key_results/experiments/closure_20260911/deepvid/best.ckpt" --note 'Saved best checkpoint verified identical to pass14; earlier training ended during pass18 after17 complete passes. No new training; unchanged upstream unmasked inference. See diagnosis_20260911/deepvid/audit.json.'

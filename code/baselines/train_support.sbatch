#!/bin/bash
#SBATCH --job-name=support_train
#SBATCH --output=/scratch/vsp7230/slurm_logs/%x.%j.out
#SBATCH --time=08:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=48GB
#SBATCH --gres=gpu:h200:1                    # 1x H200 (partition has 8/node)
#SBATCH --partition=h200_tandon             # matches your tandon accounts
#SBATCH --account=torch_pr_60_tandon_priority  # or torch_pr_60_tandon_advanced / torch_pr_62_tandon_priority
#SBATCH --mail-type=END,FAIL
#SBATCH --mail-user=vsp7230@nyu.edu
#SBATCH --no-requeue

# --- env (build this ONCE from a login node that has internet) ---
# module load anaconda3/2025.06
# conda activate voltage_denoise   # env with torch+cuda, see SETUP.md
set -e
cd /scratch/vsp7230/Voltage_Denoising/archive/code/baselines_other/wrappers_and_rest/SUPPORT

STAGE=${1:-aligned_to_session}
python -u src/train.py \
  --exp_name vd_${STAGE} \
  --noisy_data /scratch/vsp7230/Voltage_Denoising/archive/code/baselines_other/wrappers_and_rest/data/${STAGE} \
  --results_dir /scratch/vsp7230/Voltage_Denoising/archive/code/baselines_other/wrappers_and_rest/results_support_${STAGE} \
  --n_epochs 30 --patch_size 61 128 128 --patch_interval 1 64 64 \
  --bs_size 3 3 --batch_size 4
echo "DONE support $STAGE"

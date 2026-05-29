#!/bin/bash
# Generic training job. Account/partition are passed by submit_all.sh via
# `sbatch --account=.. --partition=.. --gres=gpu:1`, so they're NOT hardcoded here
# (that's how we submit the same job across all 3 accounts with no GPU-type constraint).
#SBATCH --job-name=vd_denoise
#SBATCH --output=/scratch/vsp7230/slurm_logs/%x.%j.out
#SBATCH --error=/scratch/vsp7230/slurm_logs/%x.%j.err
#SBATCH --time=08:00:00
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=48GB
#SBATCH --mail-type=END,FAIL
#SBATCH --mail-user=vsp7230@nyu.edu

set -e
MODEL=${1:-support}                 # support | srdtrans
STAGE=${2:-aligned_to_session}      # aligned_to_session | splatted
ROOT=/scratch/vsp7230/Voltage_Denoising/denoise
DATA=$ROOT/data/$STAGE

source /share/apps/anaconda3/2025.06/etc/profile.d/conda.sh
conda activate /scratch/vsp7230/conda_envs/voltage_denoise
nvidia-smi || true
python -c "import torch;print('cuda',torch.cuda.is_available(),torch.cuda.get_device_name(0))"

echo "[job] model=$MODEL stage=$STAGE data=$DATA  $(date -Is)"
# NOTE: exact entrypoint/args confirmed against the cloned repo before first real run.
if [ "$MODEL" = "support" ]; then
  cd $ROOT/SUPPORT
  python -u -m src.train \
    --exp_name vd_${STAGE} \
    --noisy_data $DATA \
    --results_dir $ROOT/results_support_${STAGE} \
    --n_epochs 30 --bs_size 3 3 --batch_size 4
else
  cd $ROOT/SRDTrans
  python -u train.py \
    --datasets_folder $DATA \
    --output_dir $ROOT/results_srdtrans_${STAGE} \
    --n_epochs 30
fi
echo "[job] DONE $(date -Is)"

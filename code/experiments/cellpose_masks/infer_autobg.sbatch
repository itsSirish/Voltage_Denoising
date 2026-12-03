#!/bin/bash
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --error=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.err
#SBATCH --time=01:00:00
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64GB
#SBATCH --gres=gpu:1
#SBATCH --no-requeue
# Inference on Run12 acq17 with the ORIGINAL code/dencell/infer.py. VD_WHAT = ep2_ep0 | autobg
set -euo pipefail
ROOT=/scratch/vsp7230/Voltage_Denoising; SF=$ROOT/code/dencell; PY=/scratch/vsp7230/miniconda3/envs/torch121/bin/python
OUT=$ROOT/experiments/new_runs/cellpose_big_model; WHAT=${VD_WHAT:?}
exec 9>$OUT/infer_${WHAT}.lock; flock -n 9 || { echo DUPLICATE; exit 0; }
scancel --name=$SLURM_JOB_NAME --state=PENDING --user=vsp7230 || true
DATA=$ROOT/data/run12/recon/recon_00017_adaptive_yfloor.tif
echo "WINNER job=$SLURM_JOB_ID $(hostname -s) what=$WHAT $(date -Is)"; nvidia-smi --query-gpu=name --format=csv,noheader || true
if [ "$WHAT" = ep2_ep0 ]; then
  M=$ROOT/models/run12/hand_masks/big_B_august_ep2/model_0.pth; N=$ROOT/models/run12/hand_masks/big_B_august_ep2/norm.npz; O=$OUT/ep2_ep0_denoised_00017.tif
elif [ "$WHAT" != autobg ]; then
  M=${VD_CKPT:?}; N=${VD_NORM:?}; O=$OUT/${WHAT}_denoised_00017.tif
else
  D=$ROOT/models/run12/cellpose_masks/big_B_background_september; N=$D/norm.npz
  M=${VD_CKPT:-$( (ls $D/model_[0-9].pth 2>/dev/null; ls -v $D/model_s*.pth 2>/dev/null) | tail -1 )}
  O=$OUT/autobg_denoised_00017.tif
  echo "{\"checkpoint\": \"$(basename $M)\", \"path\": \"$M\"}" > $OUT/autobg_checkpoint.json
fi
echo "model=$M"
"$PY" -u "$SF/infer.py" --data_file "$DATA" --model_file "$M" --norm "$N" --output_file "$O.partial.tif" --batch_size 8
mv "$O.partial.tif" "$O"; echo "INFER_DONE $O $(date -Is)"

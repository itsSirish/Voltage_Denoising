#!/bin/bash
#SBATCH --job-name=vd_sf_yf12_4400
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --time=20:00:00
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=80GB
#SBATCH --gres=gpu:1
#SBATCH --account=torch_pr_60_tandon_priority
#SBATCH --requeue
#SBATCH --signal=SIGUSR1@90
set -euo pipefail

# BLIND TimeSformer (v3 factorized) on the FULL 4400 frames of the new-run headline recon
# (adaptive_yfloor = de-striped). Prior sf_run12_yfloor capped training at --max_frames 2200;
# this trains on ALL 4400 frames (spikes are distributed across the whole 10s trial). Blind
# = clean smooth envelope; also the base movie for the post-hoc band-split spike hybrid.
EPOCHS=${1:-12}
ROOT=/scratch/vsp7230/Voltage_Denoising
SF=$ROOT/code/dencell
PY=/scratch/vsp7230/miniconda3/envs/torch121/bin/python
STAGE=adaptive_yfloor
EXP=${VD_SF_EXP:-sf_run12_yfloor_4400}
export VD_DATA_ROOT=$ROOT/experiments/new_runs/recon/run12_yfloor_inputs PYTHONUNBUFFERED=1
mkdir -p "$ROOT/jobs/logs" "$SF/results/$EXP"

mapfile -t ALL < <(ls "$VD_DATA_ROOT"/recon_*_${STAGE}.tif 2>/dev/null \
                   | sed -E 's/.*recon_([0-9]{5})_.*/\1/' | sort -u)
[ "${#ALL[@]}" -ge 4 ] || { echo "ERROR: only ${#ALL[@]} ${STAGE} stacks in $VD_DATA_ROOT"; exit 1; }
HELD="${ALL[-1]}"
TRAIN=""
for a in "${ALL[@]}"; do [ "$a" = "$HELD" ] && continue; TRAIN="${TRAIN:+$TRAIN,}$a"; done

echo "[sf-yf12-4400] stage=$STAGE epochs=$EPOCHS exp=$EXP host=$(hostname) $(date -Is)"
echo "[sf-yf12-4400] n_stacks=${#ALL[@]} train=$TRAIN heldout=$HELD (FULL 4400 frames, no cap)"
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader || true

# --max_frames 0 => use ALL frames (was 2200); blind => center_mode default, eval_every 0
"$PY" -u "$SF/train.py" \
  --arch v3 --backbone factorized --stage "$STAGE" --acqs "$TRAIN" --k 4 \
  --epochs "$EPOCHS" --batch_size 8 --lr 2e-4 --amp \
  --dim 768 --depth_tf 12 --heads 12 --workers 8 --exp "$EXP" \
  --max_frames 0 --stripe_w 0.0 --eval_every 0

CKPT=$SF/results/$EXP/model_best.pth
[ -f "$CKPT" ] || CKPT=$(ls "$SF"/results/"$EXP"/model_*.pth 2>/dev/null | sort -V | tail -1)
[ -f "$CKPT" ] || { echo "ERROR: no checkpoint"; exit 1; }
echo "[sf-yf12-4400] infer heldout $HELD $(date -Is)"

RAW=$VD_DATA_ROOT/recon_${HELD}_${STAGE}.tif
OUT=$SF/results/$EXP/denoised_${HELD}.tif
"$PY" -u "$SF/infer.py" --data_file "$RAW" --model_file "$CKPT" \
  --norm "$SF/results/$EXP/norm.npz" --output_file "$OUT" --batch_size 8

MP4=$ROOT/figs/roi_panels/sf_run12_yfloor_4400_${HELD}_compare.mp4
mkdir -p "$ROOT/figs/roi_panels"
"$PY" -u "$ROOT/jobs/make_denoise_compare_mp4.py" \
  --noisy "$RAW" --denoised "$OUT" --out "$MP4" --nframes 400 --fps 20 || true

ls -lh "$CKPT" "$OUT" "$MP4" 2>/dev/null || true
echo "[sf-yf12-4400] DONE exp=$EXP heldout=$HELD $(date -Is)"

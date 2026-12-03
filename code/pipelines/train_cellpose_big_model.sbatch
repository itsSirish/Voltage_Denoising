#!/bin/bash
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --error=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.err
#SBATCH --time=04:00:00
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64GB
#SBATCH --gres=gpu:1
#SBATCH --no-requeue
# EXACT epoch2 final-stage recipe (run12/hand_masks/big_B_august_ep2, job 15727025 opt dict), original code/dencell/train.py,
# warm-started from epoch2's parent (sf_run12_spatial_blind_tsf_pilot/model_best.pth). Only VD_ARM-specific knobs differ:
#   autobg : --event_roistack = Codex's 18 automatic background-corrected masks (ROI losses AND event sampler), acqs 1-16
#   acq17  : --acqs 00017 only (manual 19 ROIs, as epoch2); acq17_efXXX: same with --event_fraction $VD_EF (fewer repeats per event window)
set -euo pipefail
ROOT=/scratch/vsp7230/Voltage_Denoising; SF=$ROOT/code/dencell; PY=/scratch/vsp7230/miniconda3/envs/torch121/bin/python
ARM=${VD_ARM:?autobg|acq17}
EXP=sf_run12_lg_pen05_${ARM}
LOCKDIR=$ROOT/experiments/new_runs/cellpose_big_model
exec 9>$LOCKDIR/${ARM}.train.lock
flock -n 9 || { echo "DUPLICATE: another copy of $ARM holds the lock"; exit 0; }
scancel --name=$SLURM_JOB_NAME --state=PENDING --user=vsp7230 || true
echo "WINNER job=$SLURM_JOB_ID account=$SLURM_JOB_ACCOUNT node=$(hostname -s) arm=$ARM exp=$EXP start=$(date -Is)"
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader || true
export VD_DATA_ROOT=$ROOT/data/run12/recon PYTHONUNBUFFERED=1 MPLCONFIGDIR=$ROOT/.mplconfig_lb
MANUAL=$ROOT/data/run12/masks/hand_masks.tif
AUTO=$ROOT/data/run12/masks/cellpose_masks.tif
if [ "$ARM" = autobg ]; then ACQS=00001,00002,00003,00004,00005,00006,00007,00008,00009,00010,00011,00012,00013,00014,00015,00016; MASKS=$AUTO; CKPT=1500
elif [ "$ARM" = acq17auto ]; then ACQS=00017; MASKS=$AUTO; CKPT=0
elif [[ "$ARM" == acq17* ]]; then ACQS=00017; MASKS=$MANUAL; CKPT=0
else echo "bad arm"; exit 1; fi
if [ -n "${VD_STOP_AFTER:-}" ]; then
  "$PY" -u "$SF/train.py" \
    --arch v3 --backbone factorized --stage adaptive_yfloor --acqs "$ACQS" \
    --k 4 --epochs 10 --max_frames 0 --batch_size 8 --lr 1e-4 --amp --workers 8 \
    --patch 16 --dim 768 --depth_tf 12 --heads 12 \
    --center_mode spatial_blind --bs_radius 5 --laine_ch 48 \
    --event_roistack "$MASKS" --event_fraction ${VD_EF:-0.50} --event_threshold 5.0 --event_radius 2 \
    --spike_w 4.0 --l1_frac 0.85 \
    --roi_trace_w 2.0 --roi_amp_w 1.0 --roi_event_boost 12.0 \
    --spatial_pen 0.5 --center_mask_prob 0.15 --center_event_mask_boost 0.35 \
    --context_dropout 0.15 --variable_context --grad_clip 1.0 --patience 0 \
    --ckpt_every_steps $CKPT \
    --init_from "$ROOT/archive/models/superseded/run12_spatial_blind_tsf_pilot/model_best.pth" \
    --norm_from "$ROOT/archive/models/superseded/run12_spatial_blind_tsf_pilot/norm.npz" \
    --results_dir "$ROOT/models" --exp "$EXP" &
  TP=$!; CK=$ROOT/models/$EXP/model_${VD_STOP_AFTER}.pth
  until [ -s "$CK" ] && grep -q "\[ep ${VD_STOP_AFTER}\]" "$ROOT/logs/${SLURM_JOB_NAME}.${SLURM_JOB_ID}.out"; do
    kill -0 $TP 2>/dev/null || { echo "train exited early"; break; }; sleep 10; done
  sleep 20; kill $TP 2>/dev/null || true; wait $TP 2>/dev/null || true
  echo "STOPPED_AFTER_EPOCH ${VD_STOP_AFTER} $(date -Is)"
  "$PY" -u "$SF/infer.py" --data_file "$VD_DATA_ROOT/recon_00017_adaptive_yfloor.tif" \
    --model_file "$CK" --norm "$ROOT/models/$EXP/norm.npz" \
    --output_file "$LOCKDIR/${ARM}_ep${VD_STOP_AFTER}_denoised_00017.tif.partial.tif" --batch_size 8
  mv "$LOCKDIR/${ARM}_ep${VD_STOP_AFTER}_denoised_00017.tif.partial.tif" "$LOCKDIR/${ARM}_ep${VD_STOP_AFTER}_denoised_00017.tif"
  echo "INFER_DONE $(date -Is)"; exit 0
fi
"$PY" -u "$SF/train.py" \
  --arch v3 --backbone factorized --stage adaptive_yfloor --acqs "$ACQS" \
  --k 4 --epochs 10 --max_frames 0 --batch_size 8 --lr 1e-4 --amp --workers 8 \
  --patch 16 --dim 768 --depth_tf 12 --heads 12 \
  --center_mode spatial_blind --bs_radius 5 --laine_ch 48 \
  --event_roistack "$MASKS" --event_fraction ${VD_EF:-0.50} --event_threshold 5.0 --event_radius 2 \
  --spike_w 4.0 --l1_frac 0.85 \
  --roi_trace_w 2.0 --roi_amp_w 1.0 --roi_event_boost 12.0 \
  --spatial_pen 0.5 --center_mask_prob 0.15 --center_event_mask_boost 0.35 \
  --context_dropout 0.15 --variable_context --grad_clip 1.0 --patience 0 \
  --ckpt_every_steps $CKPT \
  --init_from "$ROOT/archive/models/superseded/run12_spatial_blind_tsf_pilot/model_best.pth" \
  --norm_from "$ROOT/archive/models/superseded/run12_spatial_blind_tsf_pilot/norm.npz" \
  --results_dir "$ROOT/models" --exp "$EXP"
echo "TRAIN_DONE $(date -Is)"
if [[ "$ARM" == acq17* ]]; then
  "$PY" -u "$SF/infer.py" --data_file "$VD_DATA_ROOT/recon_00017_adaptive_yfloor.tif" \
    --model_file "$ROOT/models/$EXP/model_9.pth" --norm "$ROOT/models/$EXP/norm.npz" \
    --output_file "$LOCKDIR/${ARM}_final_denoised_00017.tif" --batch_size 8
  echo "INFER_DONE $(date -Is)"
fi

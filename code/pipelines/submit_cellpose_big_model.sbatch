#!/bin/bash
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --error=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.err
#SBATCH --time=03:00:00
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64GB
#SBATCH --gres=gpu:1
#SBATCH --no-requeue
# FULLY PER-RECORDING, RANDOM INIT (zero-shot / internal learning), original code/dencell/train.py:
#  stage A = blind centre-frame TimeSformer (grandparent sf_run12_yfloor_4400 settings: blind, lr 2e-4, l1_frac 0.5, uniform, no masks)
#  stage B = epoch2 final-stage recipe on the same recording, init from stage A, THIS recording's automatic Cellpose masks,
#            50/50 draws, 10-epoch cosine, stopped after epoch 3 (= the acq17_only_ep3 setting); then inference on the same recording.
set -euo pipefail
ROOT=/scratch/vsp7230/Voltage_Denoising; SF=$ROOT/code/dencell; PY=/scratch/vsp7230/miniconda3/envs/torch121/bin/python
REC=${VD_REC:?run12|run11|run16}; EA=${VD_EPOCHS_A:-10}; STOP=${VD_STOP_AFTER:-3}
OUT=$ROOT/experiments/new_runs/cellpose_big_model; MASKS=$OUT/auto_masks/${REC}_00017_bgcorr_roistack.tif
case $REC in
  run12) DATA=$ROOT/data/run12/recon; STAGE=adaptive_yfloor ;;
  run11) DATA=$ROOT/data/run11/recon; STAGE=adaptive ;;
  run16) DATA=$ROOT/data/run16/recon; STAGE=adaptive_yfloor ;;
esac
exec 9>$OUT/pr_${REC}.lock; flock -n 9 || { echo DUPLICATE; exit 0; }
scancel --name=$SLURM_JOB_NAME --state=PENDING --user=vsp7230 || true
echo "WINNER job=$SLURM_JOB_ID $(hostname -s) rec=$REC stageA_epochs=$EA stop_after=$STOP $(date -Is)"; nvidia-smi --query-gpu=name --format=csv,noheader || true
export VD_DATA_ROOT=$DATA PYTHONUNBUFFERED=1 MPLCONFIGDIR=$ROOT/.mplconfig_lb
EXPA=sf_pr_${REC}_00017_blindA; EXPB=sf_pr_${REC}_00017_ep2B
LOG=$ROOT/logs/${SLURM_JOB_NAME}.${SLURM_JOB_ID}.out
if [ ! -s $ROOT/models/$EXPA/model_$((EA-1)).pth ]; then
"$PY" -u "$SF/train.py" --arch v3 --backbone factorized --stage "$STAGE" --acqs 00017 \
  --k 4 --epochs $EA --max_frames 0 --batch_size 8 --lr 2e-4 --amp --workers 8 \
  --patch 16 --dim 768 --depth_tf 12 --heads 12 --center_mode blind \
  --spike_w 0 --l1_frac 0.5 --grad_clip 1.0 --patience 0 \
  --results_dir "$ROOT/models" --exp "$EXPA"
fi
echo "STAGE_A_DONE $(date -Is)"
"$PY" -u "$SF/train.py" --arch v3 --backbone factorized --stage "$STAGE" --acqs 00017 \
  --k 4 --epochs 10 --max_frames 0 --batch_size 8 --lr 1e-4 --amp --workers 8 \
  --patch 16 --dim 768 --depth_tf 12 --heads 12 \
  --center_mode spatial_blind --bs_radius 5 --laine_ch 48 \
  --event_roistack "$MASKS" --event_fraction 0.50 --event_threshold 5.0 --event_radius 2 \
  --spike_w 4.0 --l1_frac 0.85 --roi_trace_w 2.0 --roi_amp_w 1.0 --roi_event_boost 12.0 \
  --spatial_pen 0.5 --center_mask_prob 0.15 --center_event_mask_boost 0.35 \
  --context_dropout 0.15 --variable_context --grad_clip 1.0 --patience 0 \
  --init_from "$ROOT/models/$EXPA/model_$((EA-1)).pth" --norm_from "$ROOT/models/$EXPA/norm.npz" \
  --results_dir "$ROOT/models" --exp "$EXPB" &
TP=$!; CK=$ROOT/models/$EXPB/model_${STOP}.pth
until [ -s "$CK" ] && grep -q "\[ep ${STOP}\]" "$LOG"; do kill -0 $TP 2>/dev/null || { echo "stage B exited early"; break; }; sleep 10; done
sleep 20; kill $TP 2>/dev/null || true; wait $TP 2>/dev/null || true
echo "STAGE_B_STOPPED_AFTER_EPOCH $STOP $(date -Is)"
"$PY" -u "$SF/infer.py" --data_file "$DATA/recon_00017_${STAGE}.tif" --model_file "$CK" --norm "$ROOT/models/$EXPB/norm.npz" \
  --output_file "$OUT/pr_${REC}_00017_denoised.tif.partial.tif" --batch_size 8
mv "$OUT/pr_${REC}_00017_denoised.tif.partial.tif" "$OUT/pr_${REC}_00017_denoised.tif"; echo "INFER_DONE $(date -Is)"

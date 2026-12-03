#!/bin/bash
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --error=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.err
#SBATCH --time=12:00:00
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=96GB
#SBATCH --gres=gpu:1
#SBATCH --no-requeue
# V1 rate series (330/440/608/880 Hz), per-recording shipped recipe = archive/experiments/4_cell_masks/2026-09-25_cellpose_auto_masks/scripts/ep2recipe_20260925/pr.sbatch:
#  stage A blind TimeSformer 10 epochs (random init) -> stage B two-branch from stage A, cell terms on the PROVIDED roistack,
#  50/50 event draws, 10-epoch cosine stopped after epoch 3, then full-movie inference. Input = *_adaptive_aligned.tif as given.
set -euo pipefail
ROOT=/scratch/vsp7230/Voltage_Denoising; SF=$ROOT/code/dencell; PY=/scratch/vsp7230/miniconda3/envs/torch121/bin/python
ACQ=${VD_ACQ:?}; RATE=${VD_RATE:?}; BS=${VD_BS:-8}; STOP=3
DATA=$ROOT/data/v1_rates/recon; MASKS=$ROOT/data/v1_rates/masks/hand_masks_${RATE}_${ACQ}.tif
OUT=$ROOT/experiments/new_runs/v1_rates; mkdir -p $OUT
exec 9>$OUT/pr_${ACQ}.lock; flock -n 9 || { echo DUPLICATE; exit 0; }
scancel --name=$SLURM_JOB_NAME --state=PENDING --user=vsp7230 || true
echo "WINNER job=$SLURM_JOB_ID $(hostname -s) acq=$ACQ rate=$RATE bs=$BS $(date -Is)"; nvidia-smi --query-gpu=name,memory.total --format=csv,noheader || true
export VD_DATA_ROOT=$DATA PYTHONUNBUFFERED=1 MPLCONFIGDIR=$ROOT/.mplconfig_lb PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
EXPA=sf_v1_${RATE}_${ACQ}_blindA; EXPB=sf_v1_${RATE}_${ACQ}_ep2B; LOG=$ROOT/logs/${SLURM_JOB_NAME}.${SLURM_JOB_ID}.out
if [ ! -s $ROOT/models/$EXPA/model_9.pth ]; then
"$PY" -u "$SF/train.py" --arch v3 --backbone factorized --stage adaptive --acqs $ACQ \
  --k 4 --epochs 10 --max_frames 0 --batch_size $BS --lr 2e-4 --amp --workers 8 \
  --patch 16 --dim 768 --depth_tf 12 --heads 12 --center_mode blind \
  --spike_w 0 --l1_frac 0.5 --grad_clip 1.0 --patience 0 --results_dir "$ROOT/models" --exp "$EXPA"
fi
echo "STAGE_A_DONE $(date -Is)"
"$PY" -u "$SF/train.py" --arch v3 --backbone factorized --stage adaptive --acqs $ACQ \
  --k 4 --epochs 10 --max_frames 0 --batch_size $BS --lr 1e-4 --amp --workers 8 \
  --patch 16 --dim 768 --depth_tf 12 --heads 12 --center_mode spatial_blind --bs_radius 5 --laine_ch 48 \
  --event_roistack "$MASKS" --event_fraction 0.50 --event_threshold 5.0 --event_radius 2 \
  --spike_w 4.0 --l1_frac 0.85 --roi_trace_w 2.0 --roi_amp_w 1.0 --roi_event_boost 12.0 \
  --spatial_pen 0.5 --center_mask_prob 0.15 --center_event_mask_boost 0.35 \
  --context_dropout 0.15 --variable_context --grad_clip 1.0 --patience 0 \
  --init_from "$ROOT/models/$EXPA/model_9.pth" --norm_from "$ROOT/models/$EXPA/norm.npz" \
  --results_dir "$ROOT/models" --exp "$EXPB" &
TP=$!; CK=$ROOT/models/$EXPB/model_${STOP}.pth
until [ -s "$CK" ] && grep -q "\[ep ${STOP}\]" "$LOG"; do kill -0 $TP 2>/dev/null || { echo "stage B exited early"; break; }; sleep 20; done
sleep 20; kill $TP 2>/dev/null || true; wait $TP 2>/dev/null || true; echo "STAGE_B_STOPPED_AFTER_EPOCH $STOP $(date -Is)"
for M in A B; do
  if [ $M = A ]; then CKP=$ROOT/models/$EXPA/model_9.pth; NZ=$ROOT/models/$EXPA/norm.npz; else CKP=$CK; NZ=$ROOT/models/$EXPB/norm.npz; fi
  D=$OUT/${RATE}_${ACQ}_stage${M}_denoised.tif; [ -s $D ] && continue
  "$PY" -u "$SF/infer.py" --data_file "$DATA/recon_${ACQ}_adaptive.tif" --model_file "$CKP" --norm "$NZ" --output_file "$D.partial.tif" --batch_size 8 && mv "$D.partial.tif" "$D"
  echo "INFER_DONE stage$M $(date -Is)"
done
echo ALL_DONE $(date -Is)

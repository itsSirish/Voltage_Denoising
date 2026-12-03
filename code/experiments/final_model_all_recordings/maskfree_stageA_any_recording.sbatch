#!/bin/bash
#SBATCH --job-name=vd_mf_any
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64GB
#SBATCH --gres=gpu:1
#SBATCH --no-requeue
# FULLY MASK-FREE pipeline on dataset $DS (datasets.sh). Footprints from nmf_any.sbatch; masks only for evaluation.
#  MODE perrec (V1 single recordings): A = existing per-recording blind transformer (no masks) -> A2 (pixel loss, footprint-chosen spike windows,
#                3 ep, all frames) -> B (ep2 recipe on footprints, stop after epoch 3 = the V1 setting) -> infer the same recording.
#  MODE tiny16 (Run11/14/16): A = tiny blind transformer trained here on acqs 1-16 (6 ep, no masks) -> A2 (1600 frames/acq, 3 ep) -> B (stop model_2) -> infer acq 17.
#  VD_FS=1 adds --flicker_w 1 --stripe_w 1 to B (the 880 Hz fix).
set -euo pipefail
source /scratch/vsp7230/Voltage_Denoising/code/experiments/final_model_all_recordings/maskfree_datasets.sh
SF=$R/code/dencell; PY=/scratch/vsp7230/miniconda3/envs/torch121/bin/python; FS=${VD_FS:-0}
NAME=maskfree_${DS}_cell; if [ "$FS" = 1 ]; then NAME=${NAME}_fs; fi; OUT=$R/experiments/new_runs/footprints_nmf/runs/$NAME; mkdir -p $OUT
[ -f $OUT/denoised_${TEST}.tif ] && { echo ALREADY_DONE; exit 0; }
[ -f $FD/footprints_roistack.tif ] || { echo "no footprints yet in $FD"; exit 1; }
exec 9>$OUT/run.lock; flock -n 9 || { echo DUPLICATE; exit 0; }
export VD_DATA_ROOT=$DATA PYTHONUNBUFFERED=1 MPLCONFIGDIR=$R/.mplconfig_lb PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
FPM=$FD/footprints_roistack.tif; FPW=$FD/footprints_weights.tif; LOG=$R/logs/${SLURM_JOB_NAME}.${SLURM_JOB_ID}.out
if [ $MODE = perrec ]; then ARCHS="--dim 768 --depth_tf 12 --heads 12"; A2F=0; STOP=3; else ARCHS="--dim 96 --depth_tf 2 --heads 4"; A2F=1600; STOP=2; fi
ARCH="--arch v3 --backbone factorized --stage $STAGE --acqs $ACQS --k 4 --batch_size 8 --amp --workers 8 --patch 16 $ARCHS --grad_clip 1.0 --patience 0 --results_dir $R/models"
EA=sf_${DS}_maskfree_tiny_A_20261030; EA2=sf_${NAME}_A2_20261030; EB=sf_${NAME}_B_20261030
echo "START job=$SLURM_JOB_ID $(hostname -s) ds=$DS mode=$MODE fs=$FS $(date -Is)"
if [ $MODE = perrec ]; then INIT=$INITA/model_9.pth; NORM=$INITA/norm.npz; else
  [ -s $R/models/$EA/model_5.pth ] || "$PY" -u $SF/train.py $ARCH --epochs 6 --max_frames 0 --lr 2e-4 --center_mode blind --spike_w 0 --l1_frac 0.5 --exp $EA
  INIT=$R/models/$EA/model_5.pth; NORM=$R/models/$EA/norm.npz; echo "A_DONE $(date -Is)"; fi
[ -s $R/models/$EA2/model_2.pth ] || "$PY" -u $SF/train.py $ARCH --epochs 3 --max_frames $A2F --lr 5e-5 --center_mode spatial_blind --bs_radius 2 --laine_ch 48 \
  --event_roistack $FPM --event_fraction 0.5 --event_threshold 5.0 --spike_w 0 --l1_frac 0.85 --roi_trace_w 0 --roi_amp_w 0 --spatial_pen 0 \
  --center_mask_prob 0 --center_event_mask_boost 0 --context_dropout 0 --init_from $INIT --norm_from $NORM --exp $EA2
echo "A2_DONE $(date -Is)"
EXTRA=""; if [ "$FS" = 1 ]; then EXTRA="--flicker_w 1.0 --stripe_w 1.0"; fi
"$PY" -u $SF/train.py $ARCH --epochs 10 --max_frames 0 --lr 1e-4 --center_mode spatial_blind --bs_radius 5 --laine_ch 48 \
  --event_roistack $FPM --event_fraction 0.50 --event_threshold 5.0 --event_radius 2 \
  --spike_w 4.0 --l1_frac 0.85 --roi_trace_w 2.0 --roi_amp_w 1.0 --roi_weightstack $FPW --roi_event_boost 12.0 \
  --spatial_pen 0.5 --center_mask_prob 0.15 --center_event_mask_boost 0.35 --context_dropout 0.15 --variable_context $EXTRA \
  --init_from $R/models/$EA2/model_2.pth --norm_from $NORM --exp $EB &
TP=$!; CK=$R/models/$EB/model_${STOP}.pth
until [ -s "$CK" ] && grep -q "\[ep ${STOP}\]" "$LOG"; do kill -0 $TP 2>/dev/null || { echo "train exited early"; break; }; sleep 30; done
sleep 20; kill $TP 2>/dev/null || true; wait $TP 2>/dev/null || true; echo "B_STOPPED $(date -Is)"
REF=$DATA/$(echo "$PAT" | sed "s/{acq}/$TEST/"); D=$OUT/denoised_${TEST}.tif
"$PY" -u $SF/infer.py --data_file $REF --model_file $CK --norm $R/models/$EB/norm.npz --output_file $D.partial.tif --batch_size 8 && mv $D.partial.tif $D
M="$NAME=$D"; for b in $BASE; do [ -f "${b#*=}" ] && M="$M $b"; done
"$PY" -u $R/code/eval/score_one_ruler.py $M --ref $REF --roistack $ROIS --out $OUT/oneruler.json || echo "ruler failed"
echo ALL_DONE $(date -Is)

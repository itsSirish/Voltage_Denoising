#!/bin/bash
#SBATCH --job-name=vd_d880
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --time=06:00:00
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64GB
#SBATCH --gres=gpu:1
#SBATCH --no-requeue
# 880 Hz V1 recording (acq 00003, per-recording: trained and denoised on the same recording, as every earlier 880 run), FULLY mask-free.
# Identical to code/experiments/final_model_all_recordings/maskfree_stageA_any_recording.sbatch DS=v1_880 (big model from the existing blind stage A v1_880hz/stage_A/big_A_20261028 model_9
# -> A2 pixel loss 3 ep -> B ep2 recipe on footprints, stop after epoch 3) except: footprints dir VD_FP and --event_repeat VD_ER.
#   VD_NAME  output name (experiments/new_runs/v1_880_dendrites/runs/$VD_NAME)
#   VD_FP    footprint dir (footprints_roistack.tif + footprints_weights.tif)
#   VD_ER    event_repeat for B (0 = off)
set -euo pipefail
DS=v1_880; source /scratch/vsp7230/Voltage_Denoising/code/experiments/final_model_all_recordings/maskfree_datasets.sh
SF=$R/code/dencell; PY=/scratch/vsp7230/miniconda3/envs/torch121/bin/python
NAME=${VD_NAME:?}; FPD=${VD_FP:?}; ER=${VD_ER:-0}
OUT=$R/experiments/new_runs/v1_880_dendrites/runs/$NAME; mkdir -p $OUT
[ -f $OUT/oneruler.json ] && { echo ALREADY_DONE; exit 0; }
[ -f $FPD/footprints_roistack.tif ] || { echo "no footprints in $FPD"; exit 1; }
exec 9>$OUT/run.lock; flock -n 9 || { echo DUPLICATE; exit 0; }
export VD_DATA_ROOT=$DATA PYTHONUNBUFFERED=1 MPLCONFIGDIR=$R/.mplconfig_lb PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
FPM=$FPD/footprints_roistack.tif; FPW=$FPD/footprints_weights.tif; LOG=$R/logs/${SLURM_JOB_NAME}.${SLURM_JOB_ID}.out
ARCH="--arch v3 --backbone factorized --stage $STAGE --acqs $ACQS --k 4 --batch_size 8 --amp --workers 8 --patch 16 --dim 768 --depth_tf 12 --heads 12 --grad_clip 1.0 --patience 0 --results_dir $R/models"
EA2=sf_v1_880_d880_${NAME}_A2_20261102; EB=sf_v1_880_d880_${NAME}_B_20261102; INIT=$INITA/model_9.pth; NORM=$INITA/norm.npz; STOP=3
echo "START job=$SLURM_JOB_ID $(hostname -s) $(nvidia-smi --query-gpu=name --format=csv,noheader | head -1) name=$NAME fp=$FPD er=$ER $(date -Is)"
[ -s $R/models/$EA2/model_2.pth ] || "$PY" -u $SF/train.py $ARCH --epochs 3 --max_frames 0 --lr 5e-5 --center_mode spatial_blind --bs_radius 2 --laine_ch 48 \
  --event_roistack $FPM --event_fraction 0.5 --event_threshold 5.0 --spike_w 0 --l1_frac 0.85 --roi_trace_w 0 --roi_amp_w 0 --spatial_pen 0 \
  --center_mask_prob 0 --center_event_mask_boost 0 --context_dropout 0 --init_from $INIT --norm_from $NORM --exp $EA2
echo "A2_DONE $(date -Is)"
BX=""; if [ "$ER" -gt 0 ]; then BX="--event_repeat $ER"; fi
N0=$(grep -c "\[ep ${STOP}\]" "$LOG" || true)
"$PY" -u $SF/train.py $ARCH --epochs 10 --max_frames 0 --lr 1e-4 --center_mode spatial_blind --bs_radius 5 --laine_ch 48 \
  --event_roistack $FPM --event_fraction 0.50 --event_threshold 5.0 --event_radius 2 \
  --spike_w 4.0 --l1_frac 0.85 --roi_trace_w 2.0 --roi_amp_w 1.0 --roi_weightstack $FPW --roi_event_boost 12.0 \
  --spatial_pen 0.5 --center_mask_prob 0.15 --center_event_mask_boost 0.35 --context_dropout 0.15 --variable_context $BX \
  --init_from $R/models/$EA2/model_2.pth --norm_from $NORM --exp $EB &
TP=$!; CK=$R/models/$EB/model_${STOP}.pth
until [ -s "$CK" ] && [ "$(grep -c "\[ep ${STOP}\]" "$LOG" || true)" -gt "$N0" ]; do kill -0 $TP 2>/dev/null || { echo "train exited early"; break; }; sleep 30; done
sleep 20; kill $TP 2>/dev/null || true; wait $TP 2>/dev/null || true; echo "B_STOPPED $(date -Is)"
[ -s "$CK" ] || { echo "no B checkpoint"; exit 1; }
REF=$DATA/$(echo "$PAT" | sed "s/{acq}/$TEST/"); D=$OUT/denoised_${TEST}.tif
"$PY" -u $SF/infer.py --data_file $REF --model_file $CK --norm $R/models/$EB/norm.npz --output_file $D.partial.tif --batch_size 8 && mv $D.partial.tif $D
M="$NAME=$D maskfree_blob=$R/experiments/new_runs/footprints_nmf/runs/maskfree_v1_880_cell/denoised_${TEST}.tif"
for b in $BASE; do [ -f "${b#*=}" ] && M="$M $b"; done
"$PY" -u $R/code/eval/score_one_ruler.py $M --ref $REF --roistack $ROIS --out $OUT/oneruler.json || echo "ruler failed"
echo ALL_DONE $(date -Is)

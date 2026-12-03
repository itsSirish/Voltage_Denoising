#!/bin/bash
#SBATCH --job-name=vd_abl
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --time=16:00:00
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64GB
#SBATCH --gres=gpu:1
#SBATCH --no-requeue
# 2026-11-01 ablations, all on the TINY model (dim 96, depth 2, heads 4; 7.7M params), Run12 acqs 1-16, held-out acq 17.
# Same three steps as smallT.sbatch / mf_tiny_var.sbatch:
#   A  : blind temporal transformer, no masks, 6 epochs           (reused if VD_A already has model_5.pth)
#   A2 : + blind-spot CNN, pixel loss only, bs 2, 3 ep x 1600 fr  (sampler from VD_MASK)
#   B  : ep2 recipe (cell terms + sampler from VD_MASK), stop at model_2
# env:
#   VD_NAME   run name (outputs archive/experiments/3_ablations/2026-11-01_tiny_pipeline_ablations/outputs/runs/$VD_NAME)
#   VD_A      stage-A exp name under models (default run12/stage_A/tiny_A_20261030 = symmetric, patch 16)
#   VD_PATCH  transformer patch size (default 16)        -- must match VD_A
#   VD_CAUSAL 1 = past-only window t-8..t-1 (--causal)   -- must match VD_A
#   VD_MASK   hand:<comma ROI list> | none | fp:<footprint roistack>:<footprint weights>
#   VD_ER     event_repeat for B (default 0 = 50% spike-window draws)
#   VD_ONLY_A 1 = train stage A only and exit
#   VD_BS     stage-B blind-spot radius (default 5 = 9x9 hole; r hides a (2r-1)^2 square)   [added 2026-11-04]
#   VD_A2     reuse this existing A2 exp name instead of training a new one            [added 2026-11-04]
#   VD_BX     extra flags appended to stage B only (e.g. "--split_cell_terms 0.5")    [added 2026-11-11]
set -euo pipefail
R=/scratch/vsp7230/Voltage_Denoising; SF=$R/code/dencell; PY=/scratch/vsp7230/miniconda3/envs/torch121/bin/python
NAME=${VD_NAME:?}; EA=${VD_A:-run12/stage_A/tiny_A_20261030}; PATCH=${VD_PATCH:-16}; CAUSAL=${VD_CAUSAL:-0}
MASK=${VD_MASK:-none}; ER=${VD_ER:-0}; ONLY_A=${VD_ONLY_A:-0}; BS=${VD_BS:-5}
DATA=$R/data/run12/recon; HAND=$R/data/run12/masks/hand_masks.tif
OUT=$R/experiments/new_runs/$NAME; mkdir -p $OUT
[ -f $OUT/oneruler.json ] && { echo ALREADY_DONE; exit 0; }
exec 9>$OUT/run.lock; flock -n 9 || { echo DUPLICATE; exit 0; }
export VD_DATA_ROOT=$DATA PYTHONUNBUFFERED=1 MPLCONFIGDIR=$R/.mplconfig_lb
ACQS=00001,00002,00003,00004,00005,00006,00007,00008,00009,00010,00011,00012,00013,00014,00015,00016
CF="${VD_ARCHX:-}"; if [ "$CAUSAL" = 1 ]; then CF="$CF --causal"; fi   # VD_ARCHX [2026-12-02]: extra model flags for every stage, e.g. "--laine_k1 5"
ARCH="--arch v3 --backbone ${VD_BACKBONE:-factorized} --stage adaptive_yfloor --acqs $ACQS --k ${VD_K:-4} --batch_size 8 --amp --workers 8 --patch $PATCH --dim 96 --depth_tf 2 --heads 4 --grad_clip 1.0 --patience 0 --results_dir $R/models $CF"
# Mask source -> sampler / cell-term flags for A2 and B.
case $MASK in
  none)   A2M="--event_fraction 0"
          BM="--event_fraction 0 --roi_trace_w 0 --roi_amp_w 0";;
  hand:*) SUB=${MASK#hand:}
          A2M="--event_roistack $HAND --roi_subset $SUB --event_fraction 0.5 --event_threshold 5.0"
          BM="--event_roistack $HAND --roi_subset $SUB --event_fraction 0.50 --event_threshold 5.0 --event_radius 2 --roi_trace_w 2.0 --roi_amp_w 1.0 --roi_event_boost 12.0";;
  fp:*)   FPM=$(echo $MASK | cut -d: -f2); FPW=$(echo $MASK | cut -d: -f3)
          A2M="--event_roistack $FPM --event_fraction 0.5 --event_threshold 5.0"
          BM="--event_roistack $FPM --event_fraction 0.50 --event_threshold 5.0 --event_radius 2 --roi_trace_w 2.0 --roi_amp_w 1.0 --roi_weightstack $FPW --roi_event_boost 12.0";;
  *) echo "bad VD_MASK=$MASK"; exit 1;;
esac
if [ "$ER" -gt 0 ]; then BM="$BM --event_repeat $ER"; fi
BM="$BM ${VD_BX:-}"
EA2=${VD_A2:-run12/new_runs/${NAME}_A2}; EB=run12/new_runs/${NAME}_B;   # [2026-12-02] models regrouped: new runs land in models/run12/new_runs/
 LOG=$R/logs/${SLURM_JOB_NAME}.${SLURM_JOB_ID}.out
echo "START job=$SLURM_JOB_ID $(hostname -s) $(nvidia-smi --query-gpu=name --format=csv,noheader | head -1) name=$NAME A=$EA patch=$PATCH causal=$CAUSAL mask=$MASK er=$ER bs=$BS A2=$EA2 $(date -Is)"
# ---- A (shared between runs; a second job waits on the lock, then finds model_5 and skips) ----
mkdir -p $R/models/$EA
( flock -x 8
  [ -s $R/models/$EA/model_5.pth ] || "$PY" -u $SF/train.py $ARCH --epochs 6 --max_frames 0 --lr 2e-4 --center_mode blind --spike_w 0 --l1_frac 0.5 --exp $EA
) 8>$R/models/$EA/stageA.lock
[ -s $R/models/$EA/model_5.pth ] || { echo "stage A missing"; exit 1; }
echo "A_DONE $(date -Is)"
if [ "$ONLY_A" = 1 ]; then rm -f $OUT/run.lock; rmdir $OUT 2>/dev/null || true; echo ONLY_A_DONE; exit 0; fi
# ---- A2 ----
[ -s $R/models/$EA2/model_2.pth ] || "$PY" -u $SF/train.py $ARCH --epochs 3 --max_frames 1600 --lr 5e-5 --center_mode spatial_blind --bs_radius 2 --laine_ch 48 \
  $A2M --spike_w 0 --l1_frac 0.85 --roi_trace_w 0 --roi_amp_w 0 --spatial_pen 0 \
  --center_mask_prob 0 --center_event_mask_boost 0 --context_dropout 0 \
  --init_from $R/models/$EA/model_5.pth --norm_from $R/models/$EA/norm.npz --exp $EA2
echo "A2_DONE $(date -Is)"
# ---- B (stop after epoch 2 = ep2's checkpoint). A/A2 also print "[ep 2]" into this log, so count B's own. ----
STOP=${VD_BSTOP:-2}; N0=$(grep -c "\[ep ${STOP}\]" "$LOG" || true)
"$PY" -u $SF/train.py $ARCH --epochs 10 --max_frames 0 --lr 1e-4 --center_mode spatial_blind --bs_radius $BS --laine_ch 48 \
  $BM --spike_w 4.0 --l1_frac 0.85 --spatial_pen 0.5 --center_mask_prob 0.15 --center_event_mask_boost 0.35 --context_dropout 0.15 --variable_context \
  --init_from $R/models/$EA2/model_2.pth --norm_from $R/models/$EA/norm.npz --exp $EB &
TP=$!; CK=$R/models/$EB/model_${STOP}.pth
until [ -s "$CK" ] && [ "$(grep -c "\[ep ${STOP}\]" "$LOG" || true)" -gt "$N0" ]; do kill -0 $TP 2>/dev/null || { echo "train exited early"; break; }; sleep 30; done
sleep 20; kill $TP 2>/dev/null || true; wait $TP 2>/dev/null || true; echo "B_STOPPED $(date -Is)"
[ -s "$CK" ] || { echo "no B checkpoint"; exit 1; }
for e in ${VD_BEVAL:-}; do [ "$e" = "$STOP" ] && continue; DE=$OUT/denoised_00017_ep${e}.tif
  [ -s $DE ] || "$PY" -u $SF/infer.py --data_file $DATA/recon_00017_adaptive_yfloor.tif --model_file $R/models/$EB/model_${e}.pth --norm $R/models/$EB/norm.npz --output_file $DE.partial.tif --batch_size 8 && mv $DE.partial.tif $DE
  "$PY" -u $R/code/eval/score_one_ruler.py "${NAME}_ep${e}=$DE" --ref $DATA/recon_00017_adaptive_yfloor.tif --roistack $HAND --events_from $R/data/reference_events/oneruler_00017.json --out $OUT/oneruler_ep${e}.json || true; done
D=$OUT/denoised_00017_ep${STOP}.tif
"$PY" -u $SF/infer.py --data_file $DATA/recon_00017_adaptive_yfloor.tif --model_file $CK --norm $R/models/$EB/norm.npz --output_file $D.partial.tif --batch_size 8 && mv $D.partial.tif $D
"$PY" $R/code/eval/rim2.py $OUT/rim2.json "$NAME=$D"
"$PY" -u $R/code/eval/score_one_ruler.py "$NAME=$D" --ref $DATA/recon_00017_adaptive_yfloor.tif --roistack $HAND \
  --events_from $R/data/reference_events/oneruler_00017.json --out $OUT/oneruler.json
echo ALL_DONE $(date -Is)

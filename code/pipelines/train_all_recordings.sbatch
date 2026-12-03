#!/bin/bash
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --time=20:00:00
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64GB
#SBATCH --gres=gpu:1
#SBATCH --no-requeue
# 2026-11-23 BEST model on dataset $DS, full training:
#   footprints = co-firing merge + split NMF footprints (cofire_any.py), sampler 4x extra (event_repeat 4)
#   A (existing blind transformer) -> A2 (+CNN, pixel loss, 3 epochs on ALL frames) -> B (cell terms on the footprints, all 10 epochs)
#   checkpoints of B scored at EVAL epochs (one-ruler with hand ROIs + flash spread); VAR=halo adds --halo_pen $HALO (anti-flash ring).
# Disk (scratch ~99.6% full): B trains into node-local $TMPDIR; denoised movies are scored there and NOT kept; only metrics and the
# EVAL checkpoints (+norm) are copied to models/<EB>. Movies can be re-made from the checkpoints later.
set -euo pipefail
source /scratch/vsp7230/Voltage_Denoising/code/pipelines/recordings.sh
SF=$R/code/dencell; PY=/scratch/vsp7230/miniconda3/envs/torch121/bin/python; VAR=${VAR:-best}; HALO=${HALO:-0}
NAME=${VAR}_${DS}; OUT=$O/runs/$NAME; mkdir -p $OUT
[ -f $OUT/summary.json ] && { echo ALREADY_DONE; exit 0; }
FPSUF=""; case $DS in v1_*) FPSUF=_$DS;; esac
[ -f $FPC/nmf_cofiring_footprints$FPSUF.tif ] || { echo "no footprints in $FPC"; exit 1; }
exec 9>$OUT/run.lock; flock -n 9 || { echo DUPLICATE; exit 0; }
scancel --name=$SLURM_JOB_NAME --state=PENDING --user=vsp7230 || true
export VD_DATA_ROOT=$DATA PYTHONUNBUFFERED=1 MPLCONFIGDIR=$R/.mplconfig_lb PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
FPM=$FPC/nmf_cofiring_footprints$FPSUF.tif; FPW=$FPC/nmf_cofiring_weights$FPSUF.tif; TMP=${TMPDIR:-/tmp}/vd_best_$SLURM_JOB_ID; mkdir -p $TMP/results
if [ $MODE = perrec ]; then ARCHS="--dim 768 --depth_tf 12 --heads 12"; STOP=3; EVAL="3 5 9"; else ARCHS="--dim 96 --depth_tf 2 --heads 4"; STOP=2; EVAL="2 5 9"; fi
ARCH0="--arch v3 --backbone factorized --stage $STAGE --acqs $ACQS --k 4 --batch_size $BSZ --amp --workers 8 --patch 16 $ARCHS --grad_clip 1.0 --patience 0"
echo "START job=$SLURM_JOB_ID $(hostname -s) $(nvidia-smi --query-gpu=name --format=csv,noheader | head -1) ds=$DS var=$VAR halo=$HALO mode=$MODE fp=$FPC $(date -Is)"
if [ $MODE = perrec ]; then INIT=$INITA/model_9.pth; NORM=$INITA/norm.npz; else
  [ -s $R/models/$EA/model_5.pth ] || "$PY" -u $SF/train.py $ARCH0 --results_dir $R/models --epochs 6 --max_frames 0 --lr 2e-4 --center_mode blind --spike_w 0 --l1_frac 0.5 --exp $EA
  INIT=$R/models/$EA/model_5.pth; NORM=$R/models/$EA/norm.npz; fi
case $DS in v1_*) DSD=${DS}hz; SZ=big;; *) DSD=$DS; SZ=tiny;; esac   # [2026-12-02] models/<dataset>/nmf_masks/<size>_<stage>_<date>
EA2=$DSD/nmf_masks/${SZ}_A2_20261123; mkdir -p $R/models/$EA2; exec 7>$R/models/$EA2/a2.lock; flock 7
[ -s $R/models/$EA2/model_2.pth ] || "$PY" -u $SF/train.py $ARCH0 --results_dir $R/models --epochs 3 --max_frames 0 --lr 5e-5 --center_mode spatial_blind --bs_radius 2 --laine_ch 48 \
  --event_roistack $FPM --event_fraction 0.5 --event_threshold 5.0 --spike_w 0 --l1_frac 0.85 --roi_trace_w 0 --roi_amp_w 0 --spatial_pen 0 \
  --center_mask_prob 0 --center_event_mask_boost 0 --context_dropout 0 --init_from $INIT --norm_from $NORM --exp $EA2
flock -u 7; echo "A2_DONE $(date -Is)"
HX=""; [ "$HALO" != 0 ] && HX="--halo_pen $HALO"
EB=$DSD/nmf_masks/${SZ}_B$([ "$VAR" = best ] || echo _$VAR)_20261123
"$PY" -u $SF/train.py $ARCH0 --results_dir $TMP/results --epochs 10 --max_frames 0 --lr 1e-4 --center_mode spatial_blind --bs_radius 5 --laine_ch 48 \
  --event_roistack $FPM --event_fraction 0.50 --event_threshold 5.0 --event_radius 2 --spike_w 4.0 --l1_frac 0.85 \
  --roi_trace_w 2.0 --roi_amp_w 1.0 --roi_weightstack $FPW --roi_event_boost 12.0 --event_repeat 4 $HX \
  --spatial_pen 0.5 --center_mask_prob 0.15 --center_event_mask_boost 0.35 --context_dropout 0.15 --variable_context \
  --init_from $R/models/$EA2/model_2.pth --norm_from $NORM --exp $EB
echo "B_DONE $(date -Is)"
REF=$DATA/$(echo "$PAT" | sed "s/{acq}/$TEST/"); mkdir -p $R/models/$EB; cp $TMP/results/$EB/norm.npz $R/models/$EB/
case $DS in run12) CUR=$R/experiments/new_runs/dend_merged_rep4/denoised_00017_ep2.tif; HM=$R/experiments/hand_vs_nmf_vs_no_masks/denoised_run12_acq17_hand_masks.tif;;
  v1_880) CUR=$R/archive/experiments/1_final_model/2026-11-02_880hz_dendrites/outputs/runs/dend_merged_rep4/denoised_00003.tif; HM=$R/archive/experiments/1_final_model/2026-10-28_v1_frame_rates/outputs/880Hz_00003_stageB_denoised.tif;;
  v1_*) CUR=$R/archive/experiments/1_final_model/2026-11-11_nmf_recipe_all_data/outputs/runs/cur_${DS}/denoised_${TEST}.tif; HM=$R/archive/experiments/1_final_model/2026-10-28_v1_frame_rates/outputs/${DS#v1_}Hz_${TEST}_stageB_denoised.tif;;
  *) CUR=$R/archive/experiments/1_final_model/2026-11-11_nmf_recipe_all_data/outputs/runs/cur_${DS}/denoised_${TEST}.tif; HM=/nonexistent;; esac
CMP=""; [ -f $CUR ] && CMP="$CMP old_merged_footprints=$CUR"; [ -f $HM ] && CMP="$CMP hand_masks=$HM"
for e in $EVAL; do
  CK=$TMP/results/$EB/model_${e}.pth; [ -s $CK ] || { echo "missing $CK"; continue; }
  cp $CK $R/models/$EB/; D=$TMP/den_ep${e}.tif
  "$PY" -u $SF/infer.py --data_file $REF --model_file $CK --norm $R/models/$EB/norm.npz --output_file $D --batch_size 8
  "$PY" -u $R/code/eval/score_one_ruler.py "${NAME}_ep${e}=$D" $CMP --ref $REF --roistack $ROIS --out $OUT/oneruler_ep${e}.json || echo "ruler failed ep$e"
  "$PY" -u $R/archive/experiments/1_final_model/2026-11-23_best_model_all_data/scripts/flash_any.py $OUT/flash_ep${e}.json $REF $ROIS $OUT/oneruler_ep${e}.json "${NAME}_ep${e}=$D" $CMP || echo "flash failed ep$e"
  rm -f $D; done
"$PY" - <<PYEOF
import json, os
O = "$OUT"; S = {}
for e in "$EVAL".split():
    try:
        rows = {r['name']: r for r in json.load(open(f"{O}/oneruler_ep{e}.json"))['rows']}; fl = json.load(open(f"{O}/flash_ep{e}.json"))
        S[f"ep{e}"] = {n: dict(amp=r.get('amp'), bg_sigma=r.get('bg_sigma'), n_events=r.get('n_events'), spread=fl.get(n, {}).get('spread_mean')) for n, r in rows.items()}
    except Exception as ex: S[f"ep{e}"] = f"missing: {ex}"
S['stop_epoch_primary'] = int("$STOP"); S['var'] = "$VAR"; S['halo'] = float("$HALO"); S['footprints'] = "$FPC"
json.dump(S, open(f"{O}/summary.json", "w"), indent=1); print(json.dumps(S, indent=1))
PYEOF
echo "ALL_DONE $(date -Is)"

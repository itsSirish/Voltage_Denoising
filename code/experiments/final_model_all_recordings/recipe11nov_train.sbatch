#!/bin/bash
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --time=12:00:00
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64GB
#SBATCH --gres=gpu:1
#SBATCH --no-requeue
# Current two-branch recipe on dataset $DS with its merged dendrite footprints (recipe11nov_datasets.sh). Same steps and flags as
# code/experiments/final_model_all_recordings/maskfree_stageA_any_recording.sbatch (A reuse -> A2 bs2 pixel loss 3 ep -> B ep2 recipe, stop model_2 tiny / model_3 per-recording)
# plus --event_repeat 4 and the merged dendrite footprints (= Run12 / 880 dend_merged_rep4). Twins on several accounts: flock + done guard,
# the winner cancels its pending twins (same job name).
set -euo pipefail
source /scratch/vsp7230/Voltage_Denoising/code/experiments/final_model_all_recordings/recipe11nov_datasets.sh
SF=$R/code/dencell; PY=/scratch/vsp7230/miniconda3/envs/torch121/bin/python; ER=4
# VAR (2026-11-12 ablations, one change each vs cur; all but blob reuse cur's A2 so only stage B differs):
#   cur (default) | rep2 = cur again | er0 = event_repeat 0 | nocell = no cell trace/amp terms (footprint sampler kept)
#   blob = cell-filtered NMF footprints without dendrite redraw or merge (own A2)
VAR=${VAR:-cur}; NAME=${VAR}_${DS}; OUT=$O/runs/$NAME; mkdir -p $OUT
CELLW="--roi_trace_w 2.0 --roi_amp_w 1.0 --roi_weightstack FPW_PLACEHOLDER --roi_event_boost 12.0"
case $VAR in cur|rep2|nocell) ;; er0) ER=0;; blob) MERGED=$CELLD;; hand) ;; hand_er0) ER=0;; *) echo "bad VAR=$VAR"; exit 1;; esac
[ -f $OUT/oneruler.json ] && { echo ALREADY_DONE; exit 0; }
[ -f $MERGED/footprints_roistack.tif ] || { echo "no footprints in $MERGED"; exit 1; }
exec 9>$OUT/run.lock; flock -n 9 || { echo DUPLICATE; exit 0; }
scancel --name=$SLURM_JOB_NAME --state=PENDING --user=vsp7230 || true
export VD_DATA_ROOT=$DATA PYTHONUNBUFFERED=1 MPLCONFIGDIR=$R/.mplconfig_lb PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
FPM=$MERGED/footprints_roistack.tif; FPW=$MERGED/footprints_weights.tif; LOG=$R/logs/${SLURM_JOB_NAME}.${SLURM_JOB_ID}.out
# [2026-11-13] VAR=hand|hand_er0: identical recipe but the HAND roistack drives the sampler and the (uniform) cell terms; own A2 shared by both
case $VAR in hand|hand_er0) FPM=$ROIS;; esac
if [ $MODE = perrec ]; then ARCHS="--dim 768 --depth_tf 12 --heads 12"; A2F=0; STOP=3; else ARCHS="--dim 96 --depth_tf 2 --heads 4"; A2F=1600; STOP=2; fi
ARCH="--arch v3 --backbone factorized --stage $STAGE --acqs $ACQS --k 4 --batch_size $BSZ --amp --workers 8 --patch 16 $ARCHS --grad_clip 1.0 --patience 0 --results_dir $R/models"
EA2=sf_all_cur_${DS}_A2_20261111; [ -n "$A2CUR" ] && EA2=$A2CUR; [ $VAR = blob ] && EA2=sf_all_blob_${DS}_A2_20261112; case $VAR in hand|hand_er0) EA2=sf_all_hand_${DS}_A2_20261113;; esac
EB=sf_all_${NAME}_B_20261111; [ $VAR != cur ] && EB=sf_all_${NAME}_B_20261112
CELLW=${CELLW/FPW_PLACEHOLDER/$FPW}; [ $VAR = nocell ] && CELLW="--roi_trace_w 0 --roi_amp_w 0"; case $VAR in hand|hand_er0) CELLW="--roi_trace_w 2.0 --roi_amp_w 1.0 --roi_event_boost 12.0";; esac
ERF=""; [ "$ER" -gt 0 ] && ERF="--event_repeat $ER"
echo "VAR=$VAR EA2=$EA2 EB=$EB CELLW=$CELLW ERF=$ERF"; echo "START job=$SLURM_JOB_ID $(hostname -s) $(nvidia-smi --query-gpu=name --format=csv,noheader | head -1) ds=$DS mode=$MODE fp=$MERGED n_fp=$($PY -c "import tifffile;print(len(tifffile.imread('$FPM')))") $(date -Is)"
if [ $MODE = perrec ]; then INIT=$INITA/model_9.pth; NORM=$INITA/norm.npz; else
  [ -s $R/models/$EA/model_5.pth ] || "$PY" -u $SF/train.py $ARCH --epochs 6 --max_frames 0 --lr 2e-4 --center_mode blind --spike_w 0 --l1_frac 0.5 --exp $EA
  INIT=$R/models/$EA/model_5.pth; NORM=$R/models/$EA/norm.npz; fi
echo "A_READY $INIT $(date -Is)"
mkdir -p $R/models/$EA2; exec 7>$R/models/$EA2/a2.lock; flock 7   # [2026-11-13] two jobs may share one A2: the second waits, then reuses it
[ -s $R/models/$EA2/model_2.pth ] || "$PY" -u $SF/train.py $ARCH --epochs 3 --max_frames $A2F --lr 5e-5 --center_mode spatial_blind --bs_radius 2 --laine_ch 48 \
  --event_roistack $FPM --event_fraction 0.5 --event_threshold 5.0 --spike_w 0 --l1_frac 0.85 --roi_trace_w 0 --roi_amp_w 0 --spatial_pen 0 \
  --center_mask_prob 0 --center_event_mask_boost 0 --context_dropout 0 --init_from $INIT --norm_from $NORM --exp $EA2
flock -u 7; echo "A2_DONE $(date -Is)"
N0=$(grep -c "\[ep ${STOP}\]" "$LOG" || true)
"$PY" -u $SF/train.py $ARCH --epochs 10 --max_frames 0 --lr 1e-4 --center_mode spatial_blind --bs_radius 5 --laine_ch 48 \
  --event_roistack $FPM --event_fraction 0.50 --event_threshold 5.0 --event_radius 2 \
  --spike_w 4.0 --l1_frac 0.85 $CELLW \
  --spatial_pen 0.5 --center_mask_prob 0.15 --center_event_mask_boost 0.35 --context_dropout 0.15 --variable_context $ERF \
  --init_from $R/models/$EA2/model_2.pth --norm_from $NORM --exp $EB &
TP=$!; CK=$R/models/$EB/model_${STOP}.pth
until [ -s "$CK" ] && [ "$(grep -c "\[ep ${STOP}\]" "$LOG" || true)" -gt "$N0" ]; do kill -0 $TP 2>/dev/null || { echo "train exited early"; break; }; sleep 30; done
sleep 20; kill $TP 2>/dev/null || true; wait $TP 2>/dev/null || true; echo "B_STOPPED $(date -Is)"
[ -s "$CK" ] || { echo "no B checkpoint"; exit 1; }
REF=$DATA/$(echo "$PAT" | sed "s/{acq}/$TEST/"); D=$OUT/denoised_${TEST}.tif
[ -s $D ] || { "$PY" -u $SF/infer.py --data_file $REF --model_file $CK --norm $R/models/$EB/norm.npz --output_file $D.partial.tif --batch_size 8 && mv $D.partial.tif $D; }
M="$NAME=$D"; [ $VAR != cur ] && [ -f "$CURD" ] && M="$M cur=$CURD"; [ -f "$OLDMF" ] && M="$M maskfree_blob=$OLDMF"
for b in $BASE; do [ -f "${b#*=}" ] && M="$M $b"; done
"$PY" -u $R/code/eval/score_one_ruler.py $M --ref $REF --roistack $ROIS --out $OUT/oneruler.json || echo "ruler failed"
echo ALL_DONE $(date -Is)

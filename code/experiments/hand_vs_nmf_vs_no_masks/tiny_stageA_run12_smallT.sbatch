#!/bin/bash
#SBATCH --job-name=vd_smallT
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --time=12:00:00
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=96GB
#SBATCH --gres=gpu:1
#SBATCH --no-requeue
# "How much of the 121M-parameter temporal transformer do we need?"  Same three-step training as ep2's lineage, smaller transformer:
#   A  : blind temporal transformer alone (centre frame withheld), 16 recordings, 6 epochs   (ep2 lineage: sf_run12_yfloor_4400, blind)
#   A2 : + blind-spot CNN, PIXEL LOSS ONLY, bs_radius 2, lr 5e-5, 3 epochs x 1600 frames     (ep2 lineage: sf_run12_spatial_blind_tsf_pilot)
#   B  : ep2's final recipe (cell terms, hand masks, sampler) from A2, stopped at model_2      (ep2 lineage: run12/hand_masks/big_B_august_ep2)
#   VD_SIZE = small (dim 192, depth 4, heads 4) | tiny (dim 96, depth 2, heads 4)
set -euo pipefail
ROOT=/scratch/vsp7230/Voltage_Denoising; SF=$ROOT/code/dencell; PY=/scratch/vsp7230/miniconda3/envs/torch121/bin/python
SZ=${VD_SIZE:?}; case $SZ in small) DIM=192; DEP=4; HD=4;; tiny) DIM=96; DEP=2; HD=4;; *) echo bad; exit 1;; esac
DATA=$ROOT/data/run12/recon; MASKS=$ROOT/data/run12/masks/hand_masks.tif
OUT=$ROOT/experiments/new_runs/footprints_nmf/runs/smallT_$SZ; mkdir -p $OUT
[ -f $OUT/denoised_00017_ep2.tif ] && { echo "ALREADY_DONE"; exit 0; }
exec 9>$OUT/run.lock; flock -n 9 || { echo DUPLICATE; exit 0; }
export VD_DATA_ROOT=$DATA PYTHONUNBUFFERED=1 MPLCONFIGDIR=$ROOT/.mplconfig_lb
ACQS=00001,00002,00003,00004,00005,00006,00007,00008,00009,00010,00011,00012,00013,00014,00015,00016
ARCH="--arch v3 --backbone factorized --stage adaptive_yfloor --acqs $ACQS --k 4 --batch_size 8 --amp --workers 8 --patch 16 --dim $DIM --depth_tf $DEP --heads $HD --grad_clip 1.0 --patience 0 --results_dir $ROOT/models"
EA=sf_run12_smallT_${SZ}_A_20261030; EA2=sf_run12_smallT_${SZ}_A2_20261030; EB=sf_run12_smallT_${SZ}_B_20261030; LOG=$ROOT/logs/${SLURM_JOB_NAME}.${SLURM_JOB_ID}.out
echo "START job=$SLURM_JOB_ID $(hostname -s) size=$SZ dim=$DIM depth=$DEP heads=$HD $(date -Is)"
[ -s $ROOT/models/$EA/model_5.pth ] || "$PY" -u $SF/train.py $ARCH --epochs 6 --max_frames 0 --lr 2e-4 --center_mode blind --spike_w 0 --l1_frac 0.5 --exp $EA
echo "A_DONE $(date -Is)"
[ -s $ROOT/models/$EA2/model_2.pth ] || "$PY" -u $SF/train.py $ARCH --epochs 3 --max_frames 1600 --lr 5e-5 --center_mode spatial_blind --bs_radius 2 --laine_ch 48 \
  --event_roistack $MASKS --event_fraction 0.5 --event_threshold 5.0 --spike_w 0 --l1_frac 0.85 --roi_trace_w 0 --roi_amp_w 0 --spatial_pen 0 \
  --center_mask_prob 0 --center_event_mask_boost 0 --context_dropout 0 \
  --init_from $ROOT/models/$EA/model_5.pth --norm_from $ROOT/models/$EA/norm.npz --exp $EA2
echo "A2_DONE $(date -Is)"
"$PY" -u $SF/train.py $ARCH --epochs 10 --max_frames 0 --lr 1e-4 --center_mode spatial_blind --bs_radius 5 --laine_ch 48 \
  --event_roistack $MASKS --event_fraction 0.50 --event_threshold 5.0 --event_radius 2 \
  --spike_w 4.0 --l1_frac 0.85 --roi_trace_w 2.0 --roi_amp_w 1.0 --roi_event_boost 12.0 \
  --spatial_pen 0.5 --center_mask_prob 0.15 --center_event_mask_boost 0.35 --context_dropout 0.15 --variable_context \
  --init_from $ROOT/models/$EA2/model_2.pth --norm_from $ROOT/models/$EA/norm.npz --exp $EB &
TP=$!; CK=$ROOT/models/$EB/model_2.pth
until [ -s "$CK" ] && grep -q "\[ep 2\]" "$LOG"; do kill -0 $TP 2>/dev/null || { echo "train exited early"; break; }; sleep 30; done
sleep 20; kill $TP 2>/dev/null || true; wait $TP 2>/dev/null || true; echo "B_STOPPED $(date -Is)"
grep -m1 -o "params[^,]*" $LOG || true
D=$OUT/denoised_00017_ep2.tif
"$PY" -u $SF/infer.py --data_file $DATA/recon_00017_adaptive_yfloor.tif --model_file $CK --norm $ROOT/models/$EB/norm.npz --output_file $D.partial.tif --batch_size 8 && mv $D.partial.tif $D
TA=$OUT/stageA_T_00017.tif
"$PY" -u $SF/infer.py --data_file $DATA/recon_00017_adaptive_yfloor.tif --model_file $ROOT/models/$EA/model_5.pth --norm $ROOT/models/$EA/norm.npz --output_file $TA.partial.tif --batch_size 8 && mv $TA.partial.tif $TA
"$PY" -u $ROOT/code/eval/score_one_ruler.py "smallT_$SZ=$D" "smallT_${SZ}_A=$TA" --ref $DATA/recon_00017_adaptive_yfloor.tif --roistack $MASKS \
  --events_from $ROOT/data/reference_events/oneruler_00017.json --out $OUT/oneruler.json
"$PY" $ROOT/code/eval/rim2.py $OUT/rim2.json "smallT_$SZ=$D"
echo ALL_DONE $(date -Is)

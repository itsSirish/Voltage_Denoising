#!/bin/bash
#SBATCH --job-name=vd_sblind_tsf12
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --time=01:30:00
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=80GB
#SBATCH --gres=gpu:1
#SBATCH --account=torch_pr_62_tandon_priority
#SBATCH --no-requeue
set -euo pipefail

# Leakage-safe hybrid:
#   1. the proven TimeSformer predicts a temporal baseline without frame t;
#   2. a Laine spatial blind-spot branch sees frame t but excludes the target
#      pixel and its full lag-1 correlated-noise ring;
#   3. pointwise fusion preserves that blind spot at every output pixel.
# The blind geometry is identical during training and inference.

ROOT=/scratch/vsp7230/Voltage_Denoising
SF=$ROOT/code/dencell
PY=/scratch/vsp7230/miniconda3/envs/torch121/bin/python
EXP=sf_run12_spatial_blind_tsf_pilot
OUTDIR=$SF/results/$EXP
SOURCE=$SF/results/sf_run12_yfloor_4400/model_11.pth
SOURCE_NORM=$SF/results/sf_run12_yfloor_4400/norm.npz
MASKS=$ROOT/data/run12/masks/hand_masks.tif
HELDOUT=$ROOT/experiments/new_runs/recon/run12_yfloor_inputs/recon_00017_adaptive_yfloor.tif

export VD_DATA_ROOT=$ROOT/experiments/new_runs/recon/run12_yfloor_inputs
export PYTHONUNBUFFERED=1
export MPLCONFIGDIR=$ROOT/.mplconfig
mkdir -p "$OUTDIR" "$ROOT/jobs/logs" "$ROOT/figs/roi_panels" "$MPLCONFIGDIR"

echo "[spatial-blind-tsf] start=$(date -Is) host=$(hostname)"
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader || true

# Direct Python: one process, one GPU, no torchrun and no DDP.
"$PY" -u "$SF/train.py" \
  --arch v3 --backbone factorized --stage adaptive_yfloor \
  --acqs 00001,00002,00003,00004,00005,00006,00007,00008,00009,00010,00011,00012,00013,00014,00015,00016 \
  --k 4 --epochs 3 --max_frames 1600 \
  --batch_size 8 --lr 5e-5 --amp --workers 8 \
  --dim 768 --depth_tf 12 --heads 12 \
  --center_mode spatial_blind --bs_radius 2 --laine_ch 48 \
  --event_roistack "$MASKS" --event_fraction 0.50 \
  --event_threshold 5.0 --event_radius 2 \
  --spike_w 0 --l1_frac 0.85 \
  --init_from "$SOURCE" --norm_from "$SOURCE_NORM" --exp "$EXP"

"$PY" -u "$SF/infer.py" \
  --data_file "$HELDOUT" \
  --model_file "$OUTDIR/model_best.pth" \
  --norm "$OUTDIR/norm.npz" \
  --output_file "$OUTDIR/denoised_00017.tif" \
  --batch_size 8

# acq00017 is held out and used only here for evaluation.
"$PY" -u "$ROOT/score_run12.py" \
  --acq 00017 \
  --gt "$ROOT/figs/run12_gt/run12_00017_spikes.npz" \
  --roistack "$MASKS" \
  --ref "$HELDOUT" \
  "spatial_blind_tsf=$OUTDIR/denoised_00017.tif" \
  "blind_tsf=$SF/results/sf_run12_yfloor_4400/denoised_00017.tif" || true

"$PY" -u "$ROOT/scripts/analysis/roi_panel_scaled.py" \
  --path "$OUTDIR/denoised_00017.tif" \
  --detect_from "$HELDOUT" \
  --roistack "$MASKS" \
  --label "Spatial-blind TimeSformer — run12 00017" \
  --acq 00017 --mark_detections --detect_k 4.5 \
  --step 1 --fps 40 --preset medium \
  --out "$ROOT/figs/roi_panels/run12_00017_spatial_blind_TimeSformer_ROIpanel.mp4" || true

ls -lh "$OUTDIR/model_best.pth" "$OUTDIR/denoised_00017.tif"
echo "[spatial-blind-tsf] DONE $(date -Is)"

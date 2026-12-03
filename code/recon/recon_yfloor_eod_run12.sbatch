#!/bin/bash
#SBATCH --job-name=vd_yf_run12
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%A_%a.out
#SBATCH --partition=cpu_short
#SBATCH --time=00:45:00
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=24GB
#SBATCH --account=torch_pr_60_tandon_advanced
#SBATCH --no-requeue
#SBATCH --array=1-17%4
set -euo pipefail

ROOT=/scratch/vsp7230/Voltage_Denoising
PY=$ROOT//share/apps/anaconda3/2025.06/bin/python
RUN=run12
PARAMS=$ROOT/data/$RUN/session/splat_params.json
OUT_DIR=$ROOT/experiments/new_runs/recon/$RUN
TRAIN_ROOT=$ROOT/experiments/new_runs/recon/run12_yfloor_inputs
mkdir -p "$OUT_DIR" "$TRAIN_ROOT" "$ROOT/jobs/logs"

acq=$(printf "%05d" "$SLURM_ARRAY_TASK_ID")
STEM=VC-vis-stim_sys3_440Hz_20X_2p5x1SAM_0p71t-0p9s-FF_0p25ms-fb_bin1_filt-on_blt-2p5_EOD-on_00002_${acq}
RAW=$ROOT/data/$RUN/raw/${STEM}.tif
YFLOOR=$OUT_DIR/${STEM}_recon_adaptive_yfloor.tif
EODCLEAN=$OUT_DIR/${STEM}_recon_adaptive_yfloor_eodclean_sy4.tif
TRAINLINK=$TRAIN_ROOT/recon_${acq}_adaptive_yfloor.tif

echo "[yf-$acq] host=$(hostname) start=$(date -Is) raw=$RAW"
[ -s "$RAW" ] || { echo "ERROR missing raw $RAW"; exit 1; }

# 1) adaptive_yfloor reconstruction (skip if already done)
if [ -s "$YFLOOR" ]; then
  echo "[yf-$acq] yfloor recon exists, skip"
else
  "$PY" -u "$ROOT/code/recon/reconstruct_raw_run_file.py" \
    --raw "$RAW" --params "$PARAMS" --method adaptive_yfloor \
    --out-dir "$OUT_DIR" --procs "$SLURM_CPUS_PER_TASK"
fi
[ -s "$YFLOOR" ] || { echo "ERROR yfloor recon not produced"; exit 1; }

# 2) sy4 EOD flat-field gain (skip if already done)
if [ -s "$EODCLEAN" ]; then
  echo "[yf-$acq] eodclean sy4 exists, skip"
else
  "$PY" -u "$ROOT/code/recon/eod_gain_correction.py" \
    --input "$YFLOOR" --output "$EODCLEAN" --sx 15 --sy 4 --chunk-frames 128
fi
[ -s "$EODCLEAN" ] || { echo "ERROR eodclean not produced"; exit 1; }

# 3) expose to the trainer under a clean stage name
ln -sf "$EODCLEAN" "$TRAINLINK"
echo "[yf-$acq] DONE $(date -Is) -> $TRAINLINK"

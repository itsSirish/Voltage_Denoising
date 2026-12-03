#!/bin/bash
#SBATCH --job-name=vd_yf_run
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
# adaptive_yfloor recon + sy4 EOD de-stripe for run14/run16 (our new method).
# Pass RUN and SX via --export: e.g. --export=ALL,RUN=run14,SX=15
: "${RUN:?set RUN}"; : "${SX:?set SX}"
ROOT=/scratch/vsp7230/Voltage_Denoising
PY=$ROOT//share/apps/anaconda3/2025.06/bin/python
PARAMS=$ROOT/data/$RUN/session/splat_params.json
OUT_DIR=$ROOT/experiments/new_runs/recon/$RUN
TRAIN=$ROOT/experiments/new_runs/recon/${RUN}_inputs
mkdir -p "$OUT_DIR" "$TRAIN" "$ROOT/jobs/logs"

# discover base raw acq tifs (exclude splatted/aligned/preview), sorted
mapfile -t FILES < <(ls "$ROOT/data/$RUN/raw"/*.tif | grep -vE "_splatted|_aligned|mc_preview" | grep -E "_[0-9]{5}\.tif$" | sort)
IDX=$((SLURM_ARRAY_TASK_ID-1))
[ "$IDX" -lt "${#FILES[@]}" ] || { echo "no file for idx $IDX (have ${#FILES[@]})"; exit 0; }
RAW="${FILES[$IDX]}"; STEM=$(basename "${RAW%.tif}")
acq=$(echo "$STEM" | grep -oE '_[0-9]{5}$' | tr -d _)
YFLOOR=$OUT_DIR/${STEM}_recon_adaptive_yfloor.tif
EODCLEAN=$OUT_DIR/${STEM}_recon_adaptive_yfloor_eodclean_sy4.tif
LINK=$TRAIN/recon_${acq}_adaptive_yfloor.tif

echo "[yf-$RUN-$acq] host=$(hostname) sx=$SX raw=$RAW $(date -Is)"
if [ ! -s "$YFLOOR" ]; then
  "$PY" -u "$ROOT/code/recon/reconstruct_raw_run_file.py" --raw "$RAW" --params "$PARAMS" \
    --method adaptive_yfloor --out-dir "$OUT_DIR" --procs "$SLURM_CPUS_PER_TASK"
fi
[ -s "$YFLOOR" ] || { echo "ERROR yfloor recon not produced"; exit 1; }
if [ ! -s "$EODCLEAN" ]; then
  "$PY" -u "$ROOT/code/recon/eod_gain_correction.py" --input "$YFLOOR" --output "$EODCLEAN" --sx "$SX" --sy 4 --chunk-frames 128
fi
[ -s "$EODCLEAN" ] || { echo "ERROR eodclean not produced"; exit 1; }
ln -sf "$EODCLEAN" "$LINK"
echo "[yf-$RUN-$acq] DONE -> $LINK $(date -Is)"

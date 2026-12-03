#!/bin/bash
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --partition=cpu_short
#SBATCH --time=03:00:00
#SBATCH --cpus-per-task=4
#SBATCH --mem=48GB
#SBATCH --no-requeue
# support_retrain_20261113 -- score one arm's acq-17 movies with the one ruler + extra.py, rebuild RESULTS.md,
# then delete the arm's intermediate-checkpoint movies (the final-checkpoint movie is kept).
# usage: sbatch --account=A --job-name=vd_suprt_score_bs3 --dependency=afterany:<all train jobs of the arm> score.sbatch BS
#        SMOKE=1 sbatch ... score.sbatch smoke     (pipeline test on the existing support_repair bs3/bs5 movies)
set -euo pipefail
BS=${1:?bs}
ROOT=/scratch/vsp7230/Voltage_Denoising
J=$ROOT/code/experiments/baselines
E=$ROOT/experiments/new_runs/support_retrain
PY=/scratch/vsp7230/miniconda3/envs/torch121/bin/python
REF=$ROOT/data/run12/recon/recon_00017_adaptive_yfloor.tif
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MPLCONFIGDIR=$E/.mpl
cd "$ROOT"
if [ "$BS" = smoke ]; then
  SC=$E/smoke/scores; mkdir -p "$SC"; TAG=99
  C=$ROOT/archive/experiments/5_baselines/2026-09-10_baseline_closure/outputs/closure_20260911/support_repair
  M="bs99_e500=$C/bs3/denoised_00017.tif bs99_e250=$C/bs5/denoised_00017.tif"
  DEL=""
else
  SC=$E/scores; mkdir -p "$SC"; TAG=$BS; RUN=$E/bs$BS
  exec 9>>"$SC/.score_bs$BS.lock"; flock -n 9 || { echo "twin scoring -> exit 0"; exit 0; }
  KEEP=$($PY -c "import json;print(' '.join(map(str,json.load(open('$RUN/plan.json'))['eval_model_epochs'])))")
  FINAL=$($PY -c "import json;print(json.load(open('$RUN/plan.json'))['n_epochs']-1)")
  M=""; DEL=""
  for EP in $KEEP; do
    f=$RUN/denoised_00017_ep${EP}.tif
    if [ -e "$f.done" ] && [ -s "$f" ]; then
      M="$M bs${BS}_e$(printf %03d $((EP+1)))=$f"
      [ "$EP" != "$FINAL" ] && DEL="$DEL $f"
    fi
  done
  if [ -z "$M" ]; then echo "no finished movie for bs$BS (training/inference incomplete)"; "$PY" -u "$J/collect.py"; exit 0; fi
fi
echo "scoring:$M"
"$PY" -u eval/score_one_ruler.py $M --ref "$REF" --roistack data/run12/masks/hand_masks.tif \
  --events_from data/reference_events/oneruler_00017.json --out "$SC/oneruler_bs$TAG.json" 2>&1 | grep -vE '^\s*$'
EXTRA_OUT=$SC/extra_bs$TAG.json "$PY" -u "$J/extra.py" $M
if [ "$BS" = smoke ]; then "$PY" -u "$J/collect.py" "$E/smoke/RESULTS_smoke.md" "$SC"; exit 0; fi
"$PY" -u "$J/collect.py"
# delete intermediate movies only if both score files list them
for f in $DEL; do
  n=$(basename "$f" .tif); e=${n#denoised_00017_ep}; name=bs${BS}_e$(printf %03d $((e+1)))
  if "$PY" -c "import json,sys; a=json.load(open('$SC/oneruler_bs$BS.json')); b=json.load(open('$SC/extra_bs$BS.json')); sys.exit(0 if '$name' in [r['name'] for r in a['rows']] and '$name' in b else 1)"; then
    rm -f "$f" && echo "removed scored intermediate $f (regenerate with infer.py)"
  fi
done
echo SCORE_DONE

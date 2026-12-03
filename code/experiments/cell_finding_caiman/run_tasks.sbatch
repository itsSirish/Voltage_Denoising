#!/bin/bash
#SBATCH --job-name=vd_cm17_fit
#SBATCH --partition=cpu_short
#SBATCH --account=torch_pr_60_tandon_advanced
#SBATCH --time=05:30:00
#SBATCH --cpus-per-task=12
#SBATCH --mem=44GB
#SBATCH --no-requeue
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
# Runs caiman_fit.py for every line of TASKFILE (OUTNAME METHOD INPUT MOVIES TAVG GSIG P1 P2), NPAR at a time, 4 threads each.
# Fits already done (fit.json present) are skipped. usage: sbatch [--cpus-per-task/--mem] run_tasks.sbatch TASKFILE NPAR
set -uo pipefail
R=/scratch/vsp7230/Voltage_Denoising; E=$R/experiments/new_runs/nmf_vs_caiman; L=$R/code/experiments/cell_finding_caiman/logs
export CAIMAN_DATA=$R/data/caiman_models MPLCONFIGDIR=$TMPDIR/mpl NUMBA_CACHE_DIR=$TMPDIR/numba OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 KERAS_BACKEND=torch
export R E L
one() {
  read NAME METHOD INP MOVS TAVG G P1 P2 <<< "$1"
  [ -f $E/$NAME/fit.json ] && { echo "$NAME ALREADY_DONE"; return 0; }
  d=$TMPDIR/$(echo $NAME | tr '/' '_'); mkdir -p $d/caiman_temp; cd $d
  CAIMAN_TEMP=$d/caiman_temp TMPDIR=$d /scratch/vsp7230/miniconda3/envs/caiman/bin/python -I -u $R/code/experiments/cell_finding_caiman/caiman_fit.py \
     $E/$NAME $METHOD $INP $MOVS $TAVG $G $P1 $P2 > $L/fit_$(echo $NAME | tr '/' '_').log 2>&1
  echo "$NAME exit $? $(grep -o 'scores.*' $L/fit_$(echo $NAME | tr '/' '_').log | cut -c1-200)"; rm -rf $d
}
export -f one
echo "start $(date -Is) $1"
cat $1 | xargs -P $2 -I{} bash -c 'one "{}"'
echo ALL_DONE $(date -Is)

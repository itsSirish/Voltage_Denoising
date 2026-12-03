#!/bin/bash
#SBATCH --job-name=vd_cm_cnmfe_rest
#SBATCH --partition=cpu_short
#SBATCH --account=torch_pr_60_tandon_advanced
#SBATCH --time=00:45:00
#SBATCH --cpus-per-task=12
#SBATCH --mem=64GB
#SBATCH --no-requeue
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
# Same as cnmfe.sbatch, for task lines given as arguments, 3 fits at a time inside one job (array tasks 21-25 sat in the queue).
# usage: sbatch cnmfe_rest.sbatch 21 22 23 24 25
set -uo pipefail
R=/scratch/vsp7230/Voltage_Denoising
E=$R/experiments/new_runs/caiman_cell_finding/cnmfe
export CAIMAN_DATA=$R/data/caiman_models MPLCONFIGDIR=$TMPDIR/mpl NUMBA_CACHE_DIR=$TMPDIR/numba
export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4
run() {
  read NAME MOV G MC MP < <(sed -n "${1}p" $R/code/experiments/cell_finding_caiman/cnmfe_tasks.txt)
  [ -f $E/$NAME/cnmfe.json ] && { echo "$NAME ALREADY_DONE"; return 0; }
  mkdir -p $E/$NAME $TMPDIR/t$1/caiman_temp; cd $TMPDIR/t$1
  echo "=== $NAME $MOV gSig $G min_corr $MC min_pnr $MP $(date -Is)"
  CAIMAN_TEMP=$TMPDIR/t$1/caiman_temp TMPDIR=$TMPDIR/t$1 /scratch/vsp7230/miniconda3/envs/caiman/bin/python -I -u \
    $R/code/experiments/cell_finding_caiman/cnmfe_fit.py $E/$NAME $MOV $G $MC $MP > $R/code/experiments/cell_finding_caiman/logs/cnmfe_rest_line$1.log 2>&1
  echo "line $1 exit $? $(grep -o 'counts.*' $R/code/experiments/cell_finding_caiman/logs/cnmfe_rest_line$1.log)"
}
export -f run; export R E
printf "%s\n" "$@" | xargs -P 3 -I{} bash -c 'run {}'
echo ALL_DONE $(date -Is)

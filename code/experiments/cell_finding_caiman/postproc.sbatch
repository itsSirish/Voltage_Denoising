#!/bin/bash
#SBATCH --job-name=vd_cm17_post
#SBATCH --partition=cpu_short
#SBATCH --account=torch_pr_60_tandon_advanced
#SBATCH --time=03:00:00
#SBATCH --cpus-per-task=10
#SBATCH --mem=50GB
#SBATCH --no-requeue
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
# OUR post-processing, unchanged scripts, applied to any K-map footprint set that already went through our map->support + area + border
# rule: cell_filter.py (ring contrast >= 1.2 on the training mean image) -> alldata_20261111/fp_any.py (unblurred maps, dendrite z4;
# also writes the old overlap merge) -> next_20261116/cofire.py (co-firing merge / split). usage: sbatch postproc.sbatch NAME=SRCDIR [...]
set -uo pipefail
R=/scratch/vsp7230/Voltage_Denoising; O=$R/experiments/new_runs/nmf_vs_caiman/step1_post
D=$R/data/run12/recon/; PAT='recon_{acq}_adaptive_yfloor.tif'
ACQS=$(seq -f %05g -s, 1 16); ACQS=${ACQS%,}
PY=/scratch/vsp7230/miniconda3/envs/torch121/bin/python
export MPLCONFIGDIR=$TMPDIR/mpl OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 R O D PAT ACQS PY
chain() {
  NAME=${1%%=*}; SRC=${1#*=}; X=$O/$NAME; mkdir -p $X; cd $R
  [ -f $X/cofire/footprints_roistack.tif ] && { echo "$NAME ALREADY_DONE"; return 0; }
  { [ -f $X/cell1.2/filter.json ] || $PY -I -u code/masks/cell_filter.py $SRC $X/cell1.2 $D "$PAT" $ACQS 1.2
    $PY -I -u code/masks/fp_any.py $X/fp $SRC $X/cell1.2 $D "$PAT" $ACQS
    $PY -I -u code/masks/cofire.py $X/fp/dend_z4 $X/cofire; } > $X/chain.log 2>&1
  echo "$NAME exit $? $(grep -E 'kept|counts' $X/chain.log | tr '\n' ' ' | cut -c1-300)"
}
export -f chain
printf "%s\n" "$@" | xargs -P 5 -I{} bash -c 'chain "{}"'
echo ALL_DONE $(date -Is)

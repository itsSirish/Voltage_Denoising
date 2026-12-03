#!/bin/bash
#SBATCH --job-name=vd_cm_nmf17
#SBATCH --partition=cpu_short
#SBATCH --account=torch_pr_60_tandon_advanced
#SBATCH --time=02:00:00
#SBATCH --cpus-per-task=16
#SBATCH --mem=64GB
#SBATCH --no-requeue
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
# Task 2 (our own pipeline): spike-band NMF footprints on ONE movie = acq 17 raw vs acq 17 denoised (hand19_rep4, rc_k0).
# Exactly the Run12 recipe that produced the 9 merged footprints, unchanged scripts, fixed settings (K 30, thr .25, sigma 2.5, z 3):
#   nmf_footprints_any.py (NMF + area + border filter) -> cell_filter.py (mean-image ring contrast >= 1.2, the movie's own mean)
#   -> fp_any.py (unblurred maps, dendrite z4, merge >20% overlap).
# nmf_footprints_any.py allows the test acq only when it is the ONLY recording (it is here: single-movie cell finding, no training).
# Denoised movies are copied to $TMPDIR first so a concurrently finishing twin cannot change them under us.
set -euo pipefail
R=/scratch/vsp7230/Voltage_Denoising
O=$R/experiments/new_runs/caiman_cell_finding/nmf_acq17
PY=/scratch/vsp7230/miniconda3/envs/torch121/bin/python
export MPLCONFIGDIR=$TMPDIR/mpl OMP_NUM_THREADS=16 OPENBLAS_NUM_THREADS=16 MKL_NUM_THREADS=16
mkdir -p $O $TMPDIR/hand19_rep4 $TMPDIR/rc_k0
cp $R/experiments/hand_vs_nmf_vs_no_masks/denoised_run12_acq17_hand_masks.tif $TMPDIR/hand19_rep4/
cp $R/experiments/hand_vs_nmf_vs_no_masks/denoised_run12_acq17_no_masks.tif $TMPDIR/rc_k0/
for NAME in raw hand19_rep4 rc_k0; do
  if [ $NAME = raw ]; then DD=$R/data/run12/recon/; PAT='recon_{acq}_adaptive_yfloor.tif'
  else DD=$TMPDIR/$NAME/; PAT='denoised_{acq}_ep2.tif'; fi
  D=$O/$NAME
  [ -f $D/fp/counts.json ] && { echo "$NAME ALREADY_DONE"; continue; }
  echo "=== $NAME $(date -Is)"
  $PY -I -u -c "import tifffile,sys; t=tifffile.TiffFile(sys.argv[1]); print('shape', t.series[0].shape, t.series[0].dtype)" "$DD${PAT/\{acq\}/00017}"
  $PY -I -u $R/code/masks/nmf_footprints_any.py 30 0.25 00017 $D/nmf_K30 2.5 3 $DD "$PAT" 00017 $R/data/run12/masks/hand_masks.tif
  $PY -I -u $R/code/masks/cell_filter.py $D/nmf_K30 $D/cell1.2 $DD "$PAT" 00017 1.2
  $PY -I -u $R/code/masks/fp_any.py $D/fp $D/nmf_K30 $D/cell1.2 $DD "$PAT" 00017
done
echo ALL_DONE $(date -Is)

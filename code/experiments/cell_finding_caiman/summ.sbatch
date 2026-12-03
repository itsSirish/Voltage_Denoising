#!/bin/bash
#SBATCH --job-name=vd_cm_volpy
#SBATCH --partition=cpu_short
#SBATCH --account=torch_pr_60_tandon_advanced
#SBATCH --time=03:00:00
#SBATCH --cpus-per-task=16
#SBATCH --mem=64GB
#SBATCH --no-requeue
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
# VolPy Mask R-CNN segmentation + CNMF-E seed images (volpy_summ.py) for: training acq 1-16 (joint summary), acq 17 raw,
# acq 17 denoised hand19_rep4, acq 17 denoised rc_k0. Downloads (Mask R-CNN .pt, torchvision COCO backbone) go to data/caiman_assets.
set -euo pipefail
R=/scratch/vsp7230/Voltage_Denoising
E=$R/experiments/new_runs/caiman_cell_finding/volpy
PY=/scratch/vsp7230/miniconda3/envs/caiman/bin/python
export CAIMAN_DATA=$R/data/caiman_models CAIMAN_TEMP=$TMPDIR/caiman_temp TORCH_HOME=$R/data/caiman_models/torch_home MPLCONFIGDIR=$TMPDIR/mpl
export OMP_NUM_THREADS=16 OPENBLAS_NUM_THREADS=16 MKL_NUM_THREADS=16 NUMBA_CACHE_DIR=$TMPDIR/numba
mkdir -p $CAIMAN_TEMP $CAIMAN_DATA/model $TORCH_HOME $TMPDIR/hand19_rep4 $TMPDIR/rc_k0 $E
cp $R/experiments/hand_vs_nmf_vs_no_masks/denoised_run12_acq17_hand_masks.tif $TMPDIR/hand19_rep4/
cp $R/experiments/hand_vs_nmf_vs_no_masks/denoised_run12_acq17_no_masks.tif $TMPDIR/rc_k0/
D=$R/data/run12/recon
TRAIN=$(for a in $(seq -w 1 16); do printf "$D/recon_000%s_adaptive_yfloor.tif," $a; done); TRAIN=${TRAIN%,}
cd $TMPDIR
for SET in raw17 hand19_rep4 rc_k0 train; do
  case $SET in
    raw17) M=$D/recon_00017_adaptive_yfloor.tif;;
    hand19_rep4|rc_k0) M=$TMPDIR/$SET/denoised_00017_ep2.tif;;
    train) M=$TRAIN;;
  esac
  [ -f $E/$SET/seed_stats.json ] && { echo "$SET ALREADY_DONE"; continue; }
  echo "=== $SET $(date -Is)"
  $PY -I -u $R/code/experiments/cell_finding_caiman/volpy_summ.py $E/$SET 440 5 $M
done
echo ALL_DONE $(date -Is)

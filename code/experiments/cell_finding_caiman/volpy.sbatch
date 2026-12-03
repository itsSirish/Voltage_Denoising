#!/bin/bash
#SBATCH --job-name=vd_cm17_volpy
#SBATCH --partition=cpu_short
#SBATCH --account=torch_pr_60_tandon_advanced
#SBATCH --time=03:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=20GB
#SBATCH --no-requeue
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
# STEP 2 VolPy: joint training summary and each recording (acq 1-17), gaussian_blur off/on (volpy_seg.py).
set -uo pipefail
R=/scratch/vsp7230/Voltage_Denoising; E=$R/experiments/new_runs/nmf_vs_caiman/volpy
D=$R/data/run12/recon
export CAIMAN_DATA=$R/data/caiman_models CAIMAN_TEMP=$TMPDIR/caiman_temp TORCH_HOME=$R/data/caiman_models/torch_home MPLCONFIGDIR=$TMPDIR/mpl
export OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 MKL_NUM_THREADS=8; mkdir -p $CAIMAN_TEMP; cd $TMPDIR
TRAIN=$(for a in $(seq -w 1 16); do printf "$D/recon_000%s_adaptive_yfloor.tif," $a; done); TRAIN=${TRAIN%,}
PY="/scratch/vsp7230/miniconda3/envs/caiman/bin/python -I -u $R/code/experiments/cell_finding_caiman/volpy_seg.py"
for B in 0 1; do $PY $E/train_joint_blur$B $B $TRAIN; done
for a in $(seq -w 1 17); do for B in 0 1; do $PY $E/acq000${a}_blur$B $B $D/recon_000${a}_adaptive_yfloor.tif; done; done
echo ALL_DONE $(date -Is)

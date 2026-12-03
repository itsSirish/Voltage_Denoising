#!/bin/bash
#SBATCH --job-name=vd_cm_cnmfe
#SBATCH --partition=cpu_short
#SBATCH --account=torch_pr_60_tandon_advanced
#SBATCH --time=04:00:00
#SBATCH --cpus-per-task=4
#SBATCH --mem=20GB
#SBATCH --no-requeue
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%A_%a.out
# One CNMF-E fit per array task; line N of cnmfe_tasks.txt = OUTNAME MOVIE GSIG MIN_CORR MIN_PNR (TMP:<run> = denoised acq 17 of that run,
# copied to $TMPDIR first). usage: sbatch --array=1-25 cnmfe.sbatch
set -euo pipefail
R=/scratch/vsp7230/Voltage_Denoising
E=$R/experiments/new_runs/caiman_cell_finding/cnmfe
read NAME MOV G MC MP < <(sed -n "${SLURM_ARRAY_TASK_ID}p" $R/code/experiments/cell_finding_caiman/cnmfe_tasks.txt)
[ -f $E/$NAME/cnmfe.json ] && { echo "$NAME ALREADY_DONE"; exit 0; }
if [[ $MOV == TMP:* ]]; then RUN=${MOV#TMP:}; mkdir -p $TMPDIR/$RUN
  cp $R/archive/experiments/3_ablations/2026-11-01_tiny_pipeline_ablations/outputs/runs/$RUN/denoised_00017_ep2.tif $TMPDIR/$RUN/; MOV=$TMPDIR/$RUN/denoised_00017_ep2.tif; fi
export CAIMAN_DATA=$R/data/caiman_models CAIMAN_TEMP=$TMPDIR/caiman_temp MPLCONFIGDIR=$TMPDIR/mpl NUMBA_CACHE_DIR=$TMPDIR/numba
export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4
mkdir -p $CAIMAN_TEMP $E/$NAME
echo "=== $NAME $MOV gSig $G min_corr $MC min_pnr $MP $(date -Is)"
cd $TMPDIR
/scratch/vsp7230/miniconda3/envs/caiman/bin/python -I -u $R/code/experiments/cell_finding_caiman/cnmfe_fit.py $E/$NAME $MOV $G $MC $MP
echo ALL_DONE $(date -Is)

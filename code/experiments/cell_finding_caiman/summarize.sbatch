#!/bin/bash
#SBATCH --job-name=vd_cm_summ
#SBATCH --partition=cpu_short
#SBATCH --account=torch_pr_60_tandon_advanced
#SBATCH --time=00:15:00
#SBATCH --cpus-per-task=2
#SBATCH --mem=8GB
#SBATCH --no-requeue
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
# Tables for RESULTS.md (summarize.py) + shape/sum check of the training footprint files as train.py will read them.
set -euo pipefail
E=/scratch/vsp7230/Voltage_Denoising/experiments/new_runs/caiman_cell_finding
PY=/scratch/vsp7230/miniconda3/envs/torch121/bin/python
$PY -I /scratch/vsp7230/Voltage_Denoising/code/experiments/cell_finding_caiman/summarize.py $E/eval_task1 $E/eval_task2_volpy $E/eval_task2_cnmfe $E/eval_task2_cnmfe_sens $E/eval_nmf_acq17 > $E/tables.md
$PY -I -c "
import glob, tifffile, numpy as np
for d in sorted(glob.glob('$E/train_footprints/*/')):
    S = tifffile.imread(d + 'footprints_roistack.tif'); W = tifffile.imread(d + 'footprints_weights.tif')
    print(d.split('/')[-2], 'roistack', S.shape, S.dtype, 'weights', W.shape, W.dtype, 'weight sums', np.round(W.reshape(len(W), -1).sum(1), 4)[:5] if W.ndim == 3 else W.sum())
" | tee $E/train_footprints/shapes.txt
echo ALL_DONE $(date -Is)

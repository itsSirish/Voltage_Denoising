#!/bin/bash
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --partition=cpu_short
#SBATCH --time=01:00:00
#SBATCH --cpus-per-task=4
#SBATCH --mem=64GB
cd /scratch/vsp7230/Voltage_Denoising; PY=/scratch/vsp7230/miniconda3/envs/torch121/bin/python; E=results; C=$E/support_cmp_20261113/conv
$PY -u code/experiments/baselines/compare_conv.py || exit 1
M="deepvid=$C/deepvid_00017_aligned.tif cellmincer=$C/cellmincer_00017_aligned.tif code/dencell_hand4x=$E/ablate_20261101/runs/hand19_rep4/denoised_00017_ep2.tif"
$PY -u eval/score_one_ruler.py $M --ref data/run12/recon/recon_00017_adaptive_yfloor.tif --roistack data/run12/masks/hand_masks.tif \
  --events_from $E/noroi_20261023/oneruler_00017.json --out $E/support_cmp_20261113/oneruler_dv_cm.json 2>&1 | grep -E " bg " 
sed 's#support_cmp_20261113/extra.json#support_cmp_20261113/extra_dv_cm.json#' code/experiments/baselines/compare_extra.py > code/experiments/baselines/compare_extra_dv_cm.py
$PY -u code/experiments/baselines/compare_extra_dv_cm.py $M; echo CONV_DONE

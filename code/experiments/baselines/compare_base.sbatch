#!/bin/bash
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --partition=cpu_short
#SBATCH --time=01:30:00
#SBATCH --cpus-per-task=4
#SBATCH --mem=64GB
cd /scratch/vsp7230/Voltage_Denoising; PY=/scratch/vsp7230/miniconda3/envs/torch121/bin/python; E=results; S=denoise; D=$E/ablate_20261101/runs
$PY -c "
import tifffile,sys
for p in sys.argv[1:]:
    with tifffile.TiffFile(p) as t: print(p.split('/')[-3:], len(t.pages), t.pages[0].shape, t.pages[0].dtype)" $E/diagnosis_20260911/deepvid/denoised_00017.tif $E/cellmincer_run12/cellmincer_ref80k/denoised_00017.tif $E/closure_20260911/support_repair/bs3/denoised_00017.tif $E/closure_20260911/support_repair/bs5/denoised_00017.tif
M="support_bs3=$S/results_support_run12_yfloor_bs3_meeting_20260910/denoised_00017_ep499.tif support_bs5=$S/results_support_run12_yfloor_bs5_meeting_20260910/denoised_00017_ep499.tif support_repair_bs3=$E/closure_20260911/support_repair/bs3/denoised_00017.tif support_repair_bs5=$E/closure_20260911/support_repair/bs5/denoised_00017.tif deepvid=$E/diagnosis_20260911/deepvid/denoised_00017.tif cellmincer=$E/cellmincer_run12/cellmincer_ref80k/denoised_00017.tif code/dencell_hand4x=$D/hand19_rep4/denoised_00017_ep2.tif code/dencell_hand=$D/rc_k19/denoised_00017_ep2.tif code/dencell_nmf=$D/dend_merged_rep4/denoised_00017_ep2.tif"
$PY -u eval/score_one_ruler.py $M --ref data/run12/recon/recon_00017_adaptive_yfloor.tif --roistack data/run12/masks/hand_masks.tif \
  --events_from $E/noroi_20261023/oneruler_00017.json --out $E/support_cmp_20261113/oneruler_all.json 2>&1 | grep -E "bg |T=|Error|error" | tail -14
sed 's#support_cmp_20261113/extra.json#support_cmp_20261113/extra_all.json#' code/experiments/baselines/compare_extra.py > code/experiments/baselines/compare_extra_all.py
$PY -u code/experiments/baselines/compare_extra_all.py $M
echo BASE_DONE

#!/bin/bash
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --partition=cpu_short
#SBATCH --time=01:00:00
#SBATCH --cpus-per-task=4
#SBATCH --mem=48GB
cd /scratch/vsp7230/Voltage_Denoising; PY=/scratch/vsp7230/miniconda3/envs/torch121/bin/python; S=denoise; D=archive/experiments/3_ablations/2026-11-01_tiny_pipeline_ablations/outputs/runs
M="support_bs3=$S/results_support_run12_yfloor_bs3_meeting_20260910/denoised_00017_ep499_commonaligned.tif support_bs5=$S/results_support_run12_yfloor_bs5_meeting_20260910/denoised_00017_ep499_commonaligned.tif code/dencell_hand=$D/rc_k19/denoised_00017_ep2.tif code/dencell_nmf=$D/dend_merged_rep4/denoised_00017_ep2.tif code/dencell_nmf_past=$D/causal_dend_merged_rep4/denoised_00017_ep2.tif code/dencell_hand_past=$D/causal_hand/denoised_00017_ep2.tif"
$PY -u eval/score_one_ruler.py $M --ref data/run12/recon/recon_00017_adaptive_yfloor.tif --roistack data/run12/masks/hand_masks.tif \
  --events_from data/reference_events/oneruler_00017.json --out experiments/baselines/scores_run12_acq17_support_vs_dencell.json 2>&1 | grep -vE "^\s*$" | tail -12
$PY -u code/experiments/baselines/compare_extra.py $M

#!/bin/bash
# 2026-11-01 submissions: ROI-count ablation, causal (past-only) window, patch 8, speed benchmark.
set -euo pipefail
cd /scratch/vsp7230/Voltage_Denoising/code/pipelines
ACC=(torch_pr_60_tandon_priority torch_pr_62_tandon_priority torch_pr_60_tandon_advanced torch_pr_60_general torch_pr_62_general)
i=0; LOG=/scratch/vsp7230/Voltage_Denoising/experiments/new_runs/submissions_ablations.txt
sub() {  # sub <name> <dependency or -> VAR=VAL...
  local name=$1 dep=$2; shift 2
  local a=${ACC[$((i % ${#ACC[@]}))]}; i=$((i + 1))
  local d=""; [ "$dep" != "-" ] && d="--dependency=afterok:$dep"
  local id=$(env "$@" VD_NAME=$name sbatch --parsable --account=$a $d --job-name=vd_abl_$name /scratch/vsp7230/Voltage_Denoising/code/pipelines/train_run12_ablation.sbatch)
  echo "$(date -Is) $name job=$id acc=$a dep=$dep $*" >> $LOG; echo "$name $id"; LAST=$id
}
HAND=hand
ALL=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18
FP=fp:/scratch/vsp7230/Voltage_Denoising/archive/experiments/4_cell_masks/2026-10-30_nmf_footprints/outputs/run12_dend_z4/footprints_roistack.tif:/scratch/vsp7230/Voltage_Denoising/archive/experiments/4_cell_masks/2026-10-30_nmf_footprints/outputs/run12_dend_z4/footprints_weights.tif
# speed benchmark
B=$(sbatch --parsable --account=${ACC[0]} /scratch/vsp7230/Voltage_Denoising/code/experiments/causal_past_only/bench_realtime.sbatch); echo "$(date -Is) bench job=$B" >> $LOG; echo "bench $B"
# new stage-A models (causal; patch 8), then their runs
sub A_causal - VD_ONLY_A=1 VD_A=run12/variants/past_only/tiny_A_20261101 VD_CAUSAL=1; AC=$LAST
sub A_p8 - VD_ONLY_A=1 VD_A=sf_run12_abl_tiny_p8_A_20261101 VD_PATCH=8; AP=$LAST
sub causal_hand $AC VD_A=run12/variants/past_only/tiny_A_20261101 VD_CAUSAL=1 VD_MASK=$HAND:$ALL
sub causal_dend_rep4 $AC VD_A=run12/variants/past_only/tiny_A_20261101 VD_CAUSAL=1 VD_MASK=$FP VD_ER=4
sub p8_hand $AP VD_A=sf_run12_abl_tiny_p8_A_20261101 VD_PATCH=8 VD_MASK=$HAND:$ALL
sub p8_dend_rep4 $AP VD_A=sf_run12_abl_tiny_p8_A_20261101 VD_PATCH=8 VD_MASK=$FP VD_ER=4
# ROI-count ablation (symmetric, patch 16, mask-free stage A run12/stage_A/tiny_A_20261030); ROI 7 never in the loss except rc_k19
sub rc_k0 - VD_MASK=none
sub rc_k1 - VD_MASK=$HAND:15
sub rc_a_k2 - VD_MASK=$HAND:11,15
sub rc_a_k4 - VD_MASK=$HAND:5,11,15,17
sub rc_a_k8 - VD_MASK=$HAND:0,5,9,10,11,15,16,17
sub rc_a_k12 - VD_MASK=$HAND:0,3,5,6,9,10,11,12,14,15,16,17
sub rc_b_k2 - VD_MASK=$HAND:14,15
sub rc_b_k4 - VD_MASK=$HAND:8,13,14,15
sub rc_b_k8 - VD_MASK=$HAND:0,6,8,9,13,14,15,16
sub rc_b_k12 - VD_MASK=$HAND:0,3,4,6,8,9,10,11,13,14,15,16
sub rc_k18 - VD_MASK=$HAND:0,1,2,3,4,5,6,8,9,10,11,12,13,14,15,16,17,18
sub rc_k19 - VD_MASK=$HAND:$ALL

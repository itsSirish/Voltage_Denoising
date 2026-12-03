#!/bin/bash
# 2026-12-02 kernel-size ablation (PI: "is 3x3 enough?"). Same tiny pipeline and recipe as hand19_rep4 (meeting model):
# hand masks (all 19 ROIs), event_repeat 4, stage A shared (run12/stage_A/tiny_A_20261030), A2 + B retrained per run.
#   ctl_k3 : control, identical recipe, 3x3 everywhere (fresh A2 + B: measures run-to-run noise vs hand19_rep4)
#   k1_5   : layer 1 5x5, layers 2-5 3x3
#   kall_5 : all 5 layers 5x5 (reach also ~doubles: confound noted)
set -euo pipefail
P=/scratch/vsp7230/Voltage_Denoising/archive/experiments/3_ablations/2026-11-01_tiny_pipeline_ablations/scripts; cd $P
LOG=/scratch/vsp7230/Voltage_Denoising/archive/experiments/2_pi_questions/2026-12-02_kernel_size_3x3_vs_5x5/scripts/submissions.txt
CHK=$(sbatch --parsable --account=torch_pr_60_general --job-name=vd_kcheck /scratch/vsp7230/Voltage_Denoising/archive/experiments/2_pi_questions/2026-12-02_kernel_size_3x3_vs_5x5/scripts/check.sbatch)
echo "$(date -Is) check job=$CHK" | tee -a $LOG
ALL=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18
ACC=(torch_pr_60_tandon_priority torch_pr_62_tandon_priority torch_pr_60_tandon_advanced); i=0
for spec in "ctl_k3:" "k1_5:--laine_k1 5" "kall_5:--laine_k 5"; do
  name=k_${spec%%:*}; ax=${spec#*:}; a=${ACC[$i]}; i=$((i+1))
  id=$(env VD_NAME=$name VD_MASK=hand:$ALL VD_ER=4 VD_ARCHX="$ax" sbatch --parsable --account=$a --dependency=afterok:$CHK --job-name=vd_abl_$name tiny_pipe.sbatch)
  echo "$(date -Is) $name job=$id acc=$a VD_ARCHX='$ax' VD_MASK=hand:all VD_ER=4 (dep check $CHK)" | tee -a $LOG
done

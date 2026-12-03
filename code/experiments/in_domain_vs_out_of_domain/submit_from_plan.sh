#!/bin/bash
# Submit the gen/gen2 mask-generalisation runs from a plan TSV (reconstructed from submissions.txt of 2026-11-13 / 2026-11-20; the original calls were inline).
# usage: bash submit_from_plan.sh gen_plan_20261113.tsv   (columns: name, VD_MASK, VD_ER, VD_A2, [BX, BSTOP, BEVAL])
#        bash submit_from_plan.sh gen2_plan_20261120.tsv  (columns: name, VD_MASK, VD_A2; ER fixed to 4)
set -euo pipefail
R=/scratch/vsp7230/Voltage_Denoising; D=$R/code/experiments/in_domain_vs_out_of_domain
ACC=(torch_pr_60_tandon_advanced torch_pr_62_tandon_priority torch_pr_60_tandon_priority torch_pr_60_general torch_pr_62_general); i=0
while IFS=$'\t' read -r name mask c3 c4 c5 c6 c7; do
  [ -z "$name" ] && continue
  if [ -n "$c4" ] && [[ "$c4" == run12/* ]]; then er=$c3; a2=$c4; bx=${c5:-}; bstop=${c6:-}; beval=${c7:-}; else er=4; a2=$c3; bx=; bstop=; beval=; fi
  acc=${ACC[$((i % ${#ACC[@]}))]}; i=$((i+1))
  id=$(env VD_NAME=$name VD_MASK=$mask VD_ER=$er VD_A2=$a2 VD_BX="$bx" VD_BSTOP=${bstop:-2} VD_BEVAL="$beval" sbatch --parsable --account=$acc --job-name=vd_abl_$name $R/code/pipelines/train_run12_ablation.sbatch)
  echo "$(date -Is) $name job=$id acc=$acc mask=$mask er=$er a2=$a2" >> $R/experiments/new_runs/submissions_gen.txt; echo "$name $id"
done < "${1:?plan tsv}"

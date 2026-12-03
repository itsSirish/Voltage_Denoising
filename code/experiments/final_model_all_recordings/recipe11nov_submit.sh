#!/bin/bash
# usage: bash submit.sh DS [DS ...]  -> one cpu_short footprint job + GPU training twins on 5 accounts (afterany on the footprint job)
set -euo pipefail
J=/scratch/vsp7230/Voltage_Denoising/code/experiments/final_model_all_recordings; cd $J
i=0
for DS in "$@"; do
  MEM=48G; [ $DS = v1_330 ] && MEM=96G; FA=torch_pr_60_general; [ $((i % 2)) = 1 ] && FA=torch_pr_62_general; i=$((i + 1))
  F=$(sbatch --parsable --export=ALL,DS=$DS --job-name=vd_allfp_$DS --account=$FA --mem=$MEM recipe11nov_footprints.sbatch)
  T=""; for a in torch_pr_60_general torch_pr_60_tandon_advanced torch_pr_60_tandon_priority torch_pr_62_general torch_pr_62_tandon_priority; do
    t=$(sbatch --parsable --export=ALL,DS=$DS --job-name=vd_all_$DS --account=$a --dependency=afterany:$F recipe11nov_train.sbatch 2>/dev/null || echo "fail:$a"); T="$T $t"; done
  echo "$(date -Is) DS=$DS fp=$F train twins:$T" | tee -a submissions.txt
done

#!/bin/bash
# 2026-11-12 ablations of the current recipe (recipe11nov_train.sbatch VAR=...): 3 GPU twins each (flock + done guard, winner cancels twins).
set -euo pipefail; cd /scratch/vsp7230/Voltage_Denoising/code/experiments/final_model_all_recordings
for spec in "$@"; do
  DS=${spec%%:*}; VAR=${spec#*:}; T=""
  for a in torch_pr_60_tandon_advanced torch_pr_62_tandon_priority torch_pr_60_tandon_priority; do
    t=$(timeout 60 sbatch --parsable --export=ALL,DS=$DS,VAR=$VAR --job-name=vd_all_${VAR}_${DS} --account=$a --time=08:00:00 recipe11nov_train.sbatch 2>/dev/null || echo fail); T="$T $t"; done
  echo "$(date -Is) ablation DS=$DS VAR=$VAR twins:$T" | tee -a submissions.txt
done

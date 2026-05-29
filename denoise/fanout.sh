#!/bin/bash
# Fan a single GPU job across the 3 tandon accounts. First to start wins; cancel the dupes.
# Usage: ./fanout.sh <jobtag> <python_script_and_args...>
# Memory-heavy jobs: set AVOID_L40S=1 to exclude l40s (48GB).
TAG="$1"; shift
SB=/scratch/vsp7230/Voltage_Denoising/denoise/gpu_job.sbatch
ACCOUNTS=(torch_pr_60_tandon_priority torch_pr_60_tandon_advanced torch_pr_62_tandon_priority)
# tandon accounts may only use *_tandon partitions; there is no l40s_tandon, so this
# spans h200/h100/a100 (no type constraint among the big GPUs) and avoids l40s for free.
PART="--partition=h200_tandon,h100_tandon,a100_tandon"
for A in "${ACCOUNTS[@]}"; do
  JN="${TAG}_${A##*tandon_}"          # e.g. vdsupinf_priority
  jid=$(sbatch --parsable --account="$A" --job-name="$JN" $PART "$SB" "$@")
  echo "submitted $JN  account=$A  jobid=$jid"
done

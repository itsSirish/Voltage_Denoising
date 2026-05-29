#!/bin/bash
# Submit the same training job across all 3 accounts with NO GPU-type constraint
# (--gres=gpu:1, several GPU partitions), so whichever schedules first wins.
# Then run watch_and_cancel.sh to scancel the duplicates once one starts.
#
# Usage: ./submit_all.sh [support|srdtrans] [aligned_to_session|splatted]
set -e
MODEL=${1:-support}; STAGE=${2:-aligned_to_session}
cd /scratch/vsp7230/Voltage_Denoising/denoise

ACCOUNTS=(torch_pr_60_tandon_priority torch_pr_60_tandon_advanced torch_pr_62_tandon_priority)
PARTS=(h200_tandon h100_tandon a100_tandon)   # "no gpu constraint" = let any type take it
JOBFILE=.last_submitted_jobs
: > $JOBFILE

for ACC in "${ACCOUNTS[@]}"; do
  for P in "${PARTS[@]}"; do
    JID=$(sbatch --parsable \
        --account="$ACC" --partition="$P" --gres=gpu:1 \
        --job-name="vd_${MODEL}_${STAGE}" \
        train_generic.sbatch "$MODEL" "$STAGE" 2>/dev/null) || { echo "skip $ACC/$P (rejected)"; continue; }
    echo "$JID  $ACC  $P"; echo "$JID" >> $JOBFILE
  done
done
echo "Submitted job ids -> $JOBFILE"
echo "Now run:  ./watch_and_cancel.sh"

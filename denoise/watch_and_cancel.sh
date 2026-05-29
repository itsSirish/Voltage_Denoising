#!/bin/bash
# Poll the jobs submitted by submit_all.sh; as soon as ONE is RUNNING,
# scancel all the others (the duplicates). Then exit.
cd /scratch/vsp7230/Voltage_Denoising/denoise
JOBS=$(cat .last_submitted_jobs 2>/dev/null)
[ -z "$JOBS" ] && { echo "no .last_submitted_jobs"; exit 1; }
echo "watching: $JOBS"
while true; do
  RUNNING=""
  for J in $JOBS; do
    ST=$(squeue -h -j "$J" -o "%t" 2>/dev/null)
    [ "$ST" = "R" ] && RUNNING=$J && break
  done
  if [ -n "$RUNNING" ]; then
    echo "job $RUNNING is RUNNING -> cancelling duplicates"
    for J in $JOBS; do [ "$J" != "$RUNNING" ] && scancel "$J" 2>/dev/null && echo "  scancel $J"; done
    echo "kept $RUNNING"; exit 0
  fi
  sleep 20
done

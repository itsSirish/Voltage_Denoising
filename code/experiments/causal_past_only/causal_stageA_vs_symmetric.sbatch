#!/bin/bash
#SBATCH --job-name=vd_causalA
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --time=01:00:00
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=48GB
#SBATCH --gres=gpu:1
#SBATCH --no-requeue
# Past-only vs past+future, temporal branch alone: run the causal stage-A model (t-8..t-1 only, never sees frame t) on held-out
# acq 17 and score it next to the symmetric stage A (t-4..t+4 without t; footprints_20261030/runs/smallT_tiny/stageA_T_00017.tif).
# Tells how much of frame t each window can predict before the blind-spot CNN adds anything.
set -euo pipefail
R=/scratch/vsp7230/Voltage_Denoising; SF=$R/code/dencell; PY=/scratch/vsp7230/miniconda3/envs/torch121/bin/python
DATA=$R/data/run12/recon; EA=run12/variants/past_only/tiny_A_20261101
OUT=$R/experiments/new_runs/causal_hand; TA=$OUT/stageA_T_causal_00017.tif
export PYTHONUNBUFFERED=1 MPLCONFIGDIR=$R/.mplconfig_lb
echo "START $SLURM_JOB_ID $(hostname -s) $(date -Is)"
[ -s $TA ] || { "$PY" -u $SF/infer.py --data_file $DATA/recon_00017_adaptive_yfloor.tif --model_file $R/models/$EA/model_5.pth \
  --norm $R/models/$EA/norm.npz --output_file $TA.partial.tif --batch_size 8 && mv $TA.partial.tif $TA; }
"$PY" -u $R/code/eval/score_one_ruler.py "stageA_causal=$TA" "stageA_symmetric=$R/experiments/new_runs/footprints_nmf/runs/smallT_tiny/stageA_T_00017.tif" \
  --ref $DATA/recon_00017_adaptive_yfloor.tif --roistack $R/data/run12/masks/hand_masks.tif \
  --events_from $R/data/reference_events/oneruler_00017.json --out $OUT/oneruler_stageA_causal_vs_symmetric.json
echo ALL_DONE $(date -Is)

#!/bin/bash
#SBATCH --job-name=vd_deepvidv2_ref
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --time=12:00:00
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=128GB
#SBATCH --gres=gpu:1
#SBATCH --account=torch_pr_62_tandon_priority
#SBATCH --no-requeue
set -euo pipefail
ROOT=/scratch/vsp7230/Voltage_Denoising
PY=/scratch/vsp7230/miniconda3/envs/torch121/bin/python
RUN=$ROOT/key_results/experiments/deepvidv2_reference_20260909
mkdir -p "$RUN"
mkdir "$RUN/.active" || exit 3
trap 'rmdir "$RUN/.active"' EXIT
test ! -e "$RUN/STARTED" || { echo 'Inspect partial run; no automatic overwrite'; exit 4; }
mkdir "$RUN/source" "$RUN/train"
cp -r "$ROOT/external/DeepVIDv2/source" "$ROOT/external/DeepVIDv2/scripts" "$RUN/source/"
cp "$ROOT/external/DeepVIDv2/deepvidv2.py" "$RUN/source/"
git -C "$ROOT/external/DeepVIDv2" rev-parse HEAD > "$RUN/upstream_commit.txt"
# Common aligned reconstruction, full frames, no ROI input/loss. No held-out movie
# is added to this folder. Folder mode triggers the upstream multi-movie defaults.
for acq in 00001 00002 00003 00004 00005 00006 00007 00008 00009 00010 00011 00012 00013 00014 00015 00016; do
  p=$ROOT/data/run12/recon/recon_${acq}_adaptive_yfloor.tif
  test -s "$p"
  ln -s "$p" "$RUN/train/${acq}.tif"
done
export PYTHONUNBUFFERED=1
export MPLCONFIGDIR=$RUN/mplconfig
export OMP_NUM_THREADS=8
mkdir -p "$MPLCONFIGDIR"
date -Is > "$RUN/STARTED"
cd "$RUN/source"
# Reference baseline: all upstream training defaults, including nonzero
# regularization, 3 COMPLETE passes (not 3 optimizer steps), and full frames.
# Further training must be based on the resulting curve, not called converged here.
"$PY" -u -m deepvidv2 train --noisy "$RUN/train" --model reference
test -s results/reference/checkpoint/checkpoint_final.ckpt
date -Is > "$RUN/REFERENCE_SCHEDULE_COMPLETE"
"$PY" -u -m deepvidv2 inference \
  --noisy "$ROOT/data/run12/recon/recon_00017_adaptive_yfloor.tif" \
  --model reference --output-file "$RUN/denoised_00017.tif"
date -Is > "$RUN/INFERENCE_COMPLETE_UNVALIDATED"

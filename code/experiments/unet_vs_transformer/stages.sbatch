#!/bin/bash
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --time=02:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=64GB
#SBATCH --gres=gpu:1
#SBATCH --no-requeue
# 2026-11-17 transformer vs U-Net at each training stage (Run12 held-out acq 17): A = temporal network only (blind, pixel loss),
# A2 = + blind-spot CNN (pixel loss only), B = + cell terms (hand masks). Movies on $TMPDIR, scores kept.
set -uo pipefail
R=/scratch/vsp7230/Voltage_Denoising; SF=$R/code/dencell; PY=/scratch/vsp7230/miniconda3/envs/torch121/bin/python; O=$R/experiments/new_runs/unet_vs_transformer
exec 9>$O/stages.lock; flock -n 9 || { echo DUPLICATE; exit 0; }
DATA=$R/data/run12/recon/recon_00017_adaptive_yfloor.tif; D=$TMPDIR/den; mkdir -p $D; M=""
for spec in "transformer_A|run12/stage_A/tiny_A_20261030|5" "transformer_A2|run12/hand_masks/tiny_A2_20261101|2" "unet_A|run12/variants/unet_temporal/unet_A_20261117|5" "unet_A2|run12/variants/unet_temporal/unet_A2_hand_20261117|2" ${EXTRA:-}; do
  IFS='|' read N E EP <<< "$spec"; [ -s $R/models/$E/model_$EP.pth ] || { echo "missing $E model_$EP"; continue; }
  $PY -u $SF/infer.py --data_file $DATA --model_file $R/models/$E/model_$EP.pth --norm $R/models/$E/norm.npz --output_file $D/$N.tif --batch_size 8 2>&1 | tail -1; M="$M $N=$D/$N.tif"; done
RU=$R/archive/experiments/3_ablations/2026-11-01_tiny_pipeline_ablations/outputs/runs; M="$M transformer_B_hand=$RU/hand19_rep4/denoised_00017_ep2.tif unet_B_hand=$RU/unet_k4_hand/denoised_00017_ep2.tif"
for x in unet_k4_nmfco unet_k30_hand; do [ -s $RU/$x/denoised_00017_ep2.tif ] && M="$M ${x}_B=$RU/$x/denoised_00017_ep2.tif"; done
[ -s $RU/nmf_cofire_rep4/denoised_00017_ep2.tif ] && M="$M transformer_B_nmfco=$RU/nmf_cofire_rep4/denoised_00017_ep2.tif"
$PY -u $R/code/eval/score_one_ruler.py $M --ref $DATA --roistack $R/data/run12/masks/hand_masks.tif --events_from $R/data/reference_events/oneruler_00017.json --out $O/oneruler_stages.json 2>&1 | grep -E " bg "
sed 's#support_cmp_20261113/extra.json#unet_20261117/extra_stages.json#' $R/code/experiments/baselines/compare_extra.py > $R/code/experiments/unet_vs_transformer/extra_stages.py
$PY -u $R/code/experiments/unet_vs_transformer/extra_stages.py $M | grep -vE "^raw"; echo STAGES_DONE

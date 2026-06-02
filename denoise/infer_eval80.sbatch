#!/bin/bash
#SBATCH --job-name=vd_infeval80
#SBATCH --output=/scratch/sd5963/slurm_logs/%x.%j.out
#SBATCH --time=04:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=48GB
#SBATCH --gres=gpu:1
#SBATCH --partition=l40s_public
#SBATCH --account=torch_pr_62_tandon_priority
#SBATCH --mail-type=END,FAIL
#SBATCH --mail-user=sd5963@nyu.edu
#SBATCH --no-requeue
# Denoise + eval the 8 HELD-OUT trials with a final 80-trial checkpoint.
# Submit: sbatch --dependency=afterok:<trainjob> infer_eval80.sbatch <method> <stage>
#   method = support | vit     stage = splatted | splatted_aligned
set -e
METHOD=${1:?need method: support|vit}
STAGE=${2:?need stage: splatted|splatted_aligned}
ROOT=/scratch/sd5963/voltage_denoising_2026/denoise
DATA=/scratch/sd5963/voltage_denoising_2026/data
SIF=/scratch/sd5963/containers/w2v2_cuda_cu128_np2.sif
HOLDOUT="00010 00020 00030 00040 00050 00060 00070 00080"

# stage -> source-tif suffix
if [ "$STAGE" = "splatted" ]; then SUF="_splatted.tif"; else SUF="_splatted_aligned.tif"; fi

if [ "$METHOD" = "support" ]; then
  SM=$ROOT/results_support_${STAGE}_80/saved_models/vd_${STAGE}_80
  CKPT=$(ls $SM/model_*.pth 2>/dev/null | grep -vE "_batch_" | sort -V | tail -1)
  OUTDIR=$ROOT/results_support_${STAGE}_80
else
  EXP=$ROOT/results_vit/${VD_VIT_EXP:-vit_${STAGE}_80}
  CKPT=$(ls $EXP/model_*.pth 2>/dev/null | sort -V | tail -1)
  OUTDIR=$EXP
fi
echo "[infeval80] method=$METHOD stage=$STAGE ckpt=$CKPT $(date -Is)"
[ -z "$CKPT" ] && { echo "no checkpoint found"; exit 1; }

for ACQ in $HOLDOUT; do
  RAW=$(ls $DATA/*${ACQ}${SUF} 2>/dev/null | head -1)
  [ -z "$RAW" ] && { echo "[infeval80] acq $ACQ: source $SUF not found, skip"; continue; }
  OUT=$OUTDIR/denoised_heldout_${ACQ}.tif
  echo "===== HELD-OUT acq $ACQ ($METHOD/$STAGE) ====="
  if [ "$METHOD" = "support" ]; then
    singularity exec --nv "$SIF" bash -c "
      cd $ROOT && \
      python3 -u infer_support.py --data_file $RAW --model_file $CKPT --output_file $OUT \
        --mid_channels 64 128 256 512 1024 --bs_size 3 --batch_size 16 && \
      echo '--- EVAL acq $ACQ ---' && \
      python3 -u eval_denoise.py --raw $RAW --den $OUT"
  else
    singularity exec --nv "$SIF" bash -c "
      cd $ROOT/vit && \
      python3 -u infer.py --data_file $RAW --model_file $CKPT --norm $EXP/norm.npz \
        --output_file $OUT --batch_size 32 && \
      echo '--- EVAL acq $ACQ (ViT subthreshold; spikes expected in residual) ---' && \
      cd $ROOT && python3 -u eval_denoise.py --raw $RAW --den $OUT"
  fi
done
echo "[infeval80] DONE method=$METHOD stage=$STAGE $(date -Is)"

#!/bin/bash
#SBATCH --job-name=vd_chaingif100
#SBATCH --output=/scratch/sd5963/slurm_logs/%x.%j.out
#SBATCH --time=01:00:00
#SBATCH --cpus-per-task=4
#SBATCH --mem=24GB
#SBATCH --gres=gpu:1
#SBATCH --partition=l40s_public
#SBATCH --account=torch_pr_62_tandon_priority
#SBATCH --mail-type=END,FAIL
#SBATCH --mail-user=sd5963@nyu.edu
#SBATCH --no-requeue
# Full-chain GIF for a HELD-OUT test trial using the CURRENT 100-epoch-chain
# checkpoints (SUPPORT model_99 final; ViT latest model_*). Infers the single
# acq on demand (skips if already present), then renders the 6-panel chain GIF.
# Submit: sbatch make_chain_gif100.sbatch <stage> [vit_exp] [tag] [acq]
#   stage   = splatted | splatted_aligned
#   vit_exp = ViT exp dir under results_vit/ (default vit_<stage>_100)
#   tag     = GIF name suffix (default heldout100_<stage>)
set -e
STAGE=${1:?need stage: splatted|splatted_aligned}
VIT_EXP=${2:-vit_${STAGE}_100}
TAG=${3:-heldout100_${STAGE}}
ACQ=${4:-00050}
REPO=/scratch/sd5963/voltage_denoising_2026
ROOT=$REPO/denoise
DATA=$REPO/data
SIF=/scratch/sd5963/containers/w2v2_cuda_cu128_np2.sif

if [ "$STAGE" = "splatted" ]; then SUF="_splatted.tif"; else SUF="_splatted_aligned.tif"; fi
RAW=$(ls $DATA/*${ACQ}${SUF} 2>/dev/null | head -1)
[ -z "$RAW" ] && { echo "source $SUF for acq $ACQ not found"; exit 1; }

SM=$ROOT/results_support_${STAGE}_100/saved_models/vd_${STAGE}_100
# VD_SUP_CKPT lets us pin a specific SUPPORT epoch (e.g. last pre-divergence ckpt);
# otherwise take the latest by version sort.
if [ -n "$VD_SUP_CKPT" ]; then SUP_CKPT=$SM/$VD_SUP_CKPT; \
  else SUP_CKPT=$(ls $SM/model_*.pth 2>/dev/null | grep -vE "_batch_" | sort -V | tail -1); fi
SUP_OUT=$ROOT/results_support_${STAGE}_100/denoised_chain_${ACQ}.tif

VEXP=$ROOT/results_vit/$VIT_EXP
VIT_CKPT=$(ls $VEXP/model_*.pth 2>/dev/null | grep -vE "_batch_" | sort -V | tail -1)
VIT_OUT=$VEXP/denoised_chain_${ACQ}.tif

echo "[chaingif100] stage=$STAGE vit_exp=$VIT_EXP tag=$TAG acq=$ACQ $(date -Is)"
echo "  raw=$RAW"
echo "  sup_ckpt=$SUP_CKPT -> $SUP_OUT"
echo "  vit_ckpt=$VIT_CKPT -> $VIT_OUT"
[ -z "$SUP_CKPT" ] && { echo "no SUPPORT checkpoint"; exit 1; }
[ -z "$VIT_CKPT" ] && { echo "no ViT checkpoint"; exit 1; }

# --- SUPPORT inference (skip if already present) ---
if [ -f "$SUP_OUT" ]; then
  echo "[chaingif100] SUPPORT output exists, reuse $SUP_OUT"
else
  singularity exec --nv "$SIF" bash -c "
    cd $ROOT && python3 -u infer_support.py --data_file $RAW --model_file $SUP_CKPT \
      --output_file $SUP_OUT --mid_channels 64 128 256 512 1024 --bs_size 3 --batch_size 16"
fi

# --- ViT inference (skip if already present) ---
if [ -f "$VIT_OUT" ]; then
  echo "[chaingif100] ViT output exists, reuse $VIT_OUT"
else
  singularity exec --nv "$SIF" bash -c "
    cd $ROOT/vit && python3 -u infer.py --data_file $RAW --model_file $VIT_CKPT \
      --norm $VEXP/norm.npz --output_file $VIT_OUT --batch_size 32"
fi

# --- chain GIF ---
singularity exec --nv "$SIF" bash -c "
  cd $REPO && python3 -u make_chain_gif.py --acq ${ACQ} \
    --sup $SUP_OUT --vit $VIT_OUT --sup_trim 30 \
    --input_stage ${STAGE} --tag ${TAG}"
echo "[chaingif100] DONE -> figs/movie_chain_${ACQ}_${TAG}.gif $(date -Is)"

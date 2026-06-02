#!/bin/bash
#SBATCH --job-name=vd_chaingif80
#SBATCH --output=/scratch/sd5963/slurm_logs/%x.%j.out
#SBATCH --time=00:40:00
#SBATCH --cpus-per-task=4
#SBATCH --mem=24GB
#SBATCH --gres=gpu:1
#SBATCH --partition=l40s_public
#SBATCH --account=torch_pr_62_tandon_priority
#SBATCH --mail-type=END,FAIL
#SBATCH --mail-user=sd5963@nyu.edu
#SBATCH --no-requeue
# Full-chain GIF for a HELD-OUT trial using the 80-trial denoised outputs.
# Submit: sbatch --dependency=afterok:<vit_eval>:<sup_eval> make_chain_gif80.sbatch <stage> [acq]
#   stage = splatted | splatted_aligned
set -e
STAGE=${1:?need stage: splatted|splatted_aligned}
ACQ=${2:-00050}
REPO=/scratch/sd5963/voltage_denoising_2026
SIF=/scratch/sd5963/containers/w2v2_cuda_cu128_np2.sif
SUP=$REPO/denoise/results_support_${STAGE}_80/denoised_heldout_${ACQ}.tif
VIT=$REPO/denoise/results_vit/vit_${STAGE}_80/denoised_heldout_${ACQ}.tif
echo "[chaingif80] stage=$STAGE acq=$ACQ $(date -Is)"
echo "  sup=$SUP  vit=$VIT"
[ -f "$SUP" ] || { echo "missing SUPPORT output $SUP"; exit 1; }
[ -f "$VIT" ] || { echo "missing ViT output $VIT"; exit 1; }

singularity exec --nv "$SIF" bash -c "
  cd $REPO && python3 -u make_chain_gif.py --acq ${ACQ} \
    --sup $SUP --vit $VIT --sup_trim 30 \
    --input_stage ${STAGE} --tag heldout_${STAGE}
"
echo "[chaingif80] DONE -> figs/movie_chain_${ACQ}_heldout_${STAGE}.gif $(date -Is)"

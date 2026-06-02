#!/bin/bash
#SBATCH --job-name=vd_roits
#SBATCH --output=/scratch/sd5963/slurm_logs/%x.%j.out
#SBATCH --time=00:30:00
#SBATCH --cpus-per-task=4
#SBATCH --mem=24GB
#SBATCH --gres=gpu:1
#SBATCH --partition=l40s_public
#SBATCH --account=torch_pr_62_tandon_priority
#SBATCH --mail-type=END,FAIL
#SBATCH --mail-user=sd5963@nyu.edu
#SBATCH --no-requeue
# 19-ROI time-series across all 5 approaches for one trial (interactive HTML + PNG).
# Submit: sbatch make_roi_ts.sbatch <stage> [acq]
set -e
STAGE=${1:-splatted_aligned}
ACQ=${2:-00050}
REPO=/scratch/sd5963/voltage_denoising_2026
SIF=/scratch/sd5963/containers/w2v2_cuda_cu128_np2.sif
SUP=$REPO/denoise/results_support_${STAGE}_100/denoised_chain_${ACQ}.tif
VIT=$REPO/denoise/results_vit/vit_${STAGE}_100/denoised_chain_${ACQ}.tif
echo "[roits] stage=$STAGE acq=$ACQ sup=$SUP vit=$VIT $(date -Is)"
[ -f "$SUP" ] || { echo "missing SUPPORT $SUP"; exit 1; }
[ -f "$VIT" ] || { echo "missing ViT $VIT"; exit 1; }
singularity exec --nv "$SIF" bash -c "
  cd $REPO && python3 -u make_roi_timeseries.py --acq ${ACQ} --stage ${STAGE} \
    --sup $SUP --vit $VIT --sup_trim 30 --mode dff"
echo "[roits] DONE $(date -Is)"

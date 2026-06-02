#!/bin/bash
#SBATCH --job-name=vd_chaintraces
#SBATCH --output=/scratch/sd5963/slurm_logs/%x.%j.out
#SBATCH --time=01:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=32GB
#SBATCH --partition=cpu_short
#SBATCH --account=torch_pr_62_tandon_priority
#SBATCH --mail-type=END,FAIL
#SBATCH --mail-user=sd5963@nyu.edu
#SBATCH --no-requeue
# CPU-only version of make_chain_traces.sbatch (the GIF script uses no GPU), so it
# does not compete with GPU training jobs for the per-user GPU quota.
# Submit: sbatch make_chain_traces_cpu.sbatch <stage> [vit_exp] [tag] [acq] [step] [win_s] [perframe_norm 0|1]
set -e
STAGE=${1:-splatted_aligned}
VIT_EXP=${2:-vit_${STAGE}_100}
TAG=${3:-heldout100_${STAGE}}
ACQ=${4:-00050}
STEP=${5:-8}
WIN=${6:-1.0}
PFN=${7:-0}
ROIS=${8:-auto}
[ "$PFN" = "1" ] && PFN_FLAG="--perframe_norm" || PFN_FLAG=""
REPO=/scratch/sd5963/voltage_denoising_2026
ROOT=$REPO/denoise
SIF=/scratch/sd5963/containers/w2v2_cuda_cu128_np2.sif
SUP=$ROOT/results_support_${STAGE}_100/denoised_chain_${ACQ}.tif
VIT=$ROOT/results_vit/${VIT_EXP}/denoised_chain_${ACQ}.tif
echo "[chaintraces-cpu] stage=$STAGE vit_exp=$VIT_EXP tag=$TAG acq=$ACQ step=$STEP win=$WIN pfn=$PFN $(date -Is)"
[ -f "$SUP" ] || { echo "missing SUPPORT $SUP"; exit 1; }
[ -f "$VIT" ] || { echo "missing ViT $VIT"; exit 1; }
singularity exec "$SIF" bash -c "
  cd $REPO && python3 -u make_chain_traces_gif.py --acq ${ACQ} \
    --sup $SUP --vit $VIT --sup_trim 30 --input_stage ${STAGE} --tag ${TAG} \
    --step ${STEP} --win_s ${WIN} --rois ${ROIS} ${PFN_FLAG}"
echo "[chaintraces-cpu] DONE $(date -Is)"

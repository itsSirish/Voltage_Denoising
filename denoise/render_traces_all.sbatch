#!/bin/bash
#SBATCH --job-name=vd_rendtraces
#SBATCH --output=/scratch/sd5963/slurm_logs/%x.%j.out
#SBATCH --time=01:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=64GB
#SBATCH --partition=cpu_short
#SBATCH --account=torch_pr_62_tandon_priority
#SBATCH --mail-type=END,FAIL
#SBATCH --mail-user=sd5963@nyu.edu
#SBATCH --no-requeue
# RENDER-ONLY (no GPU): build the all-variants chain+traces GIF from the
# denoised_tracescmp tifs already on disk (made by make_chain_traces_all.sbatch).
# Submit: sbatch render_traces_all.sbatch [acq]
set -e
ACQ=${1:-00050}
REPO=/scratch/sd5963/voltage_denoising_2026
ROOT=$REPO/denoise
SIF=/scratch/sd5963/containers/w2v2_cuda_cu128_np2.sif

VARIANTS=(
  "vit_splatted_100:ViT scratch·splatted:#d62728"
  "vit_splatted_aligned_100:ViT scratch·aligned:#9467bd"
  "vit_splatted_aligned_pre_100:ViT pretrained·aligned:#8c564b"
  "vit_splatted_aligned_mt_pre_100:ViT multitask+pre·aligned:#17becf"
)
SUP=$ROOT/results_support_splatted_aligned_100/denoised_chain_${ACQ}.tif
[ -f "$SUP" ] || { echo "missing SUPPORT $SUP"; exit 1; }
DEN_JSON="[{\"label\":\"SUPPORT ep33·aligned\",\"path\":\"$SUP\",\"trim\":30,\"color\":\"#ff7f0e\"}"
for v in "${VARIANTS[@]}"; do
  IFS=":" read -r EXP LBL COLOR <<< "$v"
  VEXP=$ROOT/results_vit/$EXP
  OUT=$VEXP/denoised_tracescmp_${ACQ}.tif
  [ -f "$OUT" ] || { echo "missing $OUT (run make_chain_traces_all.sbatch first)"; exit 1; }
  CKPT=$(ls $VEXP/model_*.pth 2>/dev/null | grep -vE "_batch_" | sort -V | tail -1)
  EP=$(basename "$CKPT" .pth | sed 's/model_//')
  DEN_JSON="$DEN_JSON,{\"label\":\"$LBL (ep$EP)\",\"path\":\"$OUT\",\"trim\":0,\"color\":\"$COLOR\"}"
done
DEN_JSON="$DEN_JSON]"
echo "[rendtraces] den_json=$DEN_JSON"

singularity exec "$SIF" bash -c "
  cd $REPO && python3 -u make_chain_traces_gif.py --acq ${ACQ} \
    --den_json '$DEN_JSON' --input_stage splatted_aligned \
    --tag heldout100_allvariants --step 8 --win_s 999 --rois 5,16,17 \
    --note 'all ViT variants vs SUPPORT (latest ckpts), acq ${ACQ} held-out, full trial'"
echo "[rendtraces] DONE -> figs/movie_chain_traces_${ACQ}_heldout100_allvariants.gif $(date -Is)"

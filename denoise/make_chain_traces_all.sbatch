#!/bin/bash
#SBATCH --job-name=vd_tracesall
#SBATCH --output=/scratch/sd5963/slurm_logs/%x.%j.out
#SBATCH --time=03:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=48GB
#SBATCH --gres=gpu:1
#SBATCH --partition=l40s_public
#SBATCH --account=torch_pr_62_tandon_priority
#SBATCH --mail-type=END,FAIL
#SBATCH --mail-user=sd5963@nyu.edu
#SBATCH --no-requeue
# Chain + ANIMATED-traces GIF comparing ALL ViT variants + SUPPORT on one held-out
# trial (acq 00050). Re-infers each ViT variant at its CURRENT latest checkpoint so
# the comparison is co-epoch-honest; reuses the SUPPORT model_33 (last finite, pre-NaN)
# output already on disk. Renders 3 input stages + SUPPORT + 4 ViT trace strips.
# Submit: sbatch make_chain_traces_all.sbatch [acq]
set -e
ACQ=${1:-00050}
REPO=/scratch/sd5963/voltage_denoising_2026
ROOT=$REPO/denoise
DATA=$REPO/data
SIF=/scratch/sd5963/containers/w2v2_cuda_cu128_np2.sif

raw_for () {                      # raw_for <stage> -> path to that stage's acq tif
  if [ "$1" = "splatted" ]; then ls $DATA/*${ACQ}_splatted.tif | head -1
  else ls $DATA/*${ACQ}_splatted_aligned.tif | head -1; fi
}

# exp_dir : stage : short label : color   (the 4 ViT variants of the 100-ep round)
VARIANTS=(
  "vit_splatted_100:splatted:ViT scratch·splatted:#d62728"
  "vit_splatted_aligned_100:splatted_aligned:ViT scratch·aligned:#9467bd"
  "vit_splatted_aligned_pre_100:splatted_aligned:ViT pretrained·aligned:#8c564b"
  "vit_splatted_aligned_mt_pre_100:splatted_aligned:ViT multitask+pre·aligned:#17becf"
)

# --- SUPPORT (reuse existing model_33 output; co-registered, finite) ---
SUP=$ROOT/results_support_splatted_aligned_100/denoised_chain_${ACQ}.tif
[ -f "$SUP" ] || { echo "missing SUPPORT $SUP"; exit 1; }
DEN_JSON="[{\"label\":\"SUPPORT ep33·aligned\",\"path\":\"$SUP\",\"trim\":30,\"color\":\"#ff7f0e\"}"

# --- ViT variants: infer acq at latest ckpt -> dedicated tracescmp output ---
for v in "${VARIANTS[@]}"; do
  IFS=":" read -r EXP STAGE LBL COLOR <<< "$v"
  VEXP=$ROOT/results_vit/$EXP
  CKPT=$(ls $VEXP/model_*.pth 2>/dev/null | grep -vE "_batch_" | sort -V | tail -1)
  [ -z "$CKPT" ] && { echo "no ckpt for $EXP, skipping"; continue; }
  EP=$(basename "$CKPT" .pth | sed 's/model_//')
  RAW=$(raw_for "$STAGE")
  OUT=$VEXP/denoised_tracescmp_${ACQ}.tif
  echo "[tracesall] $EXP ckpt=$(basename $CKPT) (ep$EP) stage=$STAGE -> $OUT $(date -Is)"
  if [ -f "$OUT" ]; then
    echo "[tracesall] output exists, reuse $OUT"
  else
    singularity exec --nv "$SIF" bash -c "
      cd $ROOT/vit && python3 -u infer.py --data_file $RAW --model_file $CKPT \
        --norm $VEXP/norm.npz --output_file $OUT --batch_size 32"
  fi
  DEN_JSON="$DEN_JSON,{\"label\":\"$LBL (ep$EP)\",\"path\":\"$OUT\",\"trim\":0,\"color\":\"$COLOR\"}"
done
DEN_JSON="$DEN_JSON]"
echo "[tracesall] den_json=$DEN_JSON"

# --- render the combined chain+traces GIF ---
singularity exec "$SIF" bash -c "
  cd $REPO && python3 -u make_chain_traces_gif.py --acq ${ACQ} \
    --den_json '$DEN_JSON' --input_stage splatted_aligned \
    --tag heldout100_allvariants --step 8 --win_s 1.0 --rois 5,16,17 \
    --note 'all ViT variants vs SUPPORT (latest ckpts), acq ${ACQ} held-out'"
echo "[tracesall] DONE -> figs/movie_chain_traces_${ACQ}_heldout100_allvariants.gif $(date -Is)"

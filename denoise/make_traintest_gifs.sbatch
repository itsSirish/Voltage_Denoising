#!/bin/bash
#SBATCH --job-name=vd_ttgifs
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
# Train/test chain GIFs for all 5 grid models, both input stages.
#   TRAIN (in-sample) acq 00011, 00021  -> need fresh inference
#   TEST  (held-out)  acq 00010, 00020  -> denoised tifs already exist
# Output: figs/movie_chain_<ACQ>_<split>_<stage>[_pre].gif
set -e
REPO=/scratch/sd5963/voltage_denoising_2026
ROOT=$REPO/denoise
DATA=$REPO/data
SIF=/scratch/sd5963/containers/w2v2_cuda_cu128_np2.sif
TRAIN_ACQS="00011 00021"
TEST_ACQS="00010 00020"

echo "[ttgifs] host=$(hostname) $(date -Is)"
nvidia-smi --query-gpu=name --format=csv,noheader || true

raw_for() {  # $1=acq $2=stage
  if [ "$2" = "splatted" ]; then ls $DATA/*${1}_splatted.tif | head -1
  else ls $DATA/*${1}_splatted_aligned.tif | head -1; fi
}
sup_ckpt() { echo $ROOT/results_support_${1}_80/saved_models/vd_${1}_80/model_2.pth; }
vit_dir()  { echo $ROOT/results_vit/vit_${1}_80; }                 # $1=stage
vit_pre_dir() { echo $ROOT/results_vit/vit_splatted_aligned_80_pre; }

# ---------- 1) fresh inference on the 2 TRAIN trials ----------
for STAGE in splatted splatted_aligned; do
  SCK=$(sup_ckpt $STAGE); SOUTD=$ROOT/results_support_${STAGE}_80
  VD=$(vit_dir $STAGE)
  for ACQ in $TRAIN_ACQS; do
    RAW=$(raw_for $ACQ $STAGE)
    echo "===== TRAIN infer acq $ACQ stage $STAGE ====="
    # SUPPORT
    SOUT=$SOUTD/denoised_train_${ACQ}.tif
    if [ ! -f "$SOUT" ]; then
      singularity exec --nv "$SIF" bash -c "cd $ROOT && python3 -u infer_support.py \
        --data_file $RAW --model_file $SCK --output_file $SOUT \
        --mid_channels 64 128 256 512 1024 --bs_size 3 --batch_size 16"
    else echo "  SUPPORT $SOUT exists, skip"; fi
    # ViT (scratch)
    VOUT=$VD/denoised_train_${ACQ}.tif
    if [ ! -f "$VOUT" ]; then
      singularity exec --nv "$SIF" bash -c "cd $ROOT/vit && python3 -u infer.py \
        --data_file $RAW --model_file $VD/model_2.pth --norm $VD/norm.npz \
        --output_file $VOUT --batch_size 32"
    else echo "  ViT $VOUT exists, skip"; fi
  done
done
# ViT pretrained on TRAIN (splatted_aligned only)
VPD=$(vit_pre_dir)
for ACQ in $TRAIN_ACQS; do
  RAW=$(raw_for $ACQ splatted_aligned)
  VOUT=$VPD/denoised_train_${ACQ}.tif
  echo "===== TRAIN infer acq $ACQ ViT-pretrained (aligned) ====="
  if [ ! -f "$VOUT" ]; then
    singularity exec --nv "$SIF" bash -c "cd $ROOT/vit && python3 -u infer.py \
      --data_file $RAW --model_file $VPD/model_2.pth --norm $VPD/norm.npz \
      --output_file $VOUT --batch_size 32"
  else echo "  ViT-pre $VOUT exists, skip"; fi
done

# ---------- 2) render all GIFs ----------
gif() {  # $1=acq $2=stage $3=split $4=sup_tif $5=vit_tif $6=tagsuffix
  echo "----- GIF acq $1 stage $2 split $3 ${6} -----"
  singularity exec --nv "$SIF" bash -c "cd $REPO && python3 -u make_chain_gif.py \
    --acq $1 --sup $4 --vit $5 --sup_trim 30 \
    --input_stage $2 --tag ${3}_${2}${6}"
}

for STAGE in splatted splatted_aligned; do
  SOUTD=$ROOT/results_support_${STAGE}_80; VD=$(vit_dir $STAGE)
  # TRAIN
  for ACQ in $TRAIN_ACQS; do
    gif $ACQ $STAGE train $SOUTD/denoised_train_${ACQ}.tif $VD/denoised_train_${ACQ}.tif ""
  done
  # TEST (use existing held-out outputs)
  for ACQ in $TEST_ACQS; do
    gif $ACQ $STAGE test $SOUTD/denoised_heldout_${ACQ}.tif $VD/denoised_heldout_${ACQ}.tif ""
  done
done
# pretrained ViT GIFs (splatted_aligned only): SUPPORT panel = aligned SUPPORT, ViT panel = pretrained
SAOUTD=$ROOT/results_support_splatted_aligned_80
for ACQ in $TRAIN_ACQS; do
  gif $ACQ splatted_aligned train $SAOUTD/denoised_train_${ACQ}.tif $VPD/denoised_train_${ACQ}.tif "_pre"
done
for ACQ in $TEST_ACQS; do
  gif $ACQ splatted_aligned test $SAOUTD/denoised_heldout_${ACQ}.tif $VPD/denoised_heldout_${ACQ}.tif "_pre"
done

echo "[ttgifs] DONE $(date -Is)"
ls -la $REPO/figs/movie_chain_*_train_*.gif $REPO/figs/movie_chain_*_test_*.gif 2>/dev/null

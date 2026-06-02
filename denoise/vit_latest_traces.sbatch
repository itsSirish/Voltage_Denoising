#!/bin/bash
#SBATCH --job-name=vd_vitlatest
#SBATCH --output=/scratch/sd5963/slurm_logs/%x.%j.out
#SBATCH --time=01:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=48GB
#SBATCH --gres=gpu:1
#SBATCH --partition=h200_tandon
#SBATCH --account=torch_pr_60_tandon_advanced
#SBATCH --mail-type=END,FAIL
#SBATCH --mail-user=sd5963@nyu.edu
#SBATCH --no-requeue
# Re-run ViT inference on acq 00050 with the LATEST checkpoint of <exp>, then render
# the chain+traces GIF (global intensity norm, pinned ROIs). Runs on h200/account-60
# so it does not compete with the l40s/account-62 ViT training chains.
# Submit: sbatch vit_latest_traces.sbatch <exp> <tag>
set -e
EXP=${1:?need vit exp, e.g. vit_splatted_aligned_100}
TAG=${2:?need output tag}
STAGE=splatted_aligned; ACQ=00050
REPO=/scratch/sd5963/voltage_denoising_2026
ROOT=$REPO/denoise
SIF=/scratch/sd5963/containers/w2v2_cuda_cu128_np2.sif
VEXP=$ROOT/results_vit/$EXP
CKPT=$(ls $VEXP/model_*.pth 2>/dev/null | grep -vE "_batch_" | sort -V | tail -1)
EP=$(basename "$CKPT" .pth | sed 's/model_//')
RAW=$(ls $REPO/data/*${ACQ}_splatted_aligned.tif | head -1)
VITOUT=$VEXP/denoised_chain_${ACQ}.tif
SUP=$ROOT/results_support_${STAGE}_100/denoised_chain_${ACQ}.tif
echo "[vitlatest] exp=$EXP ckpt=$CKPT (ep$EP) tag=$TAG $(date -Is)"
[ -z "$CKPT" ] && { echo "no ViT ckpt"; exit 1; }
[ -f "$SUP" ] || { echo "missing SUPPORT $SUP"; exit 1; }

singularity exec --nv "$SIF" bash -c "
  cd $ROOT/vit && python3 -u infer.py --data_file $RAW --model_file $CKPT \
    --norm $VEXP/norm.npz --output_file $VITOUT --batch_size 32"

singularity exec "$SIF" bash -c "
  cd $REPO && python3 -u make_chain_traces_gif.py --acq ${ACQ} \
    --sup $SUP --vit $VITOUT --sup_trim 30 --input_stage ${STAGE} --tag ${TAG} \
    --step 8 --win_s 1.0 --rois 5,16,17 --note 'SUPPORT ep33 / ViT ep'${EP}', global norm'"
echo "[vitlatest] DONE -> figs/movie_chain_traces_${ACQ}_${TAG}.gif $(date -Is)"

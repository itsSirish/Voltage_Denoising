#!/bin/bash
#SBATCH --job-name=vd_vit80
#SBATCH --output=/scratch/sd5963/slurm_logs/%x.%j.out
#SBATCH --time=14:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=64GB
#SBATCH --gres=gpu:1
#SBATCH --partition=l40s_public
#SBATCH --account=torch_pr_62_tandon_priority
#SBATCH --mail-type=END,FAIL
#SBATCH --mail-user=sd5963@nyu.edu
#SBATCH --no-requeue
# MAE-ST center-frame (subthreshold) ViT denoiser, trained on 72/80 trials
# (holdout 10,20,...,80). Lazy dataset reads frames on demand (low RAM).
# Usage: sbatch train_vit80.sbatch <stage> [epochs]
#   stage = splatted | splatted_aligned
set -e
STAGE=${1:?need stage: splatted|splatted_aligned}
EPOCHS=${2:-3}
EXTRA="${*:3}"                                   # passthrough, e.g. --pretrained
EXP=${VD_VIT_EXP:-vit_${STAGE}_80}               # override exp name for ablations
ROOT=/scratch/sd5963/voltage_denoising_2026/denoise
SIF=/scratch/sd5963/containers/w2v2_cuda_cu128_np2.sif

# 72 training acqs = 00001..00080 minus holdout {10,20,30,40,50,60,70,80}
HOLD=" 00010 00020 00030 00040 00050 00060 00070 00080 "
ACQS=""
for i in $(seq 1 80); do
  a=$(printf "000%02d" "$i")
  case "$HOLD" in *" $a "*) continue;; esac
  ACQS="${ACQS:+$ACQS,}$a"
done

echo "[vd_vit80] host=$(hostname) stage=$STAGE epochs=$EPOCHS exp=$EXP extra='$EXTRA' $(date -Is)"
echo "[vd_vit80] train acqs (72): $ACQS"
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader || true

singularity exec --nv "$SIF" bash -c "
  export HF_HOME=/scratch/sd5963/.huggingface && \
  cd $ROOT/vit && \
  python3 -u train.py --stage ${STAGE} --acqs ${ACQS} --k 4 \
    --epochs ${EPOCHS} --batch_size 8 --lr 2e-4 --amp \
    --exp ${EXP} --workers 8 ${EXTRA}
"
echo "[vd_vit80] DONE stage=$STAGE $(date -Is)"

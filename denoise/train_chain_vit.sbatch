#!/bin/bash
#SBATCH --job-name=vd_vit_chain
#SBATCH --output=/scratch/sd5963/slurm_logs/%x.%j.out
#SBATCH --time=15:30:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=64GB
#SBATCH --gres=gpu:1
#SBATCH --partition=l40s_public
#SBATCH --account=torch_pr_62_tandon_priority
#SBATCH --mail-type=END,FAIL
#SBATCH --mail-user=sd5963@nyu.edu
#SBATCH --no-requeue
# Resumable 100-epoch ViT training. Trains until the wall limit, checkpoints every
# epoch (last.ckpt = model+opt+scaler+sched+epoch), then AUTO-RESUBMITS itself
# (afterany) if fewer than TARGET epochs are done. 64-trial train set, 8 val, 8 test.
# Usage: sbatch train_chain_vit.sbatch <stage> [target_epochs] [extra...]
#   stage = splatted | splatted_aligned ;  extra e.g. --pretrained
set -e
STAGE=${1:?need stage}
TARGET=${2:-100}
EXTRA="${*:3}"
EXP=${VD_VIT_EXP:-vit_${STAGE}_100}
ROOT=/scratch/sd5963/voltage_denoising_2026/denoise
SIF=/scratch/sd5963/containers/w2v2_cuda_cu128_np2.sif

# 64 TRAIN acqs = 1..80 minus VAL{5,15,25,35,45,55,65,75} minus TEST{10,20,..,80}
EXCL=" 00005 00010 00015 00020 00025 00030 00035 00040 00045 00050 00055 00060 00065 00070 00075 00080 "
ACQS=""
for i in $(seq 1 80); do a=$(printf "000%02d" "$i"); case "$EXCL" in *" $a "*) continue;; esac; ACQS="${ACQS:+$ACQS,}$a"; done

# how many epochs already done? (count model_*.pth, excluding _batch_)
DONE=$(ls $ROOT/results_vit/$EXP/model_*.pth 2>/dev/null | grep -vE "_batch_" | wc -l)
echo "[chain_vit] stage=$STAGE exp=$EXP target=$TARGET done=$DONE extra='$EXTRA' $(date -Is)"
if [ "$DONE" -ge "$TARGET" ]; then echo "[chain_vit] target reached ($DONE>=$TARGET); stop."; exit 0; fi

# resubmit a successor that waits for THIS job to end, BEFORE we start training,
# so a wall-clock kill still chains. Successor re-checks DONE and exits if complete.
NEXT=$(sbatch --parsable --dependency=afterany:$SLURM_JOB_ID \
        $ROOT/train_chain_vit.sbatch "$STAGE" "$TARGET" $EXTRA)
echo "[chain_vit] queued successor $NEXT (afterany:$SLURM_JOB_ID)"

singularity exec --nv "$SIF" bash -c "
  export HF_HOME=/scratch/sd5963/.huggingface && \
  cd $ROOT/vit && \
  python3 -u train.py --stage ${STAGE} --acqs ${ACQS} --k 4 \
    --epochs ${TARGET} --batch_size 8 --lr 2e-4 --amp \
    --exp ${EXP} --workers 8 ${EXTRA}
"
RC=$?
echo "[chain_vit] training process exited rc=$RC $(date -Is)"
# if we finished all epochs, cancel the now-unnecessary successor
DONE2=$(ls $ROOT/results_vit/$EXP/model_*.pth 2>/dev/null | grep -vE "_batch_" | wc -l)
if [ "$DONE2" -ge "$TARGET" ]; then echo "[chain_vit] complete ($DONE2); cancelling successor $NEXT"; scancel "$NEXT" 2>/dev/null || true; fi
echo "[chain_vit] DONE handoff $(date -Is)"

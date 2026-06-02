#!/bin/bash
#SBATCH --job-name=vd_sup_chain
#SBATCH --output=/scratch/sd5963/slurm_logs/%x.%j.out
#SBATCH --time=15:30:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=128GB
#SBATCH --gres=gpu:1
#SBATCH --partition=l40s_public
#SBATCH --account=torch_pr_62_tandon_priority
#SBATCH --mail-type=END,FAIL
#SBATCH --mail-user=sd5963@nyu.edu
#SBATCH --no-requeue
# Resumable 100-epoch SUPPORT training. SUPPORT's trainer already resumes via
# --epoch N (loads epoch N-1 model+optimizer+scaler). We compute the next epoch from
# existing model_*.pth, train to the wall limit, and AUTO-RESUBMIT until TARGET.
# Trains on the 64-trial folder data100/<stage>/ ; val/test eval per epoch via VD_STAGE.
# Usage: sbatch train_chain_support.sbatch <stage> [target_epochs]
set -e
STAGE=${1:?need stage}
TARGET=${2:-100}
EXP=vd_${STAGE}_100
ROOT=/scratch/sd5963/voltage_denoising_2026/denoise
SIF=/scratch/sd5963/containers/w2v2_cuda_cu128_np2.sif
RESDIR=$ROOT/results_support_${STAGE}_100
SM=$RESDIR/saved_models/$EXP

# next epoch to run = (#existing model_N.pth excluding _batch_)
DONE=$(ls $SM/model_*.pth 2>/dev/null | grep -vE "_batch_" | wc -l)
echo "[chain_sup] stage=$STAGE exp=$EXP target=$TARGET done=$DONE $(date -Is)"
if [ "$DONE" -ge "$TARGET" ]; then echo "[chain_sup] target reached; stop."; exit 0; fi

NEXT=$(sbatch --parsable --dependency=afterany:$SLURM_JOB_ID \
        $ROOT/train_chain_support.sbatch "$STAGE" "$TARGET")
echo "[chain_sup] queued successor $NEXT (afterany:$SLURM_JOB_ID)"

# --epoch = DONE (start index): SUPPORT loads model_{DONE-1} when DONE>0, else fresh.
singularity exec --nv "$SIF" bash -c "
  export VD_STAGE=${STAGE} && \
  cd $ROOT/SUPPORT && \
  python3 -u -m src.train \
    --exp_name ${EXP} \
    --is_folder \
    --noisy_data $ROOT/data100/${STAGE} \
    --results_dir ${RESDIR} \
    --epoch ${DONE} \
    --n_epochs ${TARGET} \
    --patch_size 61 128 128 \
    --patch_interval 8 64 64 \
    --bs_size 3 3 \
    --batch_size 8 \
    --checkpoint_interval 1 \
    --use_amp \
    --n_cpu 8
"
DONE2=$(ls $SM/model_*.pth 2>/dev/null | grep -vE "_batch_" | wc -l)
if [ "$DONE2" -ge "$TARGET" ]; then echo "[chain_sup] complete ($DONE2); cancelling successor $NEXT"; scancel "$NEXT" 2>/dev/null || true; fi
echo "[chain_sup] DONE handoff $(date -Is)"

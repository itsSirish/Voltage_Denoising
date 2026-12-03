#!/bin/bash
#SBATCH --job-name=vd_tb_lever
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --time=09:00:00
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=80GB
#SBATCH --gres=gpu:1
#SBATCH --requeue
#SBATCH --signal=SIGUSR1@90
set -euo pipefail

# ============================================================================
# TWO-BRANCH LEVER FLEET -- one lever per job, SHORT, launched in parallel
# ============================================================================
# WHY THIS EXISTS (measured 2026-08-13, see the audit for every number)
#
#   The 36-epoch runs did not overfit and did not diverge. Training moved the whole
#   DC-gain budget out of the 8-frame temporal branch -- the only path in this
#   architecture that can average independent noise -- and into the same-frame Laine
#   branch, which cannot:
#
#     long_bs4   temporal share of H(0):  36.9% (ep0)  ->  12.8% (ep35)
#                centre_tap:               0.628       ->   1.298   (over unity)
#                bg sigma:                52.6         -> 115.5
#     long_bs5   temporal share:          37.6% (ep0)  ->  15.2% (ep28)
#
#   The training loss falls monotonically the whole way. corr(mean_loss, bg_sigma)
#   = -0.95 (bs4) / -0.98 (bs5). So model_best.pth -- written on the lowest loss --
#   is BY CONSTRUCTION the worst checkpoint in the run, and select_epoch_transfer's
#   H(220)/H(0) floor RISES as the temporal branch dies (0.581 -> 0.863), scoring the
#   failure as success.
#
#   On the ROI waveform, which is the only thing downstream reads:
#     bs4 ep0   spike gain 0.932 / trace-noise 0.705x  ->  net SNR 1.28x
#     bs4 ep35  spike gain 0.806 / trace-noise 0.774x  ->  net SNR 1.03x  (nothing)
#
# WHAT EACH JOB CHANGES
#   Exactly one lever versus the config that produced the approved epoch-0 renders.
#   Six epochs, not thirty-six: the good regime is measured to be epochs 0-3, and six
#   is enough to see whether the temporal share is still falling.
#
# THE SELECTION RULE IS NEW AND IT IS THE POINT
#   Section 3 does NOT render the last epoch and does NOT use the shipped tiebreak.
#   It renders the epoch with the HIGHEST TEMPORAL SHARE (H0 - centre_tap)/H0 among
#   epochs clearing the H(220)/H(0) floor -- i.e. the least-collapsed checkpoint that
#   still passes the spike-bandwidth gate. On the long runs that rule returns ep0-3,
#   which is exactly the region the user approved by eye.
#
# USAGE
#   sbatch --account=<acct> -J vd_lv_<tag> \
#     --export=ALL,VD_NAME=tb_lv_<tag>,VD_BSR=5,<lever>=...,VD_METHOD_LABEL='...' \
#     code/pipelines/train_run12_big_B_lever_fleet.sbatch
# ============================================================================

ROOT=/scratch/vsp7230/Voltage_Denoising
SF=$ROOT/code/dencell
PY=/scratch/vsp7230/miniconda3/envs/torch121/bin/python
export PATH=$(dirname $PY):$PATH

NAME=${VD_NAME:?set VD_NAME}
EXP=sf_run12_$NAME
EPOCHS=${VD_EPOCHS:-6}
BSR=${VD_BSR:-5}
K=${VD_K:-4}
BATCH_SIZE=${VD_BATCH_SIZE:-8}
BACKBONE=${VD_BACKBONE:-factorized}
MINRATIO=${VD_MIN_RATIO:-0.5}

# ---- the levers, defaulting to the config that produced the approved renders ----
SPIKE_W=${VD_SPIKE_W:-4.0}
L1_FRAC=${VD_L1_FRAC:-0.85}
ROI_TRACE_W=${VD_ROI_TRACE_W:-2.0}
ROI_AMP_W=${VD_ROI_AMP_W:-1.0}
ROI_EVENT_BOOST=${VD_ROI_EVENT_BOOST:-12.0}
SPATIAL_PEN=${VD_SPATIAL_PEN:-0.0}
LR=${VD_LR:-1e-4}
# A joint-ViT encoder has different block keys (norm1/attn/norm2) from the factorized one
# (tn/tattn/sn/sattn/mn), so warm-starting it from the factorized pilot needs train.py's
# explicit remap or all 113 M encoder params start cold -- which in 6 epochs would look
# like a ViT failure for a reason that has nothing to do with the backbone.
INIT_AS_JOINT=""
if [ "${VD_INIT_FACT_AS_JOINT:-0}" = "1" ]; then
  INIT_AS_JOINT="--init_factorized_as_joint"
fi

AUTOPROMOTE=${VD_AUTOPROMOTE:-1}
PROMOTE_ACCOUNT=${VD_PROMOTE_ACCOUNT:-torch_pr_62_general}
# Every promotion rewrites the ONE canonical figs/roi7_explorer/run12_{acq}_ALL19_CROPS.html
# and the ONE scratch dir figs/roi7_explorer/data/all19_<acq>/, so two concurrent builds
# delete each other's crop mp4s. Shared job-name + singleton serialises the whole fleet.
PROMOTE_JOBNAME=${VD_PROMOTE_JOBNAME:-vd_promote_tb}
METHOD_LABEL=${VD_METHOD_LABEL:-Two-branch lever $NAME}
METHOD_COLOUR=${VD_METHOD_COLOUR:-#f0a500}

STAGE=adaptive_yfloor
DATA=$ROOT/data/run12/recon
OUTDIR=$SF/results/$EXP
METHOD_DIR=$ROOT/key_results/experiments/twobranch_v2/$NAME
MASKS=$ROOT/data/run12/masks/hand_masks.tif
SOURCE=${VD_SOURCE:-$SF/results/sf_run12_spatial_blind_tsf_pilot/model_best.pth}
SOURCE_NORM=${VD_SOURCE_NORM:-$SF/results/sf_run12_spatial_blind_tsf_pilot/norm.npz}
TRAIN_ACQS=00001,00002,00003,00004,00005,00006,00007,00008,00009,00010,00011,00012,00013,00014,00015,00016
HELD=00017
TRAIN_INFER=00005

export VD_DATA_ROOT=$DATA
export PYTHONUNBUFFERED=1
export MPLCONFIGDIR=$ROOT/.mplconfig_lb
mkdir -p "$OUTDIR" "$METHOD_DIR" "$ROOT/jobs/logs" "$MPLCONFIGDIR"

# ---- 0. CROSS-ACCOUNT RACE LOCK ---------------------------------------------
# The standing rule is to duplicate a job across accounts and cancel the losers. That
# rule is only safe if the losers cannot start: two copies of the same VD_NAME share
# $OUTDIR and $METHOD_DIR, so both would write model_<ep>.pth over each other and the
# epoch table would be a mixture of two runs. mkdir is atomic on this filesystem, so
# the first copy to reach this line wins and every later copy exits 0 immediately.
# --requeue restarts under the SAME job id, so a job re-entering its own lock proceeds.
LOCK=$OUTDIR/.run.lock
if ! mkdir "$LOCK" 2>/dev/null; then
  HOLDER=$(cat "$LOCK/jobid" 2>/dev/null || echo unknown)
  if [ "$HOLDER" != "${SLURM_JOB_ID:-none}" ]; then
    echo "[lever] $EXP is already held by job $HOLDER -- this copy exits without touching anything"
    exit 0
  fi
  echo "[lever] re-entering own lock after requeue (job $HOLDER)"
fi
echo "${SLURM_JOB_ID:-none}" > "$LOCK/jobid"
# Cancel the sibling copies now rather than leaving them to start, hit the lock and
# burn a scheduler slot each. --state=PENDING so this can never touch the winner.
if [ -n "${SLURM_JOB_NAME:-}" ] && [ "${VD_CANCEL_SIBLINGS:-1}" = "1" ]; then
  SIBS=$(squeue -h -u "$USER" -n "$SLURM_JOB_NAME" -t PENDING -o %i | tr '\n' ' ')
  if [ -n "$SIBS" ]; then
    echo "[lever] won the race; cancelling pending siblings: $SIBS"
    scancel $SIBS || true
  fi
fi

echo "[lever] exp=$EXP backbone=$BACKBONE epochs=$EPOCHS k=$K bs_radius=$BSR batch=$BATCH_SIZE"
echo "[lever] spike_w=$SPIKE_W roi_trace_w=$ROI_TRACE_W roi_amp_w=$ROI_AMP_W"
echo "[lever] roi_event_boost=$ROI_EVENT_BOOST spatial_pen=$SPATIAL_PEN lr=$LR"
echo "[lever] start=$(date -Is) host=$(hostname) job=${SLURM_JOB_ID:-none}"
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader || true

for f in "$SOURCE" "$SOURCE_NORM" "$MASKS" "$SF/train.py" "$SF/infer.py" \
         "$SF/select_epoch_transfer.py" \
         "$DATA/recon_${HELD}_${STAGE}.tif" "$DATA/recon_${TRAIN_INFER}_${STAGE}.tif"; do
  [ -s "$f" ] || { echo "ERROR missing input: $f"; exit 1; }
done
N=$(ls "$DATA"/recon_*_${STAGE}.tif | wc -l)
[ "$N" -eq 17 ] || { echo "ERROR expected 17 ${STAGE} stacks in $DATA, found $N"; exit 1; }

# ---- 1. TRAIN ---------------------------------------------------------------
if [ -s "$OUTDIR/DONE_TRAIN" ]; then
  echo "[lever] training already complete, skipping"
else
"$PY" -u "$SF/train.py" \
  --arch v3 --backbone "$BACKBONE" --stage "$STAGE" --acqs "$TRAIN_ACQS" \
  --k "$K" --epochs "$EPOCHS" --max_frames 0 \
  --batch_size "$BATCH_SIZE" --lr "$LR" --amp --workers 8 \
  --patch 16 --dim 768 --depth_tf 12 --heads 12 \
  --center_mode spatial_blind --bs_radius "$BSR" --laine_ch 48 \
  --event_roistack "$MASKS" --event_fraction 0.50 \
  --event_threshold 5.0 --event_radius 2 \
  --spike_w "$SPIKE_W" --l1_frac "$L1_FRAC" \
  --roi_trace_w "$ROI_TRACE_W" --roi_amp_w "$ROI_AMP_W" \
  --roi_event_boost "$ROI_EVENT_BOOST" \
  --spatial_pen "$SPATIAL_PEN" \
  --center_mask_prob 0.15 --center_event_mask_boost 0.35 \
  --context_dropout 0.15 --variable_context \
  --grad_clip 1.0 --patience 0 \
  --init_from "$SOURCE" --norm_from "$SOURCE_NORM" $INIT_AS_JOINT \
  --results_dir "$SF/results" --exp "$EXP"
  touch "$OUTDIR/DONE_TRAIN"
fi

# ---- 2. MEASURE EVERY EPOCH -------------------------------------------------
if [ -s "$OUTDIR/epoch_selection.json" ]; then
  echo "[lever] epoch table already measured, skipping"
else
  "$PY" -u "$SF/select_epoch_transfer.py" \
    --exp_dir "$OUTDIR" \
    --input "$DATA/recon_${HELD}_${STAGE}.tif" \
    --out "$OUTDIR/epoch_selection.json" \
    --min_ratio "$MINRATIO" --quiet 200 560 --border 16 \
    --probe_centres 578,580,1651,1653,2909,2911,300,3000 \
    --batch_size 8 \
  || { echo "[lever] ERROR epoch table FAILED -- cannot select without it"; exit 1; }
fi

# ---- 3. SELECT ON TEMPORAL SHARE, NOT ON THE SHIPPED TIEBREAK ---------------
# (H0 - centre_tap)/H0 is the temporal branch's fraction of DC gain. It is computable
# from the table select_epoch_transfer already writes; nobody had read it that way.
SEL=$("$PY" - "$OUTDIR/epoch_selection.json" "$MINRATIO" <<'PYEOF'
import json, sys
rows = json.load(open(sys.argv[1]))["epochs"]
floor = float(sys.argv[2])
def share(r):
    h0 = r["H0"]
    return (h0 - r["centre_tap"]) / h0 if abs(h0) > 1e-9 else -9e9
ok = [r for r in rows if r["ratio_220_over_0"] == r["ratio_220_over_0"]
      and r["ratio_220_over_0"] >= floor]
pool = ok or rows
best = max(pool, key=share)
for r in rows:
    mark = " <-- SELECTED" if r["epoch"] == best["epoch"] else ""
    print(f"[lever] ep{r['epoch']:02d} bg={r['bg_sigma']:7.2f} ctap={r['centre_tap']:+.3f} "
          f"H0={r['H0']:+.3f} ratio={r['ratio_220_over_0']:+.3f} "
          f"temporal_share={100*share(r):5.1f}%{mark}", file=sys.stderr)
print(f"[lever] rule: max temporal share among the {len(pool)} epochs clearing "
      f"H(220)/H(0) >= {floor}", file=sys.stderr)
print(best["epoch"])
PYEOF
)
CKPT=$OUTDIR/model_${SEL}.pth
[ -s "$CKPT" ] || { echo "ERROR selected checkpoint missing: $CKPT"; exit 1; }
echo "[lever] rendering epoch $SEL -> $CKPT"

cp -f "$OUTDIR/norm.npz" "$METHOD_DIR/norm.npz"
cp -f "$CKPT" "$METHOD_DIR/model_rendered.pth"
cp -f "$OUTDIR/epoch_selection.json" "$METHOD_DIR/"
"$PY" - "$METHOD_DIR/render_provenance.json" "$EXP" "$CKPT" "$SEL" "$NAME" <<'PYEOF'
import hashlib, json, sys
out, exp, ckpt, ep, name = sys.argv[1:6]
h = hashlib.md5(open(ckpt, "rb").read()).hexdigest()
json.dump({"exp": exp, "method_id": name, "rendered_epoch": int(ep),
           "checkpoint": ckpt, "checkpoint_md5": h,
           "selection_rule": "max (H0-centre_tap)/H0 among epochs clearing the H(220)/H(0) floor"},
          open(out, "w"), indent=1)
print(f"[lever] provenance -> {out}  md5 {h}")
PYEOF

# ---- 4. INFER ---------------------------------------------------------------
for ACQ in "$HELD" "$TRAIN_INFER"; do
  OUT=$METHOD_DIR/denoised_${ACQ}.tif
  if [ -s "$OUT" ]; then echo "[lever] $ACQ already inferred, skip"; continue; fi
  rm -f "$OUT.part.tif"
  echo "[lever] infer $ACQ -> $OUT $(date -Is)"
  "$PY" -u "$SF/infer.py" \
    --data_file "$DATA/recon_${ACQ}_${STAGE}.tif" \
    --model_file "$CKPT" \
    --norm "$OUTDIR/norm.npz" \
    --output_file "$OUT.part.tif" \
    --batch_size 8
  mv -f "$OUT.part.tif" "$OUT"
done
ls -lh "$METHOD_DIR"/denoised_*.tif

# ---- 5. PROMOTE -------------------------------------------------------------
PROMOTE_CMD=(sbatch --parsable -J "$PROMOTE_JOBNAME" --dependency=singleton
  --account="$PROMOTE_ACCOUNT"
  --export=ALL,METHOD_DIR="$METHOD_DIR",METHOD_ID="$NAME",METHOD_LABEL="$METHOD_LABEL (ep$SEL)",METHOD_COLOUR="$METHOD_COLOUR"
  "$ROOT/jobs/promote_method.sbatch")
echo "[lever] promotion command:"; printf '  %q' "${PROMOTE_CMD[@]}"; echo
if [ "$AUTOPROMOTE" = "1" ] && [ ! -e "$METHOD_DIR/PROMOTE_SUBMITTED" ]; then
  if PJ=$("${PROMOTE_CMD[@]}"); then
    echo "$PJ" > "$METHOD_DIR/PROMOTE_SUBMITTED"
    echo "[lever] promotion job $PJ submitted (singleton on $PROMOTE_JOBNAME)"
  else
    echo "[lever] auto-promote submit FAILED -- run the command above by hand"
  fi
fi
echo "[lever] DONE exp=$EXP rendered_epoch=$SEL $(date -Is)"

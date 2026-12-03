#!/bin/bash
#SBATCH --job-name=vd_cm_run12
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --time=12:00:00
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=96GB
#SBATCH --gres=gpu:1
#SBATCH --account=torch_pr_62_tandon_priority
#SBATCH --requeue
#SBATCH --signal=SIGUSR1@90
set -euo pipefail

# ---------------------------------------------------------------------------------------------
# CellMincer on run12, end to end, into a directory the promotion gate accepts.
#
# WHY THIS IS NOT A RESUME OF cellmincer_adaptive_sharp_pool20.
#   That run was NOT run12.  Its inputs are data/old_fov3/recon_train_adaptive_sharp/recon_XXXXX_adaptive_
#   sharp_f0-2200.tif, which jobs/recon_adaptive_sharp_all.sbatch builds from data/*EOD-off_
#   XXXXX.tif -- the OLD FOV: 2200 frames, 150 x 382 (verified: preproc_00017/trend_subtracted
#   .npy is (2200, 382, 150)).  Every run12 candidate, and the canonical scorer
#   key_results/experiments/spatial_n2n/score_spatial_n2n_v2.py, lives at 4400 frames,
#   180 x 468, on data/run12/recon.  The scorer indexes fixed event
#   frames (e.g. 2909, 3742), reads data/run12/masks/hand_masks.tif (19, 180, 468) and diffs
#   against recon_XXXXX_adaptive_yfloor.tif, so a 2200x150x382 movie cannot be scored at all --
#   it would crash on the ROI mask, and any number it did print would be meaningless.
#   Hence: preprocess + train on run12 itself.  The old checkpoint is still used, as a WARM
#   START via --pretrain (weights only, no optimiser/epoch state).  That is shape-safe: the
#   feature list is structural, not data-dependent, so n_global_features is 74 on both
#   (verified against the checkpoint hparams and preproc_00017/features.pkl).
#
# WHY TEN ACQUISITIONS AND NOT TWENTY.
#   MovieDataset.__getitem__ maps sample i to movie i % n_datasets, and the dataset length is
#   gpus * n_batch = 1 * 10 = 10 (cellmincer/datasets/datasets.py).  With 20 datasets only the
#   first 10 are ever sampled.  "pool20" was really a pool of 10.  Ten is the honest number.
#   Pool = 00001..00010, which mirrors the champion's corpus (train_spatial_n2n_v2.py:
#   ACQUISITIONS = 00001..00017, HELD_OUT_ACQUISITIONS = ("00017",)), so 00017 is held out here
#   too and 00005 is in-corpus for both.  Self-supervised blind-spot training, no GT leakage.
#
# WHICH OUTPUT FILE.
#   cellmincer denoise writes both denoised_detrended_tyx.tif and denoised_tyx.tif.  The second
#   is the first plus ws_denoising.bg_movie_txy (cellmincer/denoise/main.py), i.e. re-trended.
#   Measured on the existing 00050 run, frames 600-700: input recon mean 75.35, denoised_tyx
#   mean 74.24, denoised_detrended_tyx mean -4.09.  The scorer's signed_dip_fraction divides by
#   |peak - local_baseline| taken off the RAW trace, and background_sigma / absolute amplitudes
#   are quoted in input units, so the movie MUST carry the trend.  We ship denoised_tyx.tif.
#
# Outputs
#   run dir     /scratch/vsp7230/Voltage_Denoising/cellmincer_run12_pool10
#   method dir  /scratch/vsp7230/Voltage_Denoising/key_results/experiments/cellmincer_run12/cellmincer_pool10
#               -> denoised_00005.tif, denoised_00017.tif  (4400, 180, 468) float32
# ---------------------------------------------------------------------------------------------

ROOT=/scratch/vsp7230/Voltage_Denoising
PY=/scratch/vsp7230/miniconda3/envs/torch121/bin/python
CM=/scratch/vsp7230/miniconda3/envs/torch121/bin/cellmincer
J=$ROOT/jobs
EXP=${CM_EXP:-cellmincer_run12_pool10}
RUN=$ROOT/$EXP
SRC=$ROOT/data/run12/recon
PREPROC_ROOT=${CM_PREPROC_ROOT:-$RUN}
TRAIN_CONFIG=${CM_TRAIN_CONFIG:-$J/cm_train_pooled_adash.yaml}
METHOD_DIR=${CM_METHOD_DIR:-$ROOT/key_results/experiments/cellmincer_run12/cellmincer_pool10}
METHOD_ID=${CM_METHOD_ID:-cellmincer_run12_pool10}
METHOD_LABEL=${CM_METHOD_LABEL:-CellMincer run12 pool10 20k}
METHOD_COLOUR=${CM_METHOD_COLOUR:-#4fc3f7}
PRETRAIN=${CM_PRETRAIN:-$ROOT/cellmincer_adaptive_sharp_pool20/model/last.ckpt}
PROMOTE_ACCOUNT=${PROMOTE_ACCOUNT:-torch_pr_62_general}
SUBMIT_PROMOTE=${SUBMIT_PROMOTE:-1}

export PYTHONUNBUFFERED=1
export MPLCONFIGDIR=$ROOT/.mplconfig_lb
export TMPDIR=$RUN/tmp
mkdir -p "$ROOT/jobs/logs" "$RUN" "$METHOD_DIR" "$MPLCONFIGDIR" "$TMPDIR"

# Cross-account submissions are scheduler tickets for ONE experiment, not two
# experiments.  Every ticket for the same CM_EXP resolves to the same lock and
# DONE sentinel.  At most one ticket can preprocess/train/write at a time; a
# ticket that starts while another owns the lock exits cleanly, and a ticket
# that starts after successful completion also exits without repeating work.
LOCKFILE=${CM_LOCKFILE:-$RUN/.cellmincer.lock}
DONEFILE=${CM_DONEFILE:-$RUN/DONE}
exec 9>"$LOCKFILE"
if ! flock -n 9; then
  echo "[cm-run12] another account ticket owns $LOCKFILE -- exiting without duplicate work"
  exit 0
fi
if [ -e "$DONEFILE" ]; then
  echo "[cm-run12] $DONEFILE already exists -- experiment complete, exiting"
  exit 0
fi
if [ "${CM_CANCEL_SIBLINGS:-0}" = "1" ] && [ -n "${SLURM_JOB_ID:-}" ]; then
  # The lock winner is the one real run.  Cancel its still-pending/racing
  # cross-account tickets so downstream afterany dependencies do not wait on
  # an unnecessary fallback and the queue never contains two active copies.
  RACE_PREFIX=${CM_RACE_PREFIX:-${SLURM_JOB_NAME}}
  mapfile -t SIBLINGS < <(
    squeue -h -u "$(id -un)" -o '%A|%j' 2>/dev/null || true
  )
  for sibling_record in "${SIBLINGS[@]}"; do
    sibling=${sibling_record%%|*}
    sibling_name=${sibling_record#*|}
    if [[ "$sibling_name" == "$RACE_PREFIX"* ]] \
       && [ -n "$sibling" ] && [ "$sibling" != "$SLURM_JOB_ID" ]; then
      echo "[cm-run12] lock winner $SLURM_JOB_ID cancelling fallback ticket $sibling ($sibling_name)"
      scancel "$sibling" || true
    fi
  done
fi

TRAIN_ACQS=(00001 00002 00003 00004 00005 00006 00007 00008 00009 00010)
EVAL_ACQS=(00017 00005)

echo "[cm-run12] host=$(hostname) job=${SLURM_JOB_ID:-none} exp=$EXP $(date -Is)"
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader || true
"$PY" -c "import torch; print('[cm-run12] torch', torch.__version__, 'cuda', torch.cuda.is_available())"
read -r EXPECTED_STEPS EXPECTED_RADIUS EXPECTED_PROB < <(
  "$PY" - "$TRAIN_CONFIG" <<'PYEOF'
import sys, yaml
train = yaml.safe_load(open(sys.argv[1]))["train"]
print(train["n_iters"], train.get("occlusion_radius", 0), train["occlusion_prob"])
PYEOF
)
echo "[cm-run12] config=$TRAIN_CONFIG steps=$EXPECTED_STEPS radius=$EXPECTED_RADIUS prob=$EXPECTED_PROB"

# ---- 0. inputs must exist before anything expensive starts
for acq in "${TRAIN_ACQS[@]}" "${EVAL_ACQS[@]}"; do
  input=$SRC/recon_${acq}_adaptive_yfloor.tif
  [ -s "$input" ] || { echo "ERROR: missing input $input"; exit 1; }
done

# ---- 1. preprocess (GPU; detrend + noise fit + 74 global features), idempotent
PREPROCS=()
for acq in "${TRAIN_ACQS[@]}"; do PREPROCS+=("$PREPROC_ROOT/preproc_${acq}"); done

for acq in "${TRAIN_ACQS[@]}" "${EVAL_ACQS[@]}"; do
  input=$SRC/recon_${acq}_adaptive_yfloor.tif
  preproc=$PREPROC_ROOT/preproc_${acq}
  manifest=$PREPROC_ROOT/manifest_${acq}.yaml
  if [ -s "$preproc/features.pkl" ] && [ -s "$preproc/trend_subtracted.npy" ]; then
    echo "[cm-run12] preproc $acq already present, skipping"
    continue
  fi
  echo "[cm-run12] === preprocess $acq $(date -Is)"
  "$PY" "$ROOT/denoise/write_cellmincer_manifest.py" --input "$input" --output "$manifest"
  "$CM" preprocess -i "$input" -o "$preproc" --manifest "$manifest" --config "$J/cm_preprocess.yaml"
done

# ---- 2. train n_iters steps (1 optimiser step per Lightning "epoch")
#         --checkpoint makes a requeue resume from this run's own last.ckpt; --pretrain only
#         seeds the weights on the very first launch.  The Lightning-side weights_only=False
#         patch in CellMincer/cellmincer/train/main.py is what makes --checkpoint work at all
#         (without it every restart died in _pickle.UnpicklingError; see job 14677321).
TRAIN_ARGS=(
  -d "${PREPROCS[@]}"
  -o "$RUN/model"
  --config "$TRAIN_CONFIG"
  --gpus 1
)
RUN_CKPT="$RUN/model/last.ckpt"
# Lightning versions `last.ckpt` as last-v1.ckpt when resuming unless its
# version counter is disabled.  Be robust to checkpoints made before that fix:
# choose the newest nonempty `last*` file rather than a stale canonical name.
for candidate in "$RUN/model"/last-v*.ckpt; do
  if [ -s "$candidate" ] && { [ ! -s "$RUN_CKPT" ] || [ "$candidate" -nt "$RUN_CKPT" ]; }; then
    RUN_CKPT="$candidate"
  fi
done
if [ -s "$RUN_CKPT" ]; then
  echo "[cm-run12] resuming this run from $RUN_CKPT"
  TRAIN_ARGS+=(--checkpoint "$RUN_CKPT")
elif [ -s "$PRETRAIN" ]; then
  echo "[cm-run12] warm start from $PRETRAIN (weights only)"
  TRAIN_ARGS+=(--pretrain "$PRETRAIN")
fi
echo "[cm-run12] === train $(date -Is)"
"$CM" train "${TRAIN_ARGS[@]}"
FINAL_CKPT="$RUN/model/last.ckpt"
for candidate in "$RUN/model"/last-v*.ckpt; do
  if [ -s "$candidate" ] && { [ ! -s "$FINAL_CKPT" ] || [ "$candidate" -nt "$FINAL_CKPT" ]; }; then
    FINAL_CKPT="$candidate"
  fi
done
[ -s "$FINAL_CKPT" ] || { echo "ERROR: no checkpoint after training"; exit 1; }
"$PY" - "$FINAL_CKPT" "$EXPECTED_STEPS" "$EXPECTED_RADIUS" "$EXPECTED_PROB" <<'PYEOF'
import sys, torch
ck = torch.load(sys.argv[1], map_location="cpu", weights_only=False)
expected_steps, expected_radius, expected_prob = int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4])
train = ck["hyper_parameters"]["train_config"]
print(f"[cm-run12] checkpoint global_step={ck['global_step']} epoch={ck['epoch']}", flush=True)
print(f"[cm-run12] checkpoint radius={train.get('occlusion_radius', 0)} "
      f"prob={train['occlusion_prob']} n_iters={train['n_iters']}", flush=True)
if int(ck["global_step"]) < expected_steps:
    raise SystemExit(f"ERROR: training stopped at {ck['global_step']}/{expected_steps} steps")
if int(train.get("occlusion_radius", 0)) != expected_radius:
    raise SystemExit(f"ERROR: checkpoint radius {train.get('occlusion_radius')} != {expected_radius}")
if abs(float(train["occlusion_prob"]) - expected_prob) > 1e-12:
    raise SystemExit(f"ERROR: checkpoint occlusion_prob {train['occlusion_prob']} != {expected_prob}")
PYEOF

# ---- 3. denoise the two evaluation acquisitions, full 4400 frames
for acq in "${EVAL_ACQS[@]}"; do
  out=$RUN/denoised_${acq}
  if [ -s "$out/denoised_tyx.tif" ]; then echo "[cm-run12] denoised $acq exists, skip"; continue; fi
  echo "[cm-run12] === denoise $acq $(date -Is)"
  "$CM" denoise -d "$PREPROC_ROOT/preproc_${acq}" -o "$out" --model "$FINAL_CKPT" --no-avi
done

# ---- 4. verify geometry/finiteness, then publish into the method directory
echo "[cm-run12] === verify + publish $(date -Is)"
"$PY" - "$RUN" "$METHOD_DIR" <<'PYEOF'
import shutil, sys
from pathlib import Path
import numpy as np
import tifffile

run, method = Path(sys.argv[1]), Path(sys.argv[2])
method.mkdir(parents=True, exist_ok=True)
for acq in ("00017", "00005"):
    src = run / f"denoised_{acq}" / "denoised_tyx.tif"
    with tifffile.TiffFile(src) as handle:
        shape = handle.series[0].shape
        dtype = handle.series[0].dtype
    assert shape == (4400, 180, 468), f"{src} has shape {shape}, expected (4400, 180, 468)"
    movie = tifffile.memmap(src, mode="r")
    block = np.asarray(movie[200:560], dtype=np.float32)
    assert np.isfinite(block).all(), f"{src} is not finite on the quiet block"
    print(f"[cm-run12] {src} {shape} {dtype} quiet-block mean {block.mean():.3f} "
          f"std {block.std():.3f}", flush=True)
    del movie, block
    dst = method / f"denoised_{acq}.tif"
    shutil.copyfile(src, dst)
    print(f"[cm-run12] -> {dst}", flush=True)
PYEOF
ls -lh "$METHOD_DIR"

# ---- 5. hand straight to the promotion gate (scores + 2 mp4 + ALL19 HTML rows + verify).
#         The gate reads METHOD_* from the environment; sbatch propagates the whole environment
#         by default, so nothing has to survive --export comma parsing.
export METHOD_DIR METHOD_ID METHOD_LABEL METHOD_COLOUR
if [ "$SUBMIT_PROMOTE" = "1" ]; then
  cd "$ROOT"
  sbatch --account="$PROMOTE_ACCOUNT" "$J/promote_method.sbatch" \
    || echo "[cm-run12] WARNING: promotion submit failed; run it by hand"
else
  echo "[cm-run12] promotion not submitted (SUBMIT_PROMOTE=$SUBMIT_PROMOTE)"
fi

touch "$DONEFILE"
echo "[cm-run12] DONE $(date -Is) sentinel=$DONEFILE"

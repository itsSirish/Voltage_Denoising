#!/bin/bash
#SBATCH --job-name=vd_final
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --time=04:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=64GB
#SBATCH --gres=gpu:1
set -euo pipefail

# ============================================================================
# PICK THE FINAL MODEL AND PACKAGE IT. No human in the loop.
# ============================================================================
# Runs late, looks at every checkpoint every run produced overnight, picks ONE, renders
# it on both acquisitions and writes a self-describing FINAL_MODEL directory.
#
# THE RULE (measured 2026-08-13/14, see key_results/experiments/twobranch_v2/peek/)
#   Lowest background sigma among checkpoints with dip >= 0.90x the raw reconstruction
#   AND 4/4 exact topology on the four confirmed peak-dip-peak events.
#   NOT the last epoch. NOT model_best.pth -- training loss correlates -0.95 with grain,
#   so it is by construction the WORST checkpoint. NOT H(220)/H(0) -- it scores the
#   quietest checkpoint of the night at 0.023 while the doublet is perfectly intact.
#
# FALLBACK: if nothing clears the dip floor, the packaged model is the one the user
# approved by eye on 2026-08-12 (twobranch_v3_bs4/model_0.pth, md5 00837d49...). A
# measured-but-unseen model never silently replaces a seen-and-accepted one.
# ============================================================================

ROOT=/scratch/vsp7230/Voltage_Denoising
SF=$ROOT/code/dencell
PY=/scratch/vsp7230/miniconda3/envs/torch121/bin/python
export PATH=$(dirname $PY):$PATH PYTHONUNBUFFERED=1 MPLCONFIGDIR=$ROOT/.mplconfig_lb
DATA=$ROOT/data/run12/recon
STAGE=adaptive_yfloor
PEEK=$ROOT/key_results/experiments/twobranch_v2/peek
FINAL=$ROOT/key_results/FINAL_MODEL
DIP_FLOOR=${VD_DIP_FLOOR:-0.90}
mkdir -p "$PEEK" "$MPLCONFIGDIR"

LOCK=$PEEK/.final.lock
if ! mkdir "$LOCK" 2>/dev/null; then echo "[final] held by $(cat "$LOCK/jobid" 2>/dev/null); exit"; exit 0; fi
echo "${SLURM_JOB_ID:-none}" > "$LOCK/jobid"
[ -z "${SLURM_JOB_NAME:-}" ] || scancel $(squeue -h -u "$USER" -n "$SLURM_JOB_NAME" -t PENDING -o %i | tr '\n' ' ') 2>/dev/null || true

echo "[final] $(date -Is) host=$(hostname) dip_floor=$DIP_FLOOR"

# ---- 1. measure every checkpoint of every run -------------------------------
for D in "$SF"/results/sf_run12_lg_* "$SF"/results/sf_run12_tb_lv_*; do
  [ -d "$D" ] || continue
  NAME=$(basename "$D")
  [ "$(find "$D" -maxdepth 1 -name 'model_[0-9]*.pth' -printf '.' | wc -c)" -ge 1 ] || continue
  echo "[final] measuring $NAME"
  "$PY" -u "$SF/select_epoch_transfer.py" --exp_dir "$D" \
     --input "$DATA/recon_00017_${STAGE}.tif" --out "$PEEK/${NAME}_peek.json" \
     --min_ratio 0.5 --quiet 200 560 --border 16 \
     --probe_centres 578,580,1651,1653,2909,2911,300,3000 --batch_size 8 >/dev/null 2>&1 || continue
  "$PY" -u "$ROOT/key_results/experiments/twobranch_v2/doublet_probe.py" \
     --scan "$D" --out "$PEEK/${NAME}_doublet.json" >/dev/null 2>&1 || true
done

# ---- 2. one global winner ---------------------------------------------------
WIN=$("$PY" - "$PEEK" "$DIP_FLOOR" "$SF/results" <<'PYEOF'
import glob, json, os, sys
peek, floor, res = sys.argv[1], float(sys.argv[2]), sys.argv[3]
cands = []
for dj in glob.glob(os.path.join(peek, "*_doublet.json")):
    name = os.path.basename(dj)[:-len("_doublet.json")]
    pj = os.path.join(peek, f"{name}_peek.json")
    if not os.path.exists(pj):
        continue
    sig = {r["epoch"]: r["bg_sigma"] for r in json.load(open(pj))["epochs"]}
    for k, v in json.load(open(dj))["checkpoints"].items():
        ep = int(k.rsplit("/ep", 1)[1])
        if ep in sig and v["dip_vs_input"] >= floor and v["topology_pass"] == 4:
            cands.append((sig[ep], name, ep, v["dip_vs_input"], v["amp_vs_input"]))
cands.sort()
for s, n, ep, d, a in cands[:12]:
    print(f"[final]   {n.replace('sf_run12_',''):18s} ep{ep:<2d} sigma {s:7.2f} "
          f"dip {d:.2f}x amp {a:.2f}x", file=sys.stderr)
if not cands:
    print("APPROVED_FALLBACK sf_run12_twobranch_v3_bs4 0 0 0", file=sys.stdout)
else:
    s, n, ep, d, a = cands[0]
    print(f"WINNER {n} {ep} {d:.3f} {a:.3f} {s:.2f}")
PYEOF
) || WIN="APPROVED_FALLBACK sf_run12_twobranch_v3_bs4 0 0 0"
set -- $WIN; KIND=$1; NAME=$2; EP=$3; DIP=$4; AMP=$5; SIG=${6:-na}
echo "[final] === $KIND : $NAME epoch $EP  (sigma $SIG, dip ${DIP}x, amp ${AMP}x)"

CKPT=$SF/results/$NAME/model_${EP}.pth
NORM=$SF/results/$NAME/norm.npz
[ -s "$CKPT" ] || { echo "[final] ERROR $CKPT missing"; exit 1; }

# ---- 3. package -------------------------------------------------------------
rm -rf "$FINAL"; mkdir -p "$FINAL"
cp -f "$CKPT" "$FINAL/model.pth"; cp -f "$NORM" "$FINAL/norm.npz"
MD5=$(md5sum "$FINAL/model.pth" | cut -d' ' -f1)
for ACQ in 00017 00005; do
  echo "[final] infer $ACQ"
  "$PY" -u "$SF/infer.py" --data_file "$DATA/recon_${ACQ}_${STAGE}.tif" \
     --model_file "$FINAL/model.pth" --norm "$FINAL/norm.npz" \
     --output_file "$FINAL/denoised_${ACQ}.tif.part" --batch_size 8 \
   && mv -f "$FINAL/denoised_${ACQ}.tif.part" "$FINAL/denoised_${ACQ}.tif"
done

cat > "$FINAL/README.md" <<EOF
# FINAL MODEL -- selected $(date -Is)

    run          $NAME
    epoch        $EP
    selection    $KIND
    bg sigma     $SIG      (select_epoch_transfer, quiet block 200:560, border 16)
    dip          ${DIP}x   of the raw reconstruction, on the 4 confirmed peak-dip-peak events
    amplitude    ${AMP}x   of the raw reconstruction
    topology     4/4 exact local maxima
    md5          $MD5

## Files
    model.pth              weights
    norm.npz               mean/std/geometry -- REQUIRED, the model is normalised
    denoised_00017.tif     held-out acquisition
    denoised_00005.tif     training acquisition

## Run it on anything else
    $PY $SF/infer.py \\
      --data_file <recon.tif> --model_file $FINAL/model.pth \\
      --norm $FINAL/norm.npz --output_file out.tif --batch_size 8

## Selection rule
Lowest background sigma among checkpoints keeping dip >= $DIP_FLOOR x the raw
reconstruction and 4/4 exact topology. Deliberately NOT the last epoch, NOT
model_best.pth (training loss correlates -0.95 with grain, so it is the worst
checkpoint by construction), and NOT H(220)/H(0) (it scores the quietest checkpoint
of the night at 0.023 while the doublet is perfectly intact).

## Not yet visually judged
These are measurements. The model approved by eye remains
code/dencell/results/sf_run12_twobranch_v3_bs4/model_0.pth (md5 00837d49...).
Compare on figs/dashboard/run12_00017_morning/index.html before shipping this one.
EOF
cat "$FINAL/README.md"

# ---- 4. one page with the winner against the approved model -----------------
printf '[["final","FINAL %s ep%s — bg σ %s, dip %sx, amp %sx","#059669","%s/denoised_{acq}.tif"]]' \
  "$NAME" "$EP" "$SIG" "$DIP" "$AMP" "$FINAL" > "$PEEK/final_extra.json"
"$PY" -u "$ROOT/figs/dashboard/build_dashboard.py" --acq 00017 --tag final \
  --extra-methods "$PEEK/final_extra.json" --skip-missing --preset veryfast \
  --methods "tb_bs4_ep0,final" || true
echo "[final] DONE $(date -Is)"
echo "[final] PACKAGE : $FINAL"
echo "[final] COMPARE : $ROOT/figs/dashboard/run12_00017_final/index.html"

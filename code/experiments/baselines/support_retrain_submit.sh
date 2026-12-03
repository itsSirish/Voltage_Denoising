#!/bin/bash
# support_retrain_20261113 submission. usage: bash submit.sh N_EPOCHS SLOT_TIME "BS list"
# Per arm: plan.json (refuses to overwrite a different plan), 3 training slots x 2 twins (one tandon + one
# general account; slot k+1 afterany slot k; a twin that finds the lock held exits 0; the job that finishes
# training+inference cancels the arm's still-pending siblings), then one cpu_short scoring job afterany all.
set -euo pipefail
N=${1:?n_epochs}; T=${2:?slot time}; ARMS=${3:-"3 5 7"}
ROOT=/scratch/vsp7230/Voltage_Denoising
J=$ROOT/code/experiments/baselines
E=$ROOT/experiments/new_runs/support_retrain
PY=/scratch/vsp7230/miniconda3/envs/torch121/bin/python
cd "$J"
declare -A S1A=([3]=torch_pr_60_tandon_advanced [5]=torch_pr_62_tandon_priority [7]=torch_pr_60_tandon_advanced)
declare -A S1B=([3]=torch_pr_62_general [5]=torch_pr_60_general [7]=torch_pr_60_general)
declare -A S2A=([3]=torch_pr_62_tandon_priority [5]=torch_pr_60_tandon_advanced [7]=torch_pr_62_tandon_priority)
declare -A S2B=([3]=torch_pr_60_general [5]=torch_pr_62_general [7]=torch_pr_62_general)
for BS in $ARMS; do
  RUN=$E/bs$BS; mkdir -p "$RUN"
  "$PY" - "$RUN/plan.json" "$N" "$BS" <<'EOF'
import json, os, sys, time
p, n, bs = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
ev = sorted({max(1, round(n * f)) - 1 for f in (1/16, 1/8, 1/4, 1/2)} | {n - 1})   # model_<E> indices (0-based)
plan = dict(n_epochs=n, eval_model_epochs=ev, eval_completed_epochs=[e + 1 for e in ev], bs_size=bs,
            patch_size=[61, 128, 128], patch_interval=[10, 64, 64], batch_size=16, lr=5e-4, input_frames=61,
            steps_per_epoch=6090, patches_per_epoch=97440, save_every=10,
            train=[f"data_run12_yfloor_sessionaligned_reflectpad16/recon_{i:05d}_adaptive_yfloor.tif" for i in range(1, 17)],
            test="recon_00017_adaptive_yfloor.tif (never trained on)")
if os.path.exists(p):
    old = json.load(open(p)); old.pop("created", None)
    if old != plan:
        sys.exit(f"{p} exists with a different plan; refusing")
    print("plan exists (same)")
else:
    plan["created"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    json.dump(plan, open(p, "w"), indent=1); print("plan", plan["eval_completed_epochs"])
EOF
  ids=()
  a=$(sbatch --parsable --account=${S1A[$BS]} --time=$T --job-name=vd_suprt_bs$BS train.sbatch $BS)
  b=$(sbatch --parsable --account=${S1B[$BS]} --time=$T --job-name=vd_suprt_bs$BS train.sbatch $BS)
  ids+=($a $b); prev="$a:$b"
  for slot in 2 3; do
    if [ $slot = 2 ]; then A=${S2A[$BS]}; B=${S2B[$BS]}; else A=${S1A[$BS]}; B=${S1B[$BS]}; fi
    a=$(sbatch --parsable --account=$A --time=$T --job-name=vd_suprt_bs$BS --dependency=afterany:$prev train.sbatch $BS)
    b=$(sbatch --parsable --account=$B --time=$T --job-name=vd_suprt_bs$BS --dependency=afterany:$prev train.sbatch $BS)
    ids+=($a $b); prev="$a:$b"
  done
  printf '%s\n' "${ids[@]}" > "$J/ids_train_bs$BS.txt"
  all=$(IFS=:; echo "${ids[*]}")
  sc=$(sbatch --parsable --account=torch_pr_60_tandon_advanced --job-name=vd_suprt_score_bs$BS --dependency=afterany:$all score.sbatch $BS)
  echo "$(date -Is) bs$BS N=$N slot_time=$T train=${ids[*]} score=$sc" | tee -a "$J/submissions.txt"
done

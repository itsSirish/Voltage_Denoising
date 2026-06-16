#!/usr/bin/env python3
"""run_pipeline.py — submit the voltage-imaging pipeline as a SLURM job DAG.

Each stage is its own sbatch job, chained with --dependency=afterok, and every
stage reuses the existing standalone script:

    splat_and_viz  (reconstruct splatted.tif + viz_movie visualization)
      ├─→ align_motion_correct   splatted.tif -> splatted_amc.tif
      ├─→ bm4d_denoise           splatted.tif -> BM4D/
      └─→ support_denoise        splatted.tif -> SUPPORT/
                                   └─→ dashboard (afterok: bm4d AND support)

A failed stage cancels everything downstream (--kill-on-invalid-dep=yes).

Usage:
    python run_pipeline.py                 # submit the whole DAG
    python run_pipeline.py --dry-run       # print sbatch commands only
"""

import argparse
import os
import subprocess

PYTHON  = "/scratch/ka3655/conda_envs/canvas/bin/python"
SCRIPTS = "/scratch/ka3655/Neuroinformatics"
DATA    = "/scratch/vsp7230/Voltage_Denoising/data"
RAW     = os.path.join(DATA, "vis-stim-force1s-FOV3_440Hz_8X_2p5x1SAM_0p71t-0p9s-FF_"
                             "0p25ms-fb_bin1_filter_on_EOD-off_00011.tif")
OUT     = "/scratch/ka3655/Neuroinformatics/run016_out/trial_00011"
LOGS    = "/scratch/ka3655/Neuroinformatics/logs"

ACCOUNT   = "torch_pr_608_tandon_advanced"
PARTITION = "h200_tandon"

# per-stage SLURM resources: (cpus, mem, walltime, gpu)
RES = {
    "splatviz":  (8,  "64G",  "04:00:00", False),
    "amc":       (8,  "64G",  "04:00:00", False),
    "bm4d":      (16, "128G", "12:00:00", False),
    "support":   (8,  "64G",  "08:00:00", True),
    "dashboard": (8,  "128G", "02:00:00", False),
}


def submit(name, wrap, res_key, deps=None, dry=False):
    cpus, mem, walltime, gpu = RES[res_key]
    sbatch = [
        "sbatch", "--parsable",
        f"--job-name=vi_{name}",
        f"--account={ACCOUNT}", f"--partition={PARTITION}",
        "--nodes=1", "--ntasks=1",
        f"--cpus-per-task={cpus}", f"--mem={mem}", f"--time={walltime}",
        f"--output={LOGS}/{name}_%j.out",
        f"--error={LOGS}/{name}_%j.err",
    ]
    if gpu:
        sbatch.append("--gres=gpu:1")
    if deps:
        sbatch.append(f"--dependency=afterok:{':'.join(deps)}")
        sbatch.append("--kill-on-invalid-dep=yes")
    sbatch.append(f"--wrap={wrap}")

    dep_str = f"  (after {','.join(deps)})" if deps else ""
    if dry:
        print(f"\n# {name}{dep_str}")
        print("  " + " ".join(sbatch[:-1]) + f" \\\n    --wrap='{wrap}'")
        return f"<{name}>"
    out = subprocess.run(sbatch, capture_output=True, text=True, check=True)
    jid = out.stdout.strip().split(";")[0]
    print(f"  submitted vi_{name}: {jid}{dep_str}")
    return jid


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raw",      default=RAW)
    ap.add_argument("--out",      default=OUT)
    ap.add_argument("--n-epochs", type=int, default=200)
    ap.add_argument("--roi-ids",  type=int, nargs="*", default=[5, 13, 17])
    ap.add_argument("--stride",   type=int, default=10)
    ap.add_argument("--dry-run",  action="store_true")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    os.makedirs(LOGS, exist_ok=True)

    splatted    = os.path.join(args.out, "splatted.tif")
    amc_tif     = os.path.join(args.out, "splatted_amc.tif")
    support_tif = os.path.join(args.out, "SUPPORT", "support_denoised_stack.tif")
    bm4d_tif    = os.path.join(args.out, "BM4D", "bm4d_denoised_stack.tif")
    rois        = " ".join(str(r) for r in args.roi_ids)
    S           = lambda f: os.path.join(SCRIPTS, f)

    wrap_sv   = f"{PYTHON} {S('splat_and_viz.py')} --raw {args.raw} --out {args.out}"
    wrap_amc  = f"{PYTHON} {S('align_motion_correct.py')} {splatted} --out {amc_tif}"
    wrap_bm4d = f"{PYTHON} {S('bm4d_denoise.py')} {splatted} --out {args.out} --chunk-size 64 --overlap 8 --fps 20"
    wrap_sup  = f"{PYTHON} {S('support_denoise.py')} {splatted} --out {args.out} --n-epochs {args.n_epochs} --fps 20"
    wrap_dash = (f"{PYTHON} {S('dashboard.py')} --raw {args.raw} --splatted {splatted} "
                 f"--support {support_tif} --bm4d {bm4d_tif} --out {args.out} "
                 f"--roi-ids {rois} --stride {args.stride} --fps 440 --gif-fps 20")

    print("submitting pipeline DAG:" if not args.dry_run else "DRY RUN — sbatch commands:")
    jid_sv   = submit("splatviz",  wrap_sv,   "splatviz",  dry=args.dry_run)
    jid_amc  = submit("amc",       wrap_amc,  "amc",       deps=[jid_sv], dry=args.dry_run)
    jid_bm4d = submit("bm4d",      wrap_bm4d, "bm4d",      deps=[jid_sv], dry=args.dry_run)
    jid_sup  = submit("support",   wrap_sup,  "support",   deps=[jid_sv], dry=args.dry_run)
    jid_dash = submit("dashboard", wrap_dash, "dashboard", deps=[jid_bm4d, jid_sup], dry=args.dry_run)

    if not args.dry_run:
        print("\nDAG submitted:")
        print(f"  splat_and_viz  {jid_sv}")
        print(f"  amc            {jid_amc}   (after splat_and_viz)")
        print(f"  bm4d           {jid_bm4d}  (after splat_and_viz)")
        print(f"  support        {jid_sup}   (after splat_and_viz)")
        print(f"  dashboard      {jid_dash}  (after bm4d + support)")
        print(f"\nmonitor:  squeue -u $USER")
        print(f"cancel all: scancel {jid_sv} {jid_amc} {jid_bm4d} {jid_sup} {jid_dash}")


if __name__ == "__main__":
    main()

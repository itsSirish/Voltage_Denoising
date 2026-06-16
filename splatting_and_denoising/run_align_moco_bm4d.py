#!/usr/bin/env python3
"""run_align_moco_bm4d.py — align + motion-correct + BM4D over every kernel folder,
with full visualization and per-family collection panels.

For each splatted.tif found under the sweep tree, writes into the SAME folder:

    splatted.tif                  ← input (unchanged)
    splatted_amc.tif              ← aligned + motion-corrected
    splatted_amc_mean.png         ← mean projection
    splatted_amc.gif              ← temporal movie
    splatted_amc_bm4d.tif         ← aligned + motion-corrected + BM4D
    splatted_amc_bm4d_mean.png
    splatted_amc_bm4d.gif
    .amc.done / .bm4d.done        ← stage flags for --skip-existing

And at the sweep root, per-family collection dirs for each stage:
    {family}_amc_all_mean_pngs/   {slug}_mean.png  +  panel.png
    {family}_amc_all_gifs/        {slug}.gif  +  sweep.gif  +  sweep_ALL.gif
    {family}_amc_bm4d_all_mean_pngs/
    {family}_amc_bm4d_all_gifs/

Modes:
  python run_align_moco_bm4d.py                submit one SLURM job per folder + collect job
  python run_align_moco_bm4d.py --sequential   run everything in-process
  python run_align_moco_bm4d.py --one TIFPATH  process one file (used inside SLURM wrap)
  python run_align_moco_bm4d.py --collect      only build collection dirs (final SLURM job)
  python run_align_moco_bm4d.py --dry-run      print plan without executing
"""

import argparse, glob, math, os, shutil, subprocess, sys, time
import concurrent.futures
import numpy as np
import tifffile
import viz_movie

try:
    import imageio.v2 as imageio
except ImportError:
    import imageio

# ── paths ──────────────────────────────────────────────────────────────────────
PYTHON    = "/scratch/ka3655/conda_envs/canvas/bin/python"
SCRIPTS   = "/scratch/ka3655/Neuroinformatics"
SWEEP_OUT = "/scratch/ka3655/Neuroinformatics/run016_out/trial_00011/recon_kernels_sweep"
LOGS      = "/scratch/ka3655/Neuroinformatics/logs"
ACCOUNT   = "torch_pr_608_tandon_advanced"
PARTITION = "h200_tandon"

AMC_SCRIPT  = os.path.join(SCRIPTS, "align_motion_correct.py")
BM4D_SCRIPT = os.path.join(SCRIPTS, "bm4d_denoise.py")
ROI_DEFAULT = "/scratch/vsp7230/Voltage_Denoising/data/roistack.tif"

# per-config output stems
STAGES = {
    "amc":      {"in": "splatted.tif",     "out": "splatted_amc.tif",         "flag": ".amc.done"},
    "bm4d":     {"in": "splatted_amc.tif", "out": "splatted_amc_bm4d.tif",    "flag": ".bm4d.done"},
}
# for viz
GIF_MAX_FRAMES = 300
GIF_STRIDE     = 10
GIF_FPS        = 15


# ── ROI cache ───────────────────────────────────────────────────────────────
_ROI_CACHE = {}

def _get_roi(tif):
    if not os.path.exists(ROI_DEFAULT):
        return None, None
    shape = tuple(viz_movie.load_movie(tif, n=1).shape[1:])
    if shape not in _ROI_CACHE:
        _ROI_CACHE[shape] = viz_movie.load_roi(ROI_DEFAULT, shape=shape)
    return _ROI_CACHE[shape]


# ── discovery ──────────────────────────────────────────────────────────────────

def find_splatted(sweep_dir):
    """Find every splatted.tif under sweep_dir, trying multiple folder depths."""
    # try family/slug/splatted.tif  (2-level — expected from recon_kernels_sweep)
    hits = sorted(glob.glob(os.path.join(sweep_dir, "*", "*", "splatted.tif")))
    if hits:
        hits = [h for h in hits if "_all_mean_pngs" not in h and "_all_gifs" not in h]
        if hits:
            print(f"  structure: sweep/<family>/<slug>/splatted.tif  ({len(hits)} found)")
            return hits

    # try flat slug/splatted.tif  (1-level)
    hits = sorted(glob.glob(os.path.join(sweep_dir, "*", "splatted.tif")))
    if hits:
        hits = [h for h in hits if "_all_mean_pngs" not in h and "_all_gifs" not in h]
        if hits:
            print(f"  structure: sweep/<slug>/splatted.tif  ({len(hits)} found)")
            return hits

    # try trial sub-dir level  (3-level)
    hits = sorted(glob.glob(os.path.join(sweep_dir, "*", "*", "*", "splatted.tif")))
    if hits:
        hits = [h for h in hits if "_all_mean_pngs" not in h and "_all_gifs" not in h]
        if hits:
            print(f"  structure: sweep/<trial>/<family>/<slug>/splatted.tif  ({len(hits)} found)")
            return hits

    # full recursive fallback
    hits = []
    for root, dirs, files in os.walk(sweep_dir):
        if "splatted.tif" in files:
            path = os.path.join(root, "splatted.tif")
            if "_all_mean_pngs" not in path and "_all_gifs" not in path:
                hits.append(path)
    if hits:
        print(f"  structure: (recursive)  ({len(hits)} found)")
        return sorted(hits)

    # nothing found — print what IS in the directory to help debug
    print(f"\n  sweep_dir contents of {sweep_dir}:")
    try:
        for entry in sorted(os.listdir(sweep_dir))[:30]:
            full = os.path.join(sweep_dir, entry)
            if os.path.isdir(full):
                sub = os.listdir(full)[:5]
                print(f"    {entry}/  [{', '.join(sub)}{'...' if len(os.listdir(full))>5 else ''}]")
            else:
                print(f"    {entry}")
    except Exception as e:
        print(f"    (could not list: {e})")
    return []


def slug_and_family(splat_tif):
    slug   = os.path.basename(os.path.dirname(splat_tif))
    family = os.path.basename(os.path.dirname(os.path.dirname(splat_tif)))
    return slug, family


# ── single-folder processing ───────────────────────────────────────────────────

def process_one(splat_tif, amc_args, bm4d_args, skip_existing, dry):
    folder     = os.path.dirname(splat_tif)
    slug, _fam = slug_and_family(splat_tif)

    amc_tif  = os.path.join(folder, STAGES["amc"]["out"])
    amc_flag = os.path.join(folder, STAGES["amc"]["flag"])
    if skip_existing and os.path.exists(amc_flag):
        print(f"  [{slug}] amc already done — skip")
    else:
        cmd = [PYTHON, AMC_SCRIPT, splat_tif, "--out", amc_tif] + amc_args
        print(f"  [{slug}] align+moco")
        if not dry:
            subprocess.run(cmd, check=True); open(amc_flag, "w").close()
    if not dry and os.path.exists(amc_tif):
        roi, contour = _get_roi(amc_tif)
        viz_movie.visualize(amc_tif, folder, "splatted_amc", roi=roi, contour=contour,
                            title=f"{slug} — align+moco")
        print(f"  [{slug}] amc viz done")

    bm4d_tif  = os.path.join(folder, STAGES["bm4d"]["out"])
    bm4d_flag = os.path.join(folder, STAGES["bm4d"]["flag"])
    if skip_existing and os.path.exists(bm4d_flag):
        print(f"  [{slug}] bm4d already done — skip")
    else:
        cmd = [PYTHON, BM4D_SCRIPT, amc_tif, "--out", folder] + bm4d_args
        print(f"  [{slug}] bm4d")
        if not dry:
            subprocess.run(cmd, check=True); _normalise_bm4d_output(folder, bm4d_tif)
            open(bm4d_flag, "w").close()
    if not dry and os.path.exists(bm4d_tif):
        roi, contour = _get_roi(bm4d_tif)
        viz_movie.visualize(bm4d_tif, folder, "splatted_amc_bm4d", roi=roi, contour=contour,
                            title=f"{slug} — align+moco+BM4D")
        print(f"  [{slug}] bm4d viz done")


def _normalise_bm4d_output(folder, desired_path):
    if os.path.exists(desired_path): return
    for cand in ("BM4D/bm4d_denoised_stack.tif", "bm4d_denoised_stack.tif",
                 "BM4D/bm4d_denoised.tif", "bm4d_denoised.tif", "denoised_stack.tif"):
        src = os.path.join(folder, cand)
        if os.path.exists(src):
            os.replace(src, desired_path)
            return
    print(f"    [warn] no BM4D output found in {folder} to rename")


# ── per-family collection (via viz_movie) ────────────────────────────────────

def _collection_item(tif, slug):
    mov = viz_movie.load_movie(tif, n=60)
    small = viz_movie.rollmean_frames(mov)
    step = max(1, len(small) // viz_movie.GRID_MAXFR)
    return {"label": slug, "stem": slug, "mean": mov.mean(0),
            "small": small[::step][:viz_movie.GRID_MAXFR]}


def collect_all(sweep_dir):
    families = {}
    for splat_tif in find_splatted(sweep_dir):
        slug, fam = slug_and_family(splat_tif)
        families.setdefault(fam, []).append(slug)
    for fam, slugs in sorted(families.items()):
        fam_dir = os.path.join(sweep_dir, fam)
        print(f"\n[collect] {fam}  ({len(slugs)} slugs)")
        for stage_key, stem in [("amc", "splatted_amc"), ("amc_bm4d", "splatted_amc_bm4d")]:
            items = [_collection_item(os.path.join(fam_dir, s, f"{stem}.tif"), s)
                     for s in slugs
                     if os.path.exists(os.path.join(fam_dir, s, f"{stem}.tif"))]
            if not items:
                continue
            viz_movie.make_sweep_all(items,
                os.path.join(fam_dir, f"{stage_key}_movie_grid", f"{fam}_{stage_key}_movie_grid.gif"))
            print(f"  [{fam}/{stage_key}] {len(items)} configs")
    print(f"\n[collect] done → {sweep_dir}")


# ── SLURM submission ───────────────────────────────────────────────────────────

def submit_array(splats, amc_args, bm4d_args, skip_existing, dry, sweep_dir):
    """Submit one sbatch --array job for all folders, plus a chained collect job."""
    os.makedirs(LOGS, exist_ok=True)

    # write task list: one splatted.tif path per line, index = SLURM_ARRAY_TASK_ID
    task_file = os.path.join(sweep_dir, ".amc_task_list.txt")
    with open(task_file, "w") as f:
        for tif in splats:
            f.write(tif + "\n")
    print(f"task list ({len(splats)} entries): {task_file}\n")

    script  = os.path.join(SCRIPTS, "run_align_moco_bm4d.py")
    N       = len(splats) - 1
    skip_fl = " --skip-existing" if skip_existing else ""
    amc_s   = " ".join(amc_args)
    bm4d_s  = " ".join(bm4d_args)

    wrap = (f"{PYTHON} {script} --array-task {task_file}{skip_fl} "
            f"--amc-args '{amc_s}' --bm4d-args '{bm4d_s}'")

    sbatch_array = [
        "sbatch", "--parsable",
        f"--array=0-{N}",
        "--job-name=amc_array",
        f"--account={ACCOUNT}", f"--partition={PARTITION}",
        "--gres=gpu:1", "--nodes=1", "--ntasks=1",
        "--cpus-per-task=8", "--mem=64G", "--time=06:00:00",
        f"--output={LOGS}/amc_%A_%a.out",
        f"--error={LOGS}/amc_%A_%a.err",
        f"--wrap={wrap}",
    ]

    print("sbatch array command:")
    print("  " + " ".join(sbatch_array) + "\n")

    if dry:
        print(f"[dry-run] would submit array 0-{N} ({len(splats)} tasks) + collect job")
        return

    out       = subprocess.run(sbatch_array, capture_output=True, text=True, check=True)
    array_jid = out.stdout.strip().split(";")[0]
    print(f"array job submitted: {array_jid}  ({len(splats)} tasks, 0-{N})")

    # collect job — waits for the whole array to finish
    dep          = f"afterok:{array_jid}"
    wrap_collect = f"{PYTHON} {script} --collect --sweep-out {sweep_dir}"
    sbatch_c     = [
        "sbatch", "--parsable",
        "--job-name=amc_collect",
        f"--account={ACCOUNT}", f"--partition={PARTITION}",
        "--gres=gpu:1", "--nodes=1", "--ntasks=1",
        "--cpus-per-task=4", "--mem=32G", "--time=02:00:00",
        f"--dependency={dep}", "--kill-on-invalid-dep=yes",
        f"--output={LOGS}/amc_collect_%j.out",
        f"--error={LOGS}/amc_collect_%j.err",
        f"--wrap={wrap_collect}",
    ]
    out         = subprocess.run(sbatch_c, capture_output=True, text=True, check=True)
    collect_jid = out.stdout.strip().split(";")[0]
    print(f"collect job submitted: {collect_jid}  (runs after array {array_jid} finishes)")
    print(f"\nmonitor:   squeue -u $USER")
    print(f"cancel:    scancel {array_jid} {collect_jid}")


# ── CLI ────────────────────────────────────────────────────────────────────────

def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sweep-out",    default=SWEEP_OUT)
    ap.add_argument("--array-task",   metavar="TASK_FILE",
                    help="process the SLURM_ARRAY_TASK_ID-th line of TASK_FILE (set by SLURM)")
    ap.add_argument("--one",          metavar="SPLATTED_TIF",
                    help="process a single splatted.tif directly")
    ap.add_argument("--collect",      action="store_true",
                    help="build per-family collection dirs only (final SLURM job)")
    ap.add_argument("--sequential",   action="store_true",
                    help="run one folder at a time (default: parallel)")
    ap.add_argument("--parallel", type=int, default=None, metavar="N",
                    help="number of parallel workers (default: cpu_count)")
    ap.add_argument("--skip-existing",action="store_true",
                    help="skip stages whose .done flag is present")
    ap.add_argument("--dry-run",      action="store_true")
    ap.add_argument("--amc-args",     default="",
                    help="extra flags forwarded to align_motion_correct.py (quoted)")
    ap.add_argument("--bm4d-args",    default="",
                    help="extra flags forwarded to bm4d_denoise.py (quoted)")
    args = ap.parse_args()

    amc_args  = args.amc_args.split()  if args.amc_args.strip()  else []
    bm4d_args = args.bm4d_args.split() if args.bm4d_args.strip() else []

    # ── array-task mode (inside a SLURM array job) ────────────────────────
    if args.array_task:
        task_id = int(os.environ.get("SLURM_ARRAY_TASK_ID", 0))
        with open(args.array_task) as f:
            splats_list = [l.strip() for l in f if l.strip()]
        if task_id >= len(splats_list):
            sys.exit(f"SLURM_ARRAY_TASK_ID={task_id} out of range "
                     f"(only {len(splats_list)} tasks)")
        splat_tif = splats_list[task_id]
        print(f"[array task {task_id}] {splat_tif}")
        process_one(splat_tif, amc_args, bm4d_args, args.skip_existing, args.dry_run)
        return

    # ── single-file mode ──────────────────────────────────────────────────
    if args.one:
        process_one(args.one, amc_args, bm4d_args, args.skip_existing, args.dry_run)
        return

    # collect-only mode (final SLURM job)
    if args.collect:
        collect_all(args.sweep_out)
        return

    splats = find_splatted(args.sweep_out)
    if not splats:
        sys.exit(f"No splatted.tif found under {args.sweep_out}")
    print(f"found {len(splats)} splatted.tif\n")

    # sequential or parallel local execution
    if args.sequential or args.parallel is not None or True:
        import os as _os
        from concurrent.futures import ProcessPoolExecutor, as_completed

        n_workers = 1 if args.sequential else (args.parallel or _os.cpu_count())
        print(f"running {len(splats)} folders  workers={n_workers}\n")

        def _task(tif):
            process_one(tif, amc_args, bm4d_args, args.skip_existing, args.dry_run)
            return tif

        if n_workers == 1:
            for i, tif in enumerate(splats, 1):
                print(f"[{i}/{len(splats)}] {tif}")
                _task(tif)
        else:
            with ProcessPoolExecutor(max_workers=n_workers) as ex:
                futs = {ex.submit(_task, tif): tif for tif in splats}
                done = 0
                for fut in as_completed(futs):
                    done += 1
                    tif = futs[fut]
                    try:
                        fut.result()
                        print(f"  [{done}/{len(splats)}] done  {os.path.dirname(tif)}")
                    except Exception as e:
                        print(f"  [{done}/{len(splats)}] FAILED {tif}\n    {e}")

        if not args.dry_run:
            collect_all(args.sweep_out)
        return


if __name__ == "__main__":
    main()

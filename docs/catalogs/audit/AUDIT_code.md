# AUDIT of code/ (read-only, 2026-12-02/03)

Scope: everything under `code/`. Nothing was moved. "Used by" means a script that imports or calls the file. Only `experiments/*/*/scripts`, `code/`, `notes/memory/*.md` and the root `*.md` were searched. Verdicts: **KEEP | FLATTEN | MOVE | ARCHIVE | JUNK**.

**Totals:** code/ is about 3.2 GB. recon/ is 2.9 GB (lab clones 1.4 GB, voltage-imaging-recon 1.5 GB: figures 782 MB, .venv 553 MB). baselines/ is 289 MB, almost all third-party. The actual DenCell code (dencell/ + eval/ + sim/) is about 1.5 MB.

## Biggest problems

1. **98% of code/ is not our code.** It is outputs (782 MB figures, 91 MB meeting folder, 42 MB recon_out), a broken venv (553 MB) and lab repo clones (1.4 GB, including a 904 MB .git). The DenCell code itself is about 1.5 MB.
2. **Nothing in code/ produces the input movies.** `vrecon/methods.py` defines `adaptive_yfloor` (REGISTRY, `hymin=0.65`). The only driver, `recon/jobs/recon_adaptive_acq.py`, accepts only `adaptive` or `adaptive_sharp`. The script that actually builds the aligned recon movies is `experiments/6_explainers/2026-09-17_multifov_audits/scripts/prepare_aligned.py`. Its path is broken: `parents[3]/'recon/voltage-imaging-recon'` now resolves to `experiments/recon/...`. Also, 9 tracked files in the recon repo are uncommitted, including `vrecon/methods.py`, the definition of the input method. **Commit them.**
3. **CellMincer import is broken.** The torch121 env has an editable install pointing to `/scratch/vsp7230/Voltage_Denoising/external/CellMincer/cellmincer`, which no longer exists. Fix with `pip install -e code/third_party/CellMincer --no-deps`.
4. **The recon `.venv` is dead.** It was built at `/scratch/vsp7230/Voltage_Denoising/voltage-imaging-recon`. Its editable finder and shebangs point there. `recon_adaptive_sharp_all.sbatch` only works because it `cd`s into the repo.
5. **`SUPPORT_shoham/.git` is a broken gitlink.** It points to `/scratch/vsp7230/Voltage_Denoising/denoise/SUPPORT/.git/worktrees/SUPPORT_shoham`, and `denoise/` is gone.
6. **The old model files cannot be archived yet.** `train.py:16` and `infer.py:9` import `model.SUPPORTFormer` at module top, and `model.py` imports `convhole`. `train.py:428-439` imports the spike-window sampler (`_balanced_sampler`, `_event_flags`) from `constrained_event.py` and `_fullframe_event_flags` from `maskfree_event.py`.
7. **Stale paths after the restructure:**
   - `eval/dashboards/build_dashboard.py` writes to `results/dashboards` (now `presentation/dashboard`) and reads `results/manual_reference_events.json` (now `data/reference_events/`).
   - `recon/krig_backend.py` and `recon_kernels.py` import from `/scratch/vsp7230/eo-accelerated-2p` and the repo root. Both are gone.
   - Most wrappers point at `denoise/`, `conda_envs/voltage_denoise`, `methods/RAFT` or `results/raft`, all of which are missing.
   - `infer_support_shoham.py` looks for `SUPPORT_shoham` next to itself.
   - `train.py --results_dir` defaults to a flat `models/<exp>`. That does not match the new `models/<recording>/<mask>/<size>_<stage>_<date>` layout.
   - `dencell/eval_frontier.py`, `eval/score_denoised.py` and `build_dashboard.py` carry a `sys.path[:0]=[code/eval, code/recon]` patch from the restructure. It works but is fragile.

## code/dencell (799K, 33 files)
| path | size | n | what it is | used by | verdict | reason |
|---|---|---|---|---|---|---|
| train.py | 72K | 1 | DenCell training (stages A/A2/B, losses, sampler) | experiments/1_final_model/2026-11-23_best_model_all_data/scripts/train.sbatch + ~30 sbatch | KEEP | core |
| infer.py | 7K | 1 | inference; builds the model from the norm.npz arch | same train.sbatch | KEEP | core |
| dataset.py | 9K | 1 | VoltageWindowDataset, stage suffixes, VD_DATA_ROOT | train.py, infer.py | KEEP | core |
| model_v3.py | 16K | 1 | DenCell model (temporal TF + spatial_blind Laine + 1x1 fuse) | train.py/infer.py `--arch v3` (all current) | KEEP | core |
| laine.py | 5K | 1 | blind-spot spatial CNN | model_v3.py:158 | KEEP | core |
| constrained_event.py | 22K | 1 | old frozen-baseline event model, **plus** `_event_flags` and `_balanced_sampler` (the spike-window sampler) | train.py:428,432 (every recipe with `--event_fraction`) | KEEP for now | extract the 2 sampler functions into `sampler.py`, then ARCHIVE the rest |
| maskfree_event.py | 6K | 1 | mask-free fullframe event flags | train.py:439 (`--event_source fullframe`), experiments/5_baselines/2026-10-14_.../scripts/ours/pr_v2.sbatch | KEEP for now | merge into `sampler.py` |
| model.py | 9K | 1 | v1 SUPPORTFormer (June) | train.py:16 and infer.py:9 top-level import | KEEP for now | make the import lazy (v1 branch only), then ARCHIVE |
| convhole.py | 2K | 1 | SUPPORT hole conv (v1 only) | model.py:19 | KEEP for now | goes with model.py |
| eval_frontier.py | 3K | 1 | per-epoch frontier eval (`--eval_every`, default 0) | train.py:674 (lazy, try/except) | ARCHIVE | off by default, uses the old spike_snr_eval metric, sys.path hack; train.py already survives its absence |
| model_v2.py | 7K | 1 | v2 + VideoMAE loader | lazy only (arch v2; model_v3:195 only if pretrained+joint) | ARCHIVE | no current `--arch v2` user; imports are lazy, so safe |
| model_v3_convdec.py | 5K | 1 | v3 + conv decoder (June) | only code/recon/jobs/sf_adaptive_sharp_v3c_center_stripe_pilot.sbatch (Aug) | ARCHIVE | lazy import, safe |
| train_dff.py | 63K | 1 | train.py fork with dF/F targets | experiments/4_cell_masks/2026-10-30_nmf_footprints/scripts/dff/mf_dff.sbatch, 2026-10-28_v1_frame_rates/scripts/fix.sbatch (finished) | ARCHIVE | finished ablation; 63K near-duplicate of train.py |
| train_patchtrace.py | 62K | 1 | train.py fork with patch-trace loss | 2026-10-28_v1_frame_rates/scripts/fix.sbatch (finished) | ARCHIVE | same |
| *.bak_20261202 (train, infer, laine, model_v3) | 100K | 4 | pre-kernel-size-change copies | none | ARCHIVE | finished kernel change (brief) |
| .ipynb_checkpoints/ | 7K | 1 | Jupyter autosave of infer.py | none | JUNK | autosave |
| \_\_pycache\_\_/ | 400K | 14 | bytecode | – | JUNK | cache |

## code/eval (561K, 39 files)
| path | size | n | what it is | used by | verdict | reason |
|---|---|---|---|---|---|---|
| score_one_ruler.py | 11K | 1 | THE scorer (one ruler, oneruler_00017.json) | 2026-11-23 train.sbatch, 2026-11-11 train.sbatch, ablations | KEEP | core |
| rim2.py | 3K | 1 | split-corr/rim fidelity + bg (one ruler) | 3_ablations/2026-11-01_tiny_pipeline_ablations/scripts/tiny_pipe.sbatch, 4_cell_masks/2026-10-30 mf_*.sbatch | KEEP | used by ablations |
| run12_gt_spikes.py | 16K | 1 | ROI/bg masks + calibrated run12 events | imported by build_dashboard.py:91, score_reference_free.py:48, sim/measure_real_stats.py:18 | KEEP | library |
| score_reference_free.py | 9K | 1 | reference-free scores (run11) | sim/measure_real_stats.py:19 | KEEP | library |
| spike_snr_eval.py | 10K | 1 | old Jun-Aug frontier metric | dencell/eval_frontier.py, score_denoised.py, hybrid_matched.py | ARCHIVE | its importers are being archived too |
| rim_metric.py | 5K | 1 | rim v1 | none | ARCHIVE | superseded by rim2.py |
| score_denoised.py | 6K | 1 | old frontier scorer with alignment | old recon/jobs, wrappers sbatch only | ARCHIVE | superseded by one ruler |
| score_roi_denoised.py | 6K | 1 | single-ROI scorer | old sbatch only | ARCHIVE | superseded |
| score_manual_reference_events.py | 5K | 1 | 4 manual ROI7 events scorer | none | ARCHIVE | not called |
| score_texture_seam.py | 3K | 1 | ROI/bg grain seam gate (Aug) | none | ARCHIVE | not called |
| score_all_twobranch.sh | 2K | 1 | batch scorer, Oct two-branch era | none | ARCHIVE | not called |
| hybrid_matched.py | 6K | 1 | krig-residual spike re-add (Jun-Jul) | notes only | ARCHIVE | dead method |
| make_critical_event_diagnostic.py | 5K | 1 | ROI7 frames 2909-2911 figure | none | ARCHIVE (or MOVE to an experiment) | one-off figure |
| probe_saliency_calibration.py | 8K | 1 | saliency-sigma probe | train.py help text only | ARCHIVE | one-off probe |
| eval_loss_terms.py | 8K | 1 | per-checkpoint loss decomposition | train.py help text only | ARCHIVE | one-off probe |
| roi_panel_scaled.py | 14K | 1 | old-FOV movie+traces panel | old recon/jobs + wrappers sbatch only | ARCHIVE | old FOV deliverable |
| \_\_pycache\_\_/ | 223K | 15 | bytecode | – | JUNK | cache |
| dashboards/build_dashboard.py | 82K | 1 | raw-vs-denoised HTML dashboard builder | 1_final_model/2026-10-28_v1_frame_rates/scripts/dash*.sbatch, dash_20261117/build.sbatch | KEEP | presentation/dashboard; **fix OUTROOT/REFERENCES paths** |
| dashboards/lite_dashboard.py | 2K | 1 | single-file lite HTML | build_dashboard.py:703; 5_baselines/2026-10-14 render*.py | KEEP | library |
| dashboards/lab_pipeline.py | 8K | 1 | port of the lab ROI-trace pipeline | build_dashboard.py:359; v1_frame_rates/scripts/score/fit_lab_weights.py | KEEP | library |
| dashboards/dash_20261117/ | 3K | 2 | job: baselines dashboard sbatch + methods JSON | none (finished job; JSON paths stale) | MOVE | to experiments/5_baselines/2026-11-13_baselines_vs_dencell_one_ruler/scripts/dashboard/ (a job, not code) |
| dashboards/\_\_pycache\_\_/ | 126K | 3 | bytecode | – | JUNK | cache |

## code/sim (142K, 11 files)
| path | size | n | what it is | used by | verdict | reason |
|---|---|---|---|---|---|---|
| simulate_voltage.py | 20K | 1 | synthetic voltage movie with GT | 3_ablations/2026-09-17_coverage/scripts/build_simulation.py; PLAN/STATE | KEEP | the only ground-truth tool |
| measure_real_stats.py | 9K | 1 | real-data stats the simulator matches | build_simulation.py, simulate_voltage.py | KEEP | |
| score_sim.py | 15K | 1 | full-reference scoring on sim | notes only | KEEP | belongs with the simulator |
| compare_stats.py, make_baselines.py | 4K | 2 | sim-vs-real stats; classical baselines on sim | none | ARCHIVE | not called |
| real_stats_run12_00017.json | 7K | 1 | measured stats (an output) | simulator default input | MOVE | to data/sim/ (data inside code); its source path data_run12_yfloor_... is stale |
| \_\_pycache\_\_/ | 87K | 5 | bytecode | – | JUNK | cache |

## code/baselines (289M, 505 files)
The baseline runs that are actually live are in `experiments/5_baselines/*/scripts`: 2026-10-14 support/deepvid/cellmincer, 2026-11-13_support_retrain (it carries its own SUPPORT `source/` copy), and caiman. `code/baselines/wrappers` is the May-Aug `denoise/` toolbox.

| path | size | n | what it is | used by | verdict | reason |
|---|---|---|---|---|---|---|
| baselines/ (wrapper level) | – | – | holds only wrappers/ + third_party/ | – | FLATTEN | third_party -> code/third_party; wrappers -> archive |
| wrappers/ (whole) | 138K | 42 | May-Aug SUPPORT/SRDTrans/BM4D/UDVD/RAFT runners, render_*.sh shims, env builder | no current script; most paths broken (denoise/, conda_envs/voltage_denoise, methods/RAFT) | ARCHIVE | -> archive/code/baselines_wrappers_2026-05_08/ |
| wrappers/infer_support_shoham.py, support_shoham_adaptive_sharp_tomcfg.sbatch | 8K | 2 | SUPPORT-shoham inference / Aug job | docstring mention in 5_baselines/2026-11-13_support_retrain/scripts/infer.py | ARCHIVE | broken path (HERE/SUPPORT_shoham) |
| wrappers/write_cellmincer_manifest.py, prepare_data.py, raft_register.py, run_udvd_adash.py, infer_fast_float.py, infer_support.py | 31K | 6 | old per-method helpers | none current | ARCHIVE | |
| wrappers/build_env.log | 11K | 1 | build log | – | JUNK | log |
| wrappers/\_\_pycache\_\_/ | 66K | 8 | bytecode | – | JUNK | cache |
| third_party/SUPPORT | 108M | 161 | NICALab SUPPORT @9fba0f4 (local edit to src/train.py) | 5_baselines/2026-10-14 scripts/support/support_bm.py `--support_dir` | MOVE | -> code/third_party/SUPPORT (optional: drop data/sample_data.tif, 39M) |
| third_party/CellMincer | 91M | 98 | cellarium CellMincer (editable install in torch121) | 5_baselines/2026-10-14 scripts/cellmincer/*, 2026-09_cellmincer_run12 | MOVE | -> code/third_party/CellMincer; **re-point the editable install**; docs/source/_static (46M images) optional trim |
| third_party/DeepVID_gh | 26M | 51 | bu-cisl DeepVID v1 + pretrained .h5 | 5_baselines/2026-10-14 scripts/deepvid/*.sbatch (H5 path) | MOVE | -> code/third_party/DeepVID_gh |
| third_party/DeepVIDv2 | 2.7M | 45 | bu-cisl DeepVIDv2 | 6_explainers/2026-09-10_meeting_audits scripts only; closure outputs keep their own source copy; retrain startup failed | ARCHIVE | not part of the current comparison |
| third_party/SUPPORT_shoham | 62M | 108 | lab fork of SUPPORT (phase conditioning, splatting stage) | only the archived Aug sbatch | ARCHIVE | broken gitlink; duplicates SUPPORT's sample tif and trained_models |

## code/recon (2.9G)
| path | size | n | what it is | used by | verdict | reason |
|---|---|---|---|---|---|---|
| krig_backend.py | 19K | 1 | June kriging-GUI backend | none (notes only) | ARCHIVE | imports recon_kernels from repo root + /scratch/vsp7230/eo-accelerated-2p, both gone |
| recon_kernels.py | 9K | 1 | Jun-Jul gridding-kernel sweep | krig_backend.py only | ARCHIVE | broken lab import |
| preprocess_recon.py | 7K | 1 | notch/high-pass temporal cleanup | none (memory "flicker-decardio-broken") | ARCHIVE | dead |
| splat_params.json | 0.5K | 1 | 3p5-FOV scan params (data) | July 3p5 loose scripts | MOVE | -> data/other_fov/drive_import_20260923/splat_params_3p5.json; byte-identical to voltage-imaging-recon/Data/3p5/splat_params.json |
| \_\_pycache\_\_/ | 66K | 3 | bytecode | – | JUNK | cache |
| jobs/recon_adaptive_acq.py | 3.5K | 1 | CLI: one acq -> vrecon recon stack | recon_adaptive_sharp_all.sbatch | KEEP, FLATTEN | -> code/recon/scripts/reconstruct_acq.py; add `adaptive_yfloor` to `--method`; fix default `--out_dir` (Voltage_Denoising/recon_train_adaptive, missing) |
| jobs/recon_adaptive_sharp_all.sbatch | 1.3K | 1 | Aug array job, adaptive_sharp over 80 acqs | none | ARCHIVE | finished job; uses the dead .venv |
| jobs/sf_recon_train.sbatch, vit_recon_train_ddp.sbatch, sf_adaptive_sharp_v3c_center_stripe_pilot.sbatch | 10K | 3 | Aug recon-kernel x model training sweeps | none | ARCHIVE | experiment jobs, not code; vit one calls archive/code/vit_early_own_model |
| jobs/\_\_pycache\_\_/ | 8K | 1 | bytecode | – | JUNK | cache |
| lab/ (wrapper) | 1.4G | 180 | 3 lab-code snapshots | – | ARCHIVE | not imported anywhere (lab_pipeline.py is a port) |
| lab/eo-accelerated-2p_20261029 | 1.4G | 163 | clone of shohamlab/eo-accelerated-2p (.git 904M, notebooks ~70M, figures 86M, vis-stim 273M, empty submodules VoltSFR/foci/pybreathmetrics) | none | ARCHIVE | -> archive/third_party/eo-accelerated-2p_20261029 (user rule: vendored repos stay in the project, so archive it, do not delete) |
| lab/lab_repo_main | 40M | 9 | Aug snapshot of the lab repo (splatting.py, utils.py, vis-stim notebooks + .code.py exports) | none (source of the lab_pipeline.py port) | ARCHIVE | older subset of the clone above |
| lab/shohamlab_visstim | 45M | 8 | Aug vis-stim notebooks + .code.txt exports | none | ARCHIVE | 41M notebook near-duplicates the one in lab_repo_main |
| voltage-imaging-recon/ (wrapper) | 1.5G | – | own git repo (itsSirish/voltage-imaging-recon), package `vrecon` | see below | FLATTEN | this repo becomes code/recon itself once everything else in recon/ is archived |

### code/recon/voltage-imaging-recon (leaf level)
| path | size | n | what it is | used by | verdict | reason |
|---|---|---|---|---|---|---|
| vrecon/ (__init__, geometry, methods, metrics, pipeline, spikes, splatting) | 196K | 14 | the reconstruction package; `methods.REGISTRY['adaptive_yfloor']` | recon_adaptive_acq.py; 6_explainers/2026-09-17_multifov_audits/scripts/prepare_aligned.py (broken path); tests | KEEP | source of the input movies; **commit the uncommitted edits** |
| scripts/ (reconstruct.py, make_movie.py) | 32K | 4 | `reconstruct` CLI + movie maker | pyproject entry points, Makefile | KEEP | |
| tests/ (3 tests + reference_acq00050.json) | 35K | 7 | package/GUI/regression tests | Makefile `test` | KEEP | |
| pyproject.toml, Makefile, README.md, requirements.txt, .gitignore, splat_params.json | 22K | 6 | package metadata, sample params (identical to data/other_fov/oldfov3/splat_params.json) | Makefile | KEEP | point Makefile defaults at data/other_fov/oldfov3 instead of root symlinks |
| .git/ | 38M | 222 | repo history | – | KEEP | own repo |
| plots/ (spatial_metrics.py, spike_snr_vs_threshold.py) | 46K | 4 | the 2 recon-method metric figures | Makefile `figures` | KEEP | small; justifies the recon choice |
| docs/ (PROJECT_NOTES.md, RESULTS_2026-07-10.md) | 20K | 2 | repo notes | – | KEEP | tracked repo docs |
| gui/ (kriging_gui.py, krig_backend.py, roi_snr.py, geometry.py, README, requirements) | 400K | 10 | desktop kriging/recon tuner (PyQt) | Makefile `gui` only | ARCHIVE | not in the DenCell story; history stays in git |
| gui/data/ (roi_masks_00050.npz, roi_waveforms_00050.npz) | 3.0M | 2 | GUI demo data | gui | ARCHIVE | data inside code; goes with gui |
| analysis/roi13_diag.py | 13K | 1 | one-off ROI13 diagnostic | none | ARCHIVE | one-off |
| figures/ tracked: means/*.png (10), metrics/ (2), roi13/ (3) | ~9M | 15 | README slide images | README | MOVE | -> experiments/0_reconstruction/outputs/ (no figures in code) |
| figures/means/ untracked: eod_* (7 dirs), log_stripe_validation, run14_filter_sweep, new_raw_runs, new_raw_runs_debanded(_strong), new_raw_runs_eodclean, 1 Screenshot | 777M | 1995 | Jul-Sep recon validation outputs (1203 png, 772 tif, 30 csv) | none | MOVE | eod_yfloor_*/eod_geometry_calibration -> experiments/0_reconstruction/outputs/ (evidence for adaptive_yfloor); new_raw_runs* + run14_filter_sweep + log_stripe -> archive/results/recon_figures/ |
| results/ | 543K | 4 | outputs of plots/ | – | MOVE | with figures (gitignored) |
| recon_out/ | 42M | 68 | July recon tifs/pngs/npz | none | ARCHIVE | old outputs |
| meeting/ | 91M | 105 | 2026-07-10 meeting deliverable (png, md, mp4, json) | none | ARCHIVE | -> archive/presentations/recon_meeting_20260710 |
| mip_archive/ | 11M | 19 | July MIP pngs (6 are `-checkpoint.png` duplicates) | none | ARCHIVE | `*-checkpoint.png` are JUNK |
| jobs/ (18 *.sh runners) | 13K | 18 | July runners for the loose scripts | none; paths broken (Voltage_Denoising/splat_params.json) | ARCHIVE | |
| 48 loose root *.py (adaptive_bench.py ... verify_idw_lines.py) | ~320K | 48 | July pre-package flat scripts (.gitignore calls them "superseded") | jobs/*.sh only | ARCHIVE | superseded by vrecon/ |
| 4 root symlinks (3p5_raw_00001_00003.tif, processed.pkl, roistack.tif, vis-stim-...00050.tif) | – | 4 | data links into data/other_fov | Makefile defaults | JUNK | data links inside code |
| Data/3p5/splat_params.json | 0.5K | 1 | duplicate params, 2 single-child folders | none | JUNK | duplicate of recon/splat_params.json |
| Voltage_Denoising/kriging_app/ | 2.2M | 12 | older nested copy of gui/ (smaller files) | none | JUNK | duplicate; another copy at archive/code/legacy/kriging_app |
| .venv/ | 553M | 8048 | Python 3.12 venv built at a path that no longer exists | recon_adaptive_sharp_all.sbatch (works only via cwd) | JUNK | rebuild with `pip install -e .` or use torch121 |
| vrecon.egg-info/ | 11K | 6 | build metadata | – | JUNK | regenerable |
| \_\_pycache\_\_/ (root, vrecon, scripts, gui, tests, analysis, plots, kriging_app) | ~1M | ~60 | bytecode | – | JUNK | cache |

## Proposed clean code/ tree
```
code/
  dencell/          train.py infer.py dataset.py model_v3.py laine.py sampler.py (from constrained_event+maskfree_event); model.py+convhole.py until the import is made lazy
  eval/             score_one_ruler.py rim2.py run12_gt_spikes.py score_reference_free.py
    dashboards/     build_dashboard.py lite_dashboard.py lab_pipeline.py
  recon/            (= voltage-imaging-recon git repo, flattened) pyproject.toml Makefile README.md tests/
    vrecon/         methods.py (adaptive_yfloor) geometry.py splatting.py pipeline.py metrics.py spikes.py
    scripts/        reconstruct.py make_movie.py reconstruct_acq.py (was recon/jobs/recon_adaptive_acq.py)
    plots/          spatial_metrics.py spike_snr_vs_threshold.py
  sim/              simulate_voltage.py measure_real_stats.py score_sim.py
  third_party/      SUPPORT/ CellMincer/ DeepVID_gh/
```
The result is about 245 MB, almost all of it the 3 upstream repos. Everything else goes to `archive/code/` (dencell_variants, eval_old, baselines_wrappers_2026-05_08, recon_old: krig_backend/recon_kernels/preprocess_recon/jobs/loose scripts/gui), `archive/third_party/` (eo-accelerated-2p, lab_repo_main, shohamlab_visstim, SUPPORT_shoham, DeepVIDv2), `archive/results/` (recon_out, meeting, mip_archive, old figures) or `experiments/0_reconstruction/outputs` (yfloor validation figures).

## Junk list (exact paths)
```
code/dencell/__pycache__
code/dencell/.ipynb_checkpoints
code/eval/__pycache__
code/eval/dashboards/__pycache__
code/sim/__pycache__
code/baselines/wrappers/__pycache__
code/baselines/wrappers/build_env.log
code/recon/__pycache__
code/recon/jobs/__pycache__
code/recon/lab/eo-accelerated-2p_20261029/__pycache__
code/recon/lab/eo-accelerated-2p_20261029/archive/__pycache__
code/recon/lab/eo-accelerated-2p_20261029/instrumentation/__pycache__
code/recon/lab/eo-accelerated-2p_20261029/reconstruction/__pycache__
code/recon/lab/eo-accelerated-2p_20261029/tests/__pycache__
code/recon/lab/eo-accelerated-2p_20261029/vis-stim/__pycache__
code/recon/lab/lab_repo_main/__pycache__
code/recon/voltage-imaging-recon/.venv
code/recon/voltage-imaging-recon/vrecon.egg-info
code/recon/voltage-imaging-recon/__pycache__
code/recon/voltage-imaging-recon/vrecon/__pycache__
code/recon/voltage-imaging-recon/scripts/__pycache__
code/recon/voltage-imaging-recon/gui/__pycache__
code/recon/voltage-imaging-recon/tests/__pycache__
code/recon/voltage-imaging-recon/analysis/__pycache__
code/recon/voltage-imaging-recon/plots/__pycache__
code/recon/voltage-imaging-recon/Voltage_Denoising            (nested older kriging_app copy, incl. its __pycache__)
code/recon/voltage-imaging-recon/Data                         (only Data/3p5/splat_params.json, duplicate)
code/recon/voltage-imaging-recon/3p5_raw_00001_00003.tif      (symlink)
code/recon/voltage-imaging-recon/processed.pkl                (symlink)
code/recon/voltage-imaging-recon/roistack.tif                 (symlink)
code/recon/voltage-imaging-recon/vis-stim-force1s-FOV3_440Hz_8X_2p5x1SAM_0p71t-0p9s-FF_0p25ms-fb_bin1_filter_on_EOD-off_00050.tif  (symlink)
code/recon/voltage-imaging-recon/mip_archive/*-checkpoint.png (6 files)
"code/recon/voltage-imaging-recon/figures/means/Screenshot 2026-07-24 at 12.46.58 AM.png"
```
Junk total: about 556 MB, almost all of it the .venv. Before deleting `.venv`, rewrite `recon_adaptive_sharp_all.sbatch` (or archive it, as proposed).

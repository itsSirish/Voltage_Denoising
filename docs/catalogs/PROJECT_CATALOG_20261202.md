# Project catalog - Voltage_Denoising (2026-12-02)

Read-only inventory written after this morning's restructure, so the next restructure can be planned. One row per entry at depth 1 (every top-level entry), depth 2 (children of the main folders) and depth 3 (children of pipelines/*, data/raw_runs, data/training_inputs, docs/* subfolders, results/dashboards). models/ is one line here (see docs/MODELS_CATALOG_20261202.*). pipelines/logs (2,874 Slurm logs) is one row, not one per file.

Machine-readable copy: docs/PROJECT_CATALOG_20261202.tsv (columns path, depth, type, size, n_files, modified, category, pairs, description, source). Sizes from du -sh (apparent size for single files); n_files = regular files from find -type f, so folders made only of symlinks show 0. 'ACTIVE (jobs running)' marks paths used by the queued kernel-ablation jobs 25475844-46 (PENDING at 2026-12-02 evening): do not move them until those finish.

Categories: data-raw, data-recon-input, data-masks, data-public, code-model, code-recon, code-eval, code-baseline-wrapper, third-party, final-model, pi-analysis, ablation, footprints-masks, baseline-run, explainer-analysis, dashboard, figure-or-deck, docs-ledger, notes-memory, legacy, archive, cache-junk, unknown. Pairs: the same experiment name in pipelines/, results/ and models/ (and legacy/jobs when the job code was retired).

## Totals per top-level folder

| folder | size | files | category |
|---|---|---|---|
| .cache | 1.2G | 2152 | cache-junk |
| .claude | 8.0K | 1 | cache-junk |
| .git | 437M | 351 | cache-junk |
| .memory | 2.4M | 339 | notes-memory |
| .mplconfig_lb | 27K | 1 | cache-junk |
| _archive | 12M | 3 | archive |
| baselines | 289M | 504 | code-baseline-wrapper |
| data | 845G | 1445 | data-raw |
| dencell | 541K | 23 | code-model |
| docs | 1.2G | 1841 | docs-ledger |
| eval | 118K | 16 | code-eval |
| figures | 35K | 9 | figure-or-deck |
| legacy | 472M | 3609 | legacy |
| models | 283G | 1661 | final-model |
| notes | 1.8M | 214 | notes-memory |
| pipelines | 1.1G | 3866 | code-model |
| recon | 2.9G | 10764 | code-recon |
| results | 301G | 4755 | pi-analysis |
| sim | 55K | 6 | code-eval |

## (root files and hidden folders)

Loose files at the project root (README, PATHS, agent rules, license, a stray screenshot) and hidden tool folders (.git 437 MB, .cache 1.2 GB of Cellpose/Playwright installs, .claude, .mplconfig_lb, the .memory symlink).

| path | type | size | files | modified | category | description | pairs | source |
|---|---|---|---|---|---|---|---|---|
| `.cache` | dir | 1.2G | 2152 | 2026-09-25 | cache-junk | Tool caches: isolated Cellpose 3.1.1.1 install + cyto3 weights (auto-ROI, 2026-09-25) and Playwright browser libs used to check dashboards | - | notes/memory/MEMORY.md (Sep25 autoseg entry); ls |
| `.claude` | dir | 8.0K | 1 | 2026-10-11 | cache-junk | Claude Code local settings (settings.local.json) | - | ls |
| `.git` | dir | 437M | 351 | 2026-12-02 | cache-junk | Git repository metadata (branch kriging-desktop-app); code tracked, data/outputs ignored | - | .gitignore:1 |
| `.gitignore` | file | 632 | 1 | 2026-12-02 | docs-ledger | Git ignore rules: code tracked, data/ models/ results/ notes stay out of git | _archive/gitignore_before_20261202 | .gitignore:1 |
| `.memory` | symlink→notes/memory | 2.4M | 339 | 2026-12-02 | notes-memory | Symlink kept for old paths: .memory -> notes/memory | notes/memory | PATHS.md (memory -> notes/memory) |
| `.mplconfig_lb` | dir | 27K | 1 | 2026-12-02 | cache-junk | Matplotlib font cache (fontlist json) created by local runs | - | ls |
| `AGENTS.md` | file | 1010 | 1 | 2026-12-02 | docs-ledger | Shared working rules for Codex/Claude agents (read notes/memory first, Slurm only) | CLAUDE.md | AGENTS.md:1 |
| `CLAUDE.md` | file | 739 | 1 | 2026-12-02 | docs-ledger | Claude startup pointer to notes/memory MEMORY/STATE/PLAN | AGENTS.md | CLAUDE.md:1 |
| `LICENSE` | file | 1.1K | 1 | 2026-05-29 | docs-ledger | Software license file (dated 2026-05-29) | - | ls |
| `PATHS.md` | file | 18K | 1 | 2026-12-02 | docs-ledger | Old->new path map for the 2026-12-02 restructure (use to read old notes/logs) | legacy/MOVED.tsv | PATHS.md:1 |
| `README.md` | file | 4.1K | 1 | 2026-12-02 | docs-ledger | Project overview: DenCell, folder layout, where main results live, recordings | - | README.md:1 |
| `Screenshot 2026-12-02 at 7.39.10 PM.png` | file | 205K | 1 | 2026-12-02 | cache-junk | Loose macOS screenshot (205 KB) saved at project root 2026-12-02 19:39; no note references it - UNKNOWN purpose, belongs in docs/ or deleted | - | ls (no reference found) |

## _archive

12 MB. Text-only record of the 2026-12-02 cleanup: a tarball of small files from deleted experiments, the list of deleted upstream clones, and the old .gitignore.

| path | type | size | files | modified | category | description | pairs | source |
|---|---|---|---|---|---|---|---|---|
| `_archive` | dir | 12M | 3 | 2026-12-02 | archive | Text record of the 2026-12-02 cleanup: tarball of small files from deleted experiments + list of deleted upstream clones | docs/EXPERIMENTS_ARCHIVE.md | README.md:28; sessions/2026-12-02_claude_cleanup_restructure.md:9 |
| `_archive/DELETED_CLONES.md` | file | 1001 | 1 | 2026-12-02 | archive | List of upstream clones deleted 2026-12-02 with URL@commit to re-clone (e.g. UDVD) | - | _archive/DELETED_CLONES.md:1 |
| `_archive/experiments_text_2026-12-02.tar.gz` | file | 12M | 1 | 2026-12-02 | archive | Tarball of every small text file (configs, metrics, logs, scripts) from deleted experiment folders (3,538 files) | docs/EXPERIMENTS_ARCHIVE.md | docs/EXPERIMENTS_ARCHIVE.md:22 |
| `_archive/gitignore_before_20261202` | file | 1.4K | 1 | 2026-12-02 | archive | Copy of .gitignore before the restructure | .gitignore | _archive/gitignore_before_20261202:1 |

## baselines

289 MB. Rival denoisers: upstream clones (SUPPORT, SUPPORT_shoham fork, DeepVID, DeepVIDv2, CellMincer), the early MAE-ST ViT (vit/), and ~30 small wrapper/runner scripts from May-Jul 2026 (SUPPORT/SRDTrans/BM4D/UDVD). Outputs live in results/baselines_denoise and results/support_*.

| path | type | size | files | modified | category | description | pairs | source |
|---|---|---|---|---|---|---|---|---|
| `baselines` | dir | 289M | 504 | 2026-12-02 | code-baseline-wrapper | Rival denoisers: upstream clones (SUPPORT, DeepVID, DeepVIDv2, CellMincer) plus our wrappers/run scripts (was denoise/ + external/) | results/baselines_denoise; pipelines/baselines | README.md:22; PATHS.md |
| `baselines/CellMincer` | dir | 91M | 98 | 2026-09-03 | third-party | Upstream CellMincer clone (self-supervised voltage denoiser, baseline) | results/cellmincer_run12; results/baselines_denoise/cellmincer_run12_pool10_ref80k | baselines/CellMincer/README.md:1; PATHS.md |
| `baselines/DeepVID_gh` | dir | 26M | 51 | 2026-08-21 | third-party | Upstream DeepVID clone (Platisa et al.) | results/deepvid_*; pipelines/baselines/deepvid_edfig1_20261014 | baselines/DeepVID_gh/README.md:1 |
| `baselines/DeepVIDv2` | dir | 2.7M | 45 | 2026-12-02 | third-party | Upstream DeepVID v2 clone (decoupled spatiotemporal); STATE: v2 startup failed, not trained | results/deepvidv2_reference_* | baselines/DeepVIDv2/README.md:1; home MEMORY.md |
| `baselines/SETUP.md` | file | 1.9K | 1 | 2026-05-29 | code-baseline-wrapper | How the SUPPORT + SRDTrans env was set up (2026-05-29) | baselines/build_env.sh | baselines/SETUP.md:1 |
| `baselines/SUPPORT` | dir | 108M | 161 | 2026-05-29 | third-party | Upstream NICALab SUPPORT clone (main rival baseline) | pipelines/baselines/support_*; results/support_* | baselines/SUPPORT/README.md:1 |
| `baselines/SUPPORT_shoham` | dir | 62M | 108 | 2026-07-23 | third-party | Shoham-lab fork of SUPPORT with --use_phase_conditioning (has its own CLAUDE.md) | pipelines/baselines/support_shoham_adaptive_sharp_tomcfg.sbatch | baselines/SUPPORT_shoham/README_PHASE_CONDITIONING.md:1 |
| `baselines/build_env.log` | file | 12K | 1 | 2026-05-29 | cache-junk | Log of the 2026-05-29 env build | baselines/build_env.sh | PATHS.md |
| `baselines/build_env.sh` | file | 1.4K | 1 | 2026-12-02 | code-baseline-wrapper | One-shot clone + conda env build for SUPPORT & SRDTrans | baselines/SETUP.md | baselines/build_env.sh:1 |
| `baselines/cpu_job.sbatch` | file | 352 | 1 | 2026-05-29 | code-baseline-wrapper | Generic CPU Slurm wrapper (May 2026) | - | baselines/cpu_job.sbatch:1 |
| `baselines/data` | dir | 0 | 0 | 2026-05-29 | data-recon-input | Old (May 2026) SUPPORT input folders aligned_to_session/ and splatted/ holding 6 symlinks to /scratch/sd5963 - ALL BROKEN | - | find -xtype l |
| `baselines/fanout.sh` | file | 848 | 1 | 2026-12-02 | code-baseline-wrapper | Submit one GPU job on the 3 tandon accounts, cancel duplicates | baselines/submit_all.sh | baselines/fanout.sh:1 |
| `baselines/gpu_job.sbatch` | file | 601 | 1 | 2026-05-29 | code-baseline-wrapper | Generic GPU Slurm wrapper without partition | - | baselines/gpu_job.sbatch:1 |
| `baselines/infer_fast_float.py` | file | 3.7K | 1 | 2026-07-23 | code-baseline-wrapper | Run official FAST network keeping float data | data/public_voltage_20260923/FAST | baselines/infer_fast_float.py:1 |
| `baselines/infer_support.py` | file | 2.7K | 1 | 2026-05-29 | code-baseline-wrapper | SUPPORT inference on one tif movie | baselines/SUPPORT | baselines/infer_support.py:1 |
| `baselines/infer_support_shoham.py` | file | 4.5K | 1 | 2026-07-23 | code-baseline-wrapper | Inference for Shoham-fork SUPPORT checkpoints | baselines/SUPPORT_shoham | baselines/infer_support_shoham.py:1 |
| `baselines/prepare_data.py` | file | 1.9K | 1 | 2026-12-02 | code-baseline-wrapper | Prepare SUPPORT/SRDTrans tiff inputs from recon movies | baselines/data | baselines/prepare_data.py:1 |
| `baselines/raft_register.py` | file | 9.6K | 1 | 2026-12-02 | code-baseline-wrapper | RAFT optical-flow motion correction of recon movies (method 5 of 5-method push) | - | baselines/raft_register.py:1 |
| `baselines/render_bm4d_00016.sh` | file | 143 | 1 | 2026-12-02 | code-baseline-wrapper | One-line runner: BM4D movie for acq 00016 (old FOV3) | figures/make_bm4d_movie.py | baselines/render_bm4d_00016.sh:1 |
| `baselines/render_bm4d_00021.sh` | file | 143 | 1 | 2026-12-02 | code-baseline-wrapper | One-line runner: BM4D movie for acq 00021 | figures/make_bm4d_movie.py | baselines/render_bm4d_00021.sh:1 |
| `baselines/render_bm4d_00031.sh` | file | 143 | 1 | 2026-12-02 | code-baseline-wrapper | One-line runner: BM4D movie for acq 00031 | figures/make_bm4d_movie.py | baselines/render_bm4d_00031.sh:1 |
| `baselines/render_honest.sh` | file | 292 | 1 | 2026-12-02 | code-baseline-wrapper | Runner for make_honest_movies.py | figures/make_honest_movies.py | baselines/render_honest.sh:1 |
| `baselines/render_movies.sh` | file | 331 | 1 | 2026-12-02 | code-baseline-wrapper | Runner for comparison movies | figures/ | baselines/render_movies.sh:1 |
| `baselines/render_srd.sh` | file | 136 | 1 | 2026-12-02 | code-baseline-wrapper | Runner for SRDTrans movie | figures/make_srd_movie.py | baselines/render_srd.sh:1 |
| `baselines/render_struct.sh` | file | 143 | 1 | 2026-12-02 | code-baseline-wrapper | Runner for structure+firing movie | figures/make_structure_firing.py | baselines/render_struct.sh:1 |
| `baselines/run_bm4d_full.py` | file | 1022 | 1 | 2026-12-02 | code-baseline-wrapper | VST+BM4D on full cropped old-FOV movie (reads /scratch/sd5963 data) | baselines/run_bm4d_slurm.sh | baselines/run_bm4d_full.py:1 |
| `baselines/run_bm4d_slurm.sh` | file | 123 | 1 | 2026-12-02 | code-baseline-wrapper | Slurm runner for run_bm4d_full.py | baselines/run_bm4d_full.py | baselines/run_bm4d_slurm.sh:1 |
| `baselines/run_srdtrans_infer.sh` | file | 776 | 1 | 2026-12-02 | code-baseline-wrapper | SRDTrans inference runner (SRDTrans clone itself was deleted) | - | baselines/run_srdtrans_infer.sh:1; _archive/DELETED_CLONES.md |
| `baselines/run_srdtrans_train.sh` | file | 452 | 1 | 2026-12-02 | code-baseline-wrapper | SRDTrans training runner (clone deleted) | - | baselines/run_srdtrans_train.sh:1 |
| `baselines/run_support_infer.sh` | file | 366 | 1 | 2026-12-02 | code-baseline-wrapper | SUPPORT inference runner | baselines/infer_support.py | baselines/run_support_infer.sh:1 |
| `baselines/run_support_train.sh` | file | 815 | 1 | 2026-12-02 | code-baseline-wrapper | SUPPORT training runner | baselines/SUPPORT | baselines/run_support_train.sh:1 |
| `baselines/run_support_trained_infer.sh` | file | 394 | 1 | 2026-12-02 | code-baseline-wrapper | Inference with our trained SUPPORT | baselines/SUPPORT | baselines/run_support_trained_infer.sh:1 |
| `baselines/run_udvd_adash.py` | file | 8.9K | 1 | 2026-07-23 | code-baseline-wrapper | Fine-tune official UDVD on adaptive-sharp TIFFs (UDVD clone deleted) | - | baselines/run_udvd_adash.py:1; _archive/DELETED_CLONES.md:2 |
| `baselines/submit_all.sh` | file | 1.1K | 1 | 2026-12-02 | code-baseline-wrapper | Submit same training job on 3 accounts, first to start wins | baselines/watch_and_cancel.sh | baselines/submit_all.sh:1 |
| `baselines/train_generic.sbatch` | file | 1.6K | 1 | 2026-12-02 | code-baseline-wrapper | Generic GPU training sbatch (duplicate name of pipelines/baselines/train_generic.sbatch, different content) | pipelines/baselines/train_generic.sbatch | baselines/train_generic.sbatch:1 |
| `baselines/train_support.sbatch` | file | 1.1K | 1 | 2026-12-02 | code-baseline-wrapper | SUPPORT training sbatch | baselines/SUPPORT | baselines/train_support.sbatch:1 |
| `baselines/vit` | dir | 70K | 9 | 2026-08-10 | code-baseline-wrapper | MAE-ST ViT centre-frame denoiser (an early own model, not a rival) train/infer scripts | recon/jobs/vit_recon_train_ddp.sbatch | baselines/vit/train.py:1 |
| `baselines/watch_and_cancel.sh` | file | 708 | 1 | 2026-12-02 | code-baseline-wrapper | Cancel duplicate jobs once one runs | baselines/submit_all.sh | baselines/watch_and_cancel.sh:1 |
| `baselines/watch_jobs.sh` | file | 761 | 1 | 2026-05-29 | cache-junk | Hard-coded watcher for 3 May-2026 job IDs | - | baselines/watch_jobs.sh:1 |
| `baselines/write_cellmincer_manifest.py` | file | 1.3K | 1 | 2026-07-23 | code-baseline-wrapper | Write CellMincer TYX manifest | baselines/CellMincer | baselines/write_cellmincer_manifest.py:1 |

## data

845 GB, the largest folder. Raw lab recordings (runs 11/12/14/16, V1 330-880 Hz series), reconstructions and validation variants (yfloor065_validation = 211 GB, the in-use recon), training_inputs (mostly symlink folders), old FOV3 (127 GB), public datasets (228 GB), CaImAn assets.

| path | type | size | files | modified | category | description | pairs | source |
|---|---|---|---|---|---|---|---|---|
| `data` | dir | 845G | 1445 | 2026-12-02 | data-raw | All input data: raw runs 11/12/14/16, V1 frame-rate series, reconstructions, training inputs (symlinks), old FOV3, public datasets, CaImAn assets (not in git) | - | README.md:25; sessions/2026-10-10_claude_layout_cleanup.md:9 |
| `data/caiman_data` | dir | 366M | 3 | 2026-11-13 | data-public | CaImAn model assets (cnn_model.pkl, mask_rcnn, torch hub) for VolPy/CNMF-E comparison | results/caiman_20261113; results/caiman_20261117 | ls; sessions/2026-11-13_claude_public_sweep.md:195 |
| `data/drive_import_20260923` | dir | 3.9G | 2 | 2026-10-11 | data-raw | Two raw 440 Hz tifs (run16-type 18X 00003, run11-type 20X 00005) copied from the user's Mac drive for CVPR inventory | docs/reports/cvpr_20260923 | STATE.md:245; ls |
| `data/oldfov3` | dir | 127G | 352 | 2026-10-11 | data-raw | Old FOV3 data (acq 00050 era): raw + splatted tifs, recon_00050, stim CSVs, pkls, README; 79 symlinks into its own recon_train_adaptive_sharp | legacy/kriging_app | sessions/2026-10-10_claude_layout_cleanup.md:9; data/oldfov3/README.md |
| `data/public_voltage_20260923` | dir | 228G | 311 | 2026-09-24 | data-public | Public datasets: CellMincer Optosynth, DeepVID (ED Fig 1 patch-clamp), FAST, SUPPORT paQuasAr6a | results/deepvid_edfig1_20261014; models/sf_dvid* | ls; MEMORY.md (Sep25 DATA READY) |
| `data/raw_runs` | dir | 475G | 759 | 2026-10-28 | data-raw | Lab recordings runs 11/12/14/16 (17 acqs each), V1 frame-rate series, EOD flatfields, reconstructions + validation variants | data/training_inputs | README.md:38; sessions/2026-10-10_claude_layout_cleanup.md:9 |
| `data/raw_runs/eod_flatfields` | dir | 38M | 104 | 2026-07-24 | data-recon-input | EOD flat-field gain maps (153) for run12/14/16 recon cleaning | data/raw_runs/reconstructions* | data/raw_runs/eod_flatfields/README.json |
| `data/raw_runs/new_800hz_20261028` | dir | 57G | 25 | 2026-10-08 | data-raw | V1 frame-rate series 330/440/608/880 Hz: raw, adaptive, aligned tifs + traces/signals npz | data/training_inputs/data_v1_rates_20261028; results/v1rates_20261028 | README.md:40; sessions/2026-10-28_claude_v1rates.md |
| `data/raw_runs/reconstructions` | dir | 80G | 51 | 2026-07-23 | data-recon-input | Base adaptive recon stage for run12/14/16 | - | docs/EXPERIMENTS_ARCHIVE.md:9 |
| `data/raw_runs/reconstructions_eodclean_validation` | dir | 1.5G | 2 | 2026-07-24 | data-recon-input | EOD-clean validation recon (run14, 2 files) | - | docs/EXPERIMENTS_ARCHIVE.md:9 (validation variants) |
| `data/raw_runs/reconstructions_yfloor065_validation` | dir | 211G | 475 | 2026-07-24 | data-recon-input | THE in-use yfloor/EOD-clean/session-aligned recon for run12/14/16 (targets of training_inputs symlinks). ACTIVE (jobs running) via data_run12_yfloor_sessionaligned_reflectpad16 | data/training_inputs/*_yfloor* | ls -l data/training_inputs |
| `data/raw_runs/reconstructions_yfloor_validation` | dir | 2.8G | 2 | 2026-07-24 | data-recon-input | yfloor validation recon (run12, 2 files) | - | docs/EXPERIMENTS_ARCHIVE.md:9 |
| `data/raw_runs/run11` | dir | 26G | 19 | 2026-08-11 | data-raw | Run11 (440 Hz, 42 ROIs) session-aligned adaptive tifs | data/training_inputs/data_run11_adaptive_sessionaligned | README.md:38 |
| `data/raw_runs/run12` | dir | 33G | 26 | 2026-10-11 | data-raw | Run12 raw tifs (17 acqs) + hand roistack (main dataset) | data/training_inputs/data_run12* | README.md:38; README.md:44 |
| `data/raw_runs/run14` | dir | 33G | 27 | 2026-10-11 | data-raw | Run14 raw tifs (17 acqs) | data/training_inputs/data_run14_yfloor | README.md:38 |
| `data/raw_runs/run16` | dir | 35G | 28 | 2026-10-11 | data-raw | Run16 raw tifs (17 acqs) + 3p5 splat params zip | data/training_inputs/data_run16_yfloor | README.md:38 |
| `data/training_inputs` | dir | 12G | 18 | 2026-10-28 | data-recon-input | Training-input folders = symlinks into data/raw_runs (recon tifs per run); data_run12 holds real files | data/raw_runs/reconstructions* | ls -l (symlink targets) |
| `data/training_inputs/data_run11_adaptive_sessionaligned` | dir | 0 | 0 | 2026-08-17 | data-recon-input | 17 symlinks -> data/raw_runs/run11 *_adaptive_aligned_to_session.tif | data/raw_runs/run11 | ls -l |
| `data/training_inputs/data_run12` | dir | 12G | 18 | 2026-07-24 | data-recon-input | Real files: run12 recon_*_adaptive_sharp.tif (12 GB, older adaptive_sharp input) | - | ls |
| `data/training_inputs/data_run12_yfloor` | dir | 0 | 0 | 2026-07-24 | data-recon-input | 17 symlinks -> yfloor eodclean sy4 recon | data/raw_runs/reconstructions_yfloor065_validation/run12 | ls -l |
| `data/training_inputs/data_run12_yfloor_sessionaligned_reflectpad16` | dir | 0 | 0 | 2026-07-26 | data-recon-input | 17 symlinks -> splat-aligned-to-session reflectpad16 recon = the DenCell Run12 input. ACTIVE (jobs running) | data/raw_runs/reconstructions_yfloor065_validation/run12 | ls -l; STATE.md:548 |
| `data/training_inputs/data_run12_yfloor_splataligned` | dir | 0 | 0 | 2026-07-26 | data-recon-input | 17 symlinks -> splat-aligned recon | data/raw_runs/reconstructions_yfloor065_validation/run12 | ls -l |
| `data/training_inputs/data_run14_yfloor` | dir | 0 | 0 | 2026-07-24 | data-recon-input | 17 symlinks -> run14 yfloor recon | data/raw_runs/reconstructions_yfloor065_validation/run14 | ls -l |
| `data/training_inputs/data_run16_yfloor` | dir | 0 | 0 | 2026-07-24 | data-recon-input | 17 symlinks -> run16 yfloor recon | data/raw_runs/reconstructions_yfloor065_validation/run16 | ls -l |
| `data/training_inputs/data_v1_rates_20261028` | dir | 0 | 0 | 2026-10-28 | data-recon-input | 4 symlinks -> V1 rate series adaptive aligned tifs | data/raw_runs/new_800hz_20261028 | ls -l |
| `data/training_inputs/fast_data` | dir | 0 | 0 | 2026-07-23 | data-recon-input | One folder fast_adaptive_sharp_00050_pilot5 (old-FOV FAST pilot input; contents are symlinks/empty) | - | ls |

## dencell

541 KB. The DenCell model/training/inference code. Contains 4 .bak_20261202 backups and a __pycache__. Used by the queued kernel-ablation jobs - do not move.

| path | type | size | files | modified | category | description | pairs | source |
|---|---|---|---|---|---|---|---|---|
| `dencell` | dir | 541K | 23 | 2026-12-02 | code-model | DenCell model, training and inference code (was support_transformer/*.py). ACTIVE (jobs running): kernel ablation reads train.py/laine.py/model_v3.py/infer.py | models/; pipelines/final | README.md:19; sessions/2026-12-02_claude_pi_answers.md:23 |
| `dencell/__pycache__` | dir | 150K | 5 | 2026-12-02 | cache-junk | Python bytecode cache | - | ls |
| `dencell/constrained_event.py` | file | 22K | 1 | 2026-12-02 | code-model | Frozen TimeSformer + constrained event residual; also the ROI event sampler used by training | dencell/train.py | dencell/constrained_event.py:1; dencell/maskfree_event.py:1 |
| `dencell/convhole.py` | file | 1.7K | 1 | 2026-06-02 | code-model | Blind-spot hole convolution copied verbatim from SUPPORT | dencell/model*.py | dencell/convhole.py:1 |
| `dencell/dataset.py` | file | 9.1K | 1 | 2026-12-02 | code-model | Windowed dataset (T=2k+1 frames; causal option). ACTIVE (jobs running) | dencell/train.py | dencell/dataset.py:1 |
| `dencell/eval_frontier.py` | file | 3.4K | 1 | 2026-12-02 | code-eval | Per-epoch spike-vs-SNR frontier eval | eval/spike_snr_eval.py | dencell/eval_frontier.py:1 |
| `dencell/infer.py` | file | 7.0K | 1 | 2026-12-02 | code-model | Denoise a full movie with a trained model (reads laine_k/causal from norm.npz). ACTIVE (jobs running) | models/* | dencell/infer.py:1; sessions/2026-12-02_claude_pi_answers.md:23 |
| `dencell/infer.py.bak_20261202` | file | 6.8K | 1 | 2026-11-01 | cache-junk | Backup before today's kernel-size change | dencell/infer.py | sessions/2026-12-02_claude_pi_answers.md:23 |
| `dencell/laine.py` | file | 5.5K | 1 | 2026-12-02 | code-model | Laine-2019 rotated half-plane blind-spot CNN (spatial branch); now with k/k1 kernel options. ACTIVE (jobs running) | dencell/model_v3.py | dencell/laine.py:1; sessions/2026-12-02_claude_pi_answers.md:23 |
| `dencell/laine.py.bak_20261202` | file | 5.1K | 1 | 2026-06-03 | cache-junk | Backup before kernel-size change | dencell/laine.py | sessions/2026-12-02_claude_pi_answers.md:23 |
| `dencell/maskfree_event.py` | file | 6.4K | 1 | 2026-08-18 | code-model | ROI-free coherent-transient flags for balanced sampling | dencell/train.py | dencell/maskfree_event.py:1 |
| `dencell/model.py` | file | 8.8K | 1 | 2026-06-02 | code-model | SUPPORTFormer v1 (SUPPORT blind spot + transformer), superseded | - | dencell/model.py:1 |
| `dencell/model_v2.py` | file | 6.8K | 1 | 2026-06-02 | code-model | SUPPORTFormer v2 (ViT-base, VideoMAE warm start), superseded | - | dencell/model_v2.py:1 |
| `dencell/model_v3.py` | file | 17K | 1 | 2026-12-02 | code-model | SUPPORTFormer v3 = current DenCell two-branch model. ACTIVE (jobs running) | dencell/laine.py | dencell/model_v3.py:1 |
| `dencell/model_v3.py.bak_20261202` | file | 17K | 1 | 2026-11-17 | cache-junk | Backup before kernel-size change | dencell/model_v3.py | sessions/2026-12-02_claude_pi_answers.md:23 |
| `dencell/model_v3_convdec.py` | file | 4.7K | 1 | 2026-06-05 | code-model | v3 + conv decoder experiment (2026-06-05) | - | dencell/model_v3_convdec.py:1 |
| `dencell/train.py` | file | 72K | 1 | 2026-12-02 | code-model | Main DenCell training script (stages A/A2/B, cell terms, halo_pen, causal, laine_k). ACTIVE (jobs running) | pipelines/*/train.sbatch | dencell/train.py:1; sessions/2026-11-23_claude_best_alldata.md:3 |
| `dencell/train.py.bak_20261202` | file | 72K | 1 | 2026-12-02 | cache-junk | Backup before kernel-size change | dencell/train.py | sessions/2026-12-02_claude_pi_answers.md:23 |
| `dencell/train_dff.py` | file | 63K | 1 | 2026-12-02 | code-model | Fork of train.py (dF/F target variant, mft_dff runs) | dencell/train.py | dencell/train_dff.py:1; docs/EXPERIMENTS_ARCHIVE.md:1113 |
| `dencell/train_patchtrace.py` | file | 62K | 1 | 2026-12-02 | code-model | Fork of train.py with patch-trace loss (rim X1-X4 runs) | dencell/train.py | dencell/train_patchtrace.py:1; docs/EXPERIMENTS_ARCHIVE.md:254 |

## docs

1.2 GB. Ledgers and the experiments archive at top; reports/ (dated audits, cleanup records), decks/, diagrams/, papers/ (536 MB, several duplicate PDFs), artifacts_export_20261202/ (offline copies of 23 claude.ai artifacts), share_20261202/.

| path | type | size | files | modified | category | description | pairs | source |
|---|---|---|---|---|---|---|---|---|
| `docs` | dir | 1.2G | 1841 | 2026-12-02 | docs-ledger | Ledgers, experiments archive, reports, decks, diagrams, papers, artifact exports | - | README.md:27 |
| `docs/ACTIVE_METHOD_COMPARISON.md` | file | 3.1K | 1 | 2026-08-06 | docs-ledger | Aug-2026 run12 decision table | - | docs/ACTIVE_METHOD_COMPARISON.md:1 |
| `docs/DOC_INDEX.md` | file | 6.7K | 1 | 2026-08-10 | docs-ledger | Aug-10 map of every memory/.md file (stale paths) | - | docs/DOC_INDEX.md:1 |
| `docs/EXPERIMENTS_ARCHIVE.md` | file | 132K | 1 | 2026-12-02 | docs-ledger | Record of every experiment deleted 2026-12-02 (question, method, numbers, rerun) | _archive/ | docs/EXPERIMENTS_ARCHIVE.md:1 |
| `docs/METHODS_TRIED.md` | file | 24K | 1 | 2026-08-05 | docs-ledger | Jul-27 summary of methods tried | docs/TRIED_LEDGER.md | docs/METHODS_TRIED.md:1 |
| `docs/METHOD_ARCHITECTURE_LOSS_TABLE.md` | file | 32K | 1 | 2026-08-06 | docs-ledger | Aug-06 method/arch/loss/outcome table | - | docs/METHOD_ARCHITECTURE_LOSS_TABLE.md:1 |
| `docs/METHOD_REGISTRY.md` | file | 15K | 1 | 2026-08-10 | docs-ledger | Generated method registry (generator now in legacy) | legacy/key_results/build_method_registry.py | docs/METHOD_REGISTRY.md:1 |
| `docs/NMF_CLOSURE.md` | file | 30K | 1 | 2026-08-07 | docs-ledger | Aug-2026 NMF closed-negative write-up (D1/D2) | results/nmf_d1; results/nmf_d2 | docs/NMF_CLOSURE.md:1 |
| `docs/OPEN_DIRECTIONS.md` | file | 33K | 1 | 2026-09-03 | docs-ledger | Aug/Sep open directions with closing evidence | - | docs/OPEN_DIRECTIONS.md:1 |
| `docs/POISSON_NLPCA_CLOSURE.md` | file | 34K | 1 | 2026-08-07 | docs-ledger | Poisson non-local PCA closed negative | - | docs/POISSON_NLPCA_CLOSURE.md:1 |
| `docs/TRIED_LEDGER.json` | file | 1.1M | 1 | 2026-08-20 | docs-ledger | Machine-readable tried ledger (2026-08-20) | docs/TRIED_LEDGER.md | PATHS.md |
| `docs/TRIED_LEDGER.md` | file | 471K | 1 | 2026-11-04 | docs-ledger | Ledger of everything attempted (search before proposing methods) | docs/TRIED_LEDGER.json | docs/TRIED_LEDGER.md:1; CLAUDE.md |
| `docs/TWOBRANCH_CONFIG_LEDGER.md` | file | 21K | 1 | 2026-09-03 | docs-ledger | Every two-branch configuration tested (Aug 2026) | results/twobranch_v2 | docs/TWOBRANCH_CONFIG_LEDGER.md:1 |
| `docs/artifacts_export_20261202` | dir | 267M | 1129 | 2026-12-02 | figure-or-deck | Offline export of 23 claude.ai artifacts (decks, films, pages) with INDEX.md | - | docs/artifacts_export_20261202/INDEX.md:1; sessions/2026-12-02_claude_pi_answers.md:30 |
| `docs/artifacts_export_20261202/2026-09-23_run11-transfer-audit` | dir | 670K | 3 | 2026-12-02 | figure-or-deck | Exported claude.ai artifact: Run11 Transfer Audit (web page); export: Complete: index.html + 2 images. Opens offline | - | docs/artifacts_export_20261202/INDEX.md |
| `docs/artifacts_export_20261202/2026-09-25_dense-two-branch-blueprint` | dir | 29M | 247 | 2026-12-02 | figure-or-deck | Exported claude.ai artifact: Dense Two-Branch Blueprint (web page); export: Complete: index.html + 246 frame images. Opens offline (MathJax needs internet) | - | docs/artifacts_export_20261202/INDEX.md |
| `docs/artifacts_export_20261202/2026-09-25_voltage-denoising-update` | dir | 673K | 10 | 2026-12-02 | figure-or-deck | Exported claude.ai artifact: Voltage Denoising Update (Slides); export: 8 source files + 2 images. **Download PPTX/PDF from claude.ai** | - | docs/artifacts_export_20261202/INDEX.md |
| `docs/artifacts_export_20261202/2026-10-06_why-epoch2-fails-on-optosynth` | dir | 1.0K | 1 | 2026-12-02 | figure-or-deck | Exported claude.ai artifact: Why Epoch2 Fails on Optosynth (web page); export: **Not exported.** It is a single 8.6 MB HTML file, over the tools' 4 MiB limit,  [near-empty: 1 file] | - | docs/artifacts_export_20261202/INDEX.md |
| `docs/artifacts_export_20261202/2026-10-07_two-branch-on-simulated-benchmarks` | dir | 694K | 1 | 2026-12-02 | figure-or-deck | Exported claude.ai artifact: Two-Branch on Simulated Benchmarks (web page); export: Complete: one self-contained index.html (709 KB, figures inline). Opens offline [near-empty: 1 file] | - | docs/artifacts_export_20261202/INDEX.md |
| `docs/artifacts_export_20261202/2026-10-11_two-branch-denoiser-step-by-step` | dir | 11M | 170 | 2026-12-02 | figure-or-deck | Exported claude.ai artifact: Two-Branch Denoiser, Step by Step (Motion); export: Content: 102 db JSON docs + 65 images + 1 mp4. **Watch on claude.ai** | - | docs/artifacts_export_20261202/INDEX.md |
| `docs/artifacts_export_20261202/2026-10-16_deepvid-ed1-patch-clamp-benchmark` | dir | 32M | 7 | 2026-12-02 | figure-or-deck | Exported claude.ai artifact: DeepVID ED1 Patch-Clamp Benchmark (web page); export: Complete: index.html + data.json + 4 mp4 + 1 png. The two dF/F clips (>4 MiB) we | - | docs/artifacts_export_20261202/INDEX.md |
| `docs/artifacts_export_20261202/2026-10-16_flash-dashboard-00108` | dir | 106M | 31 | 2026-12-02 | figure-or-deck | Exported claude.ai artifact: Flash Dashboard 00108 (web page); export: Complete: index.html + 30 mp4. The media were copied from `results/deepvid_edfig | - | docs/artifacts_export_20261202/INDEX.md |
| `docs/artifacts_export_20261202/2026-10-16_patch-clamp-dashboard-00108` | dir | 46M | 25 | 2026-12-02 | figure-or-deck | Exported claude.ai artifact: Patch-Clamp Dashboard 00108 (web page); export: Complete: index.html + 24 mp4. The media were copied from `results/deepvid_edfig | - | docs/artifacts_export_20261202/INDEX.md |
| `docs/artifacts_export_20261202/2026-10-28_the-loss-pixel-by-pixel` | dir | 312K | 79 | 2026-12-02 | figure-or-deck | Exported claude.ai artifact: The Loss, Pixel by Pixel (Motion); export: Content: 50 db JSON docs + 29 images. **Watch on claude.ai**. Note: people outsi | - | docs/artifacts_export_20261202/INDEX.md |
| `docs/artifacts_export_20261202/2026-10-29_how-training-uses-the-loss` | dir | 161K | 46 | 2026-12-02 | figure-or-deck | Exported claude.ai artifact: How Training Uses the Loss (Motion); export: Content: 30 db JSON docs + 16 images. **Watch on claude.ai** | - | docs/artifacts_export_20261202/INDEX.md |
| `docs/artifacts_export_20261202/2026-10-29_run12-acq-17-runs` | dir | 2.5M | 45 | 2026-12-02 | figure-or-deck | Exported claude.ai artifact: Run12 Acq 17 Runs (web page); export: Complete: index.html + 44 images. Opens offline | - | docs/artifacts_export_20261202/INDEX.md |
| `docs/artifacts_export_20261202/2026-10-30_footprints-from-the-data-motion` | dir | 2.4M | 31 | 2026-12-02 | figure-or-deck | Exported claude.ai artifact: Footprints from the Data (film) (Motion); export: Content: 24 db JSON docs + 7 images. **Watch on claude.ai** | - | docs/artifacts_export_20261202/INDEX.md |
| `docs/artifacts_export_20261202/2026-10-30_footprints-from-the-data-page` | dir | 960K | 7 | 2026-12-02 | figure-or-deck | Exported claude.ai artifact: Footprints from the Data (web page); export: Complete: index.html + 6 images. Opens offline | - | docs/artifacts_export_20261202/INDEX.md |
| `docs/artifacts_export_20261202/2026-11-11_nmf-number-by-number` | dir | 1.8M | 68 | 2026-12-02 | figure-or-deck | Exported claude.ai artifact: NMF, Number by Number (Motion); export: Content: 45 db JSON docs + 21 images. **Watch on claude.ai** | - | docs/artifacts_export_20261202/INDEX.md |
| `docs/artifacts_export_20261202/2026-11-11_spike-band-nmf-footprints` | dir | 1.5M | 4 | 2026-12-02 | figure-or-deck | Exported claude.ai artifact: Spike-Band NMF Footprints (web page); export: Complete: index.html + 3 images. Opens offline | - | docs/artifacts_export_20261202/INDEX.md |
| `docs/artifacts_export_20261202/2026-11-11_spike-band-nmf-walkthrough` | dir | 1.4M | 44 | 2026-12-02 | figure-or-deck | Exported claude.ai artifact: Spike-Band NMF Walkthrough (Motion); export: Content: 28 db JSON docs + 14 images. **Watch on claude.ai** | - | docs/artifacts_export_20261202/INDEX.md |
| `docs/artifacts_export_20261202/2026-11-12_mask-free-denoiser-results` | dir | 24K | 8 | 2026-12-02 | figure-or-deck | Exported claude.ai artifact: Mask-Free Denoiser Results (Data); export: 5 db JSON docs + **3 CSV tables with all the numbers** (`assets/*.csv`, open in  | - | docs/artifacts_export_20261202/INDEX.md |
| `docs/artifacts_export_20261202/2026-11-13_spike-band-nmf-results-and-generalisation` | dir | 2.2M | 20 | 2026-12-02 | figure-or-deck | Exported claude.ai artifact: Spike-band NMF footprints: results and generalisation (Slides); export: 15 source files + 5 images. **Download PPTX/PDF from claude.ai** | - | docs/artifacts_export_20261202/INDEX.md |
| `docs/artifacts_export_20261202/2026-11-20_dencell-main-deck` | dir | 16M | 68 | 2026-12-02 | figure-or-deck | Exported claude.ai artifact: DenCell (main deck) (Slides); export: 36 source files + 32 images. Not a ready-to-open deck: **download PPTX/PDF from  | - | docs/artifacts_export_20261202/INDEX.md |
| `docs/artifacts_export_20261202/2026-11-20_how-dencell-learns` | dir | 3.4M | 25 | 2026-12-02 | figure-or-deck | Exported claude.ai artifact: How DenCell Learns (Slides); export: 15 source files + 10 images. **Download PPTX/PDF from claude.ai** | - | docs/artifacts_export_20261202/INDEX.md |
| `docs/artifacts_export_20261202/2026-11-20_how-dencell-works` | dir | 6.2M | 178 | 2026-12-02 | figure-or-deck | Exported claude.ai artifact: How DenCell Works (Motion); export: Content: 103 db JSON docs + 73 images. **Watch on claude.ai** | - | docs/artifacts_export_20261202/INDEX.md |
| `docs/artifacts_export_20261202/2026-11-20_what-dencell-learns` | dir | 5.0M | 10 | 2026-12-02 | figure-or-deck | Exported claude.ai artifact: What DenCell Learns (web page); export: Complete: index.html + 9 images. Opens offline | - | docs/artifacts_export_20261202/INDEX.md |
| `docs/artifacts_export_20261202/INDEX.md` | file | 12K | 1 | 2026-12-02 | docs-ledger | # Voltage-denoising Claude artifacts: offline export (2026-12-02) **The live versions are at the claude.ai links below.** They are private to the owner until the  | - | docs/artifacts_export_20261202/INDEX.md:1 |
| `docs/decks` | dir | 19M | 10 | 2026-12-02 | figure-or-deck | PowerPoint/HTML decks from Jul-Aug 2026 (incl. a -Copy1 duplicate) | - | PATHS.md (key_results/*.pptx, figs/DECK*) |
| `docs/decks/DECK.html` | file | 2.7M | 1 | 2026-08-07 | figure-or-deck | Jul-Aug 2026 deck: DECK.html | - | PATHS.md |
| `docs/decks/DECK.pptx` | file | 64K | 1 | 2026-08-07 | figure-or-deck | Jul-Aug 2026 deck: DECK.pptx | - | PATHS.md |
| `docs/decks/METHODS_DECK.html` | file | 3.0M | 1 | 2026-08-07 | figure-or-deck | Jul-Aug 2026 deck: METHODS_DECK.html | - | PATHS.md |
| `docs/decks/METHODS_DECK.pptx` | file | 6.4M | 1 | 2026-08-07 | figure-or-deck | Jul-Aug 2026 deck: METHODS_DECK.pptx | - | PATHS.md |
| `docs/decks/Run12_Denoising_Story_20260818.pptx` | file | 933K | 1 | 2026-08-18 | figure-or-deck | Jul-Aug 2026 deck: Run12_Denoising_Story_20260818.pptx - same size as docs/reports/presentation_20260818 copy | - | PATHS.md |
| `docs/decks/Run12_Denoising_Story_20260818_v2.pptx` | file | 441K | 1 | 2026-08-18 | figure-or-deck | Jul-Aug 2026 deck: Run12_Denoising_Story_20260818_v2.pptx | - | PATHS.md |
| `docs/decks/Run12_Denoising_Story_20260818_v3.pptx` | file | 1.3M | 1 | 2026-08-18 | figure-or-deck | Jul-Aug 2026 deck: Run12_Denoising_Story_20260818_v3.pptx | - | PATHS.md |
| `docs/decks/Voltage_Denoising_methods.pptx` | file | 799K | 1 | 2026-07-27 | figure-or-deck | Jul-Aug 2026 deck: Voltage_Denoising_methods.pptx | - | PATHS.md |
| `docs/decks/Voltage_Denoising_methods_v2-Copy1.pptx` | file | 1.8M | 1 | 2026-07-27 | figure-or-deck | Jul-Aug 2026 deck: Voltage_Denoising_methods_v2-Copy1.pptx - DUPLICATE/copy of v2 | - | PATHS.md |
| `docs/decks/Voltage_Denoising_methods_v2.pptx` | file | 1.5M | 1 | 2026-07-27 | figure-or-deck | Jul-Aug 2026 deck: Voltage_Denoising_methods_v2.pptx | - | PATHS.md |
| `docs/diagrams` | dir | 63M | 67 | 2026-12-02 | figure-or-deck | Method diagrams/schematics (approach_*, dencell_architecture_notation, BioRender, screenshots) + work/ | - | PATHS.md (figs/diagrams) |
| `docs/diagrams/Screenshot 2026-10-16 at 1.02.34 PM.png` | file | 1010K | 1 | 2026-10-16 | figure-or-deck | Screenshot (Oct-16, BioRender/diagram work) Screenshot 2026-10-16 at 1.02.34 PM.png - opaque name | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/Screenshot 2026-10-16 at 1.03.56 PM.png` | file | 130K | 1 | 2026-10-16 | figure-or-deck | Screenshot (Oct-16, BioRender/diagram work) Screenshot 2026-10-16 at 1.03.56 PM.png - opaque name | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/Screenshot 2026-10-16 at 1.05.26 PM.png` | file | 676K | 1 | 2026-10-16 | figure-or-deck | Screenshot (Oct-16, BioRender/diagram work) Screenshot 2026-10-16 at 1.05.26 PM.png - opaque name | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/Screenshot 2026-10-16 at 1.06.16 PM.png` | file | 753K | 1 | 2026-10-16 | figure-or-deck | Screenshot (Oct-16, BioRender/diagram work) Screenshot 2026-10-16 at 1.06.16 PM.png - opaque name | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/Screenshot 2026-10-16 at 1.54.46 PM.png` | file | 449K | 1 | 2026-10-16 | figure-or-deck | Screenshot (Oct-16, BioRender/diagram work) Screenshot 2026-10-16 at 1.54.46 PM.png - opaque name | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/Screenshot 2026-10-16 at 12.24.22 PM.png` | file | 53K | 1 | 2026-10-16 | figure-or-deck | Screenshot (Oct-16, BioRender/diagram work) Screenshot 2026-10-16 at 12.24.22 PM.png - opaque name | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/Screenshot 2026-10-16 at 12.47.24 PM.png` | file | 75K | 1 | 2026-10-16 | figure-or-deck | Screenshot (Oct-16, BioRender/diagram work) Screenshot 2026-10-16 at 12.47.24 PM.png - opaque name | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/alignment_intuition_ep2_run12.png` | file | 818K | 1 | 2026-10-26 | figure-or-deck | Method diagram/schematic: alignment_intuition_ep2_run12.png | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/alignment_intuition_ep2_run12_deck.pptx` | file | 3.4M | 1 | 2026-10-29 | figure-or-deck | Method diagram/schematic: alignment_intuition_ep2_run12_deck.pptx | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/approach_cvpr_ep2_run12.pdf` | file | 590K | 1 | 2026-10-29 | figure-or-deck | Method diagram/schematic: approach_cvpr_ep2_run12.pdf | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/approach_cvpr_ep2_run12.png` | file | 435K | 1 | 2026-10-29 | figure-or-deck | Method diagram/schematic: approach_cvpr_ep2_run12.png | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/approach_cvpr_ep2_run12.svg` | file | 991K | 1 | 2026-10-29 | figure-or-deck | Method diagram/schematic: approach_cvpr_ep2_run12.svg | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/approach_cvpr_parallel_ep2_run12.pdf` | file | 485K | 1 | 2026-10-29 | figure-or-deck | Method diagram/schematic: approach_cvpr_parallel_ep2_run12.pdf | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/approach_cvpr_parallel_ep2_run12.png` | file | 345K | 1 | 2026-10-29 | figure-or-deck | Method diagram/schematic: approach_cvpr_parallel_ep2_run12.png | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/approach_cvpr_parallel_ep2_run12.svg` | file | 987K | 1 | 2026-10-29 | figure-or-deck | Method diagram/schematic: approach_cvpr_parallel_ep2_run12.svg | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/approach_intuition_compact_ep2_run12.pdf` | file | 405K | 1 | 2026-10-29 | figure-or-deck | Method diagram/schematic: approach_intuition_compact_ep2_run12.pdf | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/approach_intuition_compact_ep2_run12.png` | file | 326K | 1 | 2026-10-29 | figure-or-deck | Method diagram/schematic: approach_intuition_compact_ep2_run12.png | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/approach_intuition_compact_ep2_run12.svg` | file | 729K | 1 | 2026-10-29 | figure-or-deck | Method diagram/schematic: approach_intuition_compact_ep2_run12.svg | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/approach_intuition_cvpr_ep2_run12.pdf` | file | 592K | 1 | 2026-10-29 | figure-or-deck | Method diagram/schematic: approach_intuition_cvpr_ep2_run12.pdf | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/approach_intuition_cvpr_ep2_run12.png` | file | 429K | 1 | 2026-10-29 | figure-or-deck | Method diagram/schematic: approach_intuition_cvpr_ep2_run12.png | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/approach_intuition_cvpr_ep2_run12.svg` | file | 1.1M | 1 | 2026-10-29 | figure-or-deck | Method diagram/schematic: approach_intuition_cvpr_ep2_run12.svg | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/approach_simple_ep2_run12_deck.pptx` | file | 3.4M | 1 | 2026-10-29 | figure-or-deck | Method diagram/schematic: approach_simple_ep2_run12_deck.pptx | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/approach_twolane_compact_ep2_run12.pdf` | file | 389K | 1 | 2026-10-29 | figure-or-deck | Method diagram/schematic: approach_twolane_compact_ep2_run12.pdf | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/approach_twolane_compact_ep2_run12.png` | file | 269K | 1 | 2026-10-29 | figure-or-deck | Method diagram/schematic: approach_twolane_compact_ep2_run12.png | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/approach_twolane_compact_ep2_run12.svg` | file | 625K | 1 | 2026-10-29 | figure-or-deck | Method diagram/schematic: approach_twolane_compact_ep2_run12.svg | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/approach_twolane_research_ep2_run12.pdf` | file | 397K | 1 | 2026-10-29 | figure-or-deck | Method diagram/schematic: approach_twolane_research_ep2_run12.pdf | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/approach_twolane_research_ep2_run12.png` | file | 344K | 1 | 2026-10-29 | figure-or-deck | Method diagram/schematic: approach_twolane_research_ep2_run12.png | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/approach_twolane_research_ep2_run12.svg` | file | 625K | 1 | 2026-10-29 | figure-or-deck | Method diagram/schematic: approach_twolane_research_ep2_run12.svg | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/approach_vertical_ep2_run12.pdf` | file | 367K | 1 | 2026-10-29 | figure-or-deck | Method diagram/schematic: approach_vertical_ep2_run12.pdf | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/approach_vertical_ep2_run12.png` | file | 288K | 1 | 2026-10-29 | figure-or-deck | Method diagram/schematic: approach_vertical_ep2_run12.png | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/approach_vertical_ep2_run12.svg` | file | 604K | 1 | 2026-10-29 | figure-or-deck | Method diagram/schematic: approach_vertical_ep2_run12.svg | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/approach_vertical_tight_ep2_run12.pdf` | file | 300K | 1 | 2026-10-29 | figure-or-deck | Method diagram/schematic: approach_vertical_tight_ep2_run12.pdf | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/approach_vertical_tight_ep2_run12.png` | file | 231K | 1 | 2026-10-29 | figure-or-deck | Method diagram/schematic: approach_vertical_tight_ep2_run12.png | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/approach_vertical_tight_ep2_run12.svg` | file | 524K | 1 | 2026-10-29 | figure-or-deck | Method diagram/schematic: approach_vertical_tight_ep2_run12.svg | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/biorender_cvpr_run12.png` | file | 4.8M | 1 | 2026-10-16 | figure-or-deck | Method diagram/schematic: biorender_cvpr_run12.png | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/biorender_two_branch_denoiser_cvpr_v2.jpg` | file | 36K | 1 | 2026-10-16 | figure-or-deck | Method diagram/schematic: biorender_two_branch_denoiser_cvpr_v2.jpg | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/biorender_two_branch_denoiser_v1.jpg` | file | 35K | 1 | 2026-10-16 | figure-or-deck | Method diagram/schematic: biorender_two_branch_denoiser_v1.jpg | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/dencell_architecture_notation.pdf` | file | 223K | 1 | 2026-11-13 | figure-or-deck | Method diagram/schematic: dencell_architecture_notation.pdf | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/dencell_architecture_notation.png` | file | 780K | 1 | 2026-11-13 | figure-or-deck | Method diagram/schematic: dencell_architecture_notation.png | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/dencell_architecture_notation.svg` | file | 413K | 1 | 2026-11-13 | figure-or-deck | Method diagram/schematic: dencell_architecture_notation.svg | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/schematic_background_plus_structure_EDITABLE.pptx` | file | 2.7M | 1 | 2026-10-23 | figure-or-deck | Method diagram/schematic: schematic_background_plus_structure_EDITABLE.pptx | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/schematic_background_plus_structure_EDITABLE_ep2.pptx` | file | 2.7M | 1 | 2026-10-26 | figure-or-deck | Method diagram/schematic: schematic_background_plus_structure_EDITABLE_ep2.pptx | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/schematic_background_plus_structure_EDITABLE_ep2_preview.png` | file | 1.2M | 1 | 2026-10-26 | figure-or-deck | Method diagram/schematic: schematic_background_plus_structure_EDITABLE_ep2_preview.png | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/schematic_background_plus_structure_EDITABLE_preview.png` | file | 1.2M | 1 | 2026-10-23 | figure-or-deck | Method diagram/schematic: schematic_background_plus_structure_EDITABLE_preview.png | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/schematic_background_plus_structure_ep2.png` | file | 3.5M | 1 | 2026-10-26 | figure-or-deck | Method diagram/schematic: schematic_background_plus_structure_ep2.png | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/schematic_background_plus_structure_run12.png` | file | 3.6M | 1 | 2026-10-23 | figure-or-deck | Method diagram/schematic: schematic_background_plus_structure_run12.png | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/simple_method_run12_deck.pptx` | file | 1.6M | 1 | 2026-10-29 | figure-or-deck | Method diagram/schematic: simple_method_run12_deck.pptx | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/diagrams/work` | dir | 18M | 20 | 2026-12-02 | figure-or-deck | Method diagram/schematic: work | - | PATHS.md (figs/diagrams -> docs/diagrams) |
| `docs/papers` | dir | 536M | 65 | 2026-12-02 | docs-ledger | Paper library (PDFs, CVPR/research subsets, reviews) incl. lab acquisition manuscript docx | - | docs/papers/README.md:1 |
| `docs/papers/045007_1 (2).pdf` | file | 6.9M | 1 | 2026-09-17 | docs-ledger | Paper in project library: 045007_1 (2).pdf (browser-download suffix, no un-numbered copy present) | - | docs/papers/README.md:1 |
| `docs/papers/056009_1.pdf` | file | 19M | 1 | 2026-09-17 | docs-ledger | Paper/manuscript in project library: 056009_1.pdf | - | docs/papers/README.md:1 |
| `docs/papers/1-s2.0-S1077314226001530-main.pdf` | file | 5.4M | 1 | 2026-08-07 | docs-ledger | Paper/manuscript in project library: 1-s2.0-S1077314226001530-main.pdf | - | docs/papers/README.md:1 |
| `docs/papers/2603.25869v1.pdf` | file | 18M | 1 | 2026-09-24 | docs-ledger | Paper/manuscript in project library: 2603.25869v1.pdf | - | docs/papers/README.md:1 |
| `docs/papers/978-3-032-37255-0.pdf` | file | 161M | 1 | 2026-09-24 | docs-ledger | Paper/manuscript in project library: 978-3-032-37255-0.pdf | - | docs/papers/README.md:1 |
| `docs/papers/README.md` | file | 956 | 1 | 2026-09-17 | docs-ledger | Library README: use this folder as primary paper source (user pref 2026-09-17) | - | docs/papers/README.md:1 |
| `docs/papers/UNSURE_ICLR2025.pdf` | file | 7.1M | 1 | 2026-09-24 | docs-ledger | Paper/manuscript in project library: UNSURE_ICLR2025.pdf | - | docs/papers/README.md:1 |
| `docs/papers/UNSURE_ICLR2025.txt` | file | 60K | 1 | 2026-09-24 | docs-ledger | Text extract of UNSURE_ICLR2025.txt | - | docs/papers/README.md:1 |
| `docs/papers/biosensors-16-00031.pdf` | file | 1.1M | 1 | 2026-09-17 | docs-ledger | Paper/manuscript in project library: biosensors-16-00031.pdf | - | docs/papers/README.md:1 |
| `docs/papers/cvpr_20260923` | dir | 24M | 15 | 2026-09-23 | docs-ledger | CVPR-2026 related papers (Blind2Sound, NSP, STS-UVD) PDFs + text + dataset records | - | docs/papers/README.md:1 |
| `docs/papers/eod-accelerated-2p-nat-meth-brief-comm (1).docx` | file | 18M | 1 | 2026-09-17 | docs-ledger | Lab acquisition manuscript draft (Nat Meth brief comm, docx) | - | docs/papers/README.md:1 |
| `docs/papers/kriging_explained.pdf` | file | 246K | 1 | 2026-07-01 | docs-ledger | Paper/manuscript in project library: kriging_explained.pdf | - | docs/papers/README.md:1 |
| `docs/papers/nihpp-2023.09.14.557777v1.pdf` | file | 12M | 1 | 2026-08-10 | docs-ledger | Paper/manuscript in project library: nihpp-2023.09.14.557777v1.pdf | - | docs/papers/README.md:1 |
| `docs/papers/oe-34-13-24787.pdf` | file | 4.0M | 1 | 2026-09-17 | docs-ledger | Paper/manuscript in project library: oe-34-13-24787.pdf | - | docs/papers/README.md:1 |
| `docs/papers/oe-34-15-27892.pdf` | file | 8.1M | 1 | 2026-09-17 | docs-ledger | Paper/manuscript in project library: oe-34-15-27892.pdf | - | docs/papers/README.md:1 |
| `docs/papers/prj-13-8-2418.pdf` | file | 8.5M | 1 | 2026-09-17 | docs-ledger | Paper/manuscript in project library: prj-13-8-2418.pdf | - | docs/papers/README.md:1 |
| `docs/papers/research_20260925` | dir | 17M | 7 | 2026-09-25 | docs-ledger | Blind-spot network papers (AT-BSN, INS, TM-BSN) PDFs + text | - | docs/papers/README.md:1 |
| `docs/papers/reviews` | dir | 1.6M | 16 | 2026-10-11 | docs-ledger | READING_REVIEW_20260917.md of the first 8 PDFs + docx, inventory hashes, page text | - | docs/papers/README.md:5 |
| `docs/papers/s41467-025-64681-8.pdf` | file | 9.9M | 1 | 2026-09-17 | docs-ledger | Paper/manuscript in project library: s41467-025-64681-8.pdf | - | docs/papers/README.md:1 |
| `docs/papers/s41592-023-01820-3.pdf` | file | 19M | 1 | 2026-10-14 | docs-ledger | Paper/manuscript in project library: s41592-023-01820-3.pdf | - | docs/papers/README.md:1 |
| `docs/papers/s41592-023-02005-8 (2).pdf` | file | 11M | 1 | 2026-08-19 | docs-ledger | Paper/manuscript in project library: s41592-023-02005-8 (2).pdf - DUPLICATE (same size as un-numbered copy) | - | docs/papers/README.md:1 |
| `docs/papers/s41592-023-02005-8 (3).pdf` | file | 11M | 1 | 2026-09-17 | docs-ledger | Paper/manuscript in project library: s41592-023-02005-8 (3).pdf - DUPLICATE (same size as un-numbered copy) | - | docs/papers/README.md:1 |
| `docs/papers/s41592-023-02005-8.pdf` | file | 11M | 1 | 2026-05-28 | docs-ledger | Paper/manuscript in project library: s41592-023-02005-8.pdf | - | docs/papers/README.md:1 |
| `docs/papers/s41592-024-02400-9 (1).pdf` | file | 46M | 1 | 2026-09-17 | docs-ledger | Paper/manuscript in project library: s41592-024-02400-9 (1).pdf - DUPLICATE (same size as un-numbered copy) | - | docs/papers/README.md:1 |
| `docs/papers/s41592-024-02400-9 (2).pdf` | file | 46M | 1 | 2026-09-17 | docs-ledger | Paper/manuscript in project library: s41592-024-02400-9 (2).pdf - DUPLICATE (same size as un-numbered copy) | - | docs/papers/README.md:1 |
| `docs/papers/s41592-024-02400-9.pdf` | file | 46M | 1 | 2026-08-20 | docs-ledger | Paper/manuscript in project library: s41592-024-02400-9.pdf | - | docs/papers/README.md:1 |
| `docs/papers/s41592-025-02871-4.pdf` | file | 2.8M | 1 | 2026-09-17 | docs-ledger | Paper/manuscript in project library: s41592-025-02871-4.pdf | - | docs/papers/README.md:1 |
| `docs/papers/s41592-026-03158-y.pdf` | file | 8.9M | 1 | 2026-09-17 | docs-ledger | Paper/manuscript in project library: s41592-026-03158-y.pdf | - | docs/papers/README.md:1 |
| `docs/papers/s44303-024-00055-x.pdf` | file | 7.8M | 1 | 2026-09-17 | docs-ledger | Paper/manuscript in project library: s44303-024-00055-x.pdf | - | docs/papers/README.md:1 |
| `docs/papers/sciadv.ady9194.pdf` | file | 12M | 1 | 2026-09-17 | docs-ledger | Paper/manuscript in project library: sciadv.ady9194.pdf | - | docs/papers/README.md:1 |
| `docs/reports` | dir | 258M | 557 | 2026-12-02 | docs-ledger | Dated reports/audits/cleanup records moved from key_results/ | - | PATHS.md |
| `docs/reports/ACQUISITION_DRAFT_REVIEW_20260911.md` | file | 3.0K | 1 | 2026-09-11 | docs-ledger | # Acquisition draft review — September11 Read full main text and Methods from figs/eod-accelerated-2p-nat-meth-brief-comm.docx. This is a draft with placeholders and mismatched volume-rate descriptions, not exact per-run | - | docs/reports/ACQUISITION_DRAFT_REVIEW_20260911.md:1 |
| `docs/reports/ARCHITECTURE_METHOD_TRANSFER_AND_ARTIFACT_STATUS_20260806.md` | file | 21K | 1 | 2026-08-06 | docs-ledger | # Architecture origins, method transfer, artifacts, and live execution > **2026-08-07 review addendum:** The 2026 CVIU self-supervised denoising  | - | docs/reports/ARCHITECTURE_METHOD_TRANSFER_AND_ARTIFACT_STATUS_20260806.md:1 |
| `docs/reports/AUTO_MODE_STATUS_20260806_2232.md` | file | 13K | 1 | 2026-08-06 | archive | # Voltage denoising auto-mode status — 2026-08-06 22:32 EDT > **23:16 EDT addendum:** A2 finished inference/scoring with 4/4 topology,  | - | docs/reports/AUTO_MODE_STATUS_20260806_2232.md:1 |
| `docs/reports/BASELINE_COMPLETION_20260909.md` | file | 6.5K | 1 | 2026-09-09 | docs-ledger | # Baseline completion audit — 2026-09-09 ## Status: OPEN, not a final comparison  | - | docs/reports/BASELINE_COMPLETION_20260909.md:1 |
| `docs/reports/BASELINE_INPUT_AUDIT_20260909.json` | file | 32K | 1 | 2026-09-09 | docs-ledger | Sep-09 audit of baseline inputs (JSON companion of BASELINE_COMPLETION_20260909.md) | - | PATHS.md (key_results/<dated report>) |
| `docs/reports/CAMPAIGN_STATUS_20260806.md` | file | 13K | 1 | 2026-08-06 | archive | # Voltage-denoising campaign recovery — 2026-08-06 This is the durable handoff recovered from `CLAUDE.md`, `.memory/`, the method  | - | docs/reports/CAMPAIGN_STATUS_20260806.md:1 |
| `docs/reports/CVPR_METHOD_DIRECTION_20260909.md` | file | 7.2K | 1 | 2026-09-09 | docs-ledger | # Publication direction: equivariant, same-frame evidence for fast voltage dynamics ## Update after direct checks, 2026-09-09  | - | docs/reports/CVPR_METHOD_DIRECTION_20260909.md:1 |
| `docs/reports/DEEP_RESEARCH_BRIEF.md` | file | 20K | 1 | 2026-07-25 | docs-ledger | # Preserving fast voltage spikes through self-supervised denoising of accelerated 2-photon voltage imaging **Status:** working brief, 2026-07-25. Written for an outside researcher with expertise in imaging, signal  | - | docs/reports/DEEP_RESEARCH_BRIEF.md:1 |
| `docs/reports/DEEP_RESEARCH_BRIEF_voltage_spike_denoising.md` | file | 29K | 1 | 2026-07-25 | docs-ledger | # Preserving fast voltage transients through self-supervised denoising of accelerated two-photon voltage imaging **Audience.** An expert in optical imaging, statistical signal processing, and self-supervised  | - | docs/reports/DEEP_RESEARCH_BRIEF_voltage_spike_denoising.md:1 |
| `docs/reports/DENOISING_TEST_SEQUENCE_20260911.md` | file | 13K | 1 | 2026-09-11 | docs-ledger | # Ordered tests: less noise with preserved single-frame events User priority, September 11: choose whatever works best, without commitment to CNN, U-Net, transformer, direct reconstruction or the existing two branches. U | - | docs/reports/DENOISING_TEST_SEQUENCE_20260911.md:1 |
| `docs/reports/DISK_MAP_20260810.md` | file | 7.7K | 1 | 2026-08-10 | archive | # /scratch disk map and reclaim plan — 2026-08-10     /scratch  4.98 TB / 5.00 TB   99.58% FULL   (~21 GB free, 1,025,409 / 5M inodes)  | - | docs/reports/DISK_MAP_20260810.md:1 |
| `docs/reports/DISK_MAP_20260815.md` | file | 5.7K | 1 | 2026-08-15 | archive | # /scratch disk map — 2026-08-15 (supersedes DISK_MAP_20260810.md)     du   4.54 TB / 5.00 TB   91%   ~460 GB free  | - | docs/reports/DISK_MAP_20260815.md:1 |
| `docs/reports/EO_ROI_WEIGHTING_REVIEW_20260909.md` | file | 4.3K | 1 | 2026-09-09 | docs-ledger | # Shoham EO repository ROI weighting review Inspected repository commit 58ddcd2ada8c06d116b9af497cd3ef62bc11aa51, retrieved  | - | docs/reports/EO_ROI_WEIGHTING_REVIEW_20260909.md:1 |
| `docs/reports/EP2_ROI7_SELECTED_FRAMES_20260909.json` | file | 53K | 1 | 2026-09-09 | docs-ledger | Sep-09 selected ROI7 frames for epoch2 checks (JSON) | - | PATHS.md (key_results/<dated report>) |
| `docs/reports/FINAL_MODEL` | dir | 2.0K | 1 | 2026-12-02 | final-model | README of the Aug-14 shipped Run12 model (sf_run12_lg_pen05 ep2); .pth removed as byte-identical | models/sf_run12_lg_pen05 | docs/reports/FINAL_MODEL/README.md:1; docs/EXPERIMENTS_ARCHIVE.md:37 |
| `docs/reports/LIVE_JOB_HEALTH_20260806_2332.md` | file | 4.3K | 1 | 2026-08-06 | archive | # Live job health and metrics — 2026-08-06 23:32 EDT This is a time-sensitive Claude handoff snapshot. `squeue` and the referenced  | - | docs/reports/LIVE_JOB_HEALTH_20260806_2332.md:1 |
| `docs/reports/PAPERS_440HZ_REVIEW_20260909.md` | file | 8.6K | 1 | 2026-09-09 | docs-ledger | # Requested paper review — 2026-09-09 **Superseded where inconsistent by [method-level usefulness decisions](PAPER_USEFULNESS_DECISIONS_20260909.md).**  | - | docs/reports/PAPERS_440HZ_REVIEW_20260909.md:1 |
| `docs/reports/PAPER_USEFULNESS_DECISIONS_20260909.md` | file | 9.7K | 1 | 2026-09-09 | docs-ledger | # Paper usefulness decisions for run12 ROI 7 — 2026-09-09 This assessment supersedes the preliminary screening where they conflict.  | - | docs/reports/PAPER_USEFULNESS_DECISIONS_20260909.md:1 |
| `docs/reports/PAPER_s41592-024-02400-9_REVIEW.md` | file | 41K | 1 | 2026-08-20 | docs-ledger | # Paper review — `s41592-024-02400-9` (SN2N) **Reviewed:** 2026-08-20. Source PDF: `/scratch/vsp7230/Voltage_Denoising/s41592-024-02400-9.pdf`  | - | docs/reports/PAPER_s41592-024-02400-9_REVIEW.md:1 |
| `docs/reports/POSITION_AND_MASK_AUDIT_20260819.md` | file | 11K | 1 | 2026-08-20 | docs-ledger | # Position memorisation + near-chance event detection — audit 2026-08-19 Triggered by three questions from the user (the last two originating with the PI):  | - | docs/reports/POSITION_AND_MASK_AUDIT_20260819.md:1 |
| `docs/reports/RIVALS_AUDIT_20260903.md` | file | 6.2K | 1 | 2026-09-03 | docs-ledger | # Rival methods — implementation audit and close, 2026-09-03 Answers the PI's two-part ask: *"get the rival methods' code up and running and visualize their  | - | docs/reports/RIVALS_AUDIT_20260903.md:1 |
| `docs/reports/RUN11_TRACE_AND_RECON_AUDIT_20260820.md` | file | 12K | 1 | 2026-08-20 | docs-ledger | # run11 audit — why the waveforms look bad. 2026-08-20 Five parallel audit strands, every FATAL/MATERIAL finding then handed to an independent  | - | docs/reports/RUN11_TRACE_AND_RECON_AUDIT_20260820.md:1 |
| `docs/reports/RUN14_RUN16_QUALIFICATION_20260820.md` | file | 6.7K | 1 | 2026-08-20 | docs-ledger | # run14 / run16 qualification — 2026-08-20 ⚠️ **VERIFICATION STATUS: NONE.** Five qualification strands completed; **every adversarial  | - | docs/reports/RUN14_RUN16_QUALIFICATION_20260820.md:1 |
| `docs/reports/SELF_SUPERVISED_REVIEW_METHOD_TRIAGE_20260807.md` | file | 15K | 1 | 2026-08-06 | docs-ledger | # 2026 self-supervised denoising review: voltage-imaging method triage Snapshot: **2026-08-07 EDT**.  | - | docs/reports/SELF_SUPERVISED_REVIEW_METHOD_TRIAGE_20260807.md:1 |
| `docs/reports/architecture` | dir | 48M | 435 | 2026-10-11 | explainer-analysis | Dense two-branch architecture explainer pages + frames (435 files) | - | ls; PATHS.md |
| `docs/reports/archive_superseded` | dir | 91K | 4 | 2026-08-04 | archive | Superseded Aug memory files (PROJECT_MEMORY, SESSION_MEMORY, ...) | - | ls |
| `docs/reports/audit_20260925` | dir | 18K | 3 | 2026-09-25 | pi-analysis | Sep-25 audit scripts (acq17 doublets, run11 metric) | - | ls; sessions/2026-09-25_claude_audit_of_codex_experiments.md |
| `docs/reports/audit_optosynth_20261014` | dir | 106M | 12 | 2026-10-14 | pi-analysis | Oct-14 Optosynth audit: logs, scripts, pixel metrics, pred (106 MB) | - | ls; docs/EXPERIMENTS_ARCHIVE.md:755 |
| `docs/reports/audits` | dir | 54K | 9 | 2026-09-10 | pi-analysis | Sep-09/10 contract audits (architecture, hybrid, SUPPORT BN/resume/stitch) | - | ls |
| `docs/reports/cleanup_20260924` | dir | 2.2M | 10 | 2026-09-24 | archive | Sep-24 model cleanup inventory/audits | - | ls |
| `docs/reports/cleanup_20260925` | dir | 98K | 4 | 2026-09-25 | archive | Sep-25 cleanup plan/deleted list | - | ls |
| `docs/reports/cleanup_20261010` | dir | 974K | 10 | 2026-10-11 | archive | Oct-10 layout cleanup: MOVES.tsv, delete lists, reorganize.py | - | sessions/2026-10-10_claude_layout_cleanup.md |
| `docs/reports/compass_artifact_wf-64613028-9806-578b-90ac-2d919cbc4dab_text_markdown.md` | file | 29K | 1 | 2026-07-25 | docs-ledger | # Denoising a 440 Hz Two-Photon Voltage Movie Without Smoothing Spikes: A Decision-Ready Assessment ## TL;DR  | - | docs/reports/compass_artifact_wf-64613028-9806-578b-90ac-2d919cbc4dab_text_markdown.md:1 |
| `docs/reports/cvpr_20260923` | dir | 60M | 30 | 2026-10-11 | docs-ledger | CVPR planning: RESEARCH_PLAN.md, drive inventory, R_transfer (60 MB) | data/drive_import_20260923 | ls; sessions/2026-09-23_cvpr_planning_inventory.md |
| `docs/reports/key_results_README.md` | file | 2.1K | 1 | 2026-06-09 | docs-ledger | # Key results — voltage denoising (held-out acq 00050) Curated set of the important movies/panels. All on the held-out recording **00050**.  | - | docs/reports/key_results_README.md:1 |
| `docs/reports/meeting_20260911` | dir | 8.0K | 2 | 2026-12-02 | docs-ledger | Sep-11 meeting comparison SUMMARY + PAPER_AND_EXECUTION | pipelines/explain/meeting_20260910 | docs/reports/meeting_20260911/SUMMARY.md:1 |
| `docs/reports/paper_review_20260924` | dir | 108K | 3 | 2026-09-24 | docs-ledger | Text extracts of L2R and Frozen-CLIP papers | docs/papers | ls |
| `docs/reports/presentation_20260818` | dir | 1.4M | 5 | 2026-08-18 | figure-or-deck | Aug-18 presentation: defense md, pptx (duplicate of docs/decks copy), builder | docs/decks/Run12_Denoising_Story_* | ls |
| `docs/reports/recon_methods_research_2026-07-08.md` | file | 11K | 1 | 2026-07-08 | docs-ledger | # Recon-Methods Research Report — 2P Voltage Imaging (scattered-sample, phase-rotating EOD lattice) ## Framing: what "beating our recon" actually requires  | - | docs/reports/recon_methods_research_2026-07-08.md:1 |
| `docs/reports/timesformer` | dir | 40M | 3 | 2026-06-09 | figure-or-deck | Three Jun-2026 TimeSformer demo mp4s | - | ls |
| `docs/share_20261202` | dir | 3.5K | 1 | 2026-12-02 | docs-ledger | Draft share folder: Nov-2026 meeting notes and action items | - | sessions/2026-12-02_claude_pi_answers.md:30 |
| `docs/share_20261202/meeting_notes_2026-11_and_action_items.md` | file | 3.2K | 1 | 2026-12-02 | docs-ledger | Rebuilt notes + action items of the 16-20 Nov meeting | - | file:1 |

## eval

118 KB. Scoring scripts; score_one_ruler.py is the ruler for every comparison.

| path | type | size | files | modified | category | description | pairs | source |
|---|---|---|---|---|---|---|---|---|
| `eval` | dir | 118K | 16 | 2026-12-02 | code-eval | Scorers: score_one_ruler.py (the one ruler), rim2.py, spike/SNR metrics, loss-term decomposition | - | README.md:21 |
| `eval/eval_loss_terms.py` | file | 7.8K | 1 | 2026-12-02 | code-eval | Decompose training loss per checkpoint | dencell/train.py | eval/eval_loss_terms.py:1 |
| `eval/hybrid_matched.py` | file | 6.1K | 1 | 2026-12-02 | code-eval | Shape-aware residual recovery hybrid (#3 v2) | - | eval/hybrid_matched.py:1 |
| `eval/make_critical_event_diagnostic.py` | file | 4.9K | 1 | 2026-12-02 | code-eval | Fixed-scale visual gate for run12 ROI7 frames 2909-2911 | - | eval/make_critical_event_diagnostic.py:1 |
| `eval/probe_saliency_calibration.py` | file | 7.7K | 1 | 2026-12-02 | code-eval | What train.py's two saliency maps flag | dencell/train.py | eval/probe_saliency_calibration.py:1 |
| `eval/rim2.py` | file | 3.3K | 1 | 2026-12-02 | code-eval | Spike-shape fidelity (split corr, rim) scorer used by kept jobs | pipelines/ablations/ablate_20261101/tiny_pipe.sbatch | eval/rim2.py:1; docs/EXPERIMENTS_ARCHIVE.md:722 |
| `eval/rim_metric.py` | file | 4.4K | 1 | 2026-12-02 | code-eval | Membrane (rim) vs interior spike signal | eval/rim2.py | eval/rim_metric.py:1 |
| `eval/roi_panel_scaled.py` | file | 14K | 1 | 2026-07-27 | code-eval | Movie-over-ROI-traces panel renderer | - | eval/roi_panel_scaled.py:1 |
| `eval/run12_gt_spikes.py` | file | 16K | 1 | 2026-10-11 | code-eval | Build a defensible run12 spike set (no GT) | - | eval/run12_gt_spikes.py:1 |
| `eval/score_all_twobranch.sh` | file | 2.0K | 1 | 2026-12-02 | code-eval | Batch scorer for two-branch runs | - | eval/score_all_twobranch.sh:1 |
| `eval/score_denoised.py` | file | 5.8K | 1 | 2026-12-02 | code-eval | Score denoised movies on spike-vs-SNR frontier (old FOV) | - | eval/score_denoised.py:1 |
| `eval/score_manual_reference_events.py` | file | 4.9K | 1 | 2026-12-02 | code-eval | Score the four user-confirmed ROI7 events | results/manual_reference_events.json | eval/score_manual_reference_events.py:1 |
| `eval/score_one_ruler.py` | file | 11K | 1 | 2026-12-02 | code-eval | THE one ruler: same events/metrics for ours and every rival | all oneruler.json | eval/score_one_ruler.py:1; README.md:21 |
| `eval/score_reference_free.py` | file | 9.0K | 1 | 2026-12-02 | code-eval | Reference-free scores (run11) | - | eval/score_reference_free.py:1 |
| `eval/score_roi_denoised.py` | file | 5.6K | 1 | 2026-12-02 | code-eval | Per-ROI score sanity check | - | eval/score_roi_denoised.py:1 |
| `eval/score_texture_seam.py` | file | 3.3K | 1 | 2026-08-06 | code-eval | ROI/background grain discontinuity gate | - | eval/score_texture_seam.py:1 |
| `eval/spike_snr_eval.py` | file | 11K | 1 | 2026-12-02 | code-eval | Spike-preservation vs noise frontier for any movie | - | eval/spike_snr_eval.py:1 |

## figures

35 KB. Old movie/figure maker scripts (mostly May-Jul, old FOV and BM4D/SUPPORT/SRDTrans).

| path | type | size | files | modified | category | description | pairs | source |
|---|---|---|---|---|---|---|---|---|
| `figures` | dir | 35K | 9 | 2026-12-02 | figure-or-deck | Movie and figure maker scripts (BM4D/SUPPORT/SRDTrans comparison movies, ROI waveform mp4s) | results/figures | README.md:23 |
| `figures/make_bm4d_movie.py` | file | 2.1K | 1 | 2026-12-02 | figure-or-deck | BM4D denoise + movie for one acq (old FOV) | baselines/render_bm4d_*.sh | figures/make_bm4d_movie.py:1 |
| `figures/make_denoise_compare_movie.py` | file | 2.7K | 1 | 2026-12-02 | figure-or-deck | noisy|BM4D|SUPPORT|SRDTrans comparison movie | - | figures/make_denoise_compare_movie.py:1 |
| `figures/make_honest_movies.py` | file | 2.1K | 1 | 2026-12-02 | figure-or-deck | Raw-pixel comparison movie (no masks) | baselines/render_honest.sh | figures/make_honest_movies.py:1 |
| `figures/make_recon_kernels_movie.py` | file | 3.6K | 1 | 2026-12-02 | figure-or-deck | Same frames with different gridding kernels | recon/recon_kernels.py | figures/make_recon_kernels_movie.py:1 |
| `figures/make_roi513_crop_mp4.py` | file | 13K | 1 | 2026-12-02 | figure-or-deck | Per-ROI all-recon-methods waveform mp4 | - | figures/make_roi513_crop_mp4.py:1 |
| `figures/make_srd_movie.py` | file | 1.6K | 1 | 2026-12-02 | figure-or-deck | SRDTrans display movie | baselines/render_srd.sh | figures/make_srd_movie.py:1 |
| `figures/make_structure_firing.py` | file | 2.5K | 1 | 2026-12-02 | figure-or-deck | Cells + firing movie | baselines/render_struct.sh | figures/make_structure_firing.py:1 |
| `figures/make_validation.py` | file | 3.0K | 1 | 2026-12-02 | figure-or-deck | Per-ROI waveforms vs lab GT spikes (old FOV acq 11) | - | figures/make_validation.py:1 |
| `figures/render_run12_canonical_panels.sbatch` | file | 2.2K | 1 | 2026-12-02 | figure-or-deck | Slurm job rendering run12 canonical panels | eval/roi_panel_scaled.py | PATHS.md (jobs/render_run12_canonical_panels.sbatch) |

## legacy

472 MB. Code and job folders no longer used by kept results (MOVED.tsv maps them). legacy/jobs alone is 294 MB / 2,932 files.

| path | type | size | files | modified | category | description | pairs | source |
|---|---|---|---|---|---|---|---|---|
| `legacy` | dir | 472M | 3609 | 2026-12-02 | legacy | Code and job folders no longer used by any kept result (moved, not deleted) | legacy/MOVED.tsv | README.md:29 |
| `legacy/MOVED.tsv` | file | 44K | 1 | 2026-12-02 | legacy | Old->new paths of everything moved into legacy/ | PATHS.md | README.md:29 |
| `legacy/archive` | dir | 35M | 174 | 2026-10-11 | legacy | Older archive (logs, notebooks, neural_interp, recon_reference, vit_denoise, scratchpad) from Oct-10 layout cleanup | - | ls; sessions/2026-10-10_claude_layout_cleanup.md |
| `legacy/experiment_code` | dir | 1.5M | 192 | 2026-12-02 | legacy | Code files that lived inside deleted experiment folders (19 folders) | docs/EXPERIMENTS_ARCHIVE.md | docs/EXPERIMENTS_ARCHIVE.md:24 |
| `legacy/figs` | dir | 274K | 5 | 2026-12-02 | legacy | Old deck builder scripts | docs/decks | ls; PATHS.md |
| `legacy/gt_spikes_vs_kernel.py` | file | 7.5K | 1 | 2026-10-11 | legacy | GT spikes as a function of recon kernel | - | legacy/gt_spikes_vs_kernel.py:1 |
| `legacy/jobs` | dir | 294M | 2932 | 2026-12-02 | legacy | 427 old job folders/scripts (jobs/<other>) incl. hidden .multi_* sweep state; 9 broken symlinks | legacy/MOVED.tsv | PATHS.md (jobs/<other>) |
| `legacy/key_results` | dir | 49M | 108 | 2026-12-02 | legacy | Old key_results code + recon sweeps/movies (bm4d_sweep, dn_new, kriging_full, ...); 10 broken symlinks in dn_new | - | PATHS.md |
| `legacy/kriging_app` | dir | 93M | 13 | 2026-08-10 | legacy | Kriging desktop tuner app (PyQt6) with sample bundles | recon/krig_backend.py | legacy/kriging_app/README.md:1 |
| `legacy/kriging_gui.py` | file | 21K | 1 | 2026-06-25 | legacy | Kriging GUI (older copy) | legacy/kriging_app | legacy/kriging_gui.py:1 |
| `legacy/make_hybrid.py` | file | 7.2K | 1 | 2026-06-02 | legacy | Band-split residual hybrid denoiser (method 1) | - | legacy/make_hybrid.py:1 |
| `legacy/recon_interp_full.py` | file | 12K | 1 | 2026-10-11 | legacy | Full-movie scattered interpolation recon | - | legacy/recon_interp_full.py:1 |
| `legacy/recon_menu.py` | file | 7.8K | 1 | 2026-06-03 | legacy | Recon every method on one window of 00050 | - | legacy/recon_menu.py:1 |
| `legacy/recon_quality.py` | file | 9.0K | 1 | 2026-06-21 | legacy | Mean-projection recon quality check | - | legacy/recon_quality.py:1 |
| `legacy/rl_deconv.py` | file | 4.1K | 1 | 2026-10-11 | legacy | Richardson-Lucy/Wiener post-recon deconvolution | - | legacy/rl_deconv.py:1 |
| `legacy/score_run12.py` | file | 14K | 1 | 2026-10-11 | legacy | Score denoised run12 against calibrated spike set | eval/run12_gt_spikes.py | legacy/score_run12.py:1 |
| `legacy/scripts` | dir | 943K | 155 | 2026-12-02 | legacy | Old scripts/{analysis,figures,recon} not used by kept results | - | PATHS.md (scripts/) |
| `legacy/support_transformer` | dir | 626K | 21 | 2026-12-02 | legacy | Old support_transformer leftovers: .bak copies, smoke tests, infer_tiled, raw_denoise | dencell | ls; PATHS.md |

## models

283 GB, 210 checkpoint folders (catalogued separately in docs/MODELS_CATALOG_20261202.*). Not listed here.

| path | type | size | files | modified | category | description | pairs | source |
|---|---|---|---|---|---|---|---|---|
| `models` | dir | 283G | 1661 | 2026-12-02 | final-model | Checkpoints, one folder per training run (210 folders; catalogued separately in docs/MODELS_CATALOG_20261202). ACTIVE (jobs running): models/sf_run12_abl_k_* will be written by queued kernel jobs | pipelines/*; results/* | README.md:26 |

## notes

1.8 MB. notes/memory: MEMORY/STATE/PLAN, topic notes, sessions/ handoffs, archive/.

| path | type | size | files | modified | category | description | pairs | source |
|---|---|---|---|---|---|---|---|---|
| `notes` | dir | 1.8M | 214 | 2026-12-02 | notes-memory | Working notes shared by Claude/Codex (notes/memory) | .memory | README.md:28 |
| `notes/memory` | dir | 1.8M | 214 | 2026-11-17 | notes-memory | Shared memory: MEMORY/STATE/PLAN, ~120 topic notes, sessions/ handoffs, archive/ | .memory | CLAUDE.md; notes/memory/MEMORY.md:1 |

## pipelines

1.1 GB. Slurm job folders grouped by purpose; logs/ (674 MB, 2,874 files) and baselines/deepvid_edfig1_20261014 (423 MB) are most of the size.

| path | type | size | files | modified | category | description | pairs | source |
|---|---|---|---|---|---|---|---|---|
| `pipelines` | dir | 1.1G | 3866 | 2026-12-02 | code-model | Slurm job folders that produced kept results, by purpose (final, masks, ablations, baselines, dashboards, explain, logs) | results/* | README.md:23 |
| `pipelines/ablations` | dir | 204K | 55 | 2026-12-02 | ablation | Ablation job folders (tiny pipeline, ROI count, U-Net, kernel size, mask stats, flash) | results/ablate_20261101 etc. | README.md:23 |
| `pipelines/ablations/ablate_20261101` | dir | 115K | 24 | 2026-12-02 | ablation | tiny_pipe.sbatch (A->A2->B tiny pipeline), gen/gen2 plans, submissions, bench, merge_footprints; 4 .bak copies of tiny_pipe. ACTIVE (jobs running) | results/ablate_20261101; models/sf_run12_abl_*_20261101 | sessions/2026-11-01_claude_ablations.md:22; sessions/2026-12-02_claude_pi_answers.md:23 |
| `pipelines/ablations/coverage_20260917` | dir | 40K | 10 | 2026-10-11 | ablation | Sep-17 coverage B/C experiment code (simulation, train_A/B/C) | (results deleted) | docs/EXPERIMENTS_ARCHIVE.md:372 |
| `pipelines/ablations/flash_20261123` | dir | 3.5K | 2 | 2026-12-02 | ablation | flash_score.py/.sbatch (spread around footprints; never completed) | results/flash_20261123 (empty) | sessions/2026-11-23_claude_best_alldata.md:9 |
| `pipelines/ablations/kernel_20261202` | dir | 9.0K | 5 | 2026-12-02 | ablation | Spatial kernel-size ablation (3x3 vs 5x5 layer1/all) + blind-spot check. ACTIVE (jobs running) 25475844-46 pending | results/ablate_20261101/runs/k_*; models/sf_run12_abl_k_* | sessions/2026-12-02_claude_pi_answers.md:23 |
| `pipelines/ablations/maskstats_20261120` | dir | 8.0K | 2 | 2026-12-02 | ablation | mask_stats.py/.sbatch | results/maskstats_20261120 | sessions/2026-11-20_claude_meeting_prep.md:8 |
| `pipelines/ablations/roicount_20261101` | dir | 12K | 4 | 2026-11-01 | ablation | Per-ROI noise, event counts, ROI-count plot scripts | results/roicount_20261101 | STATE.md:34 |
| `pipelines/ablations/unet_20261117` | dir | 11K | 5 | 2026-11-17 | ablation | U-Net stages + figure scripts | results/unet_20261117 | sessions/2026-11-13_claude_public_sweep.md:267 |
| `pipelines/ablations/whole_20261029` | dir | 6.5K | 3 | 2026-10-29 | ablation | whole.sbatch: acq-17 conclusions in ep2's 16-recording setup | (results deleted); models (deleted) | docs/EXPERIMENTS_ARCHIVE.md:1019 |
| `pipelines/baselines` | dir | 425M | 595 | 2026-12-02 | baseline-run | Baseline job folders (SUPPORT retrain/cmp, CaImAn, DeepVID ED Fig1) | results/support_*, caiman_*, deepvid_edfig1_* | README.md:23 |
| `pipelines/baselines/caiman_20261113` | dir | 186K | 54 | 2026-11-13 | baseline-run | CaImAn install, CNMF-E/VolPy fits, eval, logs | results/caiman_20261113 | results/caiman_20261113/RESULTS.md:3 |
| `pipelines/baselines/caiman_20261117` | dir | 1.6M | 198 | 2026-11-17 | baseline-run | CaImAn CNMF/CNMF-E/VolPy sweeps, compare HTML, logs | results/caiman_20261117 | results/caiman_20261117/RESULTS.md:3 |
| `pipelines/baselines/deepvid_edfig1_20261014` | dir | 423M | 290 | 2026-12-02 | baseline-run | DeepVID ED Fig1 pipeline: our/DeepVID/CellMincer/NMF runs (423 MB, holds artifact media) | results/deepvid_edfig1_20261014; models/sf_dvid* | sessions/2026-10-15_claude_score_v2_edfig1.md |
| `pipelines/baselines/support_cmp_20261113` | dir | 31K | 16 | 2026-11-16 | baseline-run | SUPPORT vs DenCell comparison scoring scripts | results/support_cmp_20261113 | sessions/2026-11-13_claude_public_sweep.md:160 |
| `pipelines/baselines/support_retrain_20261113` | dir | 404K | 35 | 2026-11-13 | baseline-run | SUPPORT retrain driver (frozen upstream source, smoke tests, collect) | results/support_retrain_20261113 | sessions/2026-11-13_claude_public_sweep.md:169; sessions/2026-11-13_claude_public_sweep.md:243 |
| `pipelines/baselines/support_shoham_adaptive_sharp_tomcfg.sbatch` | file | 3.3K | 1 | 2026-12-02 | baseline-run | Shoham SUPPORT fork on adaptive_sharp with Tom's config | baselines/SUPPORT_shoham | PATHS.md |
| `pipelines/baselines/train_generic.sbatch` | file | 958 | 1 | 2026-12-02 | code-baseline-wrapper | Generic training sbatch (params via env); same name as baselines/train_generic.sbatch | baselines/train_generic.sbatch | pipelines/baselines/train_generic.sbatch:1 |
| `pipelines/dashboards` | dir | 94K | 5 | 2026-12-02 | dashboard | Dashboard builders (build_dashboard.py, lite_dashboard.py, lab_pipeline.py) + dash_20261117 | results/dashboards | PATHS.md (figs/dashboard/*.py) |
| `pipelines/dashboards/build_dashboard.py` | file | 81K | 1 | 2026-12-02 | dashboard | The raw-vs-denoised dashboard builder | results/dashboards | pipelines/dashboards/build_dashboard.py:1 |
| `pipelines/dashboards/dash_20261117` | dir | 3.0K | 2 | 2026-11-17 | dashboard | Baselines (+U-Net) dashboard build job | results/dashboards/run12_00017_cmp20261117_* | sessions/2026-11-13_claude_public_sweep.md:272 |
| `pipelines/dashboards/lab_pipeline.py` | file | 7.9K | 1 | 2026-08-17 | dashboard | Lab ROI-trace pipeline port (used by dashboards) | recon/lab | pipelines/dashboards/lab_pipeline.py:1 |
| `pipelines/dashboards/lite_dashboard.py` | file | 2.0K | 1 | 2026-09-24 | dashboard | Strip residual panels to make lite dashboards | - | pipelines/dashboards/lite_dashboard.py:1 |
| `pipelines/explain` | dir | 733K | 165 | 2026-12-02 | explainer-analysis | Explainability / meeting / PI analysis jobs | results/{embed,learn,viz,wmove,pi,prof_figs}_* | README.md:23 |
| `pipelines/explain/embed_20261120` | dir | 29K | 7 | 2026-12-02 | explainer-analysis | Embedding/probe jobs | results/embed_20261120 | sessions/2026-11-20_claude_meeting_prep.md:11 |
| `pipelines/explain/learn_20261120` | dir | 23K | 4 | 2026-12-02 | explainer-analysis | Transformer-averaging analysis jobs | results/learn_20261120 | sessions/2026-11-20_claude_meeting_prep.md:37 |
| `pipelines/explain/meeting_20260910` | dir | 124K | 26 | 2026-10-11 | explainer-analysis | Sep-10 meeting audits/dashboards/baseline continuation scripts | results/baselines_denoise; results/baseline_closure_20260910 | STATE.md; docs/EXPERIMENTS_ARCHIVE.md:317 |
| `pipelines/explain/multifov_20260917` | dir | 233K | 78 | 2026-10-11 | explainer-analysis | Sep-17 multi-FOV corpus/recon audits and training dashboard scripts | (results deleted) | docs/EXPERIMENTS_ARCHIVE.md:345 |
| `pipelines/explain/pi_20261202` | dir | 181K | 10 | 2026-12-02 | pi-analysis | PI-question analyses (mismatch, filters, diagram) + deck builder | results/pi_20261202 | sessions/2026-12-02_claude_pi_answers.md:10 |
| `pipelines/explain/prof_figs_20261113` | dir | 43K | 15 | 2026-12-02 | figure-or-deck | Professor-feedback figure jobs (waveforms, GIFs, timing) | results/prof_figs_20261113 | sessions/2026-11-13_claude_public_sweep.md:167 |
| `pipelines/explain/sim_review_20260923` | dir | 26K | 11 | 2026-12-02 | explainer-analysis | Sep-23 simulation review browser/playback/render scripts (no kept results) | - | sessions/2026-09-24_scratch_Q_phase_execution.md |
| `pipelines/explain/viz_20261120` | dir | 70K | 12 | 2026-12-02 | explainer-analysis | viz1-6 explainer figure jobs | results/viz_20261120 | sessions/2026-11-20_claude_meeting_prep.md:50 |
| `pipelines/explain/wmove_20261120` | dir | 6.5K | 2 | 2026-12-02 | explainer-analysis | Weight-move job | results/wmove_20261120 | sessions/2026-11-20_claude_meeting_prep.md:45 |
| `pipelines/final` | dir | 808K | 91 | 2026-12-02 | final-model | Jobs producing the final DenCell models on every recording | results/{best_20261123,alldata_20261111,dend880_20261102,v1rates_20261028} | README.md:35 |
| `pipelines/final/alldata_20261111` | dir | 45K | 24 | 2026-11-13 | final-model | ds.sh dataset table, fp_any.py, train.sbatch (+.bak), ablation submitter | results/alldata_20261111; models/sf_all_* | sessions/2026-11-11_claude_nmf_summary.md:52 |
| `pipelines/final/best_20261123` | dir | 21K | 6 | 2026-12-02 | final-model | Final recipe job: ds_best.sh, cofire_any.py, flash_any.py, train.sbatch | results/best_20261123; models/sf_best_* | README.md:52; sessions/2026-11-23_claude_best_alldata.md:12 |
| `pipelines/final/dend880_20261102` | dir | 21K | 8 | 2026-11-02 | final-model | 880 Hz dendrite footprints, train, eval, dashboard | results/dend880_20261102; models/sf_v1_880_d880_* | STATE.md:26 |
| `pipelines/final/v1rates_20261028` | dir | 721K | 53 | 2026-10-29 | final-model | V1 frame-rate series per-recording training, fixes, dashboards, score/ | results/v1rates_20261028; models/sf_v1_*Hz_* | docs/EXPERIMENTS_ARCHIVE.md:900 |
| `pipelines/logs` | dir | 674M | 2874 | 2026-12-02 | cache-junk | 2,874 Slurm .out/.err logs from all eras (1,121 job-name prefixes; biggest vd_raw3recon 164, vd_adash_mc 160) | pipelines/* | PATHS.md (jobs/logs); ls |
| `pipelines/masks` | dir | 14M | 81 | 2026-12-02 | footprints-masks | Mask/footprint jobs (Cellpose auto-ROI, NMF footprints, co-fire) | results/{footprints_20261030,ep2recipe_20260925,next_20261116} | README.md:23 |
| `pipelines/masks/auto_roi_train_20260925` | dir | 143K | 21 | 2026-10-11 | footprints-masks | Scratch R with automatic Cellpose ROI losses (EXPERIMENT.md) | (results deleted) | docs/EXPERIMENTS_ARCHIVE.md:633; sessions/2026-09-25_autorois_scratch_training.md |
| `pipelines/masks/ep2recipe_20260925` | dir | 32K | 9 | 2026-09-25 | footprints-masks | auto_masks.py + ep2 recipe train/infer/render | results/ep2recipe_20260925; models/sf_pr_* | README.md:35 |
| `pipelines/masks/footprints_20261030` | dir | 14M | 30 | 2026-10-30 | footprints-masks | nmf_footprints.py, cell filter, dendrite, mask-free pipelines | results/footprints_20261030 | docs/EXPERIMENTS_ARCHIVE.md:1053 |
| `pipelines/masks/fp880more_20261103` | dir | 28K | 10 | 2026-11-03 | footprints-masks | More 880 Hz mask-free footprints (K60/edge/c1.1) | (results deleted) | docs/EXPERIMENTS_ARCHIVE.md:1219 |
| `pipelines/masks/next_20261116` | dir | 37K | 11 | 2026-12-02 | footprints-masks | cofire.py, iterate, CNN figs, leak/timing/extra scoring | results/next_20261116 | sessions/2026-11-13_claude_public_sweep.md:223 |

## recon

2.9 GB. Reconstruction code: own scripts, recon/jobs, lab repos (1.4 GB) and the voltage-imaging-recon repo (1.5 GB, 10,594 files, mostly its .venv).

| path | type | size | files | modified | category | description | pairs | source |
|---|---|---|---|---|---|---|---|---|
| `recon` | dir | 2.9G | 10764 | 2026-12-02 | code-recon | Raw line-scan -> image reconstruction code (adaptive/kriging), recon jobs, voltage-imaging-recon repo, lab repos | data/raw_runs/reconstructions* | README.md:20 |
| `recon/jobs` | dir | 15K | 5 | 2026-12-02 | code-recon | Recon + recon-kernel training jobs (adaptive_sharp, sf/vit recon train) | data/raw_runs/reconstructions* | PATHS.md (jobs/recon_*) |
| `recon/krig_backend.py` | file | 19K | 1 | 2026-12-02 | code-recon | Kriging recon engine | legacy/kriging_app | recon/krig_backend.py:1 |
| `recon/lab` | dir | 1.4G | 161 | 2026-12-02 | third-party | Lab repos: eo-accelerated-2p (2026-10-29), lab_repo_main, shohamlab_visstim | pipelines/dashboards/lab_pipeline.py | PATHS.md (external/*) |
| `recon/preprocess_recon.py` | file | 6.7K | 1 | 2026-10-11 | code-recon | Temporal cleanup of recon stacks (notch, high-pass) | - | recon/preprocess_recon.py:1 |
| `recon/recon_kernels.py` | file | 8.5K | 1 | 2026-12-02 | code-recon | Recon raw data with different gridding kernels | figures/make_recon_kernels_movie.py | recon/recon_kernels.py:1 |
| `recon/splat_params.json` | file | 503 | 1 | 2026-07-10 | code-recon | Splat recon parameters | - | PATHS.md |
| `recon/voltage-imaging-recon` | dir | 1.5G | 10594 | 2026-10-11 | code-recon | Recon git repo (methods, tuner GUI) with its own .venv, sample tifs as symlinks, nested Voltage_Denoising/kriging_app | recon/lab | recon/voltage-imaging-recon/README.md:1 |

## results

301 GB. One folder per experiment output (ablate_20261101 = 107 GB, v1rates = 57 GB, alldata = 44 GB, deepvid_edfig1 = 28 GB), dashboards/ (3.2 GB), plus a few loose JSON files from Jul-Aug.

| path | type | size | files | modified | category | description | pairs | source |
|---|---|---|---|---|---|---|---|---|
| `results` | dir | 301G | 4755 | 2026-12-02 | pi-analysis | Outputs per experiment, dashboards/, figures/, baselines_denoise/ (was key_results/experiments) | pipelines/* | README.md:26 |
| `results/ablate_20261101` | dir | 107G | 415 | 2026-11-13 | ablation | Tiny-pipeline Run12 ablations: ROI count, causal/past-only, patch 8, hand vs NMF/co-fire, gen/gen2 mask generalisation, U-Net, flash halo; runs/<name>/oneruler.json. ACTIVE (jobs running): runs/k_* to be written by kernel jobs | pipelines/ablations/ablate_20261101; models/sf_run12_abl_*_20261101 (96); models/sf_run12_smallT_tiny_* | sessions/2026-11-01_claude_ablations.md:1; README.md:36; sessions/2026-12-02_claude_pi_answers.md:27 |
| `results/alldata_20261111` | dir | 44G | 106 | 2026-11-12 | final-model | Current recipe (spike-band NMF footprints) on all lab data + Run12 ablations (nocell/er0/blob/rep2); summary.md, dash CSVs | pipelines/final/alldata_20261111; models/sf_all_cur_*_20261111, sf_all_hand_* | results/alldata_20261111/summary.md:1; sessions/2026-11-11_claude_nmf_summary.md:52 |
| `results/auto_roi_20260925` | dir | 4.8M | 12 | 2026-09-25 | footprints-masks | Cellpose cyto3 automatic Run12 ROI masks (raw-mean 26 regions, bg-corrected 18) + overlay | legacy/jobs/auto_roi_20260925; pipelines/masks/ep2recipe_20260925 | notes/memory/MEMORY.md (Sep25 AUTO SEGMENTATION READY); sessions/2026-09-25_autoseg_flip_execution.md |
| `results/baseline_closure_20260910` | dir | 114M | 101 | 2026-09-10 | baseline-run | Sep-10 baseline closure runs: support_stock, deepvid, cellmincer | legacy/jobs/continue_baseline_closure_20260910.sbatch | STATE.md:866 |
| `results/baselines_denoise` | dir | 18G | 151 | 2026-12-02 | baseline-run | CellMincer run12 pool10 ref80k + stock SUPPORT bs3/bs5 500-epoch runs (Sep-10 meeting) used in later comparisons | pipelines/explain/meeting_20260910; baselines/ | PATHS.md (denoise/results_support_*, cellmincer_*); sessions/2026-11-13_claude_public_sweep.md:160 |
| `results/best_20261123` | dir | 54M | 55 | 2026-11-23 | final-model | Best DenCell (co-firing NMF footprints) full training on all 8 lab datasets: fp/<DS>/cofire, runs/best_<DS>/oneruler_ep*.json | pipelines/final/best_20261123; models/sf_best_*_20261123 | sessions/2026-11-23_claude_best_alldata.md:12 |
| `results/caiman_20261113` | dir | 2.6G | 445 | 2026-11-13 | baseline-run | CaImAn VolPy + CNMF-E cell finding on Run12, raw vs denoised (RESULTS.md) | pipelines/baselines/caiman_20261113; data/caiman_data | results/caiman_20261113/RESULTS.md:1 |
| `results/caiman_20261117` | dir | 2.7G | 654 | 2026-11-17 | baseline-run | Our spike-band NMF vs CaImAn CNMF/CNMF-E/VolPy, step by step (RESULTS.md, compare.html) | pipelines/baselines/caiman_20261117 | results/caiman_20261117/RESULTS.md:1 |
| `results/cellmincer_run12` | dir | 2.8G | 15 | 2026-09-03 | baseline-run | CellMincer on Run12: pool10, rerun, radius2, ref80k runs + RUN_STATUS.md | results/baselines_denoise/cellmincer_run12_pool10_ref80k; baselines/CellMincer | results/cellmincer_run12/RUN_STATUS.md:1 |
| `results/closure_20260911` | dir | 4.9G | 341 | 2026-09-11 | baseline-run | Sep-11 baseline closure vs candidates (cellmincer16, deepvid, spatial_s0/s1, support_repair); 32 broken preproc_* symlinks | legacy/jobs/closure_20260911 | results/closure_20260911/REPORT.md:1; docs/EXPERIMENTS_ARCHIVE.md:218 |
| `results/cnn_learn_20261113` | dir | 15M | 4 | 2026-11-13 | explainer-analysis | How the CNN learns (checkpoint A2->B, channel maps, per-term gradients): cnn_learn.pkl + 2 lock files | legacy/jobs/cnn_learn_20261113 | sessions/2026-11-13_claude_public_sweep.md:165 |
| `results/dashboards` | dir | 3.2G | 12 | 2026-12-02 | dashboard | 12 kept single-file HTML dashboards (raw vs denoised players, 150-590 MB each) | pipelines/dashboards | README.md:37; sessions/2026-12-02_claude_cleanup_restructure.md:8 |
| `results/dashboards/run11_00017_alldata20261111_lite_SINGLEFILE.html` | file | 190M | 1 | 2026-11-12 | dashboard | Single-file HTML dashboard (raw vs denoised player): run11_00017_alldata20261111_lite_SINGLEFILE.html | - | README.md:37; PATHS.md (figs/dashboard) |
| `results/dashboards/run12_00017_cmp20261113_causalmerged_lite_SINGLEFILE.html` | file | 186M | 1 | 2026-11-13 | dashboard | Single-file HTML dashboard (raw vs denoised player): run12_00017_cmp20261113_causalmerged_lite_SINGLEFILE.html | - | README.md:37; PATHS.md (figs/dashboard) |
| `results/dashboards/run12_00017_cmp20261113_handvsnmf_lite_SINGLEFILE.html` | file | 185M | 1 | 2026-11-13 | dashboard | Single-file HTML dashboard (raw vs denoised player): run12_00017_cmp20261113_handvsnmf_lite_SINGLEFILE.html | - | README.md:37; PATHS.md (figs/dashboard) |
| `results/dashboards/run12_00017_cmp20261113_roicount_lite_SINGLEFILE.html` | file | 234M | 1 | 2026-11-13 | dashboard | Single-file HTML dashboard (raw vs denoised player): run12_00017_cmp20261113_roicount_lite_SINGLEFILE.html | - | README.md:37; PATHS.md (figs/dashboard) |
| `results/dashboards/run12_00017_cmp20261117_baselines_lite_SINGLEFILE.html` | file | 522M | 1 | 2026-11-17 | dashboard | Single-file HTML dashboard (raw vs denoised player): run12_00017_cmp20261117_baselines_lite_SINGLEFILE.html | - | README.md:37; PATHS.md (figs/dashboard) |
| `results/dashboards/run12_00017_cmp20261117_baselines_unet_lite_SINGLEFILE.html` | file | 567M | 1 | 2026-11-17 | dashboard | Single-file HTML dashboard (raw vs denoised player): run12_00017_cmp20261117_baselines_unet_lite_SINGLEFILE.html | - | README.md:37; PATHS.md (figs/dashboard) |
| `results/dashboards/run14_00017_alldata20261111_lite_SINGLEFILE.html` | file | 147M | 1 | 2026-11-12 | dashboard | Single-file HTML dashboard (raw vs denoised player): run14_00017_alldata20261111_lite_SINGLEFILE.html | - | README.md:37; PATHS.md (figs/dashboard) |
| `results/dashboards/run16_00017_alldata20261111_lite_SINGLEFILE.html` | file | 216M | 1 | 2026-11-12 | dashboard | Single-file HTML dashboard (raw vs denoised player): run16_00017_alldata20261111_lite_SINGLEFILE.html | - | README.md:37; PATHS.md (figs/dashboard) |
| `results/dashboards/v1_330_00006_alldata20261113_f1485-4785_lite_SINGLEFILE.html` | file | 312M | 1 | 2026-11-13 | dashboard | Single-file HTML dashboard (raw vs denoised player): v1_330_00006_alldata20261113_f1485-4785_lite_SINGLEFILE.html | - | README.md:37; PATHS.md (figs/dashboard) |
| `results/dashboards/v1_440_00001_alldata20261113_f2200-6600_lite_SINGLEFILE.html` | file | 224M | 1 | 2026-11-13 | dashboard | Single-file HTML dashboard (raw vs denoised player): v1_440_00001_alldata20261113_f2200-6600_lite_SINGLEFILE.html | - | README.md:37; PATHS.md (figs/dashboard) |
| `results/dashboards/v1_608_00002_alldata20261113_f10944-17024_lite_SINGLEFILE.html` | file | 205M | 1 | 2026-11-13 | dashboard | Single-file HTML dashboard (raw vs denoised player): v1_608_00002_alldata20261113_f10944-17024_lite_SINGLEFILE.html | - | README.md:37; PATHS.md (figs/dashboard) |
| `results/dashboards/v1_880_00003_dend880_20261113_10s_f13156-21956_lite_SINGLEFILE.html` | file | 253M | 1 | 2026-11-13 | dashboard | Single-file HTML dashboard (raw vs denoised player): v1_880_00003_dend880_20261113_10s_f13156-21956_lite_SINGLEFILE.html | - | README.md:37; PATHS.md (figs/dashboard) |
| `results/deepvid_edfig1_20261014` | dir | 28G | 1177 | 2026-11-12 | baseline-run | DeepVID ED Fig 1 patch-clamp benchmark: our model vs DeepVID/CellMincer on public data with ephys | pipelines/baselines/deepvid_edfig1_20261014; models/sf_dvid*_*; data/public_voltage_20260923/DeepVID | sessions/2026-10-14_claude_film_deepdive.md; sessions/2026-10-15_claude_score_v2_edfig1.md |
| `results/deepvid_run12` | dir | 4.8M | 1 | 2026-10-11 | baseline-run | Single DeepVID checkpoint trained on Run12 (original buggy port arm) | results/deepvid_run12_fixed; results/deepvid_run12_faithful | notes/memory/deepvid-port-had-three-bugs.md:3; legacy/MOVED.tsv:283 |
| `results/deepvid_run12_faithful` | dir | 4.8M | 1 | 2026-10-11 | baseline-run | Single DeepVID checkpoint, 'faithful' arm of the Sep-03 port audit | results/deepvid_run12 | notes/memory/deepvid-port-had-three-bugs.md:51 |
| `results/deepvid_run12_fixed` | dir | 4.8M | 1 | 2026-10-11 | baseline-run | Single DeepVID checkpoint, 'fixed' arm of the Sep-03 port audit | results/deepvid_run12 | notes/memory/deepvid-port-had-three-bugs.md:46 |
| `results/deepvidv2_reference_20260909` | dir | 96K | 13 | 2026-09-09 | baseline-run | DeepVID v2 reference run, STARTED only, never completed (16 symlinks) | legacy/jobs/deepvidv2_reference_20260909.sbatch; baselines/DeepVIDv2 | STATE.md:598 |
| `results/deepvidv2_reference_20260910` | dir | 18M | 24 | 2026-10-11 | baseline-run | DeepVID v2 reference rerun: inference complete but unvalidated | legacy/jobs/deepvidv2_reference_20260910.sbatch | STATE.md:663; marker files |
| `results/dend880_20261102` | dir | 6.4G | 15 | 2026-11-02 | final-model | 880 Hz dendrite-footprint runs (dend z4, merged) + eval880.json | pipelines/final/dend880_20261102; models/sf_v1_880_d880_*_20261102 | STATE.md:26; docs/EXPERIMENTS_ARCHIVE.md:1146 |
| `results/detector_agreement_run11.json` | file | 1.8K | 1 | 2026-08-19 | pi-analysis | UNKNOWN - Aug-19 JSON of event-detector agreement on run11 (likely the near-chance detector audit) | - | file name; notes/memory/event-detectors-are-near-chance.md (not verified) |
| `results/detector_agreement_run11_one.json` | file | 420 | 1 | 2026-08-19 | pi-analysis | UNKNOWN - smaller companion of detector_agreement_run11.json | results/detector_agreement_run11.json | file name |
| `results/embed_20261120` | dir | 165M | 13 | 2026-11-20 | explainer-analysis | Embedding/probe analysis of hand19_rep4 vs nmf_cofire_rep4 (probes, t-SNE) | pipelines/explain/embed_20261120 | sessions/2026-11-20_claude_meeting_prep.md:11 |
| `results/ep2recipe_20260925` | dir | 12G | 266 | 2026-10-11 | footprints-masks | ep2 recipe with Cellpose (auto) masks per recording: denoised tifs, auto_masks, pages | pipelines/masks/ep2recipe_20260925; models/sf_pr_run*, sf_run12_lg_pen05_autobg, sf_run12_lg_pen05_acq17auto | README.md:35; sessions/2026-09-25_claude_cleanup.md |
| `results/explain_20261113` | dir | 657M | 20 | 2026-11-13 | explainer-analysis | Explain job: T/C split, IG per fusion channel, attention (E1-E5 figs, npz, probes) | legacy/jobs/explain_20261113 | sessions/2026-11-13_claude_public_sweep.md:148; sessions/2026-11-13_claude_public_sweep.md:163 |
| `results/figures` | dir | 0 | 0 | 2026-12-02 | figure-or-deck | EMPTY - placeholder for figs/<other> outputs (README says figures go here) | - | PATHS.md (figs/<other>) |
| `results/flash_20261123` | dir | 0 | 0 | 2026-11-23 | ablation | EMPTY - flash/halo scoring never produced output (runs died at quota) | pipelines/ablations/flash_20261123 | docs/EXPERIMENTS_ARCHIVE.md:36; sessions/2026-11-23_claude_best_alldata.md:9 |
| `results/footprints_20261030` | dir | 227M | 175 | 2026-10-30 | footprints-masks | Spike-band NMF footprint sets per recording (K30/K40/K60, dendrite z3/z4, dff) | pipelines/masks/footprints_20261030; models/sf_run1*_maskfree_tiny_A_20261030 | docs/EXPERIMENTS_ARCHIVE.md:1053; STATE.md |
| `results/learn_20261120` | dir | 1.6M | 10 | 2026-11-20 | explainer-analysis | 'Is the transformer averaging 8 frames?' attention/kernel figures | pipelines/explain/learn_20261120 | sessions/2026-11-20_claude_meeting_prep.md:37 |
| `results/manual_reference_event_scores.json` | file | 14K | 1 | 2026-07-26 | code-eval | Scores for the four user-confirmed ROI7 events (Jul-26) | eval/score_manual_reference_events.py | eval/score_manual_reference_events.py:1 |
| `results/manual_reference_events.json` | file | 2.8K | 1 | 2026-07-26 | code-eval | The four user-confirmed run12 ROI7 reference events | eval/score_manual_reference_events.py | eval/score_manual_reference_events.py:1 |
| `results/maskstats_20261120` | dir | 3.5M | 5 | 2026-11-20 | ablation | Bootstrap/permutation stats of gen2 mask-generalisation runs | pipelines/ablations/maskstats_20261120; models/sf_run12_abl_gen*_ | sessions/2026-11-20_claude_meeting_prep.md:8 |
| `results/meeting_20261113` | dir | 20M | 18 | 2026-11-13 | figure-or-deck | DenCell_20261113.pptx meeting deck + figs + nmf_h_evolve.npz | legacy/jobs/meeting_dash_20261113 | sessions/2026-11-13_claude_public_sweep.md:126 |
| `results/motion_diagnosis` | dir | 2.1M | 71 | 2026-12-02 | pi-analysis | Jul-26 motion/alignment diagnosis: STATUS.md + its own scripts/sbatch/logs (code inside a results folder) | - | results/motion_diagnosis/STATUS.md:1; docs/EXPERIMENTS_ARCHIVE.md:82 |
| `results/n2n_evaluation_protocol.json` | file | 2.2K | 1 | 2026-07-26 | docs-ledger | UNKNOWN - Jul-26 JSON describing an N2N evaluation protocol | - | file name |
| `results/next_20261116` | dir | 41M | 39 | 2026-11-16 | footprints-masks | Co-firing footprints, iterate-on-denoised, CNN figs, dendrite steps (Nov-16 'get everything done') | pipelines/masks/next_20261116; models/sf_run12_abl_nmf_cofire_*, hand_past_rep4_* | sessions/2026-11-13_claude_public_sweep.md:223 |
| `results/nmf_d1` | dir | 22M | 24 | 2026-08-10 | legacy | Aug D1 footprint-supervised temporal demixing (closed negative) incl. code | docs/NMF_CLOSURE.md | results/nmf_d1/RESULTS.md:1 |
| `results/nmf_d2` | dir | 55M | 24 | 2026-08-10 | legacy | Aug D2 localized semi-NMF (closed negative) incl. code | docs/NMF_CLOSURE.md | results/nmf_d2/RESULTS.md:1 |
| `results/nmf_math_20261111` | dir | 11M | 27 | 2026-11-11 | explainer-analysis | NMF number-by-number film data (W, H, maps per iteration) | legacy/jobs/nmf_math_20261111 | sessions/2026-11-11_claude_nmf_summary.md:39 |
| `results/nmf_video_20261111` | dir | 5.7M | 19 | 2026-11-11 | explainer-analysis | NMF walkthrough film assets (sheets, footprints) | legacy/jobs/nmf_video_20261111 | sessions/2026-11-11_claude_nmf_summary.md:30 |
| `results/noroi_20261023` | dir | 25K | 2 | 2026-12-02 | ablation | Near-empty: oneruler_00017.json + eval_windows.json + empty lock dirs (stage B without ROI losses) | legacy/jobs/noroi_20261023 | docs/EXPERIMENTS_ARCHIVE.md:812 |
| `results/one_ruler` | dir | 6.5K | 2 | 2026-08-20 | code-eval | Aug-20 one-ruler scores for run11/run12 acq 17 | eval/score_one_ruler.py | notes/memory/one-ruler-scorer.md:3 |
| `results/one_ruler_scoring.log` | file | 2.8K | 1 | 2026-08-20 | cache-junk | Log of the Aug-20 one-ruler scoring | results/one_ruler | file name |
| `results/pi_20261202` | dir | 4.1M | 22 | 2026-12-02 | pi-analysis | Answers to PI's 4 questions: branch mismatch, layer-1 filters, prediction-error defs. ACTIVE (jobs running) | pipelines/explain/pi_20261202 | sessions/2026-12-02_claude_pi_answers.md:10 |
| `results/prof_figs_20261113` | dir | 19M | 59 | 2026-12-02 | figure-or-deck | Professor-feedback figures: ROI7/15 waveforms, in-domain frames, masks generalise, GIFs (+ a stray screenshot) | pipelines/explain/prof_figs_20261113 | sessions/2026-11-13_claude_public_sweep.md:167 |
| `results/rim_20261025` | dir | 0 | 0 | 2026-12-02 | ablation | EMPTY - four empty folders X1-X4 (rim/mask-free shape runs; data deleted) | legacy/jobs/rim_20261025 | docs/EXPERIMENTS_ARCHIVE.md:874 |
| `results/roicount_20261101` | dir | 4.9M | 6 | 2026-11-01 | ablation | ROI-count in/out-of-domain plan + per-ROI event counts + curves | pipelines/ablations/roicount_20261101; models/sf_run12_abl_rc_* | STATE.md:34 |
| `results/run1416_qualify` | dir | 9.5M | 101 | 2026-12-02 | pi-analysis | Aug-20 run14/run16 qualification: lab pipeline port, offsets, census JSONs, many ad-hoc scripts | docs/reports/RUN14_RUN16_QUALIFICATION_20260820.md | STATE.md:1230; docs/reports/RUN14_RUN16_QUALIFICATION_20260820.md:1 |
| `results/saliency_budget_run11_00017.json` | file | 521 | 1 | 2026-08-19 | pi-analysis | UNKNOWN - Aug-19 saliency budget numbers for run11 acq 17 | eval/probe_saliency_calibration.py | file name |
| `results/saliency_calibration_run12_00017.json` | file | 2.9K | 1 | 2026-08-20 | pi-analysis | Output of saliency calibration probe on run12 acq 17 | eval/probe_saliency_calibration.py | eval/probe_saliency_calibration.py:1 |
| `results/support_cmp_20261113` | dir | 4.2G | 13 | 2026-11-16 | baseline-run | SUPPORT/DeepVID/CellMincer vs DenCell on one ruler (Run12 acq 17), baselines_graph.png | pipelines/baselines/support_cmp_20261113 | sessions/2026-11-13_claude_public_sweep.md:160; sessions/2026-11-13_claude_public_sweep.md:164 |
| `results/support_retrain_20261113` | dir | 9.7G | 162 | 2026-11-14 | baseline-run | Proper SUPPORT retrain on DenCell input (bs3/5/7, 200 ep) + RESULTS.md | pipelines/baselines/support_retrain_20261113 | results/support_retrain_20261113/RESULTS.md:1 |
| `results/twobranch_v2` | dir | 465M | 1 | 2026-12-02 | legacy | Aug two-branch lever runs: 61 empty dirs + one 487 MB model_selected.pth (twobranch_v3_bs4) | models/sf_run12_twobranch_v3_bs4 | docs/EXPERIMENTS_ARCHIVE.md:128 |
| `results/unet_20261117` | dir | 235K | 5 | 2026-11-17 | ablation | Transformer vs U-Net temporal branch comparison | pipelines/ablations/unet_20261117; models/sf_run12_unet_k*_A_20261117, sf_run12_abl_unet_* | sessions/2026-11-13_claude_public_sweep.md:267 |
| `results/v1rates_20261028` | dir | 57G | 29 | 2026-10-29 | final-model | V1 330/440/608/880 Hz stage A/B denoised movies + fixes | pipelines/final/v1rates_20261028; models/sf_v1_*Hz_*_blindA | docs/EXPERIMENTS_ARCHIVE.md:900; sessions/2026-10-28_claude_v1rates.md |
| `results/viz_20261120` | dir | 9.4M | 88 | 2026-11-20 | explainer-analysis | Visual explainer figures (attention, CNN filters, decoder, film assets) | pipelines/explain/viz_20261120 | sessions/2026-11-20_claude_meeting_prep.md:50 |
| `results/wmove_20261120` | dir | 228K | 3 | 2026-11-20 | explainer-analysis | Weight-move per layer + parameter shapes | pipelines/explain/wmove_20261120 | sessions/2026-11-20_claude_meeting_prep.md:45 |

## sim

55 KB. Synthetic voltage movie simulator and full-reference scorer (Aug 2026).

| path | type | size | files | modified | category | description | pairs | source |
|---|---|---|---|---|---|---|---|---|
| `sim` | dir | 55K | 6 | 2026-10-11 | code-eval | Synthetic voltage-imaging movie generator with ground truth + full-reference scorer | - | README.md:24; sim/simulate_voltage.py:1 |
| `sim/compare_stats.py` | file | 1.8K | 1 | 2026-08-20 | code-eval | Compare simulated vs real statistics | sim/measure_real_stats.py | sim/compare_stats.py:1 |
| `sim/make_baselines.py` | file | 2.4K | 1 | 2026-08-20 | code-eval | Classical + degenerate baselines on sim movie | sim/simulate_voltage.py | sim/make_baselines.py:1 |
| `sim/measure_real_stats.py` | file | 8.4K | 1 | 2026-12-02 | code-eval | Measure real-data stats for the simulator | sim/real_stats_run12_00017.json | sim/measure_real_stats.py:1 |
| `sim/real_stats_run12_00017.json` | file | 6.5K | 1 | 2026-08-20 | code-eval | Measured run12 acq17 statistics | sim/measure_real_stats.py | sim/measure_real_stats.py:1 |
| `sim/score_sim.py` | file | 16K | 1 | 2026-10-11 | code-eval | Full-reference scoring on simulated data | sim/simulate_voltage.py | sim/score_sim.py:1 |
| `sim/simulate_voltage.py` | file | 20K | 1 | 2026-10-11 | code-eval | Synthetic voltage movie with ground truth | sim/score_sim.py | sim/simulate_voltage.py:1 |

## Problems seen

Checked with `find -xtype l`, `find -type d -empty`, name patterns (`*.bak*`, `*.lock`, `__pycache__`, `mplconfig`, `*Copy*`) and file sizes, over the whole project except models/. Nothing was changed.

### Broken symlinks (46)
- `baselines/data/{aligned_to_session,splatted}/acq_000{11,16,21}.tif` (6): point to `/scratch/sd5963/voltage_denoising_2026/data/...` (another user's old data, gone). The folder has no real files.
- `results/closure_20260911/cellmincer16/preproc_*` and `cellmincer16_r2/preproc_*` (22): CellMincer preprocessing links whose targets were deleted.
- `legacy/key_results/dn_new/fov*/*/new_000*_kriging.tif` (10) and `legacy/jobs/film_20261016/**/film_assets` (8).
- Not broken but points outside the project: `notes/memory/archive/dot-memory-home-link` -> `/home/vsp7230/.claude/projects/.../memory` (makes `.memory` counts include home files).

### Empty or near-empty folders
- Empty: `results/figures`, `results/flash_20261123` (flash scoring died at quota), `results/rim_20261025` (only empty X1-X4), 114 empty directories overall (61 inside `results/twobranch_v2`, 6 in `results/noroi_20261023`, 5 in `results/baseline_closure_20260910`, 5 in `recon/lab`, 3 each in `baselines/CellMincer`, `baselines/DeepVIDv2`, `results/caiman_20261117`).
- Near-empty: `results/twobranch_v2` (465 MB = one `twobranch_v3_bs4/model_selected.pth` among 61 empty dirs; the matching model folder is `models/sf_run12_twobranch_v3_bs4`), `results/noroi_20261023` (2 JSONs + empty lock dirs), `results/deepvid_run12`, `_fixed`, `_faithful` (one 5 MB checkpoint each), `results/one_ruler` (2 JSONs), `docs/reports/FINAL_MODEL` (README only), `docs/share_20261202` (1 file), `docs/artifacts_export_20261202/2026-10-06_why-epoch2-fails-on-optosynth` (1 file; INDEX says not exported), `data/training_inputs/fast_data` (0 real files), `baselines/data` (only broken links), `.claude` (1 settings file).
- `data/training_inputs/*` show 0 files because 7 of 9 are folders of absolute symlinks into `data/raw_runs/` (mostly `reconstructions_yfloor065_validation`). Moving `data/raw_runs` breaks all of them.

### Junk (caches, locks, backups)
- 322 `*.lock` files (103 in `results/ablate_20261101`, 50 in `pipelines/baselines`, 43 in `data/public_voltage_20260923`, 28 in `results/footprints_20261030`, 22 in `results/alldata_20261111`, ...) plus `noroi_20261023/*/locks/claim` dirs.
- 27 `*.bak*` files: `dencell/{infer,laine,model_v3,train}.py.bak_20261202` (today's kernel-change backups; keep until the kernel jobs finish), `pipelines/ablations/ablate_20261101/tiny_pipe.sbatch.bak_{20261104,1113,1117,1202}`, `pipelines/final/alldata_20261111/train.sbatch.bak_20261113`, `pipelines/final/v1rates_20261028/score/build_dashboard.py.bak_20261029`, 14 in `legacy/support_transformer`.
- `__pycache__` in `dencell/`, `pipelines/ablations/kernel_20261202/`, `pipelines/explain/pi_20261202/`; `mplconfig/` caches inside 5 result folders; `.mplconfig_lb` at root; `.cache` (1.2 GB: Cellpose install + weights, Playwright browsers).
- `pipelines/logs`: 674 MB, 2,874 Slurm logs from all eras in one flat folder (1,121 job-name prefixes), most for experiments that no longer exist.
- `baselines/build_env.log`, `baselines/watch_jobs.sh` (hard-coded May job IDs), `results/one_ruler_scoring.log`.

### Duplicates
- `docs/papers/s41592-024-02400-9.pdf`, `(1)`, `(2)`: three same-size 47.7 MB copies; `s41592-023-02005-8.pdf`, `(2)`, `(3)`: three same-size 11 MB copies (~118 MB redundant). Same sizes only, bytes not compared.
- `docs/decks/Voltage_Denoising_methods_v2-Copy1.pptx` next to `..._v2.pptx`; `docs/decks/Run12_Denoising_Story_20260818.pptx` = same size as `docs/reports/presentation_20260818/Run12_Denoising_Story_20260818.pptx`.
- Same file names, different content: `baselines/train_generic.sbatch` vs `pipelines/baselines/train_generic.sbatch`; `recon/krig_backend.py` vs `legacy/kriging_app/krig_backend.py`; `legacy/kriging_gui.py` vs `legacy/kriging_app/kriging_gui.py`; `recon/voltage-imaging-recon/Voltage_Denoising/kriging_app` (a nested folder named like the project).
- `dencell/train.py`, `train_dff.py`, `train_patchtrace.py` are three 63-74 KB forks with the same docstring.
- Three overlapping baseline-closure folders: `results/baseline_closure_20260910`, `results/closure_20260911`, `results/baselines_denoise` (Sep-10 SUPPORT/CellMincer runs).

### Files in the wrong place
- Code inside results/: `results/motion_diagnosis` (scripts, sbatch, logs, mplconfig), `results/run1416_qualify` (48 ad-hoc .py scripts), `results/nmf_d1` and `nmf_d2` (`.py` files), `results/ep2recipe_20260925/score_doublets.py`.
- Media and big outputs inside pipelines/ and docs/: `pipelines/baselines/deepvid_edfig1_20261014` (423 MB), `docs/reports/audit_optosynth_20261014` (106 MB incl. `pred/`), `docs/reports/architecture` (48 MB, 435 files), `docs/reports/timesformer` (40 MB of mp4s).
- Loose files: `Screenshot 2026-12-02 at 7.39.10 PM.png` at the project root; `results/prof_figs_20261113/Screenshot 2026-11-16 at 10.30.26 PM.png`; 7 docs/diagrams `Screenshot 2026-10-16 ...png`; 8 loose JSON/log files directly under `results/` (detector_agreement, manual_reference_events, n2n_evaluation_protocol, saliency_*, one_ruler_scoring.log).
- `baselines/vit` is an early in-house MAE-ST ViT denoiser, not a rival baseline. `recon/voltage-imaging-recon` carries its own `.venv` (most of its 10,594 files).
- Result folders whose job code is in `legacy/jobs/` rather than `pipelines/`: `cnn_learn_20261113`, `explain_20261113`, `meeting_20261113` (job `meeting_dash_20261113`), `nmf_math_20261111`, `nmf_video_20261111`, `noroi_20261023`, `rim_20261025`, `closure_20260911`, `deepvidv2_reference_*`, `auto_roi_20260925`.
- Pipelines with no kept results (outputs deleted 2026-12-02, see EXPERIMENTS_ARCHIVE): `ablations/coverage_20260917`, `ablations/whole_20261029`, `explain/multifov_20260917`, `explain/sim_review_20260923`, `masks/auto_roi_train_20260925`, `masks/fp880more_20261103`.

### Opaque or misleading names
- `results/next_20261116` (co-firing footprints + iterate + CNN figures), `results/explain_20261113` (in results/ but its group is pipelines/explain), `results/twobranch_v2` (holds a v3 model), `data/training_inputs/data_run12` (older adaptive_sharp input, not the current Run12 input), `results/deepvid_run12` vs `_fixed` vs `_faithful`, `results/meeting_20261113` vs `pipelines/explain/meeting_20260910` (different meetings), `docs/reports/compass_artifact_wf-6461...md`, DOI-named PDFs in `docs/papers` (`045007_1 (2).pdf`, `056009_1.pdf`, `978-3-032-37255-0.pdf`, ...).
- Could not identify from any note: root `Screenshot 2026-12-02 ...png`; `results/detector_agreement_run11*.json`, `results/n2n_evaluation_protocol.json`, `results/saliency_budget_run11_00017.json` (only their file names describe them).

### Live-job paths (do not move yet)
Kernel-ablation jobs 25475844-46 are PENDING. They read `dencell/` and `pipelines/ablations/ablate_20261101/tiny_pipe.sbatch` + `kernel_20261202/` and the Run12 input `data/training_inputs/data_run12_yfloor_sessionaligned_reflectpad16` (-> `data/raw_runs/reconstructions_yfloor065_validation/run12`). They will write `results/ablate_20261101/runs/k_*` and `models/sf_run12_abl_k_*`, which do not exist yet.

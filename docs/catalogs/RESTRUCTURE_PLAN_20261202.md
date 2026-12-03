# Restructure plan (PROPOSAL, nothing moved yet) — 2 Dec 2026

Built from the two catalogs: `docs/PROJECT_CATALOG_20261202.md` (451 entries) and `docs/MODELS_CATALOG_20261202.md`
(210 checkpoint folders).

**The idea.** One experiment = one folder. That folder holds:

- `scripts/`: what was run (from `pipelines/...`)
- `outputs/`: what came out (from `results/...`)
- `README.md`: the question, the recipe, the result, the status, and which checkpoints in `models/` belong to it

Code that is reused across experiments stays in its own top-level folder. Every folder gets a README. `PROJECT_MAP.md`
at the root lists every folder in one line each.

## Target tree (top 3 levels)

```
Voltage_Denoising/
├── README.md            what the project is, how to navigate (rewritten)
├── PROJECT_MAP.md       every folder, one line each (new)
├── PATHS.md             old -> new paths (both restructures of 2 Dec)
├── AGENTS.md  CLAUDE.md  LICENSE
│
├── data/                INPUT DATA (845 GB) — layout unchanged inside
│   ├── raw_runs/            lab recordings run11/12/14/16 (17 acqs each), V1 330-880 Hz, flatfields, recon validations
│   ├── training_inputs/     the adaptive_yfloor movies the model reads (one folder per recording)
│   ├── public/              (was public_voltage_20260923) DeepVID, SUPPORT, CellMincer/Optosynth, FAST
│   ├── reference_events/    (was results/manual_reference_events*.json) the 4 user-confirmed ROI-7 events
│   ├── other_fov/           (was oldfov3, drive_import_20260923) older field of view + 2 extra raw tifs
│   └── caiman_assets/       (was caiman_data) CaImAn model weights for the VolPy/CNMF comparison
│
├── dencell/             THE MODEL: model_v3.py, laine.py, train.py, infer.py, dataset.py (+ older variants)
├── eval/                scorers (score_one_ruler.py = the one ruler)
├── recon/               raw scan -> image (adaptive_yfloor), lab repos
├── baselines/           rival denoisers: third_party/ (SUPPORT, DeepVID, CellMincer clones) + our wrappers
├── sim/                 synthetic movie generator + full-reference scorer
│
├── experiments/         ONE FOLDER PER EXPERIMENT: scripts/ + outputs/ + README.md
│   ├── 1_final_model/
│   ├── 2_pi_questions/
│   ├── 3_ablations/
│   ├── 4_cell_masks/
│   ├── 5_baselines/
│   └── 6_explainers/
│
├── models/              checkpoints, one folder per training run (flat: scripts address them by name) + README.md (catalog)
├── presentations/       decks/, dashboards/ (12 HTML players), diagrams/, artifacts_export/, share_20261202/
├── docs/                ledgers (TRIED_LEDGER, EXPERIMENTS_ARCHIVE, ...), papers/, reports/, catalogs
├── notes/               shared Claude/Codex memory (unchanged)
├── logs/                Slurm logs (was pipelines/logs, 2,874 files)
└── archive/             legacy/ + _archive/ + superseded experiments (read-only, nothing used by kept results)
```

The folders `pipelines/`, `results/` and `figures/` disappear. Hidden tool folders stay hidden: `.git`, `.cache`
(Cellpose install), `.claude`, `.memory`.

## experiments/ — old -> new

| new folder | scripts/ from | outputs/ from |
|---|---|---|
| **1_final_model/** | | |
| 2026-11-23_best_model_all_data | pipelines/final/best_20261123 | results/best_20261123 |
| 2026-11-11_nmf_recipe_all_data | pipelines/final/alldata_20261111 | results/alldata_20261111 |
| 2026-10-28_v1_frame_rates | pipelines/final/v1rates_20261028 | results/v1rates_20261028 |
| 2026-11-02_880hz_dendrites | pipelines/final/dend880_20261102 | results/dend880_20261102 |
| **2_pi_questions/** | | |
| 2026-12-02_branches_filters_prediction_error | pipelines/explain/pi_20261202 | results/pi_20261202 |
| 2026-12-02_kernel_size_3x3_vs_5x5 | pipelines/ablations/kernel_20261202 | runs land in 3_ablations/2026-11-01_tiny_pipeline_ablations/outputs/runs/k_* (README links) |
| **3_ablations/** | | |
| 2026-11-01_tiny_pipeline_ablations (ROI count, causal, patch 8, hand vs NMF, mask generalisation) | pipelines/ablations/ablate_20261101 | results/ablate_20261101 |
| 2026-11-01_roi_count_curves | pipelines/ablations/roicount_20261101 | results/roicount_20261101 |
| 2026-11-20_mask_generalisation_stats | pipelines/ablations/maskstats_20261120 | results/maskstats_20261120 |
| 2026-11-17_unet_vs_transformer | pipelines/ablations/unet_20261117 | results/unet_20261117 |
| 2026-10-23_stage_b_without_cell_terms | (code in archive/legacy/jobs) | results/noroi_20261023 (holds oneruler_00017.json = THE event list 45 scripts read) |
| 2026-10-29_whole_acq17 | pipelines/ablations/whole_20261029 | — |
| 2026-09-17_coverage | pipelines/ablations/coverage_20260917 | — |
| **4_cell_masks/** | | |
| 2026-10-30_nmf_footprints | pipelines/masks/footprints_20261030 | results/footprints_20261030 |
| 2026-11-16_cofiring_footprints | pipelines/masks/next_20261116 | results/next_20261116 |
| 2026-11-03_880hz_more_footprints | pipelines/masks/fp880more_20261103 | — |
| 2026-09-25_cellpose_auto_masks | pipelines/masks/auto_roi_train_20260925 + ep2recipe_20260925 | results/auto_roi_20260925 + results/ep2recipe_20260925 |
| **5_baselines/** | | |
| 2026-11-13_support_retrain | pipelines/baselines/support_retrain_20261113 | results/support_retrain_20261113 |
| 2026-11-13_baselines_vs_dencell_one_ruler | pipelines/baselines/support_cmp_20261113 | results/support_cmp_20261113 |
| 2026-11-13_caiman_cell_finding | pipelines/baselines/caiman_20261113 | results/caiman_20261113 |
| 2026-11-17_nmf_vs_caiman | pipelines/baselines/caiman_20261117 | results/caiman_20261117 |
| 2026-10-14_deepvid_patchclamp_benchmark | pipelines/baselines/deepvid_edfig1_20261014 | results/deepvid_edfig1_20261014 |
| 2026-09-10_baseline_closure | — | results/baseline_closure_20260910, closure_20260911, baselines_denoise (3 overlapping -> subfolders) |
| 2026-09_cellmincer_run12 | — | results/cellmincer_run12 |
| 2026-09_deepvid_ports | — | results/deepvid_run12{,_fixed,_faithful}, deepvidv2_reference_2026090{9,10} |
| **6_explainers/** | | |
| 2026-11-20_embeddings_probes | pipelines/explain/embed_20261120 | results/embed_20261120 |
| 2026-11-20_is_transformer_an_average | pipelines/explain/learn_20261120 | results/learn_20261120 |
| 2026-11-20_visual_explainer_figures | pipelines/explain/viz_20261120 | results/viz_20261120 |
| 2026-11-20_weight_moves | pipelines/explain/wmove_20261120 | results/wmove_20261120 |
| 2026-11-13_how_cnn_learns | (code in archive/legacy/jobs) | results/cnn_learn_20261113 |
| 2026-11-13_branch_split_gradients | (code in archive/legacy/jobs) | results/explain_20261113 |
| 2026-11-13_prof_feedback_figures | pipelines/explain/prof_figs_20261113 | results/prof_figs_20261113 |
| 2026-11-11_nmf_films | (code in archive/legacy/jobs) | results/nmf_math_20261111 + nmf_video_20261111 |
| 2026-09-10_meeting_audits | pipelines/explain/meeting_20260910 | — |
| 2026-09-17_multifov_audits | pipelines/explain/multifov_20260917 | — |
| 2026-09-23_sim_review | pipelines/explain/sim_review_20260923 | — |

## Everything else — old -> new

| old | new |
|---|---|
| results/dashboards | presentations/dashboards |
| results/meeting_20261113 | presentations/decks/2026-11-13_meeting |
| docs/decks, docs/diagrams | presentations/decks, presentations/diagrams |
| docs/artifacts_export_20261202, docs/share_20261202 | presentations/artifacts_export, presentations/share_20261202 |
| pipelines/dashboards (builders) | eval/dashboards |
| pipelines/baselines/{train_generic.sbatch, support_shoham_...sbatch} | baselines/ (renamed train_generic_v2.sbatch to avoid the name clash) |
| baselines/{CellMincer, DeepVID_gh, DeepVIDv2, SUPPORT, SUPPORT_shoham} | baselines/third_party/ |
| baselines/vit (our early ViT, not a rival) | archive/early_models/vit |
| figures/ (old BM4D/SRDTrans movie makers) | archive/figures_old |
| pipelines/logs | logs |
| legacy/, _archive/ | archive/legacy, archive/cleanup_20261202 |
| results/twobranch_v2, nmf_d1, nmf_d2, run1416_qualify, motion_diagnosis, one_ruler(+log) | archive/superseded_results/ |
| results/detector_agreement_run11*.json, n2n_evaluation_protocol.json, saliency_budget_run11_00017.json (UNKNOWN), saliency_calibration_run12_00017.json | archive/superseded_results/loose_json/ |
| results/manual_reference_events.json, manual_reference_event_scores.json | data/reference_events/ |
| data/public_voltage_20260923, oldfov3, drive_import_20260923, caiman_data | data/public, data/other_fov/{oldfov3, drive_import_20260923}, data/caiman_assets |

## Delete (junk, needs your OK)

- 3 empty results folders: `figures`, `flash_20261123`, `rim_20261025`. The flash scripts go to `archive/`.
- 114 empty directories, 322 `.lock` files, 3 `__pycache__` folders, `.mplconfig_lb` (recreated automatically).
- 46 broken symlinks. Their targets are already gone.
- Duplicate paper PDFs: 2 extra copies each of two papers (about 118 MB). Bytes are compared first.
- `docs/decks/Voltage_Denoising_methods_v2-Copy1.pptx`.
- The root screenshot. Your call.
- Today's `.bak_20261202` files: kept until the kernel runs finish.

## Space (separate decision, nothing deleted without your OK)

| item | size | note |
|---|---|---|
| `last.ckpt` in 73 model folders | 14 GiB | optimizer state, only needed to resume training |
| `model_best.pth` | 38 GiB | probably a copy of one epoch; verify byte-identical first |
| unused stage-A epochs 0–8 | 114 GiB | 98 GiB of it is DeepVID |
| `sf_dvid_*` | 82 GiB | superseded by `sf_dvid2_*` |

## How it is done safely

1. Moves are renames on the same filesystem, so they are instant and lossless. Every move is logged to `MOVES_20261202b.tsv`.
2. Path references are rewritten in active scripts (dencell, eval, recon, baselines, experiments/*/scripts). These are
   exact old-path to new-path swaps, longest path first. Old notes, logs and result JSONs are not rewritten; `PATHS.md`
   translates them.
3. Checks afterwards: `bash -n` / `py_compile` on every script, every absolute path in active scripts must exist, and
   there are no new broken symlinks.
4. **The running kernel jobs** use `results/ablate_20261101`, `pipelines/ablations/ablate_20261101` and
   `pipelines/logs`. These three old paths stay as temporary symlinks to their new homes until the jobs finish, then
   the symlinks are removed.
5. A README is written in every experiment folder, plus `PROJECT_MAP.md`.

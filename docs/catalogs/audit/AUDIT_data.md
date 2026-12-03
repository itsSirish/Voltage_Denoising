# AUDIT: data/ (read-only, 2026-12-02)

Method: ls/find/stat/du only (du per folder, `timeout 30`). Sizes are du in GiB ("G"). Nothing was moved or hashed.
"Used by" = grep of `code/` and `experiments/*/*/scripts` (.py/.sh/.sbatch/.json/.yaml), plus symlinks from code/ and experiments/ into data/. If the only users are in `archive/code/legacy`, it says "legacy only".
Duplicates are judged by **same name + same byte size**. No content hashes were run (user rule), so treat "same content" as very likely, not proven.

**Total data/ is about 846 G**: raw_runs 475 G, public 228 G, other_fov 131 G, training_inputs 12 G, caiman_assets 0.4 G, reference_events 42 K.

---

## 1. What the model actually reads (the symlink map)

`data/training_inputs/*` are mostly folders of absolute symlinks. This is where each one really points:

| model-input folder (what scripts use) | real files it points to | status |
|---|---|---|
| `training_inputs/data_run12_yfloor_sessionaligned_reflectpad16/recon_000NN_adaptive_yfloor.tif` (17 links) | `raw_runs/reconstructions_yfloor065_validation/run12/*_00002_000NN_recon_adaptive_yfloor_eodclean_sy4_splataligned_to_session_reflectpad16.tif` | **PRODUCTION run12** (`experiments/1_final_model/2026-11-23_best_model_all_data/scripts/ds_best.sh`, 101 refs) |
| `training_inputs/data_run14_yfloor/` (17 links) | `raw_runs/reconstructions_yfloor065_validation/run14/*_recon_adaptive_yfloor_eodclean_sy4.tif` | **PRODUCTION run14** (ds_best.sh) |
| `training_inputs/data_run16_yfloor/` (17 links) | `raw_runs/reconstructions_yfloor065_validation/run16/*_recon_adaptive_yfloor_eodclean_sy4.tif` | **PRODUCTION run16** (ds_best.sh) |
| `training_inputs/data_run11_adaptive_sessionaligned/recon_000NN_adaptive.tif` (17 links) | `raw_runs/run11/*_00001_000NN_adaptive_aligned_to_session.tif` | **PRODUCTION run11** (ds_best.sh). Note: this is a lab-made "adaptive" recon, not adaptive_yfloor |
| `training_inputs/data_v1_rates_20261028/recon_0000N_adaptive.tif` (4 links) | `raw_runs/new_800hz_20261028/V1_<rate>Hz_*_0000N_adaptive_aligned.tif` (00001=440 Hz, 00002=608, 00003=880, 00006=330) | **PRODUCTION V1** (ds_best.sh). The acquisition number does not tell you the rate |
| `training_inputs/data_run12_yfloor/` (17 links) | `.../yfloor065_validation/run12/*_eodclean_sy4.tif` (not session-aligned) | superseded by reflectpad16; 4 refs (`code/eval/run12_gt_spikes.py`) |
| `training_inputs/data_run12_yfloor_splataligned/` (17 links) | `.../yfloor065_validation/run12/*_eodclean_sy4_splataligned.tif` | **no users found** |
| `training_inputs/fast_data/fast_adaptive_sharp_00050_pilot5/` (1 link) | `other_fov/oldfov3/recon_train_adaptive_sharp/recon_00050_adaptive_sharp_f0-2200.tif` | legacy only (`archive/code/legacy/jobs/fast_adaptive_sharp_00050.sbatch`) |
| `training_inputs/data_run12/` (17 **real** tifs, 12 G) | none: real files, 742 MB each (adaptive_sharp kernel, about half the size of `raw_runs/reconstructions/run12`) | legacy only (`archive/code/legacy/experiment_code/run11_audit/measure.py`) |

**Confusing indirection, plainly:**
1. **The production run12/14/16 movies live in a folder named `..._validation`.** `reconstructions_yfloor065_validation` is not a validation set. It holds the real model inputs, mixed in with 5 older processing stages of the same movies.
2. **`raw_runs/` is mostly not raw.** `raw_runs/run11` contains only reconstructions (there is no run11 raw data here). `raw_runs/new_800hz_20261028` has only reconstructions. `raw_runs/reconstructions*` are reconstructions too. Only `raw_runs/run12|14|16/*.tif` are raw line-scan data.
3. **The same run12 movies are reachable through 3 training_inputs folders**, each a different processing stage. Only one is production.
4. **Links that point to links.** `experiments/5_baselines/2026-09_deepvid_ports` has 32 symlinks into `training_inputs/data_run12_yfloor_sessionaligned_reflectpad16`, which are themselves symlinks. `other_fov/oldfov3/` has 79 top-level `recon_000NN_adaptive_sharp.tif` links pointing into its own subfolder `recon_train_adaptive_sharp/`. `code/recon/voltage-imaging-recon/` has 4 links into `data/other_fov/`.
5. **Alignment differs between datasets.** The run12 input is session-aligned (reflectpad16). The run14 and run16 inputs are the unaligned `eodclean_sy4` stage. This is not a path problem, but the folder names hide it.

---

## 2. Per-folder table

| path | size | n files | what it is | used by | verdict | reason |
|---|---|---|---|---|---|---|
| `raw_runs/run12` | 33G | 26 | **Raw** line-scan recordings: 17 tifs `VC-..._00002_00001..00017.tif` (2.05 GB each). Also `roistack.tif` (hand masks), `splat_params.json`, `alignment_params.json`, `stim-12.npy`, grating `.csv/.psydat`, `session_signals/traces.npz`, `session_aligned_mips.tif` | ds_best.sh (roistack); `code/eval/dashboards/build_dashboard.py` | KEEP → `data/run12/{raw,masks,session}` | core data |
| `raw_runs/run14` | 33G | 27 | Same layout for run14 (`_00004_000NN`), plus `session_traces_processed.npz` | ds_best.sh, build_dashboard.py | KEEP → `data/run14/...` | core data |
| `raw_runs/run16` | 35G | 28 | Same for run16 (`_00001_000NN`, 18X 3p5x1SAM), plus `3p5_im_and_splat_params.zip` (1.6 G lab bundle) | ds_best.sh, build_dashboard.py; zip: none found | KEEP → `data/run16/...`; ARCHIVE the zip | zip has no users |
| `raw_runs/run11` | 26G | 19 | **Not raw.** 17 lab reconstructions `_00001_000NN_adaptive_aligned_to_session.tif` (1.58 GB each) + `roistack.tif` + `splat_params.json` | via `training_inputs/data_run11_adaptive_sessionaligned` (ds_best.sh) | KEEP, RENAME → `data/run11/{recon,masks}` | production input; "raw_runs" label is wrong |
| `raw_runs/new_800hz_20261028` | 57G | 25 | V1 single recordings at 330/440/608/880 Hz. Per rate: `_adaptive.tif` (unaligned recon), `_adaptive_aligned.tif` (motion-corrected, **the model input**), `_aligned_diagnostics.npz`, `roistack_<rate>_<acq>.tif`, `<rate>_<acq>_signals.npz`, `_traces.npz` (3.4 G total). Also `gif.gif` (40 MB) | aligned: ds_best.sh via links; roistack, signals, traces: `experiments/1_final_model/2026-10-28_v1_frame_rates/scripts/score/*` | KEEP aligned+masks+npz → `data/v1_rates/{recon,masks,traces}`; JUNK the 4 unaligned `_adaptive.tif` (26.4 G) and `gif.gif` | unaligned copies have no users |
| `raw_runs/reconstructions_yfloor065_validation/run12` | 99G | 203 (+16 diag dirs) | 17 acqs × 5 processing stages of the y-floor 0.65 recon: `yfloor` (23.5G), `yfloor_eodclean` (acq1 only, 1.4G), `yfloor_eodclean_sy4` (23.5G), `..._splataligned` (23.5G), `..._splataligned_to_session` (2 acqs, 2.8G), `..._splataligned_to_session_reflectpad16` (23.5G = **PRODUCTION**). Plus `_shifts.npz` and `_diagnostics/` (about 2 MB each) | reflectpad16: ds_best.sh; eodclean_sy4: run12_gt_spikes.py; `yfloor`: `experiments/6_explainers/2026-09-17_multifov_audits/scripts/audit_reconstruction.py`; splataligned/to_session: none | KEEP reflectpad16 (+shifts) → `data/run12/recon`. ARCHIVE `eodclean_sy4`. JUNK yfloor, yfloor_eodclean, splataligned, splataligned_to_session (51 G) | 4 of 5 stages are intermediates |
| `raw_runs/reconstructions_yfloor065_validation/run14` | 48G | 136 (+17 diag) | `yfloor` (23.5G) + `yfloor_eodclean_sy4` (23.5G = **PRODUCTION**) + diagnostics | sy4: ds_best.sh; yfloor: explainer audit only | KEEP sy4 → `data/run14/recon`; JUNK `yfloor` (23.5 G) | intermediate |
| `raw_runs/reconstructions_yfloor065_validation/run16` | 66G | 136 (+17 diag) | `yfloor` (32.5G) + `yfloor_eodclean_sy4` (32.5G = **PRODUCTION**) + diagnostics | sy4: ds_best.sh; yfloor: explainer audit only | KEEP sy4 → `data/run16/recon`; JUNK `yfloor` (32.5 G) | intermediate |
| `raw_runs/reconstructions/run12,run14,run16` | 80G | 51 | Old **adaptive_sharp** kernel recons, 17 per run (1.48 GB, or 2.05 GB for run16) | legacy only (`archive/code/legacy/jobs/recon_raw_runs_three_methods.sbatch`, `make_run12_eodclean_stacks.py`); `code/recon/.../figures/means/*/report.json` mention it | ARCHIVE off scratch, or JUNK (can be regenerated from raw) | superseded recon kernel |
| `raw_runs/reconstructions_yfloor_validation/run12` | 2.8G | 2 | First y-floor test on acq 00001 (`yfloor.tif`, `yfloor_eodclean.tif`). **Same names and byte sizes** as the acq-00001 files in yfloor065_validation/run12 | legacy only (`validate_adaptive_yfloor_full.sbatch`) | JUNK | superseded test / likely duplicate |
| `raw_runs/reconstructions_eodclean_validation/run14` | 1.5G | 2 | One-off flatfield test, run14 acq 00001 (`eodclean_128f`, `eodclean_full`) | legacy only (`validate_eod_flatfield.sbatch`) | JUNK | one-off test |
| `raw_runs/eod_flatfields/{run12,14,16}` + `README.json`, `gain_summary.csv` | 38M | 104 | Per-acquisition EOD gain maps (102 tifs) used to make the "eodclean" recons. README and CSV point to `recon_adaptive.tif`/`recon_idw.tif` files that no longer exist | legacy only (`generate_eod_gain_maps.py`) | ARCHIVE → `archive/recon_provenance/eod_flatfields` | provenance only; tiny |
| `training_inputs/data_run12_yfloor_sessionaligned_reflectpad16` | 0 (links) | 17 links | Production run12 model input (see §1) | ds_best.sh, ds.sh, build_dashboard.py, ~100 refs | FLATTEN → real files in `data/run12/recon/` | removes link + "validation" indirection |
| `training_inputs/data_run14_yfloor` | 0 | 17 links | Production run14 input | ds_best.sh | FLATTEN → `data/run14/recon/` | same |
| `training_inputs/data_run16_yfloor` | 0 | 17 links | Production run16 input | ds_best.sh | FLATTEN → `data/run16/recon/` | same |
| `training_inputs/data_run11_adaptive_sessionaligned` | 0 | 17 links | Production run11 input | ds_best.sh | FLATTEN → `data/run11/recon/` | same |
| `training_inputs/data_v1_rates_20261028` | 0 | 4 links | Production V1 input | ds_best.sh, v1 scripts | FLATTEN → `data/v1_rates/recon/` with the rate in the filename | acq number hides the rate |
| `training_inputs/data_run12_yfloor` | 0 | 17 links | Unaligned run12 stage | `code/eval/run12_gt_spikes.py` (4 refs) | JUNK (repoint that script to production) | superseded |
| `training_inputs/data_run12_yfloor_splataligned` | 0 | 17 links | Splat-aligned run12 stage | none found | JUNK | dead |
| `training_inputs/data_run12` | 12G | 18 | 17 real adaptive_sharp recons (742 MB each) + `roi_run12_acq00017.json` (polygon ROIs) | legacy only | JUNK the tifs; ARCHIVE the json | dead copy of an old kernel |
| `training_inputs/fast_data/fast_adaptive_sharp_00050_pilot5` | 0 | 1 link | Pilot link to oldfov3 acq 50 | legacy only | JUNK | dead |
| `reference_events/` | 42K | 4 | `oneruler_00017.json` (scoring events), `eval_windows.json`, `manual_reference_events.json`, `manual_reference_event_scores.json` | `code/eval/rim2.py`, build_dashboard.py, `experiments/2_pi_questions/.../pi_common.py` | KEEP | core scoring |
| `other_fov/oldfov3` (top level) | 77G | 103 files + 79 links | Older FOV3 session: 80 raw tifs `vis-stim-force1s-FOV3_..._000NN.tif` (76.4 G), `roistack.tif`, `splat_params.json`, `acq_trial_map.json`, `trial_condition_map.json`, grating csv/psydat (+ `_blue_grating...csv` variant), `extracted.pkl`/`processed.pkl` (lab outputs), `average_time_series.tif/.gif` (0.5 G), `session_aligned_mips.tif/.gif`, `combined_hybrid_perangle_balanced.html` (23 MB), `scratchpad_oldfov3_labsplat_mean.npy`, `README.md` (lab file-naming notes). Also 79 top-level links `recon_000NN_adaptive_sharp.tif` → `recon_train_adaptive_sharp/` | `code/recon/jobs/recon_adaptive_acq.py`, `code/baselines/wrappers/support_shoham_adaptive_sharp_tomcfg.sbatch`; 3 links from `code/recon/voltage-imaging-recon/` | KEEP raw+masks+params → `data/other_fov/oldfov3/{raw,masks,session}`; JUNK the 79 self-links and the scratchpad npy | not in the final model; keep only as a generalisation FOV |
| `other_fov/oldfov3/recon_train_adaptive_sharp` | 38G | 80 | 79 adaptive_sharp recons of frames 0-2200 (`recon_000NN_adaptive_sharp_f0-2200.tif`, about 500 MB each). **Acq 00036 is missing**: only a 63 MB partial `.recon_00036_adaptive_sharp.dat` from a failed write is left | support_shoham wrapper, `code/recon/jobs/recon_adaptive_sharp_all.sbatch` | KEEP → `oldfov3/recon`; JUNK the `.dat` | old kernel, but the only oldfov3 recon |
| `other_fov/oldfov3/data_oldfov_eodclean` | 12G | 175 + 2 links | 25 EOD-cleaned adaptive_sharp recons (acqs 1-24, 50) + 25 `_diagnostics/` dirs + links to `../roistack.tif`, `../extracted.pkl` | `code/eval/dashboards/build_dashboard.py` (3 refs) | ARCHIVE (or KEEP only if the dashboard is rebuilt) | second recon variant of the same FOV |
| `other_fov/drive_import_20260923` | 3.9G | 2 | 2 raw tifs from Google Drive: `18X_3p5x1SAM_00001_00003.tif` (**same name and size as `raw_runs/run16/..._00001_00003.tif`**) and `20X_2p5x1SAM_00001_00005.tif` (naming matches run11, so probably run11 acq 5 raw, the only run11 raw on disk) | `code/recon/voltage-imaging-recon/3p5_raw_00001_00003.tif` symlink → the run16 duplicate | JUNK the run16 copy (repoint that link to raw_runs/run16); MOVE the 00005 file → `data/run11/raw/` once confirmed | duplicate + orphan |
| `caiman_assets/{model,torch_home/hub/checkpoints}` | 366M | 3 | CaImAn model weights: `cnn_model.pkl`, `mask_rcnn`, `maskrcnn_resnet50_fpn_v2_coco-73cbd019.pth` | `experiments/5_baselines/2026-11-13_caiman_cell_finding/scripts/cnmfe.sbatch` (20 refs) | MOVE → `models/third_party/caiman/` (or `code/baselines/`) | model weights, not data |
| `public/DOWNLOAD_DONE.json`, `download_plan.json` | 4K | 2 | Download manifest with md5s (points to old `data/public_voltage_20260923`) | legacy only | KEEP one as `public/SOURCES.json`; JUNK the other | provenance |
| `public/CellMincer/Optosynth/raw` + `/clean` | 49G + 49G | 80 + 80 | 20 Optosynth scenes (`optosynth__S__20__N.tif`), noisy and clean, plus 60 bookkeeping files each (`.download.lock`, `.TRANSFER.json`, `.VALIDATED_20260925.json`) | `experiments/3_ablations/2026-09-17_coverage/scripts/build_simulation.py` (1 ref); otherwise legacy (`optosynth_perscene_20261007`) | KEEP tifs if the Optosynth benchmark stays in the paper, else ARCHIVE; JUNK the 120 bookkeeping files | public benchmark |
| `public/CellMincer/Optosynth/{cellmincer,deepvid,support}` | 20G + 9.7G + 20G | 16 each | **Denoiser OUTPUTS**, not data: 8 scenes each, denoised by CellMincer/DeepVID/SUPPORT, + `.VERIFIED.json` | legacy only | MOVE → `results/baselines_denoise/optosynth_{cellmincer,deepvid,support}` or JUNK | results stored in data/ |
| `public/DeepVID` (root) | 34G | 15 | `VoltageNMethods2023.zip` (36.3 GB source archive) + 14 bookkeeping files (`*.lock`, `DTN_*.json`, `*_INVENTORY.json`, `dtn_transfer.log`, `VALIDATION_PENDING.json`) | zip: `experiments/5_baselines/2026-10-14_deepvid_patchclamp_benchmark/scripts/prep_v2.py` | ARCHIVE the zip (re-downloadable, movies already extracted); JUNK the 14 bookkeeping files | 34 G for a one-time extract |
| `public/DeepVID/edfig1_movies_darksub` | 2.4G | 12 | 12 DeepVID ED-Fig-1 movies, dark-subtracted. **Misleadingly named `recon_001NN_adaptive_yfloor.tif`** (not our recon) | deepvid_patchclamp_benchmark (94 refs) | KEEP, RENAME files → `deepvid_edfig1_NN.tif` | benchmark input |
| `public/DeepVID/edfig1_movies` | 2.5G | 12 | Same 12 movies without dark subtraction, same misleading names | deepvid_patchclamp_benchmark `compare.py` (7 refs) | ARCHIVE (keep only darksub) | near-duplicate |
| `public/DeepVID/extract_probe`, `metadata`, `metadata_early` | 62M | 12 | `AIS.mat`, `SpikeyGi_5Hz.mat`; README + datacite; 8 MATLAB fig scripts | prep.py (SpikeyGi) | KEEP (merge into one `DeepVID/meta/`) | small provenance |
| `public/FAST` (root) | 17G | 7 | `2-Voltage_Simulated_Fast_Dynamics.zip` (17.7 GB), `3-Voltage_Single_Cell.zip` (0.15 GB), README, `fast_sim_dtn.log`, `*.DONE.json` | legacy only (`fast_sim_twobranch_20261006`) | JUNK the 17.7 G zip (already extracted to `sim/`); JUNK log/DONE | duplicate of sim/ |
| `public/FAST/sim/fast_spike_{2,4,6,8}ms` | 19G | 12 | Simulated FAST movies: noisy `_mov_00001.tif`, clean `_movClean_00001.tif`, `.mat` ground truth | legacy only | ARCHIVE unless a FAST benchmark is planned | no current user |
| `public/SUPPORT` (root) | 2.9G | 4 | `paQuasAr6a.zip` (3.1 GB) + `data_explanations.txt` + DONE jsons | legacy only | JUNK the zip (already extracted) | duplicate of extracted/ |
| `public/SUPPORT/extracted/*` (10 cell dirs) | 6.3G | 27 | SUPPORT paQuasAr6a patch-clamp cells (Q6a_Cell1-6 + 4 `PP046_*` pulse sets; tif + mat) | legacy only (`external_data_20260925/validate.py`) | ARCHIVE unless the SUPPORT benchmark stays; RENAME dirs without spaces/parentheses | dir names with spaces break du/scripts |

---

## 3. Proposed clean `data/` tree

One folder per dataset. Inside each: raw, recon (real files, the exact files the model reads, no symlinks), masks, session. Remove `training_inputs/` and `raw_runs/` as concepts.

```
data/README.md                     one page: dataset -> what the model reads, split (1-16 train, 17 test)
data/run12/raw/                    17 raw line-scan tifs 00001-00017
data/run12/recon/                  17 recon_000NN_adaptive_yfloor.tif (today's reflectpad16 files, renamed)
data/run12/masks/                  roistack.tif (+ roi_run12_acq00017.json)
data/run12/session/                splat/alignment params, stim-12.npy, grating csv/psydat, session_*.npz, mips, shifts npz
data/run14/{raw,recon,masks,session}
data/run16/{raw,recon,masks,session}
data/run11/{raw,recon,masks,session}   raw = the one drive_import acq-00005 file, if confirmed
data/v1_rates/recon/               recon_v1_330Hz.tif, _440Hz, _608Hz, _880Hz (today's *_adaptive_aligned.tif)
data/v1_rates/masks/               roistack_<rate>.tif
data/v1_rates/traces/              <rate>_signals.npz, <rate>_traces.npz, aligned_diagnostics.npz
data/reference_events/             4 scoring json files
data/public/DeepVID/               edfig1 movies (darksub, renamed) + meta/
data/public/Optosynth/{raw,clean}  only if the benchmark stays
data/public/SUPPORT/               extracted cells only (only if kept)
data/other_fov/oldfov3/{raw,recon,masks,session}
```
Moved out of data/: `caiman_assets` goes to `models/third_party/caiman/`; Optosynth denoiser outputs go to `results/`; flatfields and old recon kernels go to `archive/`.
Cost: about 130 references (ds_best.sh, ds.sh, build_dashboard.py, v1 scoring scripts, 32 deepvid_ports links) need a path rewrite. The existing `archive/cleanup_records/restructure_20261202b/rewrite_refs.py` tooling can do it. Run this as one Slurm/cpu_short job, after no training jobs are reading these paths.

---

## 4. Duplicates / junk list (GiB from du; "dup" = same name+size, not hashed)

**A. True duplicates (the same bytes stored twice), about 60 G**
| item | size | duplicate of |
|---|---|---|
| `public/FAST/2-Voltage_Simulated_Fast_Dynamics.zip` | 16.4 G | `public/FAST/sim/` (extracted) |
| `public/SUPPORT/paQuasAr6a.zip` | 2.9 G | `public/SUPPORT/extracted/` |
| `other_fov/drive_import_20260923/..._00001_00003.tif` | 1.9 G | `raw_runs/run16/..._00001_00003.tif` (same name+size) |
| `raw_runs/reconstructions_yfloor_validation/run12` (2 files) | 2.8 G | acq-00001 `yfloor` / `yfloor_eodclean` in yfloor065_validation/run12 (same names+sizes; possibly a different floor value) |
| `public/DeepVID/VoltageNMethods2023.zip` | 33.8 G | source of the extracted edfig1 movies (re-downloadable) |
| `public/DeepVID/edfig1_movies` vs `_darksub` | 2.5 G | near-duplicate (same movies, without dark subtraction) |

**B. Superseded intermediates (same movies at an older processing stage), about 262 G**
| item | size |
|---|---|
| yfloor065_validation/run12: `yfloor`, `yfloor_eodclean`, `splataligned`, `splataligned_to_session` | 51 G |
| yfloor065_validation/run14 `yfloor` + run16 `yfloor` | 56 G |
| yfloor065_validation/run12 `eodclean_sy4` (unaligned; only run12_gt_spikes.py) | 23.5 G (archive) |
| `raw_runs/reconstructions/` (adaptive_sharp kernel, run12/14/16) | 80 G |
| `new_800hz_20261028/*_adaptive.tif` (unaligned V1, aligned copies exist) | 26.4 G |
| `training_inputs/data_run12/*.tif` (adaptive_sharp copies) | 12 G |
| `other_fov/oldfov3/data_oldfov_eodclean` (2nd recon variant of oldfov3) | 12 G (archive) |
| `raw_runs/reconstructions_eodclean_validation/run14` | 1.5 G |

**C. Results stored in data/**: `public/CellMincer/Optosynth/{cellmincer,deepvid,support}`, 50 G. Move to results/ or delete.

**D. Small junk (delete)**
- `oldfov3/recon_train_adaptive_sharp/.recon_00036_adaptive_sharp.dat` (63 MB partial write; acq 00036 recon never finished)
- `oldfov3/scratchpad_oldfov3_labsplat_mean.npy`; `new_800hz_20261028/gif.gif` (40 MB)
- 79 self-pointing links `oldfov3/recon_000NN_adaptive_sharp.tif`; dead link folders `training_inputs/{data_run12_yfloor,data_run12_yfloor_splataligned,fast_data}`
- 165 download-bookkeeping files in `public/` (`*.lock`, `*.TRANSFER.json`, `*.VALIDATED_*.json`, `*.VERIFIED.json`, `DTN_*.json`, `*INVENTORY.json`, `*.log`, `*.DONE.json`)
- `raw_runs/run16/3p5_im_and_splat_params.zip` (1.6 G, no user; archive)

**Totals**
- A, stored twice: about 60 G (16.4 + 2.9 + 1.9 + 2.8 + 33.8 + 2.5). 34 G of it is the DeepVID zip.
- B, superseded intermediates: about 262 G. Of that, 227 G can be deleted outright and 35 G should go to archive (run12 sy4, oldfov eodclean).
- C, results stored in data/: 50 G.

Clearing A+B+C would take data/ from about 846 G to about 475 G. Nothing the final model, the scoring, or the DeepVID benchmark reads would be lost (after repointing `run12_gt_spikes.py` and the dashboard).

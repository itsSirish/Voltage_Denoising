# AUDIT — experiments/ (read-only, 2026-12-02/03, Claude subagent)

Scope: every folder under `experiments/` down to the leaves. Nothing was moved or changed. Sizes come from `du -sh` (GiB). Old names
(used in the session notes) are shown in brackets, from `archive/cleanup_records/restructure_20261202b/MOVES_20261202b.tsv`.
Scores use the one ruler (Run12 held-out acq 17 unless stated): **amp** = spike height kept vs raw (higher is better),
**bg** = background noise sigma (raw ~552; lower is better), **d'** = how easy events are to detect.

**Totals:** experiments/ = **299 GiB**. Of that, **276 GiB is 238 denoised .tif movies**. Every movie can be made again from a
kept model, and the dashboards made from them are already in `presentation/dashboard/`. The results themselves
(JSON, MD and figures) take **< 0.3 GiB**.

Verdicts: **KEEP** = part of the story, stays in the main tree (only its results, code and figures). **MERGE** = same question as
another folder. **FLATTEN** = nesting that does no work. **ARCHIVE** = move to `archive/experiments/<old name>` (not deleted).
**JUNK** = safe to delete: movies that can be made again, caches, locks, `.bak` files, empty folders, partial runs.

---

## 1. Problems to fix first (they change what "final" means)

1. **The 23-Nov "best" recipe is unfinished and does not clearly beat the 11-Nov recipe.** It has scores for only **4 of 8 recordings**:
   run11, run12, run14 and v1_608 (`outputs/runs/best_*/summary.json`). `best_v1_330` and `best_v1_440` hold only `run.lock`.
   `best_run16` and `best_v1_880` were never created. On the recordings it did score, background noise is **higher** than with
   the 11-Nov merged footprints:

   | recording, epoch | 23-Nov best (amp / bg) | 11-Nov merged footprints (amp / bg) |
   |---|---|---|
   | run11, ep2 | .80 / 31.2 | .89 / 22.3 |
   | run12, ep2 | .99 / 21.6 | .88 / 12.2 |
   | run14, ep2 | .86 / 8.9 | .89 / 7.3 |
   | v1_608, ep3 | 1.03 / 10.1 | 1.07 / 12.1 |

   On Run12 the tiny-pipeline `nmf_cofire_rep4` (.95 / 9.1 / d' 77) is the run that beats hand masks (`hand19_rep4`: .90 / 10.4 / 60).
   The full all-data training did not reproduce that gain. `MODELS_CATALOG` already falls back to the 11-Nov models for run16 and
   v1_330, and to the 880 Hz dendrite model for v1_880. **So the 11-Nov recipe is only "superseded" in name.** Keep its per-recording
   scores (`summary.md`, `dash/scores.csv`, `runs/cur_*/oneruler.json`) next to the final model until the best recipe is rerun.
2. **Hard-coded paths in the final recipe.** `ds_best.sh` and `cofire_any.py` read their starting footprints from three other experiments:
   - `1_final_model/2026-11-11_nmf_recipe_all_data/outputs/fp/<ds>/dend_z4`
   - `4_cell_masks/2026-10-30_nmf_footprints/outputs/run12_dend_z4`
   - `1_final_model/2026-11-02_880hz_dendrites/outputs/v1_880_dend_z4`

   Also, `best/outputs/fp/run12/cofire` is a **symlink** into `4_cell_masks/2026-11-16_cofiring_footprints`.
   Before archiving those folders, copy what the recipe needs (**67 MB**) into `final_model/footprints/` and update the paths.
3. **No Run12 Cellpose score exists.** `dash/scores.csv` has Cellpose scores only for run11 (.81 / 12.3) and run16 (.36 / 22.4).
   `4_cell_masks/.../ep2recipe_20260925/pr_run12_00017_denoised.tif` (1.4 GB) is the only movie that can fill this gap.
   Score it (one cpu_short job), then delete it.
4. **`5_baselines/2026-11-17_nmf_vs_caiman/outputs/RESULTS.md` is a stub** (its body is the literal text `__BODY__`).
   The real write-up is only in `compare.html`.
5. **Kernel-size runs:**
   - `k_ctl_k3` (control) and `k_kall_5` (all layers 5x5) were cancelled. Each run folder holds only `run.lock` = JUNK.
   - Their partial model folders were in `models/` at audit time: `sf_run12_abl_k_ctl_k3_{A2,B}`, `sf_run12_abl_k_kall_5_A2`. Also JUNK.
   - `k_k1_5` (first layer 5x5) finished: amp .91, bg 12.4, d' 49.9, vs `hand19_rep4` .90, 10.4, 59.7. So no gain from a 5x5 first layer.
     This is one run with no fresh control.
6. **Mislabelled runs.** `hand_k8win` and `nmf_k8win` never used the 17-frame window (`docs/EXPERIMENTS_ARCHIVE.md`, "Corrections").
7. **The patch-clamp benchmark used the old recipe** (big model, ep2 recipe, Cellpose masks), not the final model.
   Say so whenever it is quoted.
8. **Scripts that can no longer run as written.**
   - `5_baselines/2026-11-13_baselines_vs_dencell_one_ruler/scripts` still read the old paths (`diagnosis_20260911/`, `denoise/`, `results/`).
   - Several `dash_methods*.json` files still point to `results/...`.

   This does not matter for folders that go to the archive. It does for anything kept.

---

## 2. Per-experiment table

Sub-rows (↳) are subfolders. "Story?" = part of the DenCell / three-mask-types story.

### 1_final_model (106 GiB)

| path | size | what it is / finding (source) | story? | verdict | reason |
|---|---|---|---|---|---|
| `2026-11-23_best_model_all_data` [best_20261123] | 54M | Co-firing NMF footprints + full A2/B training on all 8 lab recordings, scored at 3 epochs. Only 4/8 finished; see §1.1 (`runs/best_*/summary.json`) | YES (final) | KEEP → `final_model/` | This is the final recipe |
| ↳ `scripts/` | 45K | `ds_best.sh` (dataset table), `cofire_any.py`, `flash_any.py`, `fp.sbatch`, `train.sbatch`, `submissions.txt` | yes | KEEP | Code for the recipe |
| ↳ `outputs/fp/<ds>/cofire` | 54M | Final co-firing footprints for 8 recordings. `run12` is a symlink | yes | KEEP → `final_model/footprints/` | Replace the symlink with a real copy (§1.2) |
| ↳ `outputs/runs/best_*` | 68K | `oneruler_ep*.json`, `flash_ep*.json`, `summary.json`. `best_v1_330` and `best_v1_440` = `run.lock` only | yes | KEEP `best_run11/12/14`, `best_v1_608` → `final_model/scores/`; the two lock-only folders = JUNK | Incomplete runs |
| ↳ `scripts/__pycache__` | — | cache | – | JUNK | |
| `2026-11-11_nmf_recipe_all_data` [alldata_20261111] | 44G | 11-Nov "current recipe" (merged NMF footprints) on all lab data, plus Run12 extras. `summary.md` = per-recording table: hand / NMF / Cellpose / mask-free | partly (fills 3 recordings, §1.1) | ARCHIVE, except the items below | Superseded on 4 recordings only |
| ↳ `outputs/summary.md`, `summary.json`, `dash/*.csv` | 30K | Best per-recording mask-type table (e.g. v1_330: NMF .86 / 9.6 vs hand .88 / 20.8; run16: NMF .40 / 52 vs Cellpose .36 / 22) | YES | KEEP → `mask_types/by_recording/` | The only cross-recording mask-type table |
| ↳ `outputs/runs/cur_{run11,run14,run16,v1_330,v1_440,v1_608}` | 28G | Each holds one denoised tif (1.4–11 GB) + `oneruler.json` | json yes | json KEEP (run16 and v1_330 → `final_model/scores/` as fill-ins); **tifs JUNK** | Movies can be made again; dashboards already built |
| ↳ `outputs/runs/hand_v1_440`, `hand_er0_v1_440` | 15G | Hand-mask comparators on v1_440 (tif + json) | json yes | json KEEP → `mask_types/by_recording`; tifs JUNK | |
| ↳ `outputs/runs/{blob_run14,er0_run12,er0_run14,nocell_*,rep2_*}` | 0 | `run.lock` only: these runs hit the disk quota on 2026-11-12 | no | JUNK | Partial |
| ↳ `outputs/runs/er0_v1_440` | 8K | json only | no | ARCHIVE | |
| ↳ `outputs/fp/<ds>` | 230M | NMF K30 → `dend_z4` → `dend_z4_merged` per recording | inputs | `dend_z4` (part of the 67 MB) → `final_model/footprints/sources/`; rest ARCHIVE; `fp.lock` JUNK | Needed by the final recipe (§1.2) |
| ↳ `scripts/` (+`dash/`) | 120K | `ds.sh`, `fp_any.py`, `train.sbatch` (+`.bak_20261113`), dashboard configs + 6 `*.lock` | no | ARCHIVE; `.bak`, locks, pycache JUNK | |
| `2026-11-02_880hz_dendrites` [dend880_20261102] | 6.4G | NMF footprints extended to dendrites on V1 880 Hz. Dendrites help a little: dendrite / soma retention .54 / .92 vs blob .48 / .83 (STATE 2026-11-02; `eval880.json`). This is the v1_880 final model | YES (v1_880 fill-in) | MERGE → `final_model/` (scores + footprints) | The final model for v1_880 |
| ↳ `outputs/runs/{blob_rep4,dend_merged_rep4}/denoised_00003.tif` | 6.35G | 2 × 3.4 GB movies | – | JUNK | Can be made again |
| ↳ `outputs/runs/*/oneruler.json`, `eval880.json`, `footprints_880_dend.png` | 0.4M | Scores and figure | yes | KEEP | |
| ↳ `outputs/v1_880_dend_z4(_merged)` | 2.3M | Footprints read by `ds_best.sh` | yes | KEEP → `final_model/footprints/sources/v1_880` | |
| ↳ `outputs/unblurred_maps.npy` | 2M | Intermediate | no | JUNK | Cache |
| ↳ `scripts/` | 30K | `dend880_footprints.py`, `train880`, `eval880`, dashboard | yes | KEEP (with final_model) | |
| `2026-10-28_v1_frame_rates` [v1rates_20261028] | 57G | First per-recording runs on the V1 330/440/608/880 Hz series: old shipped hand-mask recipe, big model. In-cell noise kept 50–63% (session 2026-10-28). Its stage-A models are the starting point for the V1 final models | superseded (hand-mask V1 numbers are already in the 11-Nov `summary.md`) | ARCHIVE scripts; JUNK movies | |
| ↳ `outputs/{330,440,608,880}Hz_*_stage{A,B}_denoised.tif` | 52.8G | 8 movies, 3.4–11.7 GB each | – | **JUNK** | Biggest single block after the tiny runs |
| ↳ `outputs/fix3_20261029` | 3.2G | One 880 Hz "fs" stage-B movie + 5 locks | – | JUNK | |
| ↳ `outputs/fix_20261029` | 0 | 8 lock files, no output | – | JUNK | |
| ↳ `outputs/tgate_20261029` | 0 | Empty folder | – | JUNK | |
| ↳ `outputs/lab_weights` | 2.7M | Lab ROI-weights tif + log | no | ARCHIVE | |
| ↳ `outputs/pr_*.lock`, `submissions.txt` | – | Locks; a duplicate of the submissions list | – | JUNK | |
| ↳ `scripts/score/` | 0.8M | **Outputs inside scripts**: 30 json/png/log (`score_880_fix*.json`, `roi_pick*`, `*_check.png`) + `build_dashboard.py.bak_20261029` + pycache | no | ARCHIVE; `.bak` + pycache JUNK | |
| ↳ `scripts/*.sbatch` | 60K | `pr.sbatch` built the V1 stage-A models | no | ARCHIVE | Models stay in `models/` |

### 2_pi_questions (4.3 MB)

| path | size | what it is / finding | story? | verdict | reason |
|---|---|---|---|---|---|
| `2026-12-02_branches_filters_prediction_error` [pi_20261202] | 4.2M | Answers to the PI's questions (see points 1–3 below). Source: `sessions/2026-12-02_claude_pi_answers.md` | YES | KEEP → `pi_questions/` | Today's PI analysis |
| ↳ `outputs/*.png,svg,json,npz` | 4.2M | Figures, `filters.json`, `mismatch.json`, `mismatch_traces.npz` | yes | KEEP | |
| ↳ `outputs/pi_*.py.lock` (3), `scripts/pi_diagram.py.bak_v1`, `__pycache__` | – | Locks, backup, cache | – | JUNK | |
| `2026-12-02_kernel_size_3x3_vs_5x5` [kernel_20261202] | 9K | Scripts only: blind-spot check for 5x5 kernels + `submit.sh`. Its outputs are in the tiny-pipeline runs `k_*` | yes (variant) | MERGE → `architecture_variants/kernel_5x5/` | Outputs and scripts live in different places |

What the PI analysis found:
1. Fusion C ≈ K(S−T), with K = .70 at cell pixels during spikes.
2. Fusion cuts the estimated error by 37% at spikes and 32% at dips.
3. Layer 1 has 48 distinct filters. Replacing them with a plain box filter keeps 94% of spike height.

### 3_ablations (108 GiB)

| path | size | what it is / finding | story? | verdict | reason |
|---|---|---|---|---|---|
| `2026-11-01_tiny_pipeline_ablations` [ablate_20261101] | 108G | 108 run folders: every Run12 tiny-model (96-dim) experiment trained with `scripts/tiny_pipe.sbatch`. Most runs hold `denoised_00017_ep2.tif` (1.4 GB) + `oneruler.json` + `rim2.json` + `run.lock` | mixed | **Split by question** (rows below). All 78 tifs JUNK | One folder mixes 8 questions |
| ↳ `scripts/tiny_pipe.sbatch`, `submit.sh`, `bench_realtime.py`, `dend_eval.py`, `merge_footprints.py` | 60K | The shared training driver (A → A2 → B) used by every tiny run | YES | Move `tiny_pipe.sbatch` → `code/pipelines/run12_tiny/` (shared); other scripts go with their question | Used by mask_types, variants and subset_of_cells |
| ↳ `scripts/tiny_pipe.sbatch.bak_{20261104,1113,1117,1202}`, `*.log`, `__pycache__` | 30K | Backups and logs | – | JUNK | |
| ↳ `scripts/gen_plan_20261113.tsv`, `gen2_plan_20261120.tsv`, `submissions.txt` (28K) | 33K | Run plans and job IDs | some | Plans → `subset_of_cells`; submissions ARCHIVE | |
| ↳ runs: Run12 hand vs NMF vs none: `hand19_rep4`, `nmf_cofire_rep4`, `dend_merged_rep4`(+`_rerun`), seed repeats `hand_s2/s3`, `hand_rep4_s3`, `nmf_s2/s3` | 9 runs, 5.5G | Headline Run12 mask-type comparison:<br>• hand masks .90 / 10.4 / d' 60<br>• co-firing NMF .95 / 9.1 / 77<br>• merged NMF .88 / 12.2 / 50<br>(`runs/*/oneruler.json`) | **YES** | json KEEP → `mask_types/run12_hand_vs_nmf_vs_none/`; tifs JUNK | Core story |
| ↳ no-mask reference: `rc_k0` (and `rc_k19` = all hand cells) | in subset | No masks: .62 / 33.9 / 12.8 | **YES** | Copy json into `run12_hand_vs_nmf_vs_none` | The no-mask reference |
| ↳ subset of cells: `rc_*` (12), `gen_*` (26), `gen2_*` (20) | **58 runs, 80.1G** | ROI count + do masks transfer to other cells. Summaries are in the two folders below | summary only | ARCHIVE json; **tifs JUNK (80 GiB)** | Agreed: archive, keep 2 summaries |
| ↳ past-only (causal): `causal_hand`, `causal_dend_rep4`, `causal_dend_merged_rep4`, `hand_past_s2/s3`, `hand_past_rep4_s1-3`, `nmf_past_s2/s3`, `nmf_cofire_past`, `A_causal`(empty) | 12 runs, 16.6G | Past-only with hand masks costs +35–45% background (.82 / 18.7 vs .86 / 13.8). With NMF footprints it costs nothing: `nmf_cofire_past` 1.04 / 9.7 / 77 (STATE 2026-11-01; json) | YES (variant) | json KEEP → `architecture_variants/past_only_causal/`; tifs + `stageA_T_causal_00017.tif` JUNK; `A_causal` JUNK | |
| ↳ U-Net temporal branch: `unet_k4_hand`, `unet_k4_nmfco`, `unet_k30_hand` | 3 runs, 4.1G | U-Net keeps spike height (.90) but has ~3× the background (31 vs 10) (session 2026-11-13, 11-17 entry) | YES (variant) | json KEEP → `architecture_variants/unet_temporal_branch/`; tifs JUNK | |
| ↳ kernel: `k_k1_5` / `k_ctl_k3` / `k_kall_5` | 1.4G | See §1.5 | `k_k1_5` yes | `k_k1_5` json KEEP → `architecture_variants/kernel_5x5/`; tif JUNK; the other two JUNK | Cancelled |
| ↳ patch 8: `p8_hand`, `p8_dend_rep4`, `A_p8`(empty) + `outputs/dend_eval_*.json` | <1M | Patch 8 = no dendrite gain; the patch grid just moves to 8 px (STATE 2026-11-01) | no | ARCHIVE; `A_p8` JUNK | Closed negative |
| ↳ `bs4_dend_merged_rep4` | <1M | Smaller blind spot (7x7): gate failed, bg 33.8 vs 12.2 (STATE 2026-11-04) | no | ARCHIVE | Closed |
| ↳ `flash_cofire_rep5`, `flash_halo2/8`, `flash_halo32`(lock only) | <1M | Halo price against the flash. `flash_halo2` has the best Run12 numbers on file (.97 / 6.5 / d' 108), but no strength was ever chosen: halo32 and the scoring job died at the quota | no (open lead) | ARCHIVE; `flash_halo32` JUNK | Unfinished; flag as an open lead |
| ↳ `split_*`, `split2_*`, `fsig_*` | <1M | Leak tests: splitting the cell terms = negative (.62) (STATE 2026-11-11) | no | ARCHIVE | |
| ↳ `hand/nmf_{tsal2,long9,cover50,k8win}`, `nmf_iter1_*`, `nmf_regions_rep4`, `nmf_merged_rep0` | <1M | Prof-feedback recipe probes. The k8win runs are mislabelled (§1.6) | no | ARCHIVE | |
| ↳ `outputs/realtime/bench_*.json` | 22K | Speed: tiny p16 at 4.3–4.7 ms per frame; keeps up with 440 Hz after `torch.compile` (STATE 2026-11-01) | YES (causal) | KEEP → `past_only_causal/` | |
| ↳ `outputs/footprints_dend_merged`, `..._regions` | 15M | Merged footprints (9) used by `dend_merged_rep4`; the regions variant | partly | merged → `mask_types/nmf_footprints` (why merge); regions ARCHIVE | |
| ↳ `outputs/visual/` | 4.5M | Blotch check: overlapping footprints paint blotches; merging fixes them (ROI 7 texture 290 → 80) | YES (why merge) | KEEP → `mask_types/nmf_footprints/why_merge/` | |
| ↳ 103 `run.lock` files | 0 | Locks | – | JUNK | |
| `2026-11-01_roi_count_curves` [roicount_20261101] | 4.9M | How many hand cells are needed. Held-out ROI 7 amp: k1 .58 → k8 .84 → k18 .88. d' flat after k=4–8 (`roicount_summary.json`, `roicount_curves.png`) | YES (summary) | **MERGE** with `do_masks_generalise` → `mask_types/subset_of_cells/` | Same question |
| ↳ `outputs/roi_event_counts_traces.npz` | 4.8M | Trace cache | – | JUNK | Cache |
| `2026-11-20_do_masks_generalise_to_other_cells` [maskstats_20261120] | 3.6M | Bootstrap stats over the gen/gen2 runs: spike-peak-in-right-frame fraction none .38 → k4 .61 → k8 .69 → all others .85 → own mask .92 (`mask_stats.json`) | YES (summary) | **MERGE** → `mask_types/subset_of_cells/` | Same question |
| ↳ `outputs/traces_cache.pkl` | 3.3M | Cache | – | JUNK | |
| `2026-11-17_unet_vs_transformer` [unet_20261117] | 261K | Stage-by-stage transformer vs U-Net figure + json | YES (variant) | MERGE → `architecture_variants/unet_temporal_branch/`; `stages.lock` JUNK | |
| `2026-09-17_coverage` [coverage_20260917] | 121K | Scripts only. Sep-17 A/B/C overlap-decoder test (old big model); results deleted (`EXPERIMENTS_ARCHIVE.md` §coverage) | no | ARCHIVE | No outputs |
| `2026-10-29_whole_acq17` [whole_20261029] | 6.5K | Scripts only. Showed that acq-17-only conclusions do not carry over to 16 recordings; results deleted (`EXPERIMENTS_ARCHIVE.md` l.1019) | no | ARCHIVE | No outputs; outputs sitting in scripts (`fit_lab_weights.log`) |

### 4_cell_masks (13 GiB)

| path | size | what it is / finding | story? | verdict | reason |
|---|---|---|---|---|---|
| `2026-09-25_cellpose_auto_masks` [auto_roi_20260925 + ep2recipe_20260925 + auto_roi_train] | 12G | Cellpose cyto3 automatic masks (Run12: 26 raw-mean / 18 background-corrected regions) and the per-recording ep2 recipe trained with them (old big model). This is the **only** Cellpose variant | YES (mask type 3) | KEEP masks + scores → `mask_types/cellpose_masks/`; movies JUNK | |
| ↳ `outputs/auto_roi_20260925/` | 4.8M | Masks, overlay, `RESULTS.json` | yes | KEEP | |
| ↳ `outputs/ep2recipe_20260925/auto_masks/` | 7.7M | Per-recording Cellpose masks for run11/12/16 | yes | KEEP | |
| ↳ `outputs/ep2recipe_20260925/pr_run{11,12,16}_00017_denoised.tif`, `acq17*_ep3_*.tif`, `autobg_denoised_00017.tif` | 8.9G | 6 movies | – | JUNK (score `pr_run12` first, §1.3) | |
| ↳ `outputs/ep2recipe_20260925/pages/` | 3.1G | 7 dashboard variants (lite html + mp4) | no | JUNK | Superseded dashboards |
| ↳ `outputs/ep2recipe_20260925/score_doublets.py` | 2.5K | **Code inside outputs** | – | Move to `scripts/` | |
| ↳ `scripts/ep2recipe_20260925/` | 60K | `auto_masks.py`, `train/pr/infer.sbatch` | yes | KEEP → `cellpose_masks/scripts` | |
| ↳ `scripts/auto_roi_train_20260925/` | 0.4M | Scratch-R auto vs manual mask arms (EXPERIMENT.md). Results deleted; no verdict recorded | no | ARCHIVE | Dead branch |
| ↳ `outputs/ep2recipe_20260925/autobg_checkpoint.json` | 0.5K | Points to the old `support_transformer/` path | – | ARCHIVE | |
| `2026-10-30_nmf_footprints` [footprints_20261030] | 240M | Spike-band NMF footprint builder (`nmf_footprints*.py`, `cell_filter.py`, `dendrite/`) and every footprint set it produced (K30/40/50/60, sharp, acq17-only, dff, z3/z4) | code YES | KEEP code + `run12_dend_z4` → `mask_types/nmf_footprints/`; ARCHIVE the variant sets | Only the z4 chain is used |
| ↳ `outputs/run12_dend_z4` | 5.7M | Source of the final Run12 co-firing footprints | yes | KEEP → `final_model/footprints/sources/run12` | §1.2 |
| ↳ 23 other `outputs/<set>` folders (K40, K60, v2_*, run1x_*, v1_*_K30, sharp, acq17only, z3) | 225M | Variants and lineage | no | ARCHIVE; `nmf.lock` JUNK | |
| ↳ `outputs/runs/` (22) | 77K | Mask-free tiny/big runs (json only; movies already deleted) | no | ARCHIVE | |
| ↳ `outputs/dff`, `perrec_fig_cache` | 10M | Cache | – | JUNK | |
| ↳ `scripts/unblurred/*.npy,png` | 13.7M | **Outputs inside scripts** | – | ARCHIVE | |
| `2026-11-16_cofiring_footprints` [next_20261116] | 41M | `cofire.py`: merge footprints whose spikes co-fire; this fixed the flash. Also iterate-on-denoised, CNN figures, leak and timing scores | YES (how NMF masks are made) | KEEP `cofire.py` + `footprints_cofire/` → `mask_types/nmf_footprints/`; the rest is split | Mixed contents |
| ↳ `outputs/footprints_cofire/` | 4.6M | The Run12 final footprints (target of a symlink) | yes | KEEP → `final_model/footprints/run12` | |
| ↳ `outputs/iter1/` | 31M | Footprints rebuilt on the denoised movie (`nmf_iter1_*` runs); not adopted | no | ARCHIVE | |
| ↳ `outputs/cnn_*.png/svg/json` | 3.5M | How the CNN sees hand vs NMF masks | explainer | MERGE → `explainers/inside_the_model` | Explainer, not mask code |
| ↳ `outputs/dendrite_steps*`, `extra/leak/timing_final.json` | 2.4M | Figures for the dendrite steps + final checks | partly | figures KEEP with nmf_footprints; `dendrite_steps_cache.pkl` JUNK | |
| `2026-11-03_880hz_more_footprints` [fp880more_20261103] | 61K | Scripts only. More 880 Hz footprints (K60 ladder): +.04 amp, inside run-to-run spread (STATE 2026-11-03); outputs deleted | no | ARCHIVE | No outputs |

### 5_baselines (73 GiB)

| path | size | what it is / finding | story? | verdict | reason |
|---|---|---|---|---|---|
| `2026-11-13_baselines_vs_dencell_one_ruler` [support_cmp_20261113] | 4.2G | SUPPORT / DeepVID / CellMincer vs DenCell on the same ruler. Stock SUPPORT (Sep) keeps no spikes: amp .10 / .07 (`oneruler.json`, `baselines_graph.png`) | YES | KEEP json/png → `baselines/run12_one_ruler/` | Main baseline table |
| ↳ `outputs/conv/*_aligned.tif` | 4.1G | 3 re-aligned copies of baseline movies | – | **JUNK** | Duplicate intermediates |
| ↳ `scripts/` | 40K | Still reads old paths (§1.8) | yes | KEEP; fix paths | |
| `2026-11-13_support_retrain` [support_retrain_20261113] | 9.7G | Fair SUPPORT retrain on the DenCell input (bs3/5/7, 200 epochs). Best: amp .69, bg 359; DenCell: bg 9–13 (`RESULTS.md`) | YES | MERGE → `baselines/run12_one_ruler/` (`RESULTS.md` + `scores/`) | Same ruler, same question |
| ↳ `outputs/bs{3,5,7}/denoised_00017_ep199.tif` | 4.1G | 3 movies | – | JUNK | |
| ↳ `outputs/bs*/saved_models`, `resume.pt` | 4.7G | Checkpoints | – | ARCHIVE (or delete) | Only needed to re-infer |
| ↳ `outputs/smoke/` | 1.1G | Smoke tests (400-frame tif, models, `deadline`) | – | JUNK | |
| ↳ `RESULTS.md.lock`, `.lock`, `*.done`, `logs/` | – | Locks and logs | – | JUNK | |
| ↳ `scripts/source/` | 157K | Frozen upstream SUPPORT code | – | ARCHIVE | Third-party copy |
| `2026-10-14_deepvid_patchclamp_benchmark` [deepvid_edfig1_20261014] | 28G | Public DeepVID data with patch-clamp ground truth. The old DenCell recipe keeps whole-cell spike height (1.01×) but removes the least noise (SNR 1.5× vs SUPPORT 3.9×) (`scores_v2b/summary.md`) | YES (only ground-truth test), with caveat §1.7 | KEEP `scores_v2b/{summary.md,scores.json,scores_per_movie.csv,figures}` → `baselines/patchclamp_ground_truth/` | |
| ↳ `outputs/denoised_v2/` | 15G | 51 movies (ours, DeepVID ×3, SUPPORT, stage A) | – | JUNK | Can be made again |
| ↳ `outputs/denoised/` | 4.9G | v1 movies, superseded by v2 | – | JUNK | Duplicate |
| ↳ `outputs/dff_v2/` | 3.8G | dF/F movies | – | JUNK | |
| ↳ `outputs/pages*/`, `artifact/` | 3.9G | 5 dashboard variants + mp4 clips | – | JUNK (keep one if wanted) | Duplicated dashboards |
| ↳ `outputs/scores_v2/`, `scores_v2b/cache`, `scores_v2/cache` | 210M | Older scores + caches | – | JUNK | Superseded by v2b |
| ↳ `outputs/ephys`, `masks*`, `fp_nmf` | 14M | Ground-truth spikes and masks | yes | KEEP (small) | Needed to re-score |
| ↳ `scripts/deepvid/runs`, `smoke`, `devtest`; `scripts/ours/smoke`; `scripts/cellmincer/smoke` | 425M | **Outputs inside scripts** (72 DeepVID weight files, smoke movies) | – | ARCHIVE weights; JUNK smoke | |
| `2026-09-10_baseline_closure` [baseline_closure_20260910 + closure_20260911 + baselines_denoise] | 23G | Three overlapping Sep closure folders (old big model era): stock SUPPORT 500 epochs, CellMincer, DeepVID, "hybrid". No method passed the screen (`closure_20260911/REPORT.md`) | superseded by support_retrain + one_ruler | ARCHIVE; movies JUNK | Duplicated, old |
| ↳ `baselines_denoise/results_support_*_meeting_20260910` | 12G | ep455/499 + `commonaligned` movies (3 × 1.4 GB each), checkpoints | – | tifs JUNK; checkpoints ARCHIVE | The one_ruler table already holds the scores |
| ↳ `baselines_denoise/cellmincer_run12_pool10_ref80k` | 5.7G | CellMincer movies + model | – | tifs JUNK | Same files also in `2026-09_cellmincer_run12` |
| ↳ `closure_20260911/support_repair` | 4.7G | Movies + `latest.pt`; **code in outputs** (`infer.py`, `race_guard.py`) | – | ARCHIVE; tifs JUNK | |
| ↳ `*/source/`, `mplconfig/`, 9 empty dirs | small | Third-party copies, caches | – | ARCHIVE / JUNK | |
| `2026-09_cellmincer_run12` [cellmincer_run12] | 2.8G | CellMincer on Run12: about 1.4× noise cut at ~67% height (`RUN_STATUS.md`) | baseline row only | ARCHIVE; 2 tifs (2.8G) JUNK | Already in the one_ruler table |
| `2026-09_deepvid_ports` [deepvid_run12*, deepvidv2_reference_*] | 32M | 3 DeepVID port-audit checkpoints (buggy / fixed / faithful) + DeepVIDv2 reference run that never validated (STATE: startup failed) | no | ARCHIVE | Old port audit |
| `2026-11-13_caiman_cell_finding` [caiman_20261113] | 2.6G | Off-the-shelf cell finding fails on Run12 (VolPy 1–3 cells; CNMF-E 0–1 of 19); our NMF covers 11 (`RESULTS.md`) | YES (why NMF, not CaImAn) | **MERGE** with `nmf_vs_caiman` → `mask_types/nmf_footprints/vs_caiman/`; keep `RESULTS.md`, `tables.md`, overlays | Same question |
| ↳ `outputs/cnmfe/`, `volpy/`, `train_footprints/`, `nmf_acq17/` | 2.5G | Component weight tifs | – | ARCHIVE | |
| ↳ `scripts/logs/` | 138K | Logs | – | JUNK | |
| `2026-11-17_nmf_vs_caiman` [caiman_20261117] | 2.7G | Step-by-step fair comparison incl. CNMF on our input (`compare.html`; `RESULTS.md` is a stub, §1.4) | YES | **MERGE** → same folder; keep `compare.html`, `*_best.json`, `compare_*.json` | |
| ↳ `outputs/footprints/`, `step1_*`, `sweep*`, `volpy`, `p2` | 2.7G | Component sets + sweeps | – | ARCHIVE | |
| ↳ `scripts/logs/` (171 files), `scripts/tmpf4jbo_pd/` (empty), 3 empty `step1_post` dirs | 1.4M | Logs, empty folders | – | JUNK | |

### 6_explainers (0.9 GiB)

| path | size | what it is / finding | story? | verdict | reason |
|---|---|---|---|---|---|
| `2026-11-13_branch_split_gradients` [explain_20261113] | 657M | T/C branch split, IG per fusion channel, attention (E1–E5 figures). **No scripts here**; code in `archive/code/legacy/jobs/explain_20261113` | YES (inside the model) | KEEP figures + `summary.json`, `spread*.json`, gif → `explainers/inside_the_model/` | |
| ↳ `*_probe.pkl` (4 × 147M), `*.npz` (5) | 0.65G | Probe caches | – | **JUNK** | Cache |
| `2026-11-13_how_cnn_learns` [cnn_learn_20261113] | 15M | CNN learning A2 → B. Only `rc_learn.json` + `cnn_learn.pkl`; no scripts | YES | MERGE → `inside_the_model`; pkl + 2 locks JUNK | |
| `2026-11-20_is_transformer_an_average` [learn_20261120] | 1.7M | "Is the transformer just averaging 8 frames?" No: `not_an_average*.png`, `learn*.json` | YES | MERGE → `inside_the_model`; locks JUNK | |
| `2026-11-20_embeddings_probes` [embed_20261120] | 165M | Probes / t-SNE, hand vs NMF representations | YES | MERGE → `inside_the_model`; `reps_*.npz` (168M) JUNK | |
| `2026-11-20_weight_moves` [wmove_20261120] | 250K | How far each layer's weights move during training | YES | MERGE → `inside_the_model` | |
| `2026-11-20_visual_explainer_figures` [viz_20261120] | 9.6M | viz1–6 figures (attention, CNN filters, decoder, film assets) | YES | MERGE → `inside_the_model`; FLATTEN `film_assets` + `film_assets2` into one folder | |
| `2026-11-11_nmf_films` [nmf_math + nmf_video] | 17M | Data for the NMF explainer films. No scripts (code in `archive/code/legacy/jobs/nmf_*`) | YES | KEEP → `explainers/nmf_explained/`; FLATTEN the 2 subfolders | |
| `2026-11-13_prof_feedback_figures` [prof_figs_20261113] | 19M | Prof-feedback figures. `timing.json` = KEY: masks on other cells transfer timing and shape but not height (session 2026-11-13 l.222) | partly | `timing.json` + `masks_generalise.*` + `included_vs_excluded*` → `mask_types/subset_of_cells/`; rest KEEP as `explainers/prof_feedback_figures/`; stray Screenshot JUNK | |
| `2026-09-10_meeting_audits` [meeting_20260910] | 361K | Scripts only (Sep-10 audits, dashboards, hybrid) | no | ARCHIVE | Old era, no outputs |
| `2026-09-17_multifov_audits` [multifov_20260917] | 597K | Scripts only (multi-FOV corpus / recon audits) | no | ARCHIVE | No outputs |
| `2026-09-23_sim_review` [sim_review_20260923] | 71K | Scripts only (simulation review browser); 3 job-id txt files | no | ARCHIVE | No outputs |

Junk found across all of experiments/:
- 272 `*.lock` files + 6 `locks/` folders
- 7 `.bak` files
- 45 `__pycache__` folders (3.4 MB) and 4 `mplconfig/` folders
- 20 empty folders
- 267 log files

---

## 3. Proposed clean experiments/ tree

Readable names, no bare dates; dates go in each README line. Everything not listed goes to `archive/experiments/<old name>/`.

```
experiments/
├── README.md                       one line per folder: question → answer → where the numbers are
├── final_model/                    DenCell, co-firing NMF footprints, all 8 lab recordings (from best_20261123)
│   ├── scripts/                    ds_best.sh, cofire_any.py, fp/train.sbatch, flash_any.py (+ dend880 scripts)
│   ├── footprints/                 final co-firing footprints per recording + sources/ (dend_z4 inputs, 67 MB, real copies)
│   └── scores/                     best_* summaries + fill-ins: run16 & v1_330 (11-Nov), v1_880 (dendrite run); missing v1_440
├── mask_types/                     hand vs NMF vs Cellpose vs none: the masks enter training only
│   ├── run12_hand_vs_nmf_vs_none/  hand19_rep4, nmf_cofire_rep4, dend_merged_rep4, rc_k0, seed repeats (json only)
│   ├── by_recording/               11-Nov summary.md + scores.csv: hand / NMF / Cellpose / mask-free per recording
│   ├── nmf_footprints/             builder code (NMF → cell filter → dendrite → co-fire merge), why_merge figures, vs_caiman
│   ├── cellpose_masks/             Cellpose masks + ep2-recipe scripts + scores (old big model only)
│   └── subset_of_cells/            ROI-count curves + mask-generalisation stats + timing.json (58 runs archived)
├── architecture_variants/          one change to the network, same tiny Run12 pipeline
│   ├── past_only_causal/           causal runs (json) + real-time speed bench
│   ├── unet_temporal_branch/       U-Net vs transformer figure + 3 runs (json)
│   └── kernel_5x5/                 k_k1_5 result + blind-spot check (ctl / all-5x5 cancelled)
├── baselines/
│   ├── run12_one_ruler/            SUPPORT (retrained), DeepVID, CellMincer vs DenCell on the same ruler
│   └── patchclamp_ground_truth/    public DeepVID data with ephys: scores_v2b, ephys, masks (old recipe)
├── pi_questions/                   branches/fusion mismatch, layer-1 filters, prediction-error definitions, figures
└── explainers/
    ├── inside_the_model/           branch split, CNN learning, not-an-average, embeddings, weight moves, viz figures
    ├── nmf_explained/              NMF film data
    └── prof_feedback_figures/      Nov-13 professor-feedback figures
```

Shared driver: `tiny_pipe.sbatch` (+ `submit.sh`) → `code/pipelines/run12_tiny/`. It is used by mask_types, architecture_variants
and subset_of_cells. The kernel `submit.sh` hard-codes its current path.

**Size that stays in the main tree: about 0.25 GiB.**

| part | approx. size |
|---|---|
| final_model | 120 MB |
| mask_types | 35 MB |
| explainers | 60 MB |
| pi_questions | 4 MB |
| baselines | 7 MB |
| architecture_variants | 1 MB |

**About 298.7 of 299 GiB leaves:**
- **about 281 GiB is JUNK** to delete (movies, dashboards, caches);
- **about 17 GiB goes to the ARCHIVE**: baseline checkpoints (~10 GiB), CaImAn component sets (~5 GiB), footprint variants and old code.

---

## 4. Junk + large-file list (GiB)

| what | where | size | verdict |
|---|---|---|---|
| 78 tiny-run denoised movies (`denoised_00017_ep2.tif`, 1.4 GB each; 58 of them subset-of-cells = 80.1 GiB) | `3_ablations/2026-11-01_tiny_pipeline_ablations/outputs/runs/*/` | 107.8 | JUNK |
| V1 frame-rate stage A/B movies (8) + 880 Hz fs movie | `1_final_model/2026-10-28_v1_frame_rates/outputs/` | 56.0 | JUNK |
| 11-Nov per-recording movies (cur_*, hand_v1_440, hand_er0_v1_440) | `1_final_model/2026-11-11_nmf_recipe_all_data/outputs/runs/` | 43.1 | JUNK (keep json) |
| Patch-clamp benchmark movies (`denoised_v2` 15, `denoised` 4.9, `dff_v2` 3.8) | `5_baselines/2026-10-14_deepvid_patchclamp_benchmark/outputs/` | 22.6 | JUNK |
| Sep baseline closure movies | `5_baselines/2026-09-10_baseline_closure/outputs/` | 17.8 | JUNK |
| Sep baseline checkpoints (.pth / .pt) | same | 4.3 | ARCHIVE |
| Cellpose ep2-recipe movies (6) | `4_cell_masks/2026-09-25_cellpose_auto_masks/outputs/ep2recipe_20260925/` | 8.9 | JUNK (score `pr_run12` first) |
| Dashboard page variants (html + mp4) | `.../ep2recipe_20260925/pages` 3.1 + `.../deepvid_patchclamp_benchmark/outputs/pages*,artifact` 3.9 | 7.0 | JUNK (already in `presentation/dashboard`) |
| 880 Hz dendrite movies | `1_final_model/2026-11-02_880hz_dendrites/outputs/runs/` | 6.35 | JUNK |
| SUPPORT retrain movies 4.1 + smoke 1.1 | `5_baselines/2026-11-13_support_retrain/outputs/` | 5.2 | JUNK |
| SUPPORT retrain checkpoints | same, `bs*/saved_models`, `resume.pt` | 4.7 | ARCHIVE |
| Re-aligned baseline copies | `5_baselines/2026-11-13_baselines_vs_dencell_one_ruler/outputs/conv/` | 4.1 | JUNK |
| CellMincer movies | `5_baselines/2026-09_cellmincer_run12/outputs/cellmincer_ref80k/` | 2.8 | JUNK |
| CaImAn component weights + footprint sets | `5_baselines/2026-11-13_caiman_cell_finding/outputs/{cnmfe,...}` 2.5 + `2026-11-17_nmf_vs_caiman/outputs/footprints,...` 2.7 | 5.2 | ARCHIVE |
| Probe / embedding caches (`*_probe.pkl` 4 × 147 MB, `*.npz`, `reps_*.npz`, `cnn_learn.pkl`) | `6_explainers/2026-11-13_branch_split_gradients`, `2026-11-20_embeddings_probes`, `2026-11-13_how_cnn_learns` | 0.84 | JUNK |
| DeepVID per-movie weights + smoke outputs inside `scripts/` | `5_baselines/2026-10-14_deepvid_patchclamp_benchmark/scripts/{deepvid,ours,cellmincer}` | 0.42 | ARCHIVE weights / JUNK smoke |
| Footprint variant sets (23) | `4_cell_masks/2026-10-30_nmf_footprints/outputs/` | 0.22 | ARCHIVE |
| 11-Nov `fp/` (except dend_z4 sources) | `1_final_model/2026-11-11_nmf_recipe_all_data/outputs/fp/` | 0.2 | ARCHIVE |
| Small caches: `traces_cache.pkl` 3.3M, `roi_event_counts_traces.npz` 4.8M, `dendrite_steps_cache.pkl` 1.2M, `unblurred_maps*.npy` 2–5M, `scores_v2*/cache` 178M | several | 0.2 | JUNK |
| Partial / cancelled runs: `k_ctl_k3`, `k_kall_5`, `flash_halo32`, `A_causal`, `A_p8`, `best_v1_330`, `best_v1_440`, 11-Nov `blob/er0/nocell/rep2` (7) | runs folders | 0 | JUNK |
| 272 `*.lock` + 6 `locks/`; 7 `.bak` (4 × `tiny_pipe.sbatch.bak_*`, `train.sbatch.bak_20261113`, `build_dashboard.py.bak_20261029`, `pi_diagram.py.bak_v1`); 45 `__pycache__`; 4 `mplconfig`; 20 empty dirs (e.g. `tgate_20261029`, `scripts/tmpf4jbo_pd`); 267 logs; `Screenshot 2026-11-16 ...png` | everywhere | <0.01 | JUNK |
| Code living in outputs | `ep2recipe_20260925/score_doublets.py`, `closure_20260911/support_repair/{infer,race_guard}.py`, `*/source/` frozen upstream copies | small | move to scripts / ARCHIVE |
| Outputs living in scripts | `v1_frame_rates/scripts/score/` (30 json/png/log), `nmf_footprints/scripts/unblurred/` (13.7M), `deepvid_patchclamp/scripts/*/runs,smoke` (425M), `*/scripts/logs/` (caiman ×2, support_retrain), `*.log` in tiny / whole / roicount scripts | 0.44 | ARCHIVE / JUNK |
| Experiments with no outputs | `coverage`, `whole_acq17`, `880hz_more_footprints`, `kernel_size` (outputs in tiny runs), `meeting_audits`, `multifov_audits`, `sim_review` | <1M | ARCHIVE (kernel → MERGE) |
| Outputs with no scripts | `branch_split_gradients`, `how_cnn_learns`, `nmf_films` (code in `archive/code/legacy/jobs/`), Sep baselines | – | note in README |

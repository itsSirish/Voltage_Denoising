# Model checkpoint catalog — `models/` (2026-12-02)

Read-only inventory of all 210 folders in `/scratch/vsp7230/Voltage_Denoising/models/` (282 GiB by file bytes),
built from `ls`/`du`/`stat` and the job scripts, submission logs and session notes. No checkpoint was opened. The
machine-readable version is `docs/MODELS_CATALOG_20261202.tsv`, one row per folder: size, files, newest date, recording,
stage, category, pipeline, results, purpose, and the file:line each claim comes from.

## Naming scheme (checked against the scripts)

`sf_` marks runs of the `support_transformer` training code, now `dencell/` (DenCell). `models/` used to be
`support_transformer/results`; see PATHS.md:229. Recordings: `run11/run12/run14/run16` are the 440 Hz lab sessions
(acqs 1–16 train, 17 held out). `v1_330/440/608/880` (or `v1_330Hz_00006`…) are the single-recording V1 frame-rate
series (acq 00006/00001/00002/00003); the model trains and tests on the same acquisition. `dvid`/`dvid2`/`dvidnmf` are
DenCell trained on each public DeepVID ED-Fig1 movie (00101–00112): `dvid` = v1 input, `dvid2` = dark-subtracted v2
input (`pr_v2.sbatch:17`). Stages, from `pipelines/final/best_20261123/train.sbatch:27-43`:
- **A** (`_A_`, `blindA`): temporal transformer only, blind centre frame, pixel loss, no masks.
- **A2**: adds the blind-spot CNN (`spatial_blind`, bs_radius 2), pixel loss only. Masks are used only to sample event frames.
- **B** (`_B`, `ep2B`): bs_radius 5, cell trace/amp terms (`roi_trace_w 2`, `roi_amp_w 1`) and the spike sampler.

`ep2` is the August shipped model, `sf_run12_lg_pen05` epoch 2. In that name, `lg_*` are the 10-epoch lever runs and
`pen05` is spatial_pen 0.5 (EXPERIMENTS_ARCHIVE.md:131-139). `ep2B`/`blindA` mean "the ep2 recipe's stage B / blind
stage A". `pr` means per-recording, random init (`pipelines/masks/ep2recipe_20260925/pr.sbatch:11`). `tiny` is the 7.7M
transformer (dim 96, depth 2) trained on 16 acqs. The big 121M model (dim 768, depth 12) is used per recording.

In the 2026-11-01 ablation family (`sf_run12_abl_<NAME>_{A2,B}_20261101`, built by `tiny_pipe.sbatch:53`), the
`_20261101` suffix is the family date, not the training date. Runs trained up to 11-20 carry it.
- Mask and sampler terms: `hand`/`hand19` = all 19 hand ROIs; `rc_k<n>` = ROI-count with n hand ROIs in the loss
  (ROI 7 held out), random orders `a`/`b`; `rep4` = event_repeat 4 (VD_ER=4).
- Footprints: `nmf`/`dend`/`dend_merged`/`cofire`/`nmfco` = NMF footprint masks (dendrite z4, overlap-merged 14→9,
  co-firing merge).
- Window: `causal`/`past` = past-only window t-8..t.
- Mask-generalisation test: `gen`/`gen2_f<fold>_k<n>_d<draw>` / `_kall_s<seed>`; `k0` = no masks, `k19` = own masks.
- Backbone: `unet_k4`/`unet_k30` = U-Net replacing the transformer.

`sf_all_cur_*` is the 11-11 "current recipe" on all lab data. `sf_best_<DS>_A2` plus `sf_best_best_<DS>_B` (VAR=best,
NAME=best_<DS>) is the 11-23 all-data best recipe.

**ACTIVE:** no `sf_run12_abl_k_*` folder exists yet. Jobs 25475844/45/46 (`vd_abl_k_ctl_k3`, `k_k1_5`, `k_kall_5`) are
PENDING (squeue 2026-12-02), from `pipelines/ablations/kernel_20261202/submit.sh:13-16`. They will create
`sf_run12_abl_k_{ctl_k3,k1_5,kall_5}_{A2,B}_20261101`. Do not move `models/` or `sf_run12_smallT_tiny_A_20261030`
(their shared stage A) while they run.

## Summary by category

| Category | Folders | Size (GiB) | of which last.ckpt | of which model_best.pth |
|---|---|---|---|---|
| final | 32 | 49.5 | 4.3 | 7.2 |
| meeting-model | 4 | 0.7 | 0.2 | 0.1 |
| ablation | 82 | 26.2 | 9.1 | 3.9 |
| footprints-test | 2 | 0.2 | 0 | 0.1 |
| causal | 15 | 2.6 | 0.7 | 0.4 |
| baseline-compare | 8 | 3.6 | 0 | 0 |
| public-data | 62 | 193.3 | 0 | 26.2 |
| superseded | 5 | 6.0 | 0 (+4.1 GiB denoised .tif) | 0.5 |
| unknown | 0 | – | – | – |
| **total** | **210** | **282.2** | **14.3** | **38.4** |

### Checkpoints that reported results depend on

- **Meeting model (2026-11 meeting; PI pages 2026-12-02):** A `sf_run12_smallT_tiny_A_20261030/model_5.pth` →
  A2 `sf_run12_abl_rc_k19_A2_20261101/model_2.pth` (pi_filters uses its `model_best.pth`) →
  B `sf_run12_abl_hand19_rep4_B_20261101/model_2.pth` (`pipelines/explain/pi_20261202/pi_common.py:16`;
  wmove/viz4 also read A model_0–5, A2 model_0–2, B model_0–2).
- **Other explain/meeting figures:**
  - `sf_run12_abl_nmf_cofire_rep4_B_20261101/model_2.pth`, `sf_run12_abl_rc_k0_A2_20261101/model_2.pth`,
    `sf_run12_abl_gen_k0_s1_B_20261101/model_2.pth`, `sf_run12_abl_gen_f1_kall_s1_B_20261101/model_2.pth`
    (`embed2.py:32-37`).
  - `sf_run12_abl_causal_hand_B_20261101/model_2.pth` (`pi_mismatch.py:136`).
  - `sf_run12_unet_k4_A_20261117/model_5.pth` (`learn.py:32`).
  - `sf_best_best_run12_B_20261123/model_5.pth` (`pi_filters.py:17`).
- **All-data best (README "best per recording"):** `sf_best_best_{run11,run12,run14}_B_20261123/model_{2,5,9}.pth`,
  `sf_best_best_v1_608_B_20261123/model_{3,5,9}.pth`, `sf_best_best_v1_440_B_20261123/model_3.pth`, each with its
  `norm.npz`. `summary.json` records no chosen epoch. Init chain: `sf_best_<DS>_A2_20261123/model_2.pth` ←
  `sf_run12_smallT_tiny_A_20261030/model_5.pth`, `sf_run1{1,4}_maskfree_tiny_A_20261030/model_5.pth`, or
  `sf_v1_{330,440,608}Hz_*_blindA/model_9.pth`.
- **Where sf_best has no stage B:** run16 and v1_330 use `sf_all_cur_{run16,v1_330}_B_20261111`. v1_880 uses
  `sf_v1_880_d880_dend_merged_rep4_B_20261102` (A from `sf_v1_880Hz_00003_blindA/model_9.pth`).
- **README comparators:**
  - Cellpose masks: `sf_pr_run{11,12,16}_00017_ep2B/model_3.pth` and `sf_run12_lg_pen05_autobg/model_0.pth`.
  - No masks: `sf_run12_abl_rc_k0_*`.
  - Mask statistics (`maskstats_20261120`): all 46 `gen`/`gen2` stage-B folders.

## Folders

### final (32 folders)

#### final / run11

| Folder | Size | Stage | Files | Newest | Results | Purpose |
|---|---|---|---|---|---|---|
| `sf_all_cur_run11_A2_20261111` | 123M | A2 | model_{0,1,2}.pth(31M each) event_flags_roi.npz model_best.pth(31M) norm.npz | 2026-11-11 | results/alldata_20261111/runs/cur_run11 | 2026-11-11 'current recipe' (merged NMF footprints, ER4) on run11, stage A2; README 'best per recording'; compared as old_merged_footprints in best_20261123 |
| `sf_all_cur_run11_B_20261111` | 123M | B | model_{0,1,2}.pth(31M each) event_flags_roi.npz model_best.pth(31M) norm.npz | 2026-11-11 | results/alldata_20261111/runs/cur_run11 | 2026-11-11 'current recipe' (merged NMF footprints, ER4) on run11, stage B; README 'best per recording'; compared as old_merged_footprints in best_20261123 |
| `sf_best_best_run11_B_20261123` | 92M | B | model_{2,5,9}.pth(31M each) norm.npz | 2026-11-23 | results/best_20261123/runs/best_run11 | All-data best recipe stage B (run11): cofire NMF footprints, ER4, 10 epochs on node TMPDIR; only eval epochs copied back (no model_best/last.ckpt) |
| `sf_best_run11_A2_20261123` | 213M | A2 | model_{0,1,2}.pth(31M each) a2.lock event_flags_roi.npz last.ckpt(90M) model_best.pth(31M) norm.npz | 2026-11-23 | results/best_20261123/runs/best_run11 | All-data best recipe stage A2 (run11): + blind-spot CNN, pixel loss, cofire footprints as event sampler, full frames, 3 epochs; init for sf_best_best_run11_B |
| `sf_run11_maskfree_tiny_A_20261030` | 212M | A | model_{0,1,2,3,4,5}.pth(30M each) model_best.pth(30M) norm.npz | 2026-10-30 | results/footprints_20261030/runs/maskfree_run11_cell | Mask-free tiny stage A for run11 (16 acqs); init (model_5) of sf_all_cur_run11_* and sf_best_run11_A2 |

#### final / run12

| Folder | Size | Stage | Files | Newest | Results | Purpose |
|---|---|---|---|---|---|---|
| `sf_best_best_run12_B_20261123` | 92M | B | model_{2,5,9}.pth(30M each) norm.npz | 2026-11-23 | results/best_20261123/runs/best_run12 | All-data best recipe stage B (run12): cofire NMF footprints, ER4, 10 epochs on node TMPDIR; only eval epochs copied back (no model_best/last.ckpt) |
| `sf_best_run12_A2_20261123` | 212M | A2 | model_{0,1,2}.pth(30M each) a2.lock event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz | 2026-11-23 | results/best_20261123/runs/best_run12 | All-data best recipe stage A2 (run12): + blind-spot CNN, pixel loss, cofire footprints as event sampler, full frames, 3 epochs; init for sf_best_best_run12_B |

#### final / run14

| Folder | Size | Stage | Files | Newest | Results | Purpose |
|---|---|---|---|---|---|---|
| `sf_all_cur_run14_A2_20261111` | 122M | A2 | model_{0,1,2}.pth(30M each) event_flags_roi.npz model_best.pth(30M) norm.npz | 2026-11-11 | results/alldata_20261111/runs/cur_run14 | 2026-11-11 'current recipe' (merged NMF footprints, ER4) on run14, stage A2; README 'best per recording'; compared as old_merged_footprints in best_20261123 |
| `sf_all_cur_run14_B_20261111` | 122M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz model_best.pth(30M) norm.npz | 2026-11-11 | results/alldata_20261111/runs/cur_run14 | 2026-11-11 'current recipe' (merged NMF footprints, ER4) on run14, stage B; README 'best per recording'; compared as old_merged_footprints in best_20261123 |
| `sf_best_best_run14_B_20261123` | 92M | B | model_{2,5,9}.pth(30M each) norm.npz | 2026-11-23 | results/best_20261123/runs/best_run14 | All-data best recipe stage B (run14): cofire NMF footprints, ER4, 10 epochs on node TMPDIR; only eval epochs copied back (no model_best/last.ckpt) |
| `sf_best_run14_A2_20261123` | 212M | A2 | model_{0,1,2}.pth(30M each) a2.lock event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz | 2026-11-23 | results/best_20261123/runs/best_run14 | All-data best recipe stage A2 (run14): + blind-spot CNN, pixel loss, cofire footprints as event sampler, full frames, 3 epochs; init for sf_best_best_run14_B |
| `sf_run14_maskfree_tiny_A_20261030` | 211M | A | model_{0,1,2,3,4,5}.pth(30M each) model_best.pth(30M) norm.npz | 2026-10-30 | results/footprints_20261030/runs/maskfree_run14_cell | Mask-free tiny stage A for run14 (16 acqs); init (model_5) of sf_all_cur_run14_* and sf_best_run14_A2 |

#### final / run16

| Folder | Size | Stage | Files | Newest | Results | Purpose |
|---|---|---|---|---|---|---|
| `sf_all_cur_run16_A2_20261111` | 124M | A2 | model_{0,1,2}.pth(31M each) event_flags_roi.npz model_best.pth(31M) norm.npz | 2026-11-11 | results/alldata_20261111/runs/cur_run16 | 2026-11-11 'current recipe' (merged NMF footprints, ER4) on run16, stage A2; README 'best per recording'; compared as old_merged_footprints in best_20261123 |
| `sf_all_cur_run16_B_20261111` | 124M | B | model_{0,1,2}.pth(31M each) event_flags_roi.npz model_best.pth(31M) norm.npz | 2026-11-11 | results/alldata_20261111/runs/cur_run16 | 2026-11-11 'current recipe' (merged NMF footprints, ER4) on run16, stage B; README 'best per recording'; compared as old_merged_footprints in best_20261123 |
| `sf_run16_maskfree_tiny_A_20261030` | 214M | A | model_{0,1,2,3,4,5}.pth(30M each) model_best.pth(30M) norm.npz | 2026-10-30 | results/footprints_20261030/runs/maskfree_run16_cell | Mask-free tiny stage A for run16 (16 acqs); init (model_5) of sf_all_cur_run16_* and sf_best_run16_A2 |

#### final / v1_330

| Folder | Size | Stage | Files | Newest | Results | Purpose |
|---|---|---|---|---|---|---|
| `sf_all_cur_v1_330_A2_20261111` | 1.9G | A2 | model_{0,1,2}.pth(469M each) event_flags_roi.npz model_best.pth(469M) norm.npz | 2026-11-11 | results/alldata_20261111/runs/cur_v1_330 | 2026-11-11 'current recipe' (merged NMF footprints, ER4) on v1_330, stage A2; README 'best per recording'; compared as old_merged_footprints in best_20261123 |
| `sf_all_cur_v1_330_B_20261111` | 2.3G | B | model_{0,1,2,3}.pth(469M each) event_flags_roi.npz model_best.pth(469M) norm.npz | 2026-11-12 | results/alldata_20261111/runs/cur_v1_330 | 2026-11-11 'current recipe' (merged NMF footprints, ER4) on v1_330, stage B; README 'best per recording'; compared as old_merged_footprints in best_20261123 |
| `sf_best_v1_330_A2_20261123` | 2.8G | A2 | model_{0,1}.pth(469M each) a2.lock event_flags_roi.npz last.ckpt(1398M) model_best.pth(469M) norm.npz | 2026-11-23 | results/best_20261123/runs/best_v1_330 | All-data best recipe stage A2 (v1_330): + blind-spot CNN, pixel loss, cofire footprints as event sampler, full frames, 3 epochs; init for sf_best_best_v1_330_B; NO stage-B folder exists and results has only run.lock (B never finished) |
| `sf_v1_330Hz_00006_blindA` | 5.1G | A | model_{0,1,2,3,4,5,6,7,8,9}.pth(469M each) model_best.pth(469M) norm.npz | 2026-10-28 | results/v1rates_20261028 | Per-recording stage A (blind temporal transformer, 10 epochs, big 121M) for V1 rate series; init (model_9) of sf_all_cur_v1_*, sf_best_v1_*, d880 |

#### final / v1_440

| Folder | Size | Stage | Files | Newest | Results | Purpose |
|---|---|---|---|---|---|---|
| `sf_all_cur_v1_440_A2_20261111` | 1.9G | A2 | model_{0,1,2}.pth(466M each) a2.lock event_flags_roi.npz model_best.pth(466M) norm.npz | 2026-11-13 | results/alldata_20261111/runs/cur_v1_440 | 2026-11-11 'current recipe' (merged NMF footprints, ER4) on v1_440, stage A2; README 'best per recording'; compared as old_merged_footprints in best_20261123 |
| `sf_all_cur_v1_440_B_20261111` | 2.3G | B | model_{0,1,2,3}.pth(466M each) event_flags_roi.npz model_best.pth(466M) norm.npz | 2026-11-11 | results/alldata_20261111/runs/cur_v1_440 | 2026-11-11 'current recipe' (merged NMF footprints, ER4) on v1_440, stage B; README 'best per recording'; compared as old_merged_footprints in best_20261123 |
| `sf_best_best_v1_440_B_20261123` | 467M | B | model_{3}.pth(466M each) norm.npz | 2026-11-23 | results/best_20261123/runs/best_v1_440 | All-data best recipe stage B (v1_440): cofire NMF footprints, ER4, 10 epochs on node TMPDIR; only eval epochs copied back (no model_best/last.ckpt); results folder has only run.lock (scoring never finished) |
| `sf_best_v1_440_A2_20261123` | 3.2G | A2 | model_{0,1,2}.pth(466M each) a2.lock event_flags_roi.npz last.ckpt(1393M) model_best.pth(466M) norm.npz | 2026-11-23 | results/best_20261123/runs/best_v1_440 | All-data best recipe stage A2 (v1_440): + blind-spot CNN, pixel loss, cofire footprints as event sampler, full frames, 3 epochs; init for sf_best_best_v1_440_B |
| `sf_v1_440Hz_00001_blindA` | 5.1G | A | model_{0,1,2,3,4,5,6,7,8,9}.pth(466M each) model_best.pth(466M) norm.npz | 2026-10-28 | results/v1rates_20261028 | Per-recording stage A (blind temporal transformer, 10 epochs, big 121M) for V1 rate series; init (model_9) of sf_all_cur_v1_*, sf_best_v1_*, d880 |

#### final / v1_608

| Folder | Size | Stage | Files | Newest | Results | Purpose |
|---|---|---|---|---|---|---|
| `sf_all_cur_v1_608_A2_20261111` | 1.9G | A2 | model_{0,1,2}.pth(464M each) event_flags_roi.npz model_best.pth(464M) norm.npz | 2026-11-11 | results/alldata_20261111/runs/cur_v1_608 | 2026-11-11 'current recipe' (merged NMF footprints, ER4) on v1_608, stage A2; README 'best per recording'; compared as old_merged_footprints in best_20261123 |
| `sf_all_cur_v1_608_B_20261111` | 2.3G | B | model_{0,1,2,3}.pth(464M each) event_flags_roi.npz model_best.pth(464M) norm.npz | 2026-11-11 | results/alldata_20261111/runs/cur_v1_608 | 2026-11-11 'current recipe' (merged NMF footprints, ER4) on v1_608, stage B; README 'best per recording'; compared as old_merged_footprints in best_20261123 |
| `sf_best_best_v1_608_B_20261123` | 1.4G | B | model_{3,5,9}.pth(464M each) norm.npz | 2026-11-23 | results/best_20261123/runs/best_v1_608 | All-data best recipe stage B (v1_608): cofire NMF footprints, ER4, 10 epochs on node TMPDIR; only eval epochs copied back (no model_best/last.ckpt) |
| `sf_best_v1_608_A2_20261123` | 3.2G | A2 | model_{0,1,2}.pth(464M each) a2.lock event_flags_roi.npz last.ckpt(1390M) model_best.pth(464M) norm.npz | 2026-11-23 | results/best_20261123/runs/best_v1_608 | All-data best recipe stage A2 (v1_608): + blind-spot CNN, pixel loss, cofire footprints as event sampler, full frames, 3 epochs; init for sf_best_best_v1_608_B |
| `sf_v1_608Hz_00002_blindA` | 5.0G | A | model_{0,1,2,3,4,5,6,7,8,9}.pth(464M each) model_best.pth(464M) norm.npz | 2026-10-29 | results/v1rates_20261028 | Per-recording stage A (blind temporal transformer, 10 epochs, big 121M) for V1 rate series; init (model_9) of sf_all_cur_v1_*, sf_best_v1_*, d880 |

#### final / v1_880

| Folder | Size | Stage | Files | Newest | Results | Purpose |
|---|---|---|---|---|---|---|
| `sf_v1_880Hz_00003_blindA` | 5.0G | A | model_{0,1,2,3,4,5,6,7,8,9}.pth(463M each) model_best.pth(463M) norm.npz | 2026-10-29 | results/v1rates_20261028 | Per-recording stage A (blind temporal transformer, 10 epochs, big 121M) for V1 rate series; init (model_9) of sf_all_cur_v1_*, sf_best_v1_*, d880 |
| `sf_v1_880_d880_dend_merged_rep4_A2_20261102` | 1.9G | A2 | model_{0,1,2}.pth(463M each) event_flags_roi.npz model_best.pth(463M) norm.npz | 2026-11-02 | results/dend880_20261102 | 880 Hz per-recording big model with merged dendrite NMF footprints + ER4 (stage A2); the only kept DenCell B for v1_880 (sf_best v1_880 never produced) |
| `sf_v1_880_d880_dend_merged_rep4_B_20261102` | 2.3G | B | model_{0,1,2,3}.pth(463M each) event_flags_roi.npz model_best.pth(463M) norm.npz | 2026-11-02 | results/dend880_20261102 | 880 Hz per-recording big model with merged dendrite NMF footprints + ER4 (stage B); the only kept DenCell B for v1_880 (sf_best v1_880 never produced) |

### meeting-model (4 folders)

#### meeting-model / run12

| Folder | Size | Stage | Files | Newest | Results | Purpose |
|---|---|---|---|---|---|---|
| `sf_run12_abl_hand19_rep4_B_20261101` | 214M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-13 | results/ablate_20261101/runs/hand19_rep4 | MEETING MODEL: stage B, all 19 hand ROIs, ER4, A2 = rc_k19_A2; model_2.pth used by explain/pi/viz/embed/wmove |
| `sf_run12_abl_nmf_cofire_rep4_B_20261101` | 212M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz | 2026-11-16 | results/ablate_20261101/runs/nmf_cofire_rep4 | NMF co-firing footprints stage B (ER4, A2 = dend_merged_rep4_A2); README 'NMF masks' model; model_2 used in embed2/pi_filters |
| `sf_run12_abl_rc_k19_A2_20261101` | 124M | A2 | model_{0,1,2}.pth(30M each) event_flags_roi.npz model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-01 | results/ablate_20261101/runs/rc_k19; results/roicount_20261101 | Stage A2 of the meeting chain (init of hand19_rep4, hand_s2/s3, hand_rep4_s3, hand_tsal2/long9); also ROI-count k=19 A2 |
| `sf_run12_smallT_tiny_A_20261030` | 211M | A | model_{0,1,2,3,4,5}.pth(30M each) model_best.pth(30M) norm.npz stageA.lock | 2026-11-01 | results/footprints_20261030/runs/smallT_tiny | Stage A of the meeting chain (A smallT_tiny_A -> A2 rc_k19 -> B hand19_rep4); also stage-A init of every run12 abl_* run and sf_best_run12 |

### ablation (82 folders)

#### ablation / run12

| Folder | Size | Stage | Files | Newest | Results | Purpose |
|---|---|---|---|---|---|---|
| `sf_run12_abl_gen2_f1_k8_d4_B_20261101` | 213M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-20 | results/ablate_20261101/runs/gen2_f1_k8_d4; results/maskstats_20261120 | Mask generalisation test gen2_f1_k8_d4 (fold f*, k masked cells, draw d/seed s; A2 = rc_k0_A2, ER4) stage B |
| `sf_run12_abl_gen2_f1_k8_d5_B_20261101` | 213M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-20 | results/ablate_20261101/runs/gen2_f1_k8_d5; results/maskstats_20261120 | Mask generalisation test gen2_f1_k8_d5 (fold f*, k masked cells, draw d/seed s; A2 = rc_k0_A2, ER4) stage B |
| `sf_run12_abl_gen2_f1_kall_s3_B_20261101` | 214M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-20 | results/ablate_20261101/runs/gen2_f1_kall_s3; results/maskstats_20261120 | Mask generalisation test gen2_f1_kall_s3 (fold f*, k masked cells, draw d/seed s; A2 = rc_k0_A2, ER4) stage B |
| `sf_run12_abl_gen2_f2_k8_d4_B_20261101` | 213M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-20 | results/ablate_20261101/runs/gen2_f2_k8_d4; results/maskstats_20261120 | Mask generalisation test gen2_f2_k8_d4 (fold f*, k masked cells, draw d/seed s; A2 = rc_k0_A2, ER4) stage B |
| `sf_run12_abl_gen2_f2_k8_d5_B_20261101` | 213M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-20 | results/ablate_20261101/runs/gen2_f2_k8_d5; results/maskstats_20261120 | Mask generalisation test gen2_f2_k8_d5 (fold f*, k masked cells, draw d/seed s; A2 = rc_k0_A2, ER4) stage B |
| `sf_run12_abl_gen2_f2_kall_s3_B_20261101` | 214M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-20 | results/ablate_20261101/runs/gen2_f2_kall_s3; results/maskstats_20261120 | Mask generalisation test gen2_f2_kall_s3 (fold f*, k masked cells, draw d/seed s; A2 = rc_k0_A2, ER4) stage B |
| `sf_run12_abl_gen2_f3_k8_d4_B_20261101` | 213M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-20 | results/ablate_20261101/runs/gen2_f3_k8_d4; results/maskstats_20261120 | Mask generalisation test gen2_f3_k8_d4 (fold f*, k masked cells, draw d/seed s; A2 = rc_k0_A2, ER4) stage B |
| `sf_run12_abl_gen2_f3_k8_d5_B_20261101` | 213M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-20 | results/ablate_20261101/runs/gen2_f3_k8_d5; results/maskstats_20261120 | Mask generalisation test gen2_f3_k8_d5 (fold f*, k masked cells, draw d/seed s; A2 = rc_k0_A2, ER4) stage B |
| `sf_run12_abl_gen2_f3_k8_d6_B_20261101` | 213M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-20 | results/ablate_20261101/runs/gen2_f3_k8_d6; results/maskstats_20261120 | Mask generalisation test gen2_f3_k8_d6 (fold f*, k masked cells, draw d/seed s; A2 = rc_k0_A2, ER4) stage B |
| `sf_run12_abl_gen2_f3_kall_s3_B_20261101` | 214M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-20 | results/ablate_20261101/runs/gen2_f3_kall_s3; results/maskstats_20261120 | Mask generalisation test gen2_f3_kall_s3 (fold f*, k masked cells, draw d/seed s; A2 = rc_k0_A2, ER4) stage B |
| `sf_run12_abl_gen2_f3_kall_s4_B_20261101` | 214M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-20 | results/ablate_20261101/runs/gen2_f3_kall_s4; results/maskstats_20261120 | Mask generalisation test gen2_f3_kall_s4 (fold f*, k masked cells, draw d/seed s; A2 = rc_k0_A2, ER4) stage B |
| `sf_run12_abl_gen2_f4_k8_d4_B_20261101` | 213M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-20 | results/ablate_20261101/runs/gen2_f4_k8_d4; results/maskstats_20261120 | Mask generalisation test gen2_f4_k8_d4 (fold f*, k masked cells, draw d/seed s; A2 = rc_k0_A2, ER4) stage B |
| `sf_run12_abl_gen2_f4_k8_d5_B_20261101` | 213M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-20 | results/ablate_20261101/runs/gen2_f4_k8_d5; results/maskstats_20261120 | Mask generalisation test gen2_f4_k8_d5 (fold f*, k masked cells, draw d/seed s; A2 = rc_k0_A2, ER4) stage B |
| `sf_run12_abl_gen2_f4_k8_d6_B_20261101` | 213M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-20 | results/ablate_20261101/runs/gen2_f4_k8_d6; results/maskstats_20261120 | Mask generalisation test gen2_f4_k8_d6 (fold f*, k masked cells, draw d/seed s; A2 = rc_k0_A2, ER4) stage B |
| `sf_run12_abl_gen2_f4_kall_s3_B_20261101` | 214M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-20 | results/ablate_20261101/runs/gen2_f4_kall_s3; results/maskstats_20261120 | Mask generalisation test gen2_f4_kall_s3 (fold f*, k masked cells, draw d/seed s; A2 = rc_k0_A2, ER4) stage B |
| `sf_run12_abl_gen2_f4_kall_s4_B_20261101` | 214M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-20 | results/ablate_20261101/runs/gen2_f4_kall_s4; results/maskstats_20261120 | Mask generalisation test gen2_f4_kall_s4 (fold f*, k masked cells, draw d/seed s; A2 = rc_k0_A2, ER4) stage B |
| `sf_run12_abl_gen2_k0_s3_B_20261101` | 212M | B | model_{0,1,2}.pth(30M each) last.ckpt(90M) model_best.pth(30M) norm.npz | 2026-11-20 | results/ablate_20261101/runs/gen2_k0_s3; results/maskstats_20261120 | Mask generalisation test gen2_k0_s3 (fold f*, k masked cells, draw d/seed s; A2 = rc_k0_A2, ER4) stage B |
| `sf_run12_abl_gen2_k0_s4_B_20261101` | 212M | B | model_{0,1,2}.pth(30M each) last.ckpt(90M) model_best.pth(30M) norm.npz | 2026-11-20 | results/ablate_20261101/runs/gen2_k0_s4; results/maskstats_20261120 | Mask generalisation test gen2_k0_s4 (fold f*, k masked cells, draw d/seed s; A2 = rc_k0_A2, ER4) stage B |
| `sf_run12_abl_gen2_k19_s3_B_20261101` | 214M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-20 | results/ablate_20261101/runs/gen2_k19_s3; results/maskstats_20261120 | Mask generalisation test gen2_k19_s3 (fold f*, k masked cells, draw d/seed s; A2 = rc_k0_A2, ER4) stage B |
| `sf_run12_abl_gen2_k19_s4_B_20261101` | 214M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-20 | results/ablate_20261101/runs/gen2_k19_s4; results/maskstats_20261120 | Mask generalisation test gen2_k19_s4 (fold f*, k masked cells, draw d/seed s; A2 = rc_k0_A2, ER4) stage B |
| `sf_run12_abl_gen_f1_k2_d1_B_20261101` | 213M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-13 | results/ablate_20261101/runs/gen_f1_k2_d1; results/maskstats_20261120 | Mask generalisation test gen_f1_k2_d1 (fold f*, k masked cells, draw d/seed s; A2 = rc_k0_A2, ER4) stage B |
| `sf_run12_abl_gen_f1_k2_d2_B_20261101` | 213M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-13 | results/ablate_20261101/runs/gen_f1_k2_d2; results/maskstats_20261120 | Mask generalisation test gen_f1_k2_d2 (fold f*, k masked cells, draw d/seed s; A2 = rc_k0_A2, ER4) stage B |
| `sf_run12_abl_gen_f1_k2_d3_B_20261101` | 213M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-14 | results/ablate_20261101/runs/gen_f1_k2_d3; results/maskstats_20261120 | Mask generalisation test gen_f1_k2_d3 (fold f*, k masked cells, draw d/seed s; A2 = rc_k0_A2, ER4) stage B |
| `sf_run12_abl_gen_f1_k4_d1_B_20261101` | 213M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-13 | results/ablate_20261101/runs/gen_f1_k4_d1; results/maskstats_20261120 | Mask generalisation test gen_f1_k4_d1 (fold f*, k masked cells, draw d/seed s; A2 = rc_k0_A2, ER4) stage B |
| `sf_run12_abl_gen_f1_k4_d2_B_20261101` | 213M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-13 | results/ablate_20261101/runs/gen_f1_k4_d2; results/maskstats_20261120 | Mask generalisation test gen_f1_k4_d2 (fold f*, k masked cells, draw d/seed s; A2 = rc_k0_A2, ER4) stage B |
| `sf_run12_abl_gen_f1_k4_d3_B_20261101` | 213M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-13 | results/ablate_20261101/runs/gen_f1_k4_d3; results/maskstats_20261120 | Mask generalisation test gen_f1_k4_d3 (fold f*, k masked cells, draw d/seed s; A2 = rc_k0_A2, ER4) stage B |
| `sf_run12_abl_gen_f1_k8_d1_B_20261101` | 213M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-14 | results/ablate_20261101/runs/gen_f1_k8_d1; results/maskstats_20261120 | Mask generalisation test gen_f1_k8_d1 (fold f*, k masked cells, draw d/seed s; A2 = rc_k0_A2, ER4) stage B |
| `sf_run12_abl_gen_f1_k8_d2_B_20261101` | 213M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-13 | results/ablate_20261101/runs/gen_f1_k8_d2; results/maskstats_20261120 | Mask generalisation test gen_f1_k8_d2 (fold f*, k masked cells, draw d/seed s; A2 = rc_k0_A2, ER4) stage B |
| `sf_run12_abl_gen_f1_k8_d3_B_20261101` | 213M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-13 | results/ablate_20261101/runs/gen_f1_k8_d3; results/maskstats_20261120 | Mask generalisation test gen_f1_k8_d3 (fold f*, k masked cells, draw d/seed s; A2 = rc_k0_A2, ER4) stage B |
| `sf_run12_abl_gen_f1_kall_s1_B_20261101` | 214M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-13 | results/ablate_20261101/runs/gen_f1_kall_s1; results/maskstats_20261120 | Mask generalisation test gen_f1_kall_s1 (fold f*, k masked cells, draw d/seed s; A2 = rc_k0_A2, ER4) stage B; model_2 used in embed2 ('17 other cells') |
| `sf_run12_abl_gen_f1_kall_s2_B_20261101` | 214M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-14 | results/ablate_20261101/runs/gen_f1_kall_s2; results/maskstats_20261120 | Mask generalisation test gen_f1_kall_s2 (fold f*, k masked cells, draw d/seed s; A2 = rc_k0_A2, ER4) stage B |
| `sf_run12_abl_gen_f2_k2_d1_B_20261101` | 213M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-13 | results/ablate_20261101/runs/gen_f2_k2_d1; results/maskstats_20261120 | Mask generalisation test gen_f2_k2_d1 (fold f*, k masked cells, draw d/seed s; A2 = rc_k0_A2, ER4) stage B |
| `sf_run12_abl_gen_f2_k2_d2_B_20261101` | 213M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-13 | results/ablate_20261101/runs/gen_f2_k2_d2; results/maskstats_20261120 | Mask generalisation test gen_f2_k2_d2 (fold f*, k masked cells, draw d/seed s; A2 = rc_k0_A2, ER4) stage B |
| `sf_run12_abl_gen_f2_k2_d3_B_20261101` | 213M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-13 | results/ablate_20261101/runs/gen_f2_k2_d3; results/maskstats_20261120 | Mask generalisation test gen_f2_k2_d3 (fold f*, k masked cells, draw d/seed s; A2 = rc_k0_A2, ER4) stage B |
| `sf_run12_abl_gen_f2_k4_d1_B_20261101` | 213M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-14 | results/ablate_20261101/runs/gen_f2_k4_d1; results/maskstats_20261120 | Mask generalisation test gen_f2_k4_d1 (fold f*, k masked cells, draw d/seed s; A2 = rc_k0_A2, ER4) stage B |
| `sf_run12_abl_gen_f2_k4_d2_B_20261101` | 213M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-13 | results/ablate_20261101/runs/gen_f2_k4_d2; results/maskstats_20261120 | Mask generalisation test gen_f2_k4_d2 (fold f*, k masked cells, draw d/seed s; A2 = rc_k0_A2, ER4) stage B |
| `sf_run12_abl_gen_f2_k4_d3_B_20261101` | 213M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-13 | results/ablate_20261101/runs/gen_f2_k4_d3; results/maskstats_20261120 | Mask generalisation test gen_f2_k4_d3 (fold f*, k masked cells, draw d/seed s; A2 = rc_k0_A2, ER4) stage B |
| `sf_run12_abl_gen_f2_k8_d1_B_20261101` | 213M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-13 | results/ablate_20261101/runs/gen_f2_k8_d1; results/maskstats_20261120 | Mask generalisation test gen_f2_k8_d1 (fold f*, k masked cells, draw d/seed s; A2 = rc_k0_A2, ER4) stage B |
| `sf_run12_abl_gen_f2_k8_d2_B_20261101` | 213M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-14 | results/ablate_20261101/runs/gen_f2_k8_d2; results/maskstats_20261120 | Mask generalisation test gen_f2_k8_d2 (fold f*, k masked cells, draw d/seed s; A2 = rc_k0_A2, ER4) stage B |
| `sf_run12_abl_gen_f2_k8_d3_B_20261101` | 213M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-13 | results/ablate_20261101/runs/gen_f2_k8_d3; results/maskstats_20261120 | Mask generalisation test gen_f2_k8_d3 (fold f*, k masked cells, draw d/seed s; A2 = rc_k0_A2, ER4) stage B |
| `sf_run12_abl_gen_f2_kall_s1_B_20261101` | 214M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-13 | results/ablate_20261101/runs/gen_f2_kall_s1; results/maskstats_20261120 | Mask generalisation test gen_f2_kall_s1 (fold f*, k masked cells, draw d/seed s; A2 = rc_k0_A2, ER4) stage B |
| `sf_run12_abl_gen_f2_kall_s2_B_20261101` | 214M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-13 | results/ablate_20261101/runs/gen_f2_kall_s2; results/maskstats_20261120 | Mask generalisation test gen_f2_kall_s2 (fold f*, k masked cells, draw d/seed s; A2 = rc_k0_A2, ER4) stage B |
| `sf_run12_abl_gen_k0_s1_B_20261101` | 212M | B | model_{0,1,2}.pth(30M each) last.ckpt(90M) model_best.pth(30M) norm.npz | 2026-11-14 | results/ablate_20261101/runs/gen_k0_s1; results/maskstats_20261120 | Mask generalisation test gen_k0_s1 (fold f*, k masked cells, draw d/seed s; A2 = rc_k0_A2, ER4) stage B; model_2 used in embed2 ('B: no masks') |
| `sf_run12_abl_gen_k0_s2_B_20261101` | 212M | B | model_{0,1,2}.pth(30M each) last.ckpt(90M) model_best.pth(30M) norm.npz | 2026-11-13 | results/ablate_20261101/runs/gen_k0_s2; results/maskstats_20261120 | Mask generalisation test gen_k0_s2 (fold f*, k masked cells, draw d/seed s; A2 = rc_k0_A2, ER4) stage B |
| `sf_run12_abl_gen_k19_s1_B_20261101` | 214M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-14 | results/ablate_20261101/runs/gen_k19_s1; results/maskstats_20261120 | Mask generalisation test gen_k19_s1 (fold f*, k masked cells, draw d/seed s; A2 = rc_k0_A2, ER4) stage B |
| `sf_run12_abl_gen_k19_s2_B_20261101` | 214M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-13 | results/ablate_20261101/runs/gen_k19_s2; results/maskstats_20261120 | Mask generalisation test gen_k19_s2 (fold f*, k masked cells, draw d/seed s; A2 = rc_k0_A2, ER4) stage B |
| `sf_run12_abl_rc_a_k12_A2_20261101` | 123M | A2 | model_{0,1,2}.pth(30M each) event_flags_roi.npz model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-01 | results/ablate_20261101/runs/rc_a_k12; results/roicount_20261101 | ROI-count ablation rc_a_k12 (random order a/b, k hand ROIs in loss; ROI 7 held out), stage A2 |
| `sf_run12_abl_rc_a_k12_B_20261101` | 123M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-01 | results/ablate_20261101/runs/rc_a_k12; results/roicount_20261101 | ROI-count ablation rc_a_k12 (random order a/b, k hand ROIs in loss; ROI 7 held out), stage B |
| `sf_run12_abl_rc_a_k2_A2_20261101` | 123M | A2 | model_{0,1,2}.pth(30M each) event_flags_roi.npz model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-01 | results/ablate_20261101/runs/rc_a_k2; results/roicount_20261101 | ROI-count ablation rc_a_k2 (random order a/b, k hand ROIs in loss; ROI 7 held out), stage A2 |
| `sf_run12_abl_rc_a_k2_B_20261101` | 123M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-01 | results/ablate_20261101/runs/rc_a_k2; results/roicount_20261101 | ROI-count ablation rc_a_k2 (random order a/b, k hand ROIs in loss; ROI 7 held out), stage B |
| `sf_run12_abl_rc_a_k4_A2_20261101` | 123M | A2 | model_{0,1,2}.pth(30M each) event_flags_roi.npz model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-01 | results/ablate_20261101/runs/rc_a_k4; results/roicount_20261101 | ROI-count ablation rc_a_k4 (random order a/b, k hand ROIs in loss; ROI 7 held out), stage A2 |
| `sf_run12_abl_rc_a_k4_B_20261101` | 123M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-01 | results/ablate_20261101/runs/rc_a_k4; results/roicount_20261101 | ROI-count ablation rc_a_k4 (random order a/b, k hand ROIs in loss; ROI 7 held out), stage B |
| `sf_run12_abl_rc_a_k8_A2_20261101` | 123M | A2 | model_{0,1,2}.pth(30M each) event_flags_roi.npz model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-01 | results/ablate_20261101/runs/rc_a_k8; results/roicount_20261101 | ROI-count ablation rc_a_k8 (random order a/b, k hand ROIs in loss; ROI 7 held out), stage A2 |
| `sf_run12_abl_rc_a_k8_B_20261101` | 123M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-01 | results/ablate_20261101/runs/rc_a_k8; results/roicount_20261101 | ROI-count ablation rc_a_k8 (random order a/b, k hand ROIs in loss; ROI 7 held out), stage B |
| `sf_run12_abl_rc_b_k12_A2_20261101` | 123M | A2 | model_{0,1,2}.pth(30M each) event_flags_roi.npz model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-01 | results/ablate_20261101/runs/rc_b_k12; results/roicount_20261101 | ROI-count ablation rc_b_k12 (random order a/b, k hand ROIs in loss; ROI 7 held out), stage A2 |
| `sf_run12_abl_rc_b_k12_B_20261101` | 123M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-01 | results/ablate_20261101/runs/rc_b_k12; results/roicount_20261101 | ROI-count ablation rc_b_k12 (random order a/b, k hand ROIs in loss; ROI 7 held out), stage B |
| `sf_run12_abl_rc_b_k2_A2_20261101` | 123M | A2 | model_{0,1,2}.pth(30M each) event_flags_roi.npz model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-01 | results/ablate_20261101/runs/rc_b_k2; results/roicount_20261101 | ROI-count ablation rc_b_k2 (random order a/b, k hand ROIs in loss; ROI 7 held out), stage A2 |
| `sf_run12_abl_rc_b_k2_B_20261101` | 123M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-01 | results/ablate_20261101/runs/rc_b_k2; results/roicount_20261101 | ROI-count ablation rc_b_k2 (random order a/b, k hand ROIs in loss; ROI 7 held out), stage B |
| `sf_run12_abl_rc_b_k4_A2_20261101` | 123M | A2 | model_{0,1,2}.pth(30M each) event_flags_roi.npz model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-01 | results/ablate_20261101/runs/rc_b_k4; results/roicount_20261101 | ROI-count ablation rc_b_k4 (random order a/b, k hand ROIs in loss; ROI 7 held out), stage A2 |
| `sf_run12_abl_rc_b_k4_B_20261101` | 123M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-01 | results/ablate_20261101/runs/rc_b_k4; results/roicount_20261101 | ROI-count ablation rc_b_k4 (random order a/b, k hand ROIs in loss; ROI 7 held out), stage B |
| `sf_run12_abl_rc_b_k8_A2_20261101` | 123M | A2 | model_{0,1,2}.pth(30M each) event_flags_roi.npz model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-01 | results/ablate_20261101/runs/rc_b_k8; results/roicount_20261101 | ROI-count ablation rc_b_k8 (random order a/b, k hand ROIs in loss; ROI 7 held out), stage A2 |
| `sf_run12_abl_rc_b_k8_B_20261101` | 123M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-01 | results/ablate_20261101/runs/rc_b_k8; results/roicount_20261101 | ROI-count ablation rc_b_k8 (random order a/b, k hand ROIs in loss; ROI 7 held out), stage B |
| `sf_run12_abl_rc_k0_A2_20261101` | 122M | A2 | model_{0,1,2}.pth(30M each) model_best.pth(30M) norm.npz | 2026-11-01 | results/ablate_20261101/runs/rc_k0; results/roicount_20261101 | ROI-count k=0 (no masks), stage A2; README 'no masks' model; rc_k0_A2 is the A2 init of all gen/gen2 runs (and embed2 'A2') |
| `sf_run12_abl_rc_k0_B_20261101` | 122M | B | model_{0,1,2}.pth(30M each) model_best.pth(30M) norm.npz | 2026-11-01 | results/ablate_20261101/runs/rc_k0; results/roicount_20261101 | ROI-count k=0 (no masks), stage B; README 'no masks' model; rc_k0_A2 is the A2 init of all gen/gen2 runs (and embed2 'A2') |
| `sf_run12_abl_rc_k18_A2_20261101` | 124M | A2 | model_{0,1,2}.pth(30M each) event_flags_roi.npz model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-01 | results/ablate_20261101/runs/rc_k18; results/roicount_20261101 | ROI-count ablation rc_k18 (random order a/b, k hand ROIs in loss; ROI 7 held out), stage A2 |
| `sf_run12_abl_rc_k18_B_20261101` | 124M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-01 | results/ablate_20261101/runs/rc_k18; results/roicount_20261101 | ROI-count ablation rc_k18 (random order a/b, k hand ROIs in loss; ROI 7 held out), stage B |
| `sf_run12_abl_rc_k19_B_20261101` | 124M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-01 | results/ablate_20261101/runs/rc_k19; results/roicount_20261101 | ROI-count ablation rc_k19 (random order a/b, k hand ROIs in loss; ROI 7 held out), stage B |
| `sf_run12_abl_rc_k1_A2_20261101` | 122M | A2 | model_{0,1,2}.pth(30M each) event_flags_roi.npz model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-01 | results/ablate_20261101/runs/rc_k1; results/roicount_20261101 | ROI-count ablation rc_k1 (random order a/b, k hand ROIs in loss; ROI 7 held out), stage A2 |
| `sf_run12_abl_rc_k1_B_20261101` | 123M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-01 | results/ablate_20261101/runs/rc_k1; results/roicount_20261101 | ROI-count ablation rc_k1 (random order a/b, k hand ROIs in loss; ROI 7 held out), stage B |
| `sf_run12_abl_unet_k30_hand_A2_20261101` | 363M | A2 | model_{0,1,2}.pth(60M each) event_flags_roi.npz last.ckpt(121M) model_best.pth(60M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-17 | results/ablate_20261101/runs/unet_k30_hand; results/unet_20261117 | U-Net backbone replacing transformer (unet_k30_hand), stage A2 |
| `sf_run12_abl_unet_k30_hand_B_20261101` | 363M | B | model_{0,1,2}.pth(60M each) event_flags_roi.npz last.ckpt(121M) model_best.pth(60M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-17 | results/ablate_20261101/runs/unet_k30_hand; results/unet_20261117 | U-Net backbone replacing transformer (unet_k30_hand), stage B |
| `sf_run12_abl_unet_k4_hand_A2_20261101` | 362M | A2 | model_{0,1,2}.pth(60M each) event_flags_roi.npz last.ckpt(120M) model_best.pth(60M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-17 | results/ablate_20261101/runs/unet_k4_hand; results/unet_20261117 | U-Net backbone replacing transformer (unet_k4_hand), stage A2 |
| `sf_run12_abl_unet_k4_hand_B_20261101` | 362M | B | model_{0,1,2}.pth(60M each) event_flags_roi.npz last.ckpt(120M) model_best.pth(60M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-17 | results/ablate_20261101/runs/unet_k4_hand; results/unet_20261117 | U-Net backbone replacing transformer (unet_k4_hand), stage B |
| `sf_run12_abl_unet_k4_nmfco_A2_20261101` | 360M | A2 | model_{0,1,2}.pth(60M each) event_flags_roi.npz last.ckpt(120M) model_best.pth(60M) norm.npz | 2026-11-17 | results/ablate_20261101/runs/unet_k4_nmfco; results/unet_20261117 | U-Net backbone replacing transformer (unet_k4_nmfco), stage A2 |
| `sf_run12_abl_unet_k4_nmfco_B_20261101` | 360M | B | model_{0,1,2}.pth(60M each) event_flags_roi.npz last.ckpt(120M) model_best.pth(60M) norm.npz | 2026-11-17 | results/ablate_20261101/runs/unet_k4_nmfco; results/unet_20261117 | U-Net backbone replacing transformer (unet_k4_nmfco), stage B |
| `sf_run12_smallT_tiny_A2_20261030` | 122M | A2 | model_{0,1,2}.pth(30M each) event_flags_roi.npz model_best.pth(30M) norm.npz | 2026-10-30 | results/footprints_20261030/runs/smallT_tiny | Model-size test (tiny 7.7M transformer) stage A2, hand masks; the 'smallT_tiny .861' comparator in the 11-01 ablations (rerun = rc_k19) |
| `sf_run12_smallT_tiny_B_20261030` | 122M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz model_best.pth(30M) norm.npz | 2026-10-30 | results/footprints_20261030/runs/smallT_tiny | Model-size test (tiny 7.7M transformer) stage B, hand masks; the 'smallT_tiny .861' comparator in the 11-01 ablations (rerun = rc_k19) |
| `sf_run12_unet_k30_A_20261117` | 538M | A | model_{0,1,2,3,4,5}.pth(60M each) last.ckpt(119M) model_best.pth(60M) norm.npz stageA.lock | 2026-11-17 | results/unet_20261117 | U-Net stage A (pixel loss, no masks) for the U-Net backbone ablation; k=k30_A_20261117 |
| `sf_run12_unet_k4_A_20261117` | 536M | A | model_{0,1,2,3,4,5}.pth(59M each) last.ckpt(119M) model_best.pth(59M) norm.npz stageA.lock | 2026-11-17 | results/unet_20261117 | U-Net stage A (pixel loss, no masks) for the U-Net backbone ablation; k=k4_A_20261117 |

#### ablation / v1_440

| Folder | Size | Stage | Files | Newest | Results | Purpose |
|---|---|---|---|---|---|---|
| `sf_all_hand_er0_v1_440_B_20261112` | 3.7G | B | model_{0,1,2,3}.pth(466M each) event_flags_roi.npz last.ckpt(1393M) model_best.pth(466M) norm.npz | 2026-11-13 | results/alldata_20261111/runs/hand_er0_v1_440 | Sampler 2x2 on V1 440 acq 1 (hand vs NMF masks x 50/50 vs 4x-extra repeats): VAR=hand_er0, stage B |
| `sf_all_hand_v1_440_A2_20261113` | 3.2G | A2 | model_{0,1,2}.pth(466M each) a2.lock event_flags_roi.npz last.ckpt(1393M) model_best.pth(466M) norm.npz | 2026-11-13 | results/alldata_20261111/runs/hand_v1_440 | Sampler 2x2 on V1 440 acq 1 (hand vs NMF masks x 50/50 vs 4x-extra repeats): VAR=hand, stage A2 |
| `sf_all_hand_v1_440_B_20261112` | 3.7G | B | model_{0,1,2,3}.pth(466M each) event_flags_roi.npz last.ckpt(1393M) model_best.pth(466M) norm.npz | 2026-11-13 | results/alldata_20261111/runs/hand_v1_440 | Sampler 2x2 on V1 440 acq 1 (hand vs NMF masks x 50/50 vs 4x-extra repeats): VAR=hand, stage B |

### footprints-test (2 folders)

#### footprints-test / run12

| Folder | Size | Stage | Files | Newest | Results | Purpose |
|---|---|---|---|---|---|---|
| `sf_run12_abl_dend_merged_rep4_A2_20261101` | 122M | A2 | model_{0,1,2}.pth(30M each) event_flags_roi.npz model_best.pth(30M) norm.npz | 2026-11-01 | results/ablate_20261101/runs/dend_merged_rep4 | Merged dendrite NMF footprints (14->9, ER4) stage A2 (blotch fix); A2 is the init for nmf_*/flash_*/split runs and best_20261123 run12 comparison |
| `sf_run12_abl_dend_merged_rep4_B_20261101` | 122M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz model_best.pth(30M) norm.npz | 2026-11-01 | results/ablate_20261101/runs/dend_merged_rep4 | Merged dendrite NMF footprints (14->9, ER4) stage B (blotch fix); A2 is the init for nmf_*/flash_*/split runs and best_20261123 run12 comparison |

### causal (15 folders)

#### causal / run12

| Folder | Size | Stage | Files | Newest | Results | Purpose |
|---|---|---|---|---|---|---|
| `sf_run12_abl_causal_dend_merged_rep4_A2_20261101` | 122M | A2 | model_{0,1,2}.pth(30M each) event_flags_roi.npz model_best.pth(30M) norm.npz | 2026-11-02 | results/ablate_20261101/runs/causal_dend_merged_rep4 | Causal/past-only variant causal_dend_merged_rep4, stage A2 |
| `sf_run12_abl_causal_dend_merged_rep4_B_20261101` | 122M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz model_best.pth(30M) norm.npz | 2026-11-02 | results/ablate_20261101/runs/causal_dend_merged_rep4 | Causal/past-only variant causal_dend_merged_rep4, stage B |
| `sf_run12_abl_causal_dend_rep4_A2_20261101` | 122M | A2 | model_{0,1,2}.pth(30M each) event_flags_roi.npz model_best.pth(30M) norm.npz | 2026-11-01 | results/ablate_20261101/runs/causal_dend_rep4 | Causal/past-only variant causal_dend_rep4, stage A2 |
| `sf_run12_abl_causal_dend_rep4_B_20261101` | 122M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz model_best.pth(30M) norm.npz | 2026-11-01 | results/ablate_20261101/runs/causal_dend_rep4 | Causal/past-only variant causal_dend_rep4, stage B |
| `sf_run12_abl_causal_hand_A2_20261101` | 124M | A2 | model_{0,1,2}.pth(30M each) event_flags_roi.npz model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-01 | results/ablate_20261101/runs/causal_hand | Causal/past-only variant causal_hand, stage A2 |
| `sf_run12_abl_causal_hand_B_20261101` | 124M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-01 | results/ablate_20261101/runs/causal_hand | Causal/past-only variant causal_hand, stage B; model_2 used in pi_20261202/pi_mismatch.py |
| `sf_run12_abl_hand_past_rep4_s1_B_20261101` | 214M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-16 | results/ablate_20261101/runs/hand_past_rep4_s1 | Causal/past-only variant hand_past_rep4_s1, stage B |
| `sf_run12_abl_hand_past_rep4_s2_B_20261101` | 214M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-16 | results/ablate_20261101/runs/hand_past_rep4_s2 | Causal/past-only variant hand_past_rep4_s2, stage B |
| `sf_run12_abl_hand_past_rep4_s3_B_20261101` | 214M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-16 | results/ablate_20261101/runs/hand_past_rep4_s3 | Causal/past-only variant hand_past_rep4_s3, stage B |
| `sf_run12_abl_hand_past_s2_B_20261101` | 214M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-13 | results/ablate_20261101/runs/hand_past_s2 | Causal/past-only variant hand_past_s2, stage B |
| `sf_run12_abl_hand_past_s3_B_20261101` | 214M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-13 | results/ablate_20261101/runs/hand_past_s3 | Causal/past-only variant hand_past_s3, stage B |
| `sf_run12_abl_nmf_cofire_past_B_20261101` | 212M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz | 2026-11-16 | results/ablate_20261101/runs/nmf_cofire_past | Causal/past-only variant nmf_cofire_past, stage B |
| `sf_run12_abl_nmf_past_s2_B_20261101` | 212M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz | 2026-11-13 | results/ablate_20261101/runs/nmf_past_s2 | Causal/past-only variant nmf_past_s2, stage B |
| `sf_run12_abl_nmf_past_s3_B_20261101` | 212M | B | model_{0,1,2}.pth(30M each) event_flags_roi.npz last.ckpt(90M) model_best.pth(30M) norm.npz | 2026-11-13 | results/ablate_20261101/runs/nmf_past_s3 | Causal/past-only variant nmf_past_s3, stage B |
| `sf_run12_abl_tiny_causal_A_20261101` | 211M | A | model_{0,1,2,3,4,5}.pth(30M each) model_best.pth(30M) norm.npz stageA.lock | 2026-11-01 | results/ablate_20261101/runs/A_causal | Causal (past-only t-8..t) stage A; init of all causal_*/ *_past* runs |

### baseline-compare (8 folders)

#### baseline-compare / run11

| Folder | Size | Stage | Files | Newest | Results | Purpose |
|---|---|---|---|---|---|---|
| `sf_pr_run11_00017_blindA` | 465M | A | model_{9}.pth(464M each) norm.npz | 2026-09-25 | results/ep2recipe_20260925/pr_run11_00017_denoised.tif | ep2 recipe with Cellpose auto masks trained per recording (run11, test acq 17), stage A; 'perrec_cellpose' comparator in alldata; blindA model_9 also used by intuition/simple_method |
| `sf_pr_run11_00017_ep2B` | 465M | B | model_{3}.pth(465M each) event_flags_roi.npz norm.npz | 2026-09-25 | results/ep2recipe_20260925/pr_run11_00017_denoised.tif | ep2 recipe with Cellpose auto masks trained per recording (run11, test acq 17), stage B; 'perrec_cellpose' comparator in alldata; blindA model_9 also used by intuition/simple_method |

#### baseline-compare / run12

| Folder | Size | Stage | Files | Newest | Results | Purpose |
|---|---|---|---|---|---|---|
| `sf_pr_run12_00017_blindA` | 465M | A | model_{9}.pth(464M each) norm.npz | 2026-09-25 | results/ep2recipe_20260925/pr_run12_00017_denoised.tif | ep2 recipe with Cellpose auto masks trained per recording (run12, test acq 17), stage A; 'perrec_cellpose' comparator in alldata; blindA model_9 also used by intuition/simple_method |
| `sf_pr_run12_00017_ep2B` | 465M | B | model_{3}.pth(465M each) event_flags_roi.npz norm.npz | 2026-09-25 | results/ep2recipe_20260925/pr_run12_00017_denoised.tif | ep2 recipe with Cellpose auto masks trained per recording (run12, test acq 17), stage B; 'perrec_cellpose' comparator in alldata; blindA model_9 also used by intuition/simple_method |
| `sf_run12_lg_pen05` | 465M | B (ep2 two-branch recipe) | model_{2}.pth(465M each) event_flags.npz norm.npz | 2026-08-14 | results/twobranch_v2 (dashboards) | Shipped Aug run12 denoiser 'ep2' (FINAL_MODEL, byte-identical copy); 121M two-branch; historical reference |
| `sf_run12_lg_pen05_autobg` | 465M | B (ep2 two-branch recipe) | model_{0}.pth(465M each) event_flags_roi.npz norm.npz | 2026-09-25 | results/ep2recipe_20260925; results/auto_roi_20260925 | ep2 recipe retrained on run12 acqs 1-16 with automatic (Cellpose) background-corrected ROI masks; README 'Cellpose masks' model |

#### baseline-compare / run16

| Folder | Size | Stage | Files | Newest | Results | Purpose |
|---|---|---|---|---|---|---|
| `sf_pr_run16_00017_blindA` | 466M | A | model_{9}.pth(465M each) norm.npz | 2026-09-25 | results/ep2recipe_20260925/pr_run16_00017_denoised.tif | ep2 recipe with Cellpose auto masks trained per recording (run16, test acq 17), stage A; 'perrec_cellpose' comparator in alldata; blindA model_9 also used by intuition/simple_method |
| `sf_pr_run16_00017_ep2B` | 466M | B | model_{3}.pth(465M each) event_flags_roi.npz norm.npz | 2026-09-25 | results/ep2recipe_20260925/pr_run16_00017_denoised.tif | ep2 recipe with Cellpose auto masks trained per recording (run16, test acq 17), stage B; 'perrec_cellpose' comparator in alldata; blindA model_9 also used by intuition/simple_method |

### public-data (62 folders)

#### public-data / DeepVID-EDFig1

| Folder | Size | Stage | Files | Newest | Results | Purpose |
|---|---|---|---|---|---|---|
| `sf_dvid2_00101_blindA` | 5.0G | A | model_{0,1,2,3,4,5,6,7,8,9}.pth(462M each) model_best.pth(462M) norm.npz | 2026-10-15 | results/deepvid_edfig1_20261014/denoised_v2 | ep2 recipe per movie on DeepVID ED-Fig1 v2 (dark-subtracted) input, stage A |
| `sf_dvid2_00101_ep2B` | 2.8G | B | model_{0,1,2,3,4}.pth(463M each) event_flags_roi.npz model_best.pth(463M) norm.npz train_stageB.19876877.log | 2026-10-15 | results/deepvid_edfig1_20261014/denoised_v2 | ep2 recipe per movie on DeepVID ED-Fig1 v2 (dark-subtracted) input, stage B |
| `sf_dvid2_00101_ep2B_ff` | 2.8G | B | model_{0,1,2,3,4}.pth(463M each) event_flags_fullframe.npz model_best.pth(463M) norm.npz train_stageB.19876877.log | 2026-10-15 | results/deepvid_edfig1_20261014/denoised_v2 | ep2 recipe per movie on DeepVID ED-Fig1 v2 (dark-subtracted) input, stage B; full-frame event-flag FALLBACK run |
| `sf_dvid2_00102_blindA` | 5.0G | A | model_{0,1,2,3,4,5,6,7,8,9}.pth(462M each) model_best.pth(462M) norm.npz | 2026-10-15 | results/deepvid_edfig1_20261014/denoised_v2 | ep2 recipe per movie on DeepVID ED-Fig1 v2 (dark-subtracted) input, stage A |
| `sf_dvid2_00102_ep2B` | 4.5K | B | event_flags_roi.npz train_stageB.19877082.log | 2026-10-15 | results/deepvid_edfig1_20261014/denoised_v2 | ep2 recipe per movie on DeepVID ED-Fig1 v2 (dark-subtracted) input, stage B |
| `sf_dvid2_00102_ep2B_ff` | 3.2G | B | model_{0,1,2,3,4,5}.pth(463M each) event_flags_fullframe.npz model_best.pth(463M) norm.npz train_stageB.19877082.log | 2026-10-15 | results/deepvid_edfig1_20261014/denoised_v2 | ep2 recipe per movie on DeepVID ED-Fig1 v2 (dark-subtracted) input, stage B; full-frame event-flag FALLBACK run |
| `sf_dvid2_00103_blindA` | 5.0G | A | model_{0,1,2,3,4,5,6,7,8,9}.pth(462M each) model_best.pth(462M) norm.npz | 2026-10-15 | results/deepvid_edfig1_20261014/denoised_v2 | ep2 recipe per movie on DeepVID ED-Fig1 v2 (dark-subtracted) input, stage A |
| `sf_dvid2_00103_ep2B` | 2.3G | B | model_{0,1,2,3}.pth(463M each) event_flags_roi.npz model_best.pth(463M) norm.npz train_stageB.19877171.log | 2026-10-15 | results/deepvid_edfig1_20261014/denoised_v2 | ep2 recipe per movie on DeepVID ED-Fig1 v2 (dark-subtracted) input, stage B |
| `sf_dvid2_00104_blindA` | 5.0G | A | model_{0,1,2,3,4,5,6,7,8,9}.pth(462M each) model_best.pth(462M) norm.npz | 2026-10-15 | results/deepvid_edfig1_20261014/denoised_v2 | ep2 recipe per movie on DeepVID ED-Fig1 v2 (dark-subtracted) input, stage A |
| `sf_dvid2_00104_ep2B` | 2.3G | B | model_{0,1,2,3}.pth(463M each) event_flags_roi.npz model_best.pth(463M) norm.npz train_stageB.19877175.log | 2026-10-15 | results/deepvid_edfig1_20261014/denoised_v2 | ep2 recipe per movie on DeepVID ED-Fig1 v2 (dark-subtracted) input, stage B |
| `sf_dvid2_00105_blindA` | 5.0G | A | model_{0,1,2,3,4,5,6,7,8,9}.pth(462M each) model_best.pth(462M) norm.npz | 2026-10-15 | results/deepvid_edfig1_20261014/denoised_v2 | ep2 recipe per movie on DeepVID ED-Fig1 v2 (dark-subtracted) input, stage A |
| `sf_dvid2_00105_ep2B` | 14K | B | event_flags_roi.npz train_stageB.19877179.log | 2026-10-15 | results/deepvid_edfig1_20261014/denoised_v2 | ep2 recipe per movie on DeepVID ED-Fig1 v2 (dark-subtracted) input, stage B |
| `sf_dvid2_00105_ep2B_ff` | 2.3G | B | model_{0,1,2,3}.pth(463M each) event_flags_fullframe.npz model_best.pth(463M) norm.npz train_stageB.19877179.log | 2026-10-15 | results/deepvid_edfig1_20261014/denoised_v2 | ep2 recipe per movie on DeepVID ED-Fig1 v2 (dark-subtracted) input, stage B; full-frame event-flag FALLBACK run |
| `sf_dvid2_00106_blindA` | 5.0G | A | model_{0,1,2,3,4,5,6,7,8,9}.pth(462M each) model_best.pth(462M) norm.npz | 2026-10-15 | results/deepvid_edfig1_20261014/denoised_v2 | ep2 recipe per movie on DeepVID ED-Fig1 v2 (dark-subtracted) input, stage A |
| `sf_dvid2_00106_ep2B` | 2.3G | B | model_{0,1,2,3}.pth(463M each) event_flags_roi.npz model_best.pth(463M) norm.npz train_stageB.19877184.log | 2026-10-15 | results/deepvid_edfig1_20261014/denoised_v2 | ep2 recipe per movie on DeepVID ED-Fig1 v2 (dark-subtracted) input, stage B |
| `sf_dvid2_00107_blindA` | 5.0G | A | model_{0,1,2,3,4,5,6,7,8,9}.pth(462M each) model_best.pth(462M) norm.npz | 2026-10-15 | results/deepvid_edfig1_20261014/denoised_v2 | ep2 recipe per movie on DeepVID ED-Fig1 v2 (dark-subtracted) input, stage A |
| `sf_dvid2_00107_ep2B` | 2.3G | B | model_{0,1,2,3}.pth(463M each) event_flags_roi.npz model_best.pth(463M) norm.npz train_stageB.19877188.log | 2026-10-15 | results/deepvid_edfig1_20261014/denoised_v2 | ep2 recipe per movie on DeepVID ED-Fig1 v2 (dark-subtracted) input, stage B |
| `sf_dvid2_00108_blindA` | 5.0G | A | model_{0,1,2,3,4,5,6,7,8,9}.pth(462M each) model_best.pth(462M) norm.npz | 2026-10-15 | results/deepvid_edfig1_20261014/denoised_v2 | ep2 recipe per movie on DeepVID ED-Fig1 v2 (dark-subtracted) input, stage A |
| `sf_dvid2_00108_ep2B` | 2.3G | B | model_{0,1,2,3}.pth(463M each) event_flags_roi.npz model_best.pth(463M) norm.npz train_stageB.19877192.log | 2026-10-15 | results/deepvid_edfig1_20261014/denoised_v2 | ep2 recipe per movie on DeepVID ED-Fig1 v2 (dark-subtracted) input, stage B |
| `sf_dvid2_00109_blindA` | 5.0G | A | model_{0,1,2,3,4,5,6,7,8,9}.pth(462M each) model_best.pth(462M) norm.npz | 2026-10-15 | results/deepvid_edfig1_20261014/denoised_v2 | ep2 recipe per movie on DeepVID ED-Fig1 v2 (dark-subtracted) input, stage A |
| `sf_dvid2_00109_ep2B` | 2.3G | B | model_{0,1,2,3}.pth(463M each) event_flags_roi.npz model_best.pth(463M) norm.npz train_stageB.19877197.log | 2026-10-15 | results/deepvid_edfig1_20261014/denoised_v2 | ep2 recipe per movie on DeepVID ED-Fig1 v2 (dark-subtracted) input, stage B |
| `sf_dvid2_00110_blindA` | 5.0G | A | model_{0,1,2,3,4,5,6,7,8,9}.pth(462M each) model_best.pth(462M) norm.npz | 2026-10-15 | results/deepvid_edfig1_20261014/denoised_v2 | ep2 recipe per movie on DeepVID ED-Fig1 v2 (dark-subtracted) input, stage A |
| `sf_dvid2_00110_ep2B` | 2.3G | B | model_{0,1,2,3}.pth(463M each) event_flags_roi.npz model_best.pth(463M) norm.npz train_stageB.19877201.log | 2026-10-15 | results/deepvid_edfig1_20261014/denoised_v2 | ep2 recipe per movie on DeepVID ED-Fig1 v2 (dark-subtracted) input, stage B |
| `sf_dvid2_00111_blindA` | 5.0G | A | model_{0,1,2,3,4,5,6,7,8,9}.pth(462M each) model_best.pth(462M) norm.npz | 2026-10-15 | results/deepvid_edfig1_20261014/denoised_v2 | ep2 recipe per movie on DeepVID ED-Fig1 v2 (dark-subtracted) input, stage A |
| `sf_dvid2_00111_ep2B` | 2.3G | B | model_{0,1,2,3}.pth(463M each) event_flags_roi.npz model_best.pth(463M) norm.npz train_stageB.19877215.log | 2026-10-15 | results/deepvid_edfig1_20261014/denoised_v2 | ep2 recipe per movie on DeepVID ED-Fig1 v2 (dark-subtracted) input, stage B |
| `sf_dvid2_00112_blindA` | 5.0G | A | model_{0,1,2,3,4,5,6,7,8,9}.pth(462M each) model_best.pth(462M) norm.npz | 2026-10-15 | results/deepvid_edfig1_20261014/denoised_v2 | ep2 recipe per movie on DeepVID ED-Fig1 v2 (dark-subtracted) input, stage A |
| `sf_dvid2_00112_ep2B` | 2.3G | B | model_{0,1,2,3}.pth(463M each) event_flags_roi.npz model_best.pth(463M) norm.npz train_stageB.19877218.log | 2026-10-15 | results/deepvid_edfig1_20261014/denoised_v2 | ep2 recipe per movie on DeepVID ED-Fig1 v2 (dark-subtracted) input, stage B |
| `sf_dvid_00101_blindA` | 5.0G | A | model_{0,1,2,3,4,5,6,7,8,9}.pth(462M each) model_best.pth(462M) norm.npz | 2026-10-14 | results/deepvid_edfig1_20261014/denoised | ep2 recipe per movie on DeepVID ED-Fig1 v1 (not dark-subtracted) input, stage A; superseded by sf_dvid2_* |
| `sf_dvid_00101_ep2B` | 1.5K | B | event_flags_roi.npz | 2026-10-14 | results/deepvid_edfig1_20261014/denoised | ep2 recipe per movie on DeepVID ED-Fig1 v1 (not dark-subtracted) input, stage B; superseded by sf_dvid2_* |
| `sf_dvid_00102_blindA` | 5.0G | A | model_{0,1,2,3,4,5,6,7,8,9}.pth(462M each) model_best.pth(462M) norm.npz | 2026-10-14 | results/deepvid_edfig1_20261014/denoised | ep2 recipe per movie on DeepVID ED-Fig1 v1 (not dark-subtracted) input, stage A; superseded by sf_dvid2_* |
| `sf_dvid_00102_ep2B` | 1.5K | B | event_flags_roi.npz | 2026-10-14 | results/deepvid_edfig1_20261014/denoised | ep2 recipe per movie on DeepVID ED-Fig1 v1 (not dark-subtracted) input, stage B; superseded by sf_dvid2_* |
| `sf_dvid_00103_blindA` | 5.0G | A | model_{0,1,2,3,4,5,6,7,8,9}.pth(462M each) model_best.pth(462M) norm.npz | 2026-10-14 | results/deepvid_edfig1_20261014/denoised | ep2 recipe per movie on DeepVID ED-Fig1 v1 (not dark-subtracted) input, stage A; superseded by sf_dvid2_* |
| `sf_dvid_00103_ep2B` | 2.3G | B | model_{0,1,2,3}.pth(463M each) event_flags_roi.npz model_best.pth(463M) norm.npz | 2026-10-14 | results/deepvid_edfig1_20261014/denoised | ep2 recipe per movie on DeepVID ED-Fig1 v1 (not dark-subtracted) input, stage B; superseded by sf_dvid2_* |
| `sf_dvid_00104_blindA` | 5.0G | A | model_{0,1,2,3,4,5,6,7,8,9}.pth(462M each) model_best.pth(462M) norm.npz | 2026-10-14 | results/deepvid_edfig1_20261014/denoised | ep2 recipe per movie on DeepVID ED-Fig1 v1 (not dark-subtracted) input, stage A; superseded by sf_dvid2_* |
| `sf_dvid_00104_ep2B` | 2.3G | B | model_{0,1,2,3}.pth(463M each) event_flags_roi.npz model_best.pth(463M) norm.npz | 2026-10-14 | results/deepvid_edfig1_20261014/denoised | ep2 recipe per movie on DeepVID ED-Fig1 v1 (not dark-subtracted) input, stage B; superseded by sf_dvid2_* |
| `sf_dvid_00105_blindA` | 5.0G | A | model_{0,1,2,3,4,5,6,7,8,9}.pth(462M each) model_best.pth(462M) norm.npz | 2026-10-14 | results/deepvid_edfig1_20261014/denoised | ep2 recipe per movie on DeepVID ED-Fig1 v1 (not dark-subtracted) input, stage A; superseded by sf_dvid2_* |
| `sf_dvid_00105_ep2B` | 2.3G | B | model_{0,1,2,3}.pth(463M each) event_flags_roi.npz model_best.pth(463M) norm.npz | 2026-10-14 | results/deepvid_edfig1_20261014/denoised | ep2 recipe per movie on DeepVID ED-Fig1 v1 (not dark-subtracted) input, stage B; superseded by sf_dvid2_* |
| `sf_dvid_00106_blindA` | 5.0G | A | model_{0,1,2,3,4,5,6,7,8,9}.pth(462M each) model_best.pth(462M) norm.npz | 2026-10-14 | results/deepvid_edfig1_20261014/denoised | ep2 recipe per movie on DeepVID ED-Fig1 v1 (not dark-subtracted) input, stage A; superseded by sf_dvid2_* |
| `sf_dvid_00106_ep2B` | 2.3G | B | model_{0,1,2,3}.pth(463M each) event_flags_roi.npz model_best.pth(463M) norm.npz | 2026-10-14 | results/deepvid_edfig1_20261014/denoised | ep2 recipe per movie on DeepVID ED-Fig1 v1 (not dark-subtracted) input, stage B; superseded by sf_dvid2_* |
| `sf_dvid_00107_blindA` | 5.0G | A | model_{0,1,2,3,4,5,6,7,8,9}.pth(462M each) model_best.pth(462M) norm.npz | 2026-10-14 | results/deepvid_edfig1_20261014/denoised | ep2 recipe per movie on DeepVID ED-Fig1 v1 (not dark-subtracted) input, stage A; superseded by sf_dvid2_* |
| `sf_dvid_00107_ep2B` | 2.3G | B | model_{0,1,2,3}.pth(463M each) event_flags_roi.npz model_best.pth(463M) norm.npz | 2026-10-14 | results/deepvid_edfig1_20261014/denoised | ep2 recipe per movie on DeepVID ED-Fig1 v1 (not dark-subtracted) input, stage B; superseded by sf_dvid2_* |
| `sf_dvid_00108_blindA` | 5.0G | A | model_{0,1,2,3,4,5,6,7,8,9}.pth(462M each) model_best.pth(462M) norm.npz | 2026-10-14 | results/deepvid_edfig1_20261014/denoised | ep2 recipe per movie on DeepVID ED-Fig1 v1 (not dark-subtracted) input, stage A; superseded by sf_dvid2_* |
| `sf_dvid_00108_ep2B` | 2.3G | B | model_{0,1,2,3}.pth(463M each) event_flags_roi.npz model_best.pth(463M) norm.npz | 2026-10-14 | results/deepvid_edfig1_20261014/denoised | ep2 recipe per movie on DeepVID ED-Fig1 v1 (not dark-subtracted) input, stage B; superseded by sf_dvid2_* |
| `sf_dvid_00109_blindA` | 5.0G | A | model_{0,1,2,3,4,5,6,7,8,9}.pth(462M each) model_best.pth(462M) norm.npz | 2026-10-14 | results/deepvid_edfig1_20261014/denoised | ep2 recipe per movie on DeepVID ED-Fig1 v1 (not dark-subtracted) input, stage A; superseded by sf_dvid2_* |
| `sf_dvid_00109_ep2B` | 2.3G | B | model_{0,1,2,3}.pth(463M each) event_flags_roi.npz model_best.pth(463M) norm.npz | 2026-10-14 | results/deepvid_edfig1_20261014/denoised | ep2 recipe per movie on DeepVID ED-Fig1 v1 (not dark-subtracted) input, stage B; superseded by sf_dvid2_* |
| `sf_dvid_00110_blindA` | 5.0G | A | model_{0,1,2,3,4,5,6,7,8,9}.pth(462M each) model_best.pth(462M) norm.npz | 2026-10-14 | results/deepvid_edfig1_20261014/denoised | ep2 recipe per movie on DeepVID ED-Fig1 v1 (not dark-subtracted) input, stage A; superseded by sf_dvid2_* |
| `sf_dvid_00110_ep2B` | 2.3G | B | model_{0,1,2,3}.pth(463M each) event_flags_roi.npz model_best.pth(463M) norm.npz | 2026-10-14 | results/deepvid_edfig1_20261014/denoised | ep2 recipe per movie on DeepVID ED-Fig1 v1 (not dark-subtracted) input, stage B; superseded by sf_dvid2_* |
| `sf_dvid_00111_blindA` | 5.0G | A | model_{0,1,2,3,4,5,6,7,8,9}.pth(462M each) model_best.pth(462M) norm.npz | 2026-10-14 | results/deepvid_edfig1_20261014/denoised | ep2 recipe per movie on DeepVID ED-Fig1 v1 (not dark-subtracted) input, stage A; superseded by sf_dvid2_* |
| `sf_dvid_00111_ep2B` | 2.3G | B | model_{0,1,2,3}.pth(463M each) event_flags_roi.npz model_best.pth(463M) norm.npz | 2026-10-14 | results/deepvid_edfig1_20261014/denoised | ep2 recipe per movie on DeepVID ED-Fig1 v1 (not dark-subtracted) input, stage B; superseded by sf_dvid2_* |
| `sf_dvid_00112_blindA` | 5.0G | A | model_{0,1,2,3,4,5,6,7,8,9}.pth(462M each) model_best.pth(462M) norm.npz | 2026-10-14 | results/deepvid_edfig1_20261014/denoised | ep2 recipe per movie on DeepVID ED-Fig1 v1 (not dark-subtracted) input, stage A; superseded by sf_dvid2_* |
| `sf_dvid_00112_ep2B` | 2.3G | B | model_{0,1,2,3}.pth(463M each) event_flags_roi.npz model_best.pth(463M) norm.npz | 2026-10-14 | results/deepvid_edfig1_20261014/denoised | ep2 recipe per movie on DeepVID ED-Fig1 v1 (not dark-subtracted) input, stage B; superseded by sf_dvid2_* |
| `sf_dvidnmf_00101_A2` | 1.9G | A2 | model_{0,1,2}.pth(463M each) event_flags_roi.npz model_best.pth(463M) norm.npz | 2026-11-12 | results/deepvid_edfig1_20261014 (ours_nmf) | DenCell with NMF footprints on DeepVID ED-Fig1 movie, stage A2 (A = sf_dvid2_*_blindA) |
| `sf_dvidnmf_00101_B` | 2.8G | B | model_{0,1,2,3,4}.pth(463M each) event_flags_roi.npz model_best.pth(463M) norm.npz train_stageB.22898777.log | 2026-11-12 | results/deepvid_edfig1_20261014 (ours_nmf) | DenCell with NMF footprints on DeepVID ED-Fig1 movie, stage B (A = sf_dvid2_*_blindA) |
| `sf_dvidnmf_00101_Bnocell` | 2.3G | B | model_{0,1,2,3}.pth(463M each) event_flags_roi.npz model_best.pth(463M) norm.npz train_stageB.22898777.log | 2026-11-12 | results/deepvid_edfig1_20261014 (ours_nmf) | DenCell with NMF footprints on DeepVID ED-Fig1 movie, stage B (A = sf_dvid2_*_blindA); no cell terms (roi_trace_w=roi_amp_w=0) |
| `sf_dvidnmf_00102_A2` | 1.9G | A2 | model_{0,1,2}.pth(463M each) event_flags_roi.npz model_best.pth(463M) norm.npz | 2026-11-12 | results/deepvid_edfig1_20261014 (ours_nmf) | DenCell with NMF footprints on DeepVID ED-Fig1 movie, stage A2 (A = sf_dvid2_*_blindA) |
| `sf_dvidnmf_00102_B` | 2.8G | B | model_{0,1,2,3,4}.pth(463M each) event_flags_roi.npz model_best.pth(463M) norm.npz train_stageB.22898784.log | 2026-11-12 | results/deepvid_edfig1_20261014 (ours_nmf) | DenCell with NMF footprints on DeepVID ED-Fig1 movie, stage B (A = sf_dvid2_*_blindA) |
| `sf_dvidnmf_00102_Bnocell` | 2.8G | B | model_{0,1,2,3,4}.pth(463M each) event_flags_roi.npz model_best.pth(463M) norm.npz train_stageB.22898784.log | 2026-11-12 | results/deepvid_edfig1_20261014 (ours_nmf) | DenCell with NMF footprints on DeepVID ED-Fig1 movie, stage B (A = sf_dvid2_*_blindA); no cell terms (roi_trace_w=roi_amp_w=0) |
| `sf_dvidnmf_00103_A2` | 1.4G | A2 | model_{0,1}.pth(463M each) event_flags_roi.npz model_best.pth(463M) norm.npz | 2026-11-12 | results/deepvid_edfig1_20261014 (ours_nmf) | DenCell with NMF footprints on DeepVID ED-Fig1 movie, stage A2 (A = sf_dvid2_*_blindA) |
| `sf_dvidnmf_00104_A2` | 1.4G | A2 | model_{0,1}.pth(463M each) event_flags_roi.npz model_best.pth(463M) norm.npz | 2026-11-12 | results/deepvid_edfig1_20261014 (ours_nmf) | DenCell with NMF footprints on DeepVID ED-Fig1 movie, stage A2 (A = sf_dvid2_*_blindA) |
| `sf_dvidnmf_00105_A2` | 1.4G | A2 | model_{0,1}.pth(463M each) event_flags_roi.npz model_best.pth(463M) norm.npz | 2026-11-12 | results/deepvid_edfig1_20261014 (ours_nmf) | DenCell with NMF footprints on DeepVID ED-Fig1 movie, stage A2 (A = sf_dvid2_*_blindA) |
| `sf_dvidnmf_00106_A2` | 1.4G | A2 | model_{0,1}.pth(463M each) event_flags_roi.npz model_best.pth(463M) norm.npz | 2026-11-12 | results/deepvid_edfig1_20261014 (ours_nmf) | DenCell with NMF footprints on DeepVID ED-Fig1 movie, stage A2 (A = sf_dvid2_*_blindA) |
| `sf_dvidnmf_00107_A2` | 926M | A2 | model_{0}.pth(463M each) event_flags_roi.npz model_best.pth(463M) norm.npz | 2026-11-12 | results/deepvid_edfig1_20261014 (ours_nmf) | DenCell with NMF footprints on DeepVID ED-Fig1 movie, stage A2 (A = sf_dvid2_*_blindA) |

### superseded (5 folders)

#### superseded / run12

| Folder | Size | Stage | Files | Newest | Results | Purpose |
|---|---|---|---|---|---|---|
| `sf_run12_abl_rc_a_k12_B_20261101_preempted` | 93M | B | model_{0,1}.pth(30M each) event_flags_roi.npz model_best.pth(30M) norm.npz roi_subset.json roistack_subset.tif | 2026-11-01 | - | First rc_a_k12 stage B, killed by preemption at ep2 (only model_0,1); replaced by sf_run12_abl_rc_a_k12_B_20261101 |
| `sf_run12_lg_pen05_acq17auto` | 465M | B (ep2 two-branch recipe) | model_{3}.pth(465M each) event_flags_roi.npz norm.npz | 2026-09-25 | results/ep2recipe_20260925/acq17auto_ep3_denoised_00017.tif | ep2 recipe trained on acq 17 only with 18 automatic ROIs (ep3); train-on-test arm |
| `sf_run12_spatial_blind_tsf_pilot` | 1.9G | A2-like (ep2 lineage: blind TSF + spatial branch, pixel loss) | denoised_00017.tif(1415M) event_flags.npz model_best.pth(465M) norm.npz | 2026-07-25 | - | ep2 lineage parent (blind TSF + spatial branch, pixel loss); warm-start for ep2recipe/auto_roi/whole_20261029; contains a 1.4 GB denoised_00017.tif |
| `sf_run12_twobranch_v3_bs4` | 465M | other (Aug two-branch v3) | model_{0}.pth(465M each) CLEANUP_20260924.json DONE_TRAIN epoch_selection.json event_flags.npz norm.npz | 2026-09-24 | results/twobranch_v2/twobranch_v3_bs4 | Aug two-branch v3 with 7x7 blind spot ('eye-approved' multi-acq); only model_0 kept; denoised output used by build_dashboard/rim_metric |
| `sf_run12_yfloor_4400` | 3.3G | A (ep2 lineage: blind TSF, no masks) | model_{11}.pth(464M each) CLEANUP_20260924.json denoised_00005.tif(1415M) norm.npz preserve_00017_free.tif(1415M) | 2026-09-24 | - | ep2 lineage grandparent stage A (blind TSF, no masks, model_11); 'big' stage-A init in footprints_20261030 mf_pipeline; holds two 1.4 GB denoised tifs |

## Problems

**Opaque names**
- The `_20261101` suffix on every `sf_run12_abl_*` folder is the family date. Runs trained 11-13 to 11-20 (gen, gen2,
  hand_past_rep4, nmf_cofire, unet) still carry it.
- `sf_best_best_*` doubles "best" because VAR=best and NAME=best_<DS> (`train.sbatch:38`).
- `lg_pen05`, `ep2B`, `blindA` and `pr` only make sense with the August ep2 history (see the naming scheme above).
- Recording names are spelled two ways: `v1_440` vs `v1_440Hz_00001`.
- `sf_dvid` and `sf_dvid2` differ only in input version (v2 = dark-subtracted).
- `rc_k19_A2` is the meeting model's A2 but is filed as a ROI-count run.
- `sf_run12_smallT_tiny_A_20261030` is the stage A of nearly everything on run12, yet it sits under a 10-30
  "model-size" name.

**Duplicates and failed runs**
- `model_best.pth` (190 files, 38.4 GiB) is always about 1–1.5 KB larger than the epoch files. It is probably a copy
  of one epoch plus metadata. This was not verified, because checkpoints were not loaded. 26.2 GiB of it is in
  public-data folders.
- `sf_run12_abl_rc_a_k12_B_20261101_preempted` (93 MB) is a killed first attempt. The rerun is
  `sf_run12_abl_rc_a_k12_B_20261101`.
- Four near-empty failed stage-B folders hold only event flags or logs: `sf_dvid_00101_ep2B`, `sf_dvid_00102_ep2B`,
  `sf_dvid2_00102_ep2B`, `sf_dvid2_00105_ep2B`. The `_ep2B_ff` fallbacks replaced them.
- `sf_dvid_*` (82.2 GiB) is the v1-input version of the DeepVID benchmark, superseded by `sf_dvid2_*` (90.8 GiB).
- `sf_run12_lg_pen05` is byte-identical to `FINAL_MODEL/` (EXPERIMENTS_ARCHIVE.md:38).
- `sf_all_cur_{run11,run14,v1_440,v1_608}` are superseded by `sf_best_*` for the same recordings. They are kept as the
  "old_merged_footprints" comparator.

**Large training-state files**
- `last.ckpt`: 73 files, 14.3 GiB. Each is about 3× the weight file (weights plus optimizer state), so it is only
  needed to resume training. Breakdown:
  - 1.36 GiB each in `sf_best_v1_{330,440,608}_A2_20261123` and `sf_all_hand{,_er0}_v1_440_*` (6 files, ~8.2 GiB).
  - ~90 MB each in 56 run12 ablation stage-B folders (46 gen/gen2, hand19_rep4, 5 hand_past, 4 nmf) and in
    `sf_best_run{11,12,14}_A2_20261123`.
  - ~120 MB in 8 U-Net folders.
- Every-epoch weights are kept in stage-A folders where only the last epoch is used downstream (`model_9`, or
  `model_5` for tiny):
  - `blindA` epochs 0–8: 113.9 GiB, of which 97.5 GiB in the 24 `sf_dvid*_blindA` folders and 16.4 GiB in the four
    `sf_v1_*Hz_blindA`.
  - 5.0 GiB per DeepVID blindA folder.
  - Exception: wmove/viz4 read `smallT_tiny_A` model_0–5, so keep those.
- Denoised movies inside model folders: `sf_run12_yfloor_4400` holds two 1.4 GB tifs and
  `sf_run12_spatial_blind_tsf_pilot` holds `denoised_00017.tif` (1.4 GB), 4.1 GiB in total.
- The gen/gen2 folders hold `roistack_subset.tif`, but those files are small (<1 MB).

**Unknowns and gaps**
- No folder is unidentified: every name matches a script line or note.
- The best epoch for `sf_best_best_*` was never recorded.
- `results/best_20261123/runs/best_{v1_330,v1_440}` hold only `run.lock`, so those trainings were not scored. They
  likely died at the 11-23 /scratch quota, but this was not verified.
- best_run16 and best_v1_880 have no model folder at all.
- `results/dend880_20261102/runs/` now holds only `blob_rep4`. The d880 dend_merged_rep4 outputs survive only in
  `eval880.json`.
- `lg_pen05` itself: the meaning of `lg` is not stated in any kept file. "Long" (10-epoch lever runs) is an inference.

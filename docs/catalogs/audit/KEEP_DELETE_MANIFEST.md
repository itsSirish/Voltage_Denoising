# Keep / delete manifest — centred on DenCell (2026-12-03, for approval)

**Scope kept:**
- the model code: training, inference, reconstruction;
- the 2 models: the current tiny one (since 30 Oct) and the earlier big one (August, "ep2");
- the main ablations: hand masks · Cellpose masks · NMF masks · in- vs out-of-domain (masks on other cells) · baselines · causal (past-only) · kernel 5×5.

**Rules:**
- KEEP = needed for those.
- DELETE = a method we don't use, or a result outside that scope.
- ASK = your call.

Sizes are approximate (from the audits).

## models/ (now 56 GB) and archive/models/ (~227 GB)

| verdict | path | why |
|---|---|---|
| KEEP | `models/run12/stage_A/tiny_A_20261030` | current model, stage A |
| KEEP | `models/run12/hand_masks/tiny_A2_20261101`, `tiny_B_20261101` | hand-mask ablation (reference model for all figures) |
| KEEP | `models/run12/hand_masks/big_B_august_ep2` | the earlier big model |
| KEEP | `models/run12/nmf_masks/tiny_A2_20261101`, `tiny_B_cofiring_20261101`, `tiny_A2_20261123`, `tiny_B_20261123` | NMF ablation + all-data recipe |
| DELETE | `models/run12/nmf_masks/tiny_B_merged_dendrites_20261101` | older NMF variant, replaced by co-firing |
| KEEP | `models/run12/cellpose_masks/big_A_september`, `big_B_september` | Cellpose ablation |
| DELETE | `models/run12/cellpose_masks/big_B_background_september` | Cellpose background variant, not used |
| KEEP | `models/run12/no_masks/*` | reference for in/out-of-domain |
| KEEP | `models/run12/variants/past_only/*` (5) | causal ablation |
| KEEP | `models/run12/variants/kernel_5x5/*` (2) | kernel ablation |
| ASK | `models/run12/variants/unet_temporal/*` (5) | transformer vs U-Net: a baseline for the temporal branch; keep if it's in "baselines" |
| KEEP | `models/{run11,run14,run16,v1_*}/stage_A/*`, `…/nmf_masks/*` | our model on every recording |
| KEEP | `models/{run11,run16}/cellpose_masks/*`, `models/v1_440hz/hand_masks/*` | Cellpose / hand ablations on other recordings |
| DELETE | `archive/models/subset_of_cells` (68) | in/out-of-domain checkpoints; the scores + statistics + 3 example movies are kept in experiments |
| DELETE | `archive/models/past_only_repeats` (10) | causal repeats; their scores are kept |
| DELETE | `archive/models/recipe_20261111_superseded` (8) | 11 Nov checkpoints; scores + movies kept |
| DELETE | `archive/models/{superseded, unet_k30, kernel_test_cancelled, model_size_test, sampler_test}` (13) | not used |
| ASK | `archive/models/deepvid_public` (62, **194 GB**) | DenCell on the public DeepVID patch-clamp data (ground-truth ephys benchmark) — in or out? |

## experiments/ (299 GB)

| verdict | path | why |
|---|---|---|
| KEEP | `1_final_model/2026-11-23_best_model_all_data` | final recipe scores |
| KEEP | `1_final_model/2026-11-11_nmf_recipe_all_data` (43 GB, movies) | per-recording scores + the movies behind the run11/14/16/V1 dashboards |
| KEEP | `1_final_model/2026-11-02_880hz_dendrites` (6 GB) | V1 880 Hz model + its dashboard |
| DELETE | `1_final_model/2026-10-28_v1_frame_rates/outputs` movies (**56 GB**) | older V1 recipe outputs (the V1 stage-A models stay in `models/`); keep scripts + scores |
| KEEP | `2_pi_questions/*` | PI analysis, kernel test |
| KEEP (movies + scores) | `3_ablations/…tiny_pipeline_ablations/outputs/runs/` for **hand19_rep4, nmf_cofire_rep4, rc_k0, gen_f1_kall_s1, causal_hand, nmf_cofire_past, k_k1_5, unet_k4_hand, unet_k4_nmfco** | the main ablations (+ one out-of-domain example) |
| KEEP scores, DELETE movie | same folder: all `gen_*`, `gen2_*`, `rc_*` (other 58), `hand_past_*`, `nmf_past_*`, `hand_s2/s3/rep4_s3`, `nmf_s2/s3` | in/out-of-domain and causal statistics need the scores, not 58 movies (**~85 GB**) |
| DELETE | same folder: `A_causal, A_p8, p8_*, bs4_dend_merged_rep4, dend_merged_rep4(_rerun), causal_dend_rep4, causal_dend_merged_rep4, flash_* (4), fsig_*, split*_dend_merged_rep4, *_cover50, *_k8win, *_long9, *_tsal2, nmf_iter1_*, nmf_merged_rep0, nmf_regions_rep4, k_ctl_k3, k_kall_5, unet_k30_hand` | side tests, not in scope (~25 GB) |
| KEEP | `3_ablations/2026-11-01_roi_count_curves`, `2026-11-20_do_masks_generalise_to_other_cells` | in/out-of-domain results |
| KEEP / ASK | `3_ablations/2026-11-17_unet_vs_transformer` | with the U-Net question above |
| DELETE | `3_ablations/2026-10-29_whole_acq17`, `2026-09-17_coverage` | old, no outputs |
| KEEP | `4_cell_masks/2026-10-30_nmf_footprints`, `2026-11-16_cofiring_footprints`, `2026-09-25_cellpose_auto_masks` (incl. 6 Cellpose movies) | NMF + Cellpose mask ablations |
| DELETE | `4_cell_masks/2026-11-03_880hz_more_footprints` | superseded, no outputs |
| KEEP | `5_baselines/2026-11-13_support_retrain`, `2026-11-13_baselines_vs_dencell_one_ruler`, `2026-11-13_caiman_cell_finding`, `2026-11-17_nmf_vs_caiman` | baselines + cell finding |
| DELETE | `5_baselines/2026-09-10_baseline_closure` (23 GB), `2026-09_cellmincer_run12` (2.8 GB), `2026-09_deepvid_ports` | September baseline runs, replaced by the November comparison |
| ASK | `5_baselines/2026-10-14_deepvid_patchclamp_benchmark` (28 GB) | goes with `deepvid_public` above |
| KEEP figures, DELETE caches | `6_explainers/*` (keep ~60 MB of figures, delete ~0.84 GB of probe caches) | figures back the "what the model learns" slides |

## data/ (846 GB)

| verdict | path | why |
|---|---|---|
| KEEP | `raw_runs/run11`, `run12`, `run14`, `run16` | raw scans + hand masks |
| KEEP | production reconstructions (the `adaptive_yfloor` files `training_inputs/*` point to) + `new_800hz_20261028` aligned V1 recons/masks/traces | what the model reads |
| KEEP | `raw_runs/eod_flatfields` | needed by the reconstruction |
| KEEP | `reference_events/`, `caiman_assets/` | scoring, CaImAn baseline |
| DELETE | `raw_runs/reconstructions/` (adaptive_sharp, **80 GB**), `reconstructions_eodclean_validation` (1.5 GB), `reconstructions_yfloor_validation` (2.8 GB) | reconstruction methods we don't use |
| DELETE | non-production stages inside `reconstructions_yfloor065_validation` (yfloor, yfloor_eodclean, splataligned, eodclean_sy4…, **~131 GB**) | older stages of the same movies |
| DELETE | `new_800hz_20261028/*_adaptive.tif` unaligned (26 GB), `training_inputs/data_run12` (12 GB), dead link folders | superseded copies |
| DELETE | `public/FAST` (~16 GB + extracted), `public/SUPPORT` (~3 GB + extracted), `public/CellMincer` (Optosynth + 50 GB outputs) | public datasets not used by any kept experiment |
| ASK | `public/DeepVID` (zip 34 GB + edfig1 movies) | goes with the patch-clamp benchmark |
| ASK | `other_fov/oldfov3` (**127 GB**, raw + recon of the older field of view) | raw lab data, not used now |
| KEEP / DELETE | `other_fov/drive_import_20260923` | keep the run11 acq-00005 raw (move to `run11/`); delete the run16 duplicate |
| KEEP (reorganise) | D1: `data/<recording>/{raw, recon, masks, session}` | same files, no "validation" links |

## code/ (3.2 GB)

| verdict | path | why |
|---|---|---|
| KEEP | `dencell/` (model_v3, laine, train, infer, dataset + model.py, convhole.py, constrained_event.py, maskfree_event.py that they import) | the model |
| DELETE | `dencell/{model_v2, model_v3_convdec, train_dff, train_patchtrace, eval_frontier}.py`, `*.bak*` | old variants |
| KEEP | `eval/` scorers used by kept experiments + `eval/dashboards/` | evaluation |
| KEEP | `recon/voltage-imaging-recon` (vrecon/, scripts/, tests/) + `recon/jobs/recon_adaptive_acq.py` | reconstruction |
| DELETE | `recon/voltage-imaging-recon/{.venv, figures, Voltage_Denoising, Data, mip_archive}`, links, `__pycache__` (~1.4 GB) | environment, figures, a nested old app copy |
| DELETE | `recon/krig_backend.py`, `recon_kernels.py`, `preprocess_recon.py`, `splat_params.json`, old recon jobs | other recon methods |
| ASK | `recon/lab/` (1.4 GB: eo-accelerated-2p [has git], lab_repo_main, shohamlab_visstim [no git — no other copy known]) | lab code; deleting the two without git may lose them |
| KEEP | `baselines/third_party/{SUPPORT, CellMincer, DeepVID_gh}` + their wrappers | baselines |
| DELETE | `baselines/third_party/{DeepVIDv2, SUPPORT_shoham}`, wrappers for BM4D / SRDTrans / UDVD / RAFT | methods not used |
| DELETE | `sim/` | synthetic-data simulator, not used |

## archive/ (everything already moved out)

| verdict | path | why |
|---|---|---|
| KEEP | `archive/cleanup_records/` | move logs (needed to translate old paths) |
| DELETE | `archive/code/` (legacy code, old figure scripts, early ViT, flash), `archive/results/` (superseded results), `archive/presentations/` (old decks, diagrams, 18 artifact exports, 5 superseded dashboards), `archive/docs/` (old ledgers, ~40 reports), `archive/papers_duplicates/`, `archive/screenshots/` | not in scope |
| ASK | `archive/results/twobranch_v2/…/model_selected.pth` | weights of the August-approved "bs4" render (predecessor of the big model) |

**Totals if all DELETE rows run:**
- data: ~330 GB
- experiments: ~195 GB
- archive/models: ~33 GB (+194 GB if `deepvid_public` goes)
- code: ~1.5 GB
- archive: a few GB

ASK items decide another ~350 GB.

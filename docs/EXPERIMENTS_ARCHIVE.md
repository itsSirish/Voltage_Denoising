# Experiments archive (cleanup of 2026-12-02)

This file is the lasting record of every Voltage_Denoising experiment and model run whose data was deleted on
2026-12-02 to free `/scratch` (~1.1 TB). Each entry gives the question, method, recorded numbers, verdict and how
to rerun it. Numbers are copied from the result files and notes as they existed on 2026-12-02; nothing was re-scored.

## What was kept (not described here)

- **Data:** all raw data (runs 11/12/14/16, 800 Hz v1 rates, oldfov3, drive import, public datasets, CaImAn inputs) and
  all adaptive recon (in-use aligned recon, base yfloor stage, adaptive_sharp, validation variants, training_inputs).
- **Models (`support_transformer/results`, 209 runs):** final DenCell (`best_20261123`, `sf_all_cur_*`), hand masks
  (`hand19_rep4`), NMF masks (`nmf_cofire_rep4`), Cellpose masks (`sf_pr_*`, `sf_run12_lg_pen05_autobg` + lineage
  `lg_pen05`, `spatial_blind_tsf_pilot`, `yfloor_4400`), no masks (`rc_k0`), in/out-of-domain mask ablation
  (roicount `rc_*`, `gen`/`gen2`), autoregressive (`*causal*`, `*_past*`), U-Net, DenCell on public DeepVID data
  (`sf_dvid*`, to prune later), and the init chain (`smallT_tiny`, `maskfree_tiny_A`, `blindA`, `dend_merged_rep4`).
- **Results:** baselines (SUPPORT retrain/cmp, DeepVID, CellMincer, CaImAn, `baseline_closure`, `closure_20260911`),
  `best_20261123`, `alldata`, `dend880`, `v1rates` stage A/B, footprints, roicount, maskstats, explainability folders.
- **Dashboards:** 12 single-file pages (baselines, baselines+U-Net, hand vs NMF, roicount, causal, other runs).

## Where things went

- Every small text file (configs, metrics JSON, logs, scripts) from the deleted folders:
  `_archive/experiments_text_2026-12-02.tar.gz` (3,538 files).
- Every code file that lived inside a deleted experiment folder: `legacy/experiment_code/<folder>/...`.
- Scripts referenced below as `jobs/<x>`, `scripts/...` or root `*.py`: moved to `legacy/` if no longer used by an
  active pipeline (same relative path under `legacy/`).
- Deleted upstream clones and their commits: `_archive/DELETED_CLONES.md`.

## Corrections the archive pass found (read before trusting older notes)

- **The 17-frame "k8 window" test never ran.** `hand_k8win`, `nmf_k8win` and the `k8` A2 all used the normal 9-frame
  window (`k=4`, `T=9`), so the 11-13 note's "no height gain from a wider window" is unsupported.
- **B1′ is half untested, not closed.** The closure numbers in memory belong to the brick16 pair (median 0.887,
  54/153 chunks ≥ 0.90). The block3p8_frozen pair passes the conditional-mean gate in 135/153 chunks (median 0.957)
  and was never trained on.
- **Runs that died at the /scratch quota and have no results:** `sf_all_er0/nocell/rep2/blob` (2026-11-12),
  `flash_halo32` + the flash scoring (2026-11-23, so no halo strength was chosen), `epoch2_per_fov` (2026-09-25).
- `FINAL_MODEL/model.pth` and `norm.npz` are byte-identical to `support_transformer/results/sf_run12_lg_pen05/` (kept).

---

## A. Aug – mid Sep 2026

Scope note: several folders in this block are dated 2026-07-25/27 (file mtimes) and two run families are later (Oct/Nov); all are kept here in date order. Paths are relative to `/scratch/vsp7230/Voltage_Denoising` unless absolute. Metric rulers differ between entries and are NOT interchangeable: the canonical `fp_gate_scores.json` gate (`score_spatial_n2n_v2.py`: topo, amp, σ00017, bg σ, FP/silent cell; raw FP 12.69), `bgσ17` from the two-branch promote scoreboards (raw 486.7), `score_reference_free.py` (bg σ / in-cell σ / amp; raw run12 551.7, reads FINAL at 13.7 where bgσ17 says 9.7), and `score_one_ruler.py` (raw bg σ 468.79 or 552.35 depending on file). Data roots that July/Aug scripts reference at top level (`data_run12_yfloor_sessionaligned_reflectpad16/`, `data_oldfov_eodclean/`) now live under `data/training_inputs/` and `data/oldfov3/`, so old scripts need path edits before a rerun.

### temporal_radius (2026-07-25): does shrinking the blind TimeSformer's temporal blind radius (4 → 2 → 1) bring the spike back?
- **Method:** Inference only, on the frozen blind TimeSformer `support_transformer/results/sf_run12_yfloor_4400/model_11.pth` + `norm.npz`. Frames outside radius 1/2/4 are replaced by the mean of the kept neighbours, so the 9-frame slot layout is unchanged. Run12 held-out acq 00017 (all 4400 frames, `..._00017_recon_adaptive_yfloor_eodclean_sy4.tif`). Outputs go to `sf_run12_temporal_radius{1,2,4}`.
- **Result:** radius1: σ 16.14, spike_amp 405.6, spike SNR 9.32, detect 0.667, FP 54.0/silent cell, topology 0/4, amp 0.432 (registry: ROI-7 σ 61.5, bg σ 14.3). radius2: σ 11.04, SNR 13.54, FP 39.85. radius4: σ 8.03, SNR 15.40, FP 51.23. Full-frame pixel jitter r1 21.05 / r2 11.60 / r4 7.31, against 7.34 for the standard blind model. Measured H(Nyquist) for r1 is −0.450, against −0.017 for the 9-tap kernel.
- **Finding:** CLOSED NEGATIVE. Narrowing the hole does not restore the spike. An ideal 3-tap leave-one-out kernel has H(Nyq) = −1.000, a perfect doublet inverter (memory `blind-model-is-a-boxcar.md`, 2026-07-26 audit). Radius2/4 were never put on the canonical scoreboard.
- **Rerun:** `key_results/experiments/temporal_radius/run12_radius_single.sbatch` (VD_RADIUS=1|2|4) and `infer_temporal_radius.py`. ⚠ Both the sbatch and the script are inside the folder being deleted. The base checkpoint lives outside it, in `sf_run12_yfloor_4400`.

### gated_spatial (2026-07-25/26): can a bounded "blind-safe" gated spatial correction on a frozen blind TimeSformer keep spikes without adding noise?
- **Method:** `out = temporal + gate·residual_scale·tanh(spatial_correction)`. The gate is a fixed 7×7 annulus with the centre 3×3 removed, with its noise scale taken from context frames. Temporal trunk frozen (init `sf_run12_yfloor_4400/model_11.pth`; 102,337 of 121M params trainable). 16 run12 acqs × 1600 frames, k 4, 4 epochs, held-out 00017. Arms: `sf_run12_gate_b02_t1_s075_arch` (gate base .20, threshold 1, scale .75), `_b02_t1_s100_eventloss` (adds spike and ROI trace/amp losses), `_b03_t2_s100_ctxaug` (base .30, threshold 2, variable-context augmentation). Also inference-only gate-sparsity arms `gate_sparse_t2_w050` and `t5_w100`.
- **Result** (`HELDOUT_RESULTS.md`): arch: ROI noise reduction 4.48×, pixel jitter 173.03 (23.6× blind), spike kept 44.1%, FP 23.4/silent cell, doublets R/M/E 0/6/0. eventloss: 3.00×, 200.68, 60.8%, FP 28.5, 2/4/0. ctxaug: 3.44×, 156.75, 55.0%, FP 22.0, 1/5/0. Frozen blind TSF for comparison: 17.56×, 7.34, 38.7%, FP 51.7, 1/4/1. A post-hoc α=0.15 blend of eventloss gives σ 11.65, SNR 15.62, detect 1.0, FP 38.0. Registry: gate_sparse_t2_w050 3/4, amp 0.618, FP 76.08; t5_w100 2/4, amp 0.518, FP 64.23.
- **Finding:** Visually rejected for shimmer; the gated family is closed negative (recorded as "no effect" on spike preservation). The three main arms never got a canonical `fp_gate_scores.json`.
- **Rerun:** `run12_gated_single.sbatch` (VD_VARIANT=0/1/2), `run12_gate_sparsity_single.sbatch`, `gated_model_v3.py`, `branch_scale_sweep.py`, `score_pixel_jitter.py`. ⚠ All of these are inside the deleted folder. Run dirs: `support_transformer/results/sf_run12_gate_*`.

### results_dashboard (2026-07-25/27): one HTML review page for the late-July run12 experiments (no new experiment)
- **Method:** `build_dashboard.py` and siblings assemble `index.html` and `dashboard_data.json` from the gated variants (jobs 14773790/1/…), the α=0.15 blend and temporal radii 1/2/4, plus ROI 0/5/7 crop explorers and `roi7_results_grid_template.html`.
- **Result:** No new numbers. `dashboard_data.json` is the source of the temporal-radius and α=0.15 rows quoted above.
- **Finding:** Superseded by the later `figs/dashboard/build_dashboard.py` format (memory `the-dashboard-is-the-format`).
- **Rerun:** Builder scripts are inside the deleted folder.

### phase_stabilization (2026-07-25): is reconstruction shimmer phase-locked to the EOD scan, and removable before denoising?
- **Method:** Cross-fitted EOD-phase harmonic subtraction (h1, h2, h4): odd frames fit the correction applied to even frames and vice versa, using a 31-frame temporal baseline. Run12 acq 00017 raw scan plus the adaptive_yfloor_eodclean_sy4 recon. Only ROI 0/5/7 crops were materialised.
- **Result** (`run12_00017_phase_stabilization.json`): ROI-7 crop jitter: input 773.16, h1 772.39, h2 773.56, h4 776.06, against TimeSformer 15.14. Phase-locked high-pass energy fraction 0.0143 / 0.0163 / 0.0184. Event retention 100.9 / 100.9 / 100.5%. Median phase increment 0.283 cycles/frame.
- **Finding:** CLOSED NEGATIVE. A near no-op: it preserves events but removes almost no noise.
- **Rerun:** `phase_stabilize_roi057.py` (inside the deleted folder). It reads `data/raw_runs/run12/..._00017.tif`.

### cross_acquisition (2026-07-25/26): do the temporal_radius1 and gate-sparsity candidates behave the same on a second run12 acquisition (00005)?
- **Method:** Inference only, on run12 acq 00005 (`..._00005_recon_adaptive_yfloor_eodclean_sy4.tif`). VD_MODE radius1 used `sf_run12_yfloor_4400/model_11.pth`; sparse_t2 and sparse_t5 used the gate runtime override. Outputs went to `sf_run12_temporal_radius1/`, `sf_run12_gate_sparse_t2_w050/` and `sf_run12_gate_sparse_t5_w100/`, each as `denoised_00005.tif`. All three logs end `[cross-acq] DONE`.
- **Result:** No recorded result found in the folder (only 4 PNGs of acq00005 ROI0/ROI7 frames). The ledger notes only that `texture_seam_00005.json` rows exist for the gate-sparse and temporal-radius pilots.
- **Finding:** No verdict of its own; both families were closed on 00017 (see above).
- **Rerun:** `key_results/experiments/cross_acquisition/infer_run12_acq_single.sbatch` (inside the deleted folder). It calls scripts in the also-deleted `temporal_radius/` and `gated_spatial/` folders.

### exact_frame_score (2026-07-26): exact-frame canonical scores on run12 00017 for input, session-aligned blind TSF and centre-visible spatial N2N ep5
- **Method:** One score file, `run12_00017_scores.json`, from the run12 anchor scorer. No producing script or job was found (grep over jobs/ and *.py).
- **Result:** input_recon: σ 137.80, spike_amp 753.5, SNR 5.55, detect 1.0, FP 12.69/silent cell. blind_session: σ 8.31, amp 312.3, SNR 15.77, detect 0.667, FP 53.54. center_visible_ep5_session: σ 29.32, amp 178.4 (spike_keep 23.68%), SNR 5.55, detect 0.667, noise_red 4.70×, FP 11.54.
- **Finding:** The centre-visible N2N ep5 is closed negative: it keeps under a quarter of the spike.
- **Rerun:** Nothing beyond the JSON.

### motion_diagnosis (2026-07-26/27): is motion or alignment confounding spike timing and masks, and what is the canonical session-aligned input root?
- **Method:** Recover the lab's per-frame subpixel Fourier shifts by phase correlation and transfer them to the adaptive-yfloor+sy4 recon. Build `data_run12_yfloor_sessionaligned_reflectpad16` (16 px reflect pad). Run a ROI7 centre-blind timing diagnosis on the blind TSF.
- **Result:** Reproduces the lab-aligned splat at median corr 0.999321 (00017) / 0.999204 (00005). Motion: 00005 median 3.58 px, max 8.97; 00017 median 0.38, max 1.43. Omitted session offset: 1.25 px median, 2.72 max. Certification PASS: 17 acqs, max shift 11.08 px, median splat corr 0.99893, 1 flagged frame. Aligning 00017 moves input topology from 4/6 to 5/6 resolved doublets. Blind output peaks land at 2910/2912 against true 2909/2911 (a one-frame-late ghost). Aligned split-raw gate on held-out 00017: 0 silent-cell triggers, 12/14 anchors, 8/8 complexes.
- **Finding:** Session alignment is live (the canonical pre-denoising root). Rigid motion cannot fake a spikelet. The fixed-profile raw-guided add-back was rejected ("mask pasted on"). The blind model's "preserved doublet" is a ghost (closed negative).
- **Rerun:** `prepare_sessionaligned_reflectpad_data_root.{py,sbatch}`, `certify_sessionaligned_reflectpad_root.py`, `infer_*.sbatch`, `roi7_center_blind_diagnosis.py`, plus the `run12_sessionaligned_reflectpad16_certification.json` and alignment-offset JSONs. ⚠ The builder and certificate for the canonical run12 data root are inside the deleted folder. The data root itself is now at `data/training_inputs/data_run12_yfloor_sessionaligned_reflectpad16`.

### spatial_n2n (2026-07-26 → 08-07): home of the same-frame spatial Noise2Noise family (champion high band), plus the A5 footprint-FiLM test (08-06)
- **Method:** Code and launchers for the family:
  - `train_spatial_n2n_v2.py --pair block3`: symmetric A→B/B→A N2N on the block3p8 photon-split arms from `raw_sample_oracle/guard_band_independence`. It produced `block3_v2ep44`, the high band of the smooth band-split champion.
  - R2R arms, Blind2Unblind (A3), temporal-guard N2N, centre-visible TSF N2N, learned fusion.
  - A5 (job 15449394): soft static footprint map → zero-init per-pixel FiLM on every hidden layer; 16 acqs, held-out 00017; checkpoint `epoch_044.pt` fixed before training; fused with the blind low band at w=1.
- **Result:** block3_v2ep44: 4/4, amp 0.679, σ00017 59.4, bg σ 135.3, FP 10.15. r2r_a100: 4/4, 0.674, 60.1, 139.6, FP 8.92. A5: 4/4, amp gain 0.828, ROI-7 σ 75.2, bg σ 101.1, FP 13.85, ROI/BG texture ratio 1.511×. Comparators: unmasked smooth 0.713 / 56.9 / 129.1 / 10.62 / 1.019×; masked band-split 69.83×.
- **Finding:** A5 fixes the paste seam but fails on noise: closed negative, with FiLM kept as a reusable component. The block3 high band remained the champion's component.
- **Rerun:** `run_spatial_n2n_v2.sbatch`, `jobs/a5_footprint_conditioned.sbatch`. ⚠ This folder holds `score_spatial_n2n_v2.py`, the canonical FP-gate scorer that writes every `fp_gate_scores.json` (METHOD_REGISTRY: "the one authoritative gate"), and `train_spatial_n2n_v2.py`. 16 job files reference code here, as does `laine_a2/train_laine_predictive.py`. Deleting this folder breaks rescoring and retraining of the champion. Corpus: `key_results/experiments/raw_sample_oracle/` (outside this list).

### sample_split_n2n (2026-08-05/06): is the champion's photon-split N2N held back by its split rule or by train/apply mismatch?
- **Method:**
  - B1 split-rule probe: six raw-sample split rules plus an unfrozen block3p8 control, on two acqs.
  - B1′ brick16 scale gate: full 4400 frames on 00017/00005.
  - Arm inference: the block3_v2ep44 checkpoint applied to its own 37.5%-photon arms, and their average.
- **Result:**
  - Fast-axis noise correlation ρ 0.391 at lag 1, 0.019 at lag 2, flat to lag 64.
  - brick16 at 50% photons/arm: ρ 0.0356 (probe), 0.0368 at 4400 frames. It FAILS the conditional mean on 00017 (mean-image corr 0.926 vs block3p8 0.995); 00005 passes (0.976).
  - Arm blur 0.964 vs full recon 0.594 px.
  - arm_A 4/4, amp 0.726, bg 165.4, FP 30.23. arm_B 3/4, 0.774, FP 30.15. arm_avg 3/4, 0.750, bg 138.5, FP 19.31. Shipped f(full) FP 10.62.
- **Finding:** Arm inference REFUTED: photon count dominates distribution match. The brick16 corpus rebuild was stopped and the retrain never ran (closed negative). The ledger later corrects the memory: the block3p8_frozen pair passed the conditional mean in 135/153 chunks, and the "all 153 FAIL" figure was brick16's.
- **Rerun:** `jobs/{b1_split_probe,b1prime_brick16_gate,b1prime_brick16_corpus,b1prime_brick16_retrain,arm_inference_test}.sbatch`. ⚠ `arm_inference/arm_*/denoised_*.tif` are symlinks to `denoisedA/B_*.tif` and `jobs/laine_a2_*.sbatch` expects `arm_inference/armA_/armB_{ACQ}.tif`. None of these targets exist on disk now.

### laine_a2 (2026-08-06): can a Laine-2019 predictive posterior re-admit the observed centre pixel and keep spike amplitude without noise?
- **Method:** 80.7k-param radius-3 exact-blind CNN emitting a Gaussian prior mean/variance. Observation variance fixed from robust A−B differences of the block3 arms. Closed-form centre-visible posterior, averaged over matched A/B arms. 16 acqs, held-out 00017. 20 epochs, batch 16, patch 96, channels 40, features 48, lr 2e-4; epoch 20 declared beforehand (job 15450125). Precision sweep over prior-variance scale 0 / 0.125 / 0.25 / 0.5 / 1.0, selected on 00005 only (job 15451247).
- **Result:** Posterior: 4/4, mean amp gain 0.935, ROI-7 σ 117.4, bg σ 273.6, FP 21.92/silent cell, texture 1.915×. Sweep: 0 → 2/4, amp 0.576, bg 84.7, FP 22.77; 0.125 (selected) → 4/4, 0.830, ROI-7 σ 99.6, bg 115.8, FP 23.85; 0.25 → 0.881, bg 151.3, FP 24.77; 0.5 → 0.916, bg 209.1, FP 23.31. Raw FP 12.69; unmasked smooth 10.62.
- **Finding:** CLOSED NEGATIVE. Amplitude works, noise and false events fail; temperature tuning is closed. The centre-measurement path was kept as an idea. One ledger row says the selected scale is "0.0125 (not 0.125)", but `selection.json` and PRECISION_RESULTS.md both say 0.125 (pvs0125).
- **Rerun:** `jobs/laine_a2_predictive.sbatch`, `jobs/laine_a2_precision_sweep.sbatch`. Checkpoints are in `support_transformer/results/sf_run12_laine_a2_predictive/` (outside this list). ⚠ `train_laine_predictive.py` and `infer_laine_posterior.py` are inside the deleted folder and import from `spatial_n2n/`. The arm TIFFs the inference expects (`sample_split_n2n/arm_inference/armA_/armB_*.tif`) are already missing.

### framerate_e1 (2026-08-06): would a higher acquisition frame rate (880 Hz) help resolve doublets?
- **Method:** `e1_invariance.py`. Decimation ladder variance law σ_obs(d)² = σ_true² + d²/12, at fixed confirmed peak positions. Full 4400 frames, two acqs, 500 phase-randomised surrogates, 300 injection trials, 200 spatial-coherence surrogates. Pre-registered refute threshold: boxcar fraction > 0.20.
- **Result:** At 440 Hz the sampling boxcar is 4.9% of observed event variance. 880 Hz predicts 1.8% narrower FWHM and 1.9% better separation, at 41% more photon noise. Narrow-event mixture MLE 0% (95% upper bound 21%). σ tracks 1/√d (0.703 vs 0.707, 0.516 vs 0.500, 0.405 vs 0.408). Spike FWHM 3.5 frames; SNR peaks at 73–110 Hz.
- **Finding:** CLOSED NEGATIVE: both predeclared claims upheld. The helpful acquisition lever is more photons per unit time, not more frames.
- **Rerun:** `jobs/framerate_e1_invariance.sbatch` (cpu_short). The output `figs/framerate_e1/e1_invariance.json` lives outside the folder. ⚠ The script `e1_invariance.py` is inside the deleted folder.

### poisson_nlpca (2026-08-06/07): does Poisson non-local PCA (Salmon et al.) help in this sub-photon regime?
- **Method:** Refutation of the observation model (photon-transfer curve, non-negativity, independence), then a controlled run of the estimator with the Poisson VST versus an identical Gaussian arm. Run12 00017 and 00005, full 4400 frames (`method_vst/`, `method_gauss/`).
- **Result:** Data sit at 0.15–0.58 photons/sample. 17.4–26.9% of samples convert to negative counts. Removing the negatives contradicts the PTC slope by 8.3–11.9×. Noise correlation +0.386 on the raw fast axis. Background-σ reduction with VST 1.698× vs 2.011× without (00017), 1.763× vs 2.118× (00005). FP 14.23/silent cell with VST vs 12.23 without (raw 12.69).
- **Finding:** CLOSED NEGATIVE twice (model and experiment). The Poisson likelihood is a cost.
- **Rerun:** `jobs/poisson_nlpca_closure.sbatch`. The full write-up `key_results/POISSON_NLPCA_CLOSURE.md` lives outside the folder. ⚠ `poisson_nlpca.py`, `refute_poisson_likelihood.py` and `refutation_numbers.json` are inside the deleted folder; the ledger also cites `refutation_numbers.json` for the N2N spatial-correlation cap.

### twobranch_v2 (+ run dir sf_run12_twobranch_v3_bs4) (2026-08-06 → 08-19): which levers improve the two-branch model (blind temporal TimeSformer + Laine same-frame spatial branch, 121.35M)?
- **Method:**
  - Base fleet (`jobs/twobranch_lever_fleet.sbatch`): arch v3, factorized, k 4, 6 epochs, batch 8, lr 1e-4, spatial_blind bs_radius 5, laine_ch 48, spike_w 4, roi_trace_w 2, roi_amp_w 1, event_fraction 0.5. Warm start `sf_run12_spatial_blind_tsf_pilot/model_best.pth`. Run12 acqs 00001–00016, held-out 00017.
  - Arms: v2 bs3 levers (job 15449512) and its joint-ViT companion (15450774); v3 bs4/bs5; levers k8, spike_w 1.5, event-loss off, joint ViT, bs 6/7/8, spatial_pen 0.05–2.0; 10-epoch `lg_*`; final pen bracket `tb_fin_pen07/10/14/05bs4`; mask-free strict/pseudo-event/scratch.
- **Result** (bgσ17 / amp / topo / FP):
  - Winner lg_pen05 ep2: 9.7 / 1.029 / 4/4 / 29.6.
  - pen 1.0: 10.4 / 0.892 / 3/4. pen 2.0: 9.5 / 0.890 / 2/4. pen 0.5 at bs4: 32.5.
  - Dead knobs: k8 28.8, spike_w 27.3, event-off 33.0, joint ViT 33.4.
  - bs4 ep0 (approved render): 54.4 / 1.038. Long bs4 ep35: 115.5.
  - v2 epoch ladder: bg 111.5 → 153.9 over ep1–8.
  - Mask-free (reference-free ruler): strict bg 6.98 / amp 0.456; pseudo 11.41 / 0.462; scratch 10.15 / 0.237.
- **Finding:** spatial_pen is the only live lever. More training worsens results (invented 16–24 px coherent texture). `lg_pen05` ep2 became FINAL_MODEL (2026-08-15/16). The selector picks epoch 0 by construction. The mask-free runs were flatteners, but that verdict was REOPENED on 2026-08-19 as a four-variable confound.
- **Rerun:** `jobs/twobranch_lever_fleet.sbatch`, `jobs/twobranch_v2_levers_run12.sbatch`, `jobs/run12_maskfree_{strict,pseudoevent,scratch}.sbatch`. The FINAL checkpoint is safe in `key_results/FINAL_MODEL/`. ⚠ `support_transformer/results/sf_run12_twobranch_v3_bs4/model_0.pth` and `twobranch_v2/twobranch_v3_bs4/model_selected.pth` are the only weights of the user-approved bs4 render (the 2026-09-25 cleanup explicitly kept it as "APPROVED RENDER").

### cm_bands (2026-08-10/11): can CellMincer's low noise floor be kept by using only one of its frequency bands?
- **Method:** Band recombination `out = gauss_t(low, 1.4) + g·(high − gauss_t(high, 1.4))` with σ 1.4 frames (f_3dB 41.7 Hz) and g 1.0. Low and high bands came from CellMincer radius-2 (`cellmincer_r2`), block3_v2ep44 or the blind TSF.
- **Result:** cmlow_b3high: 4/4, amp 0.711, bg σ 135.81/140.37, FP 15.15. blindlow_cmhigh: 3/4, amp 0.558, bg 112.01/146.63, FP 37.85. cmlow_cmhigh: 4/4, amp 0.556, bg 116.73/154.31, FP 40.15 (reproduces CellMincer r2). Incumbent FP 10.62.
- **Finding:** CLOSED NEGATIVE, structurally: CellMincer's σ and its false positives are the same property and both live in its high band.
- **Rerun:** No producing script found; `manifest.json` records the formula and sources. ⚠ `cm_bands/cellmincer_r2/denoised_*.tif` are dangling symlinks: the target `cellmincer_run12_radius2/` no longer exists, and the CellMincer source tree is also gone.

### run11_pen + run11_FINAL + runs r11_base_l2 / r11_l1_p05 / r11_l1_p15 (2026-08-17/18): first two-branch training on run11 (180×499, 42 ROIs); L1 vs L2 spatial-penalty norm; does run12 FINAL transfer?
- **Method:**
  - `jobs/run11_pen_fleet.sbatch`: 6 epochs, warm start `key_results/FINAL_MODEL/model.pth`, run11 00001–00016, held-out 00017. Data `data/training_inputs/data_run11_adaptive_sessionaligned` → `data/raw_runs/run11/`; own mean/std.
  - Arms: r11_base_l2 (pen 0.5, l2), r11_l1_p05 (0.05, l1), r11_l1_p15 (0.15, l1).
  - `run11_FINAL/`: zero-shot FINAL_MODEL via `infer_tiled.py` on acqs 00001/00002/00017.
- **Result** (`score_reference_free.py`): raw bg σ 495.3, in-cell σ 735.3. r11_l1_p15 ep0 13.6 / 68.9 / amp 0.838. r11_base_l2 ep0 39.0 / 83.2 / 0.796. r11_l1_p05 ep0 49.7 / 118.5 / 0.799. FINAL zero-shot 18.4 / 21.5 / 0.204.
- **Finding:** L1 at 0.15 dominates; ep0 wins all three runs. FINAL does not transfer: it flattens and erases cells. run11_pen was superseded by run11_fruitful r11_fl1. ⚠ Later (2026-08-20 audit): run11 00017 has a ×1.59 gain step at frame ~3226, so amplitude and dF/F numbers on it are contaminated.
- **Rerun:** `jobs/run11_pen_fleet.sbatch`, `jobs/run11_pen_infer_acq.sbatch`, `jobs/run11_final_infer.sbatch`. The init lives in FINAL_MODEL (kept). The run dirs `support_transformer/results/r11_*` are being deleted. The only `/scratch/sd5963` use is `HF_HOME=/scratch/sd5963/.huggingface` (a cache, not data).

### run11_fruitful + runs r11_fl1 / r11_sub15 (2026-08-18): does a background "flicker" penalty and sub-epoch checkpointing stop the invented-texture drift?
- **Method:** `jobs/run11_fruitful.sbatch`. New `--flicker_w 1.0` (coherent deviation from the temporal baseline, background only, `flicker_blur 17`, `flicker_dilate 8`) and `--ckpt_every_steps`. spatial_pen L1, spike_w 4.0, l1_frac 0.5, 2 epochs cosine, warm start FINAL_MODEL, run11 00001–16 / held-out 00017; 8784 steps/epoch. r11_sub15 = the same without flicker, sub-step checkpoints only.
- **Result** (reference-free ruler, bg σ / in-cell σ / amp): r11_fl1 model_0 10.25 / 26.37 / 0.947; s3000 10.47 / 25.72 / 0.946; s14000 10.91 / 28.71 / 0.924. r11_sub15 s3000 9.83 / 46.37 / 0.830; model_0 14.34 / 67.03 / 0.815. Prior best r11_l1_p15: 13.6 / 68.9 / 0.838.
- **Finding:** Flicker wins on all three axes on run11, and the optimum sits inside epoch 0 (~step 3000). Corrected 2026-08-21: across four A/Bs the in-cell win generalises but the background win does not (−24% / +5% / −0.1% / +24%). No visual verdict recorded. Both jobs hit the 8 h wall.
- **Rerun:** `jobs/run11_fruitful.sbatch`. The init is in FINAL_MODEL (kept). Per-checkpoint parts and loss-term JSONs are inside the deleted folder.

### spatial_bias (2026-08-19/20): has the TimeSformer branch memorised absolute cell positions?
- **Method:** `probe_spatial_bias.py` / `probe_branch_equivariance.py`: roll the input by s px, denoise, roll back; interior only, 40 px margin, 48 windows. Tested on r11_fl1 model_0 / s1000, r11_sub15 model_0 (run11), FINAL `sf_run12_lg_pen05/model_2.pth`, and the patch-trained `sf_run12_r12_patch_fl1` ep0/ep9 (run12).
- **Result:** r11_fl1 TSF branch relRMS 0.633 at a 4 px shift (full output 0.569); 8 px 0.809; 16 px 0.900. The Laine branch changes only 1.3–5.5%. Already 0.543 at s1000. Patch fingerprint 3.5× (r11_sub15 4.10×). Run12 FINAL: 0.4231 at 4 px, 0.8054 at 16 px; modmap 2.62×. Patch-trained ep0 0.4887 / ep9 0.6780 at 4 px. The acceptance target was relRMS < 0.1.
- **Finding:** Position memorisation is confirmed (closed negative). The cause is no spatial augmentation plus a learned per-absolute-position query. Patch training did not fix it, and the whole memorisation-fix family was visually rejected on 2026-08-21.
- **Rerun:** `jobs/probe_spatial_bias.sbatch`, `jobs/probe_branch_equiv.sbatch` (jobs 16060702/16060799). It needs the r11_fl1 / r11_sub15 checkpoints, which are being deleted.

### cross_fov_oldfov (2026-08-19/20): does run12 FINAL_MODEL work zero-shot on the old FOV (150×382, padded into 192×480)?
- **Method:** `jobs/crossfov_oldfov_final.sbatch`: FINAL_MODEL on `data_oldfov_eodclean/recon_0000{1,5}_adaptive_sharp.tif` (now under `data/oldfov3/`), scored with `score_reference_free.py`.
- **Result:** 00001: raw bg σ 72.426 / cell σ 80.606 → 1.743 / 0.853, amp 0.0044 on the single event. 00005: 71.781 / 79.385 → 1.730 / 0.846, 0 events.
- **Finding:** TOTAL COLLAPSE (closed negative): the output is essentially a still image, consistent with position memorisation.
- **Rerun:** The sbatch is above. The two output TIFFs and the score JSONs are inside the deleted folder.

### run11_audit (2026-08-20): why do run11 dashboard waveforms look bad: reconstruction, masks, or our trace pipeline?
- **Method:** A five-strand audit with adversarial verification (13 findings survived, 7 refuted). The folder holds about 100 probe scripts and arrays.
- **Result:** The default dashboard trace was `roi_mean` in raw counts, not dF/F. The rolling-MAD edge bug put 90.9% of detected spikes (388/427) in the first/last 440 frames. Our F0 sits about 1 noise-σ low. The run11 recon is not worse: per-ROI dF/F noise 12.49% vs 12.52%. run11 00017 has a gain step (ratio 1.590 between frames 3220 and 3230). 18/42 ROIs sit below +1σ contrast. No raw scan exists for run11.
- **Finding:** The reconstruction hypothesis is refuted; trace-pipeline bugs and the 00017 gain step are the causes. Do not build run11 deliverables on 00017.
- **Rerun:** The write-up `key_results/RUN11_TRACE_AND_RECON_AUDIT_20260820.md` lives outside the folder. ⚠ All probe scripts and arrays (`measure*.py`, `verif_*.py`, `f0_compare.py`, …) are inside the deleted folder.

### oldfov_twobranch + runs ofov_l2_p05 / ofov_l1_p15 / ofov_fl1 (2026-08-20/21): does the two-branch recipe work when trained on the old FOV itself?
- **Method:** `jobs/oldfov_twobranch_fleet.sbatch`. Old FOV padded to 160×384 (n_sp 240); warm start drops the position query; own mean/std. Data `data/oldfov3/data_oldfov_eodclean`, held-out 00050. Arms: L2 pen 0.5, L1 pen 0.15, flicker 1.0, with sub-step checkpoints.
- **Result** (reference-free ruler, old-FOV 00050): raw bg σ 71.22 / cell 78.42. ofov_l1_p15_0: 0.51 / 6.63, amp 0.286. ofov_fl1_s3000: 0.69 / 1.72, amp 0.202. ofov_fl1_0: 0.94 / 2.94, amp 0.270. ofov_l2_p05_0: 0.98 / 9.36, amp 0.345. Raw has only 1 event at 5σ across 19 ROIs (event_counts: ~0–2 per acq).
- **Finding:** Every arm keeps ≤ 0.345 of the single event, i.e. flattening. The job header itself warns that amp is "a direction, not a value" on this quiet FOV. No explicit verdict note found; two arms were shown on the 2026-08-28 old-FOV rivals dashboard.
- **Rerun:** `jobs/oldfov_twobranch_fleet.sbatch`, `score_ofov.sh`. Run dirs `support_transformer/results/ofov_*` are being deleted. The only `sd5963` use is the HF_HOME cache.

### run12_ladder (2026-08-20 → 09-03): one-variable-at-a-time run12 ladder covering saliency-gate calibration, event-penalty valve, no-position codes, patch training, even-ROI memorisation, flicker, gain, and the ROI recon-off arms
- **Method:**
  - Launchers: `jobs/run12_maskfree_ladder.sbatch` / `jobs/run_ladder.sbatch` (VD_SAL_K, VD_PEN_EVENT, VD_ROI_SUBSET, VD_FLICKER, …).
  - Init: `sf_run12_spatial_blind_tsf_pilot/model_best.pth`; run12 00001–16 / held-out 00017. Scored with `score_reference_free.py` (raw 551.67 / 836.24).
  - `l1w0roi` (2026-08-28): `--l1_frac 1.0 --spike_w 0 --roi_recon_w 0`, flicker 1.0, pen_event 0.10, ckpt every 1500 steps, scored with `score_one_ruler.py`.
- **Result** (bg σ / in-cell / amp):
  - k3_pe010 ep2 14.61 / 93.39 / 0.983. lg_pe000 ep2 13.71 / 0.972. lg_pe010 17.50.
  - nopos_whole ep2 33.10 / 151.33 / 1.040. nopos_patch ≤ amp 0.575 (in-cell/bg 1.20–1.26). patch_fl1/sc005/sc020 amp 0.20–0.37.
  - evenroi amp 0.756 → 0.566 over ep1–5. k3_pe010_fl1 ep1 11.05 / 44.78 / 0.965. sq_wholeframe ep2 15.91 / 0.985.
  - l1w0roi ep0 8.06 (58.1×) / 39.27 / 1.061, d′ 158.5; step 3000: 6.29 / 1.002, d′ 198.9. l1w0roi_pure ep0 8.26 / 18.74 / 0.160.
- **Finding:** The calibrated gate ties a correctly configured legacy gate (crossed interaction). No-position costs 2.3× in bg σ. Patch training is CLOSED. The whole memorisation-fix family (nopos, patch, evenroi, mask-free) was visually rejected on 2026-08-21 ("all of those seem horrible"). l1w0roi was the first arm to win on both axes; no visual verdict recorded. Gain arms `k3pe010fl1_g010/g030/g100` (gain_w 0.1/0.3/1.0; jobs 16158801–3; outputs written 2026-08-22): no recorded result found (checked logs, memory, ledgers).
- **Rerun:** Launchers above (`VD_INFER_EPOCHS` fix after the 2026-08-21 disk-quota crash). Score tables `scores_00017*.json`, `doublet_dips.json` and `gtfree_sn2n_00017.json` are inside the deleted folder; the l1w0roi tables are also copied in `key_results/TWOBRANCH_CONFIG_LEDGER.md`.

### run14_ladder + run16_ladder + runs sf_run14_r14_base / _r14_fl1, sf_run16_r16_nopos / _r16_nopos_fl1 (2026-08-21): does the flicker penalty generalise to other sessions?
- **Method:** Ladder launcher, 6 epochs, saliency_k 3, pen 0.5, pen_event 0.10. Init `sf_run12_spatial_blind_tsf_pilot/model_best.pth`. run14 uses run12 norm, 192×480; run16 uses its own norm, 192×656, shared_query + no_pos_sp. Data `data/training_inputs/data_run{14,16}_yfloor`, held-out 00017.
- **Result** (bg σ / in-cell / amp): run14 raw 391.9 / 715.7 (3 events). r14_base ep1 11.94 / 100.95 / 0.840. r14_fl1 ep1 11.70 / 50.43 / 0.771. run16 raw 674.5 / 1071.0 (5 events). r16_nopos ep5 39.05 / 195.86 / 1.026. r16_nopos_fl1 ep4 48.59 / 170.21 / 0.946.
- **Finding:** Flicker cuts in-cell σ everywhere but its background effect is arm-dependent. Amplitude fell 8–9% on run14/run16 (memory `run11-flicker-penalty-wins`, corrected 2026-08-21 10:25). Qualification doc: run14 is a clean drop-in but sparse (0.52 events per ROI-acq); unverified (its verifiers died).
- **Rerun:** `jobs/run12_maskfree_ladder.sbatch` (logs `vd_r14_*`, `vd_r16_*`), `jobs/score_new_arms_20260821.sbatch`. `key_results/RUN14_RUN16_QUALIFICATION_20260820.md` is kept.

### oldfov_pad (2026-08-28): padded old-FOV inputs/outputs for an old-FOV rivals dashboard
- **Method:** Referenced only by `figs/dashboard/extra_oldfov_20260828.json`, which expects `deepvid_pad_{acq}.tif` and `support_pad_{acq}.tif` here. Only `blindtsf_scaled_00050.tif` remains.
- **Result:** The dashboard labels record DeepVID "spk_keep 69.6%, noise_red 1.40x" and SUPPORT "noise_red 34.3x, spk_keep 0.3%". No score file in the folder.
- **Finding:** No verdict recorded. The page `figs/dashboard/oldfov_00050_rivals4_20260828_SINGLEFILE.html` lives outside the folder.
- **Rerun:** No producing script found.

### hybrid_meeting_20260910 / _r2 (2026-09-10): can a ROI-free local temporal-attention U-Net + same-frame Laine branch beat epoch2 (FINAL)?
- **Method:** Random init. Local temporal-attention U-Net (channels 24, spatial 32, k 4) plus a radius-5 Laine same-frame branch, pointwise additive fusion. No ROIs and no absolute spatial embeddings. Uniform 160 px crops, 0.5·L1 + 0.5·MSE, max 30k updates. Training acqs 1–15, validation 16, development 17; aligned reflectpad16 recons. The first job (17329268) failed with CUDA invalid configuration from unchunked attention; the retry r2 is job 17332991.
- **Result:** r2 reached 30000 steps ("convergence_established": false), best validation 0.7644. ROI7 quiet difference-MAD 33.039 vs epoch2 78.452 (input 122.414), 0 quiet crossings. It lost the exact maxima at 1651/1655 and 2909, with negative valley depths.
- **Finding:** "NOT a win": it buys noise by losing doublet structure. Failed the closure development screen.
- **Rerun:** `jobs/hybrid_meeting_20260910.sbatch`, `jobs/audit_hybrid_meeting_20260910.sbatch`; frozen source in `source/` (inside the deleted folder). Metrics are copied to `key_results/meeting_20260911/hybrid/` (kept). ⚠ `best.pt` and all step checkpoints are only in `_r2`.

### closure_20260911 (2026-09-11): with adequately trained rival baselines, does a new spatial-attention candidate beat epoch2?
- **Method:**
  - DeepVID continuation up to 12 more passes (plateau rule).
  - Fresh matched16 CellMincer: 80k steps, n_batch 16 (the first attempt failed on SLURM ntasks; retry `cellmincer16_r2`).
  - Stock SUPPORT with a repaired checkpoint guard (`support_repair`, 500 epochs). The original run flooded about 421 GB of per-batch checkpoints.
  - New candidate `spatial_s0/s1`: other-frame temporal attention predicts non-negative unit-sum weights over 48 current-frame offsets (5 px grid to 15 px, central 9×9 excluded), plus a fixed-Gaussian control.
  - Aligned acqs 1–16, development acq 17.
- **Result** (ROI7 quiet noise; epoch2 78.452, input 122.414): spatial_s0 74.775, s1 73.102 (min valley ratios .803 / .787, peak ratios .916 / .906, 2 quiet crossings vs epoch2's 1). Fixed control 70.451 (peak/valley .534/.557). support_stock_bs3 77.807, bs5 49.691 (later doublets lost). deepvidv2_closure 112.834. cellmincer_matched16 114.495. Both spatial seeds plateaued at 40k steps (dev loss ~1.1620).
- **Finding:** Spatial attention "does not beat epoch2": no method passed the development screen. Later (2026-11-13) the stock SUPPORT retrain read bs3 .631 / bg 366 and bs5 .576 / bg 247.
- **Rerun:** `jobs/closure_20260911/*.sbatch` / `*.py` (spatial_attention.py is also cited from this folder). `REPORT.md`, `comparison.json` and `jobs.json` are in the deleted folder; metrics are copied in `key_results/meeting_20260911/`. ⚠ The trained baseline checkpoints (DeepVID passes, CM16, SUPPORT repair) live only in this folder.

### diagnosis_20260911 (2026-09-11): why are baseline movies weakly denoised, and how predictable is the noise under the blind spot?
- **Method:** Jobs 17377225–17379016:
  - HQ native 440 Hz render.
  - DeepVID best-pass-14 audit and inference.
  - Reconstruction sparse-weight/parity/noise-sharing diagnostics.
  - Native TIFF appearance audit.
  - Conditional noise-predictability model.
  - Four synthetic controlled-learning CNN arms: iid / correlated × mask0 / mask3, plus a clean-target oracle.
  - multifov corpus inventory.
- **Result:**
  - Native cell median pixel MAD: raw 701.18, epoch2 78.62, DeepVID 6-pass 652.23, CM 82k 534.81.
  - Dedup+adaptive parity max < .0005 ADU; effective independent sample count median 3.7.
  - Hiding only the centre pixel leaves a median 94% of noise variance predictable.
  - Controlled arms: correlated mask0 response ~.998 at clean MSE ~.749; radius3 clean MSE ~.0148 at response ~.239; oracle ~.162.
  - DeepVID best14 ROI7 112.834. Multi-FOV: 68 movies inventoried, training not launched.
- **Finding:** The weak baseline denoising is real (not a display artefact). These are model-based diagnostics, not proofs; no winner.
- **Rerun:** `jobs/diagnosis_20260911/*.sbatch` / `*.py`. Outputs (`report.json`, the DeepVID `denoised_00017.tif`) are inside the deleted folder.

### run11_R_transfer_20260918 (2026-09-18): does candidate R (original absolute-query two-branch, retrained Sep 18) denoise an unseen session, or does it paint run12 cells?
- **Method:** Frozen R `key_results/experiments/ep2_general_20260918/R/best.pt` (step 15962), run12 FINAL norm, no ROI input, no updates. 64 evenly spaced frames of run11 acq 00017, centre-cropped x15:483 to 180×468. A spatially flat control input was added.
- **Result:** High-pass (σ 6 px) spatial correlation: output vs actual run11 .01795; output vs run12 training anatomy .81557; flat control vs run12 .85243; run11 vs run12 .01067.
- **Finding:** Confirmed memorised anatomy: R paints run12 cells even on flat input. R is a same-recording reference only, not an unseen-FOV denoiser. It does not isolate ROI-loss causality.
- **Rerun:** `jobs/run11_R_transfer_20260918/audit.py`, `render_cached.py`, `audit.executed.txt`. The checkpoint lives in `ep2_general_20260918/` (outside this list). `RESULTS.json`, `arrays.npz` and `anatomy.png` are inside the deleted folder.

### runs sf_r12multi_X1–X4_20261025 (2026-10-25/26, outside period): the epoch2 recipe trained mask-free on all 16 run12 acqs
- **Method:** `jobs/rim_20261025/multi.sbatch`, `train_patchtrace.py`: no roistack, event_fraction 0, ROI terms 0, patch_trace_w 6, mask-free flicker. Init `sf_run12_spatial_blind_tsf_pilot/model_best.pth`, norm `key_results/FINAL_MODEL/norm.npz`. 10-epoch cosine stopped after ep3; held-out 00017. X1 pen 0, X2 pen 0.5, X3 bs_radius 3, X4 bs_radius 4 + flicker 2.0.
- **Result** (`rim_20261025/oneruler_X.json`; raw bg 552.35, d′ 1.27): X1 ep3 bg 48.77, amp 0.801, d′ 11.53 (ep2 43.37 / 0.788 / 12.58). X2 ep3 44.24 / 0.744 / 12.06. Session note: X1 rim R7 .79, split .25. X3/X4: denoised ep0–3 written, but no recorded result found.
- **Finding:** "Nothing mask-free reaches ep2" (split .44, bg 10). X1 is visually the closest mask-free row (membrane ring) but has a dashed top-row artefact.
- **Rerun:** `jobs/rim_20261025/multi.sbatch` (VD_RUN=X1..X4). Its inputs are outside the deletion list.

### run k8 (2026-11-13, outside period): the "A2" stage of the hand_k8win / nmf_k8win ablation, meant as a 17-frame temporal window
- **Method:** `jobs/ablate_20261101/tiny_pipe.sbatch` A2 stage with `VD_A2=k8`. Tiny two-branch (dim 96, depth 2), bs_radius 2, 3 epochs × 1600 frames, init `sf_run12_smallT_tiny_A_20261030/model_5.pth`. Stage B runs (hand masks / NMF footprints) warm-start from `k8/model_2.pth`.
- **Result:** hand_k8win bg 10.89, amp 0.911, d′ 57.66. nmf_k8win bg 10.26, amp 0.905, d′ 64.5. The session note compares these with 9-frame ER4 runs (hand ~.91 / 10.7, NMF ~.90 / 12.4) and concludes "no height gain".
- **Finding:** ⚠ The logs show `'k': 4` and `T=9` in both the A2 and B option dicts, and the submission line sets no VD_K. This run therefore appears to have used the 9-frame window, so the "17-frame window" conclusion is unsupported.
- **Rerun:** `jobs/ablate_20261101/tiny_pipe.sbatch` with `VD_K=8` (logs `jobs/logs/vd_abl_{hand,nmf}_k8win.*.out`). Deleting `results/k8` orphans the init of `sf_run12_abl_{hand,nmf}_k8win_B_20261101`.

Sources: key_results/TRIED_LEDGER.json/.md, TWOBRANCH_CONFIG_LEDGER.md, METHOD_REGISTRY.md, POISSON_NLPCA_CLOSURE.md, RUN11_TRACE_AND_RECON_AUDIT_20260820.md, RUN14_RUN16_QUALIFICATION_20260820.md, meeting_20260911/SUMMARY.md; per-folder RESULTS/README/STATUS/REPORT/score JSONs; job headers in jobs/*.sbatch and jobs/logs/*.out; memory notes (blind-model-is-a-boxcar, b1-is-the-champion, run11-*-wins, nopos-costs-background-calibration-wins, memorisation-fix-family-visually-rejected, l1w0roi-recon-off-in-rois-wins, maskfree-run12-flattens-spikes) and sessions 2026-09-10, 2026-09-11, 2026-09-18*, 2026-09-25_claude_cleanup, 2026-10-23_claude_noroi, 2026-11-13_claude_public_sweep.

---

## B. Sep 17 – 30 2026 (R/Q two-branch era)

Conventions used below. "acq17" means Run12 acquisition 00017: held out from the optimizer, same FOV, and inspected many times, so it is not a sealed test. "ep2" is FINAL_MODEL. "ROI7 quiet MAD" is `quiet_difference_MAD_ADU[7]`: Run12 source frames 200:560 treated as quiet, a raw-relative number with no clean truth behind it. The "two annotated ROI7 doublets" on acq17 sit at source frames 1651/1655 and 2909/2911; on them ep2 has valleys 633.785/461.997 ADU, both exact. Unless stated otherwise, all paths are relative to `/scratch/vsp7230/Voltage_Denoising`.

**Shared dependency to keep before deleting.** `key_results/experiments/multifov_20260917/training_inputs/` (105 KB: `manifest.json` plus `*_sampling.npz`) is read by most later Sep jobs: ep2_general, ep2_context, dense, qdense, coverage, R_per_fov, epoch2_per_fov, pixel_readout, auto_roi_train and others. The manifest also points Run14 and Run16 at `multifov_20260917/aligned/` (57 GB). Several later runs also start from checkpoints inside folders on this list. Each case is flagged under **Rerun**.

### raw_sample_oracle (2026-07-25 → 2026-08-11; undated folder, the "B1/B1′" corpus): can the raw scattered photon samples be split into independent arms for sample-split Noise2Noise, and what do raw samples alone say about ROI events?
- **Method:** The builders live inside the folder itself: `guard_band_recon_independence.py`, `guard_band_brick16_corpus.py`, `run12_raw_roi_oracle.py`, `crossfit_raw_motion_audit.py` and others.
  - **B1 corpus** (`guard_band_independence/`, 94 GB): 17 Run12 acqs × 8 chunks with arms guard4_0, guard4_2, block3p8_012 and block3p8_456. It is the training corpus of `block3_v2ep44` (`spatial_n2n/train_spatial_n2n_v2.py --pair block3`), which is the high band of the band-split champion.
  - **B1′:** frozen-bandwidth (kernel fit once on the full sample cloud) brick16 pairs (50% of photons per arm) and block3p8_frozen pairs (37.5% per arm). Job 15604955 built it with `--no-require-gate` into `guard_band_brick16/`: 153 chunks, ~99.4 GB. The tif stacks have since been deleted; 1.8 MB of gate JSON remains.
- **Result:**
  - B1 gate: max residual correlation 0.0085 (threshold 0.05), mean-image correlation 0.973. Guard-band cross-arm correlation is +0.011, against +0.468 for a naive parity split.
  - Raw ROI oracle on acq17 (ROIs 0/5/7): median 7519 samples per frame, weighted fit RMS median 53.0, 11 events resolved. Raw-guided variant: 0 silent triggers, anchor coverage 12/14, event complexes 8/8. Cross-fit mask-free variant: 0 silent triggers, anchors 11/14, complexes 8/8.
  - brick16 scale gate (`sample_split_n2n/b1_brick16_scale_gate_00017.json`): meanCorr 0.9256, FAIL on 00017; PASS on 00005.
  - B1′ gate, recounted from all 153 reports for this record:

    | pair | mean-image corr min / median / max | chunks ≥0.90 | conditional-mean pass | max residual corr |
    |---|---|---|---|---|
    | brick16 | 0.834 / 0.887 / 0.960 | 54/153 | 29/153 | 0.038 |
    | block3p8_frozen | 0.901 / 0.957 / 0.963 | 153/153 | 135/153 | 0.0076 |

    124/153 chunks report status FAIL, because a report fails if either pair fails.
- **Finding:**
  - B1 is live: it is the champion's high band.
  - The brick16 half of B1′ is closed: it fails the conditional-mean check on 00017.
  - **Caveat (the write-off used the wrong pair's numbers).** `memory/b1prime-block3frozen-gate-failure.md` (2026-08-11) closed the block3_frozen half on these figures: "all 153 FAIL, median 0.887, 54/153 clear 0.90, block3p8 gets 0.995". Those are the **brick16** pair's numbers. The build log `jobs/logs/vd_b1p_b3frozen.15604955.out` prints brick16's values on each chunk line (e.g. chunk 00001 f64-576 logs `max|r|=0.0367 meanCorr=0.8776`, which is the brick16 pair; block3p8_frozen there is 0.0054/0.9501).
  - The 0.995 figure is the *unfrozen* block3p8 scale-gate value, so it is not a like-for-like comparison.
  - The TRIED_LEDGER verifier marked the closure NOT SUPPORTED (verdict "unknown"). On disk, block3_frozen clears its own gate in 135/153 chunks and was never trained on. **B1′ block3_frozen is untested, not closed.**
- **Rerun:**
  - Copy the `*.py`/`*.sbatch` builders out of this folder before deleting it. The launchers that call them are `jobs/b1prime_{brick16_corpus,brick16_gate,brick16_retrain,block3frozen_corpus}.sbatch` and `jobs/raw_roi_all19_audit.sbatch`.
  - Inputs are the raw scans in `data/raw_runs/run12` (kept).
  - Deleting `guard_band_independence/` removes the only copy of block3_v2ep44's training corpus.

### FINAL_MODEL (2026-08-14): the shipped Run12 denoiser, `sf_run12_lg_pen05` epoch 2
- **Method:** Two-branch v3 factorized model, 121.353281M parameters:
  - Temporal transformer: dim 768, depth 12, 12 heads, fixed per-position queries and absolute spatial embeddings.
  - Spatial branch: Laine radius 5 (bs_radius 5), 48 channels.
  - Losses and training: spatial_pen 0.5 (L2), roi_trace_w 2, roi_amp_w 1, l1_frac 0.85, spike_w 4. 10-epoch cosine schedule on Run12 acqs 1–16, warm-started from `sf_run12_spatial_blind_tsf_pilot/model_best.pth`.
  - `model.pth` = `model_2.pth` (md5 a7869d3845f3eaf51029b3ea56559c9b, the third zero-based epoch).
  - Selection rule: lowest bg sigma with dip ≥0.90× and 4/4 exact topology.
- **Result (README / TWOBRANCH_CONFIG_LEDGER):** bg sigma 9.73, dip 0.993× raw, amplitude 1.029× raw, topology 4/4, FP 29.62. Epoch U-curve of bg sigma: 14.17, 11.42, 9.73, 11.71, 11.44, 10.94.
- **Finding:** Still the same-recording reference against which every Sep experiment was compared. Known limits:
  - H220/H0 is −0.0181, which fails the project's own frequency floor.
  - The README says it was "not yet visually judged" at selection.
  - Zero-shot on Run11 it removes about four fifths of each spike (amp 0.204).
  - It paints Run12 anatomy onto other FOVs (Run11, and Optosynth below).
- **Rerun:** Training: `jobs/twobranch_lever_fleet.sbatch` (log `jobs/logs/vd_lg_pen05.15727025.out`). Selection: `jobs/final_model.sbatch`. Identical copies of `model.pth` and `norm.npz` (md5 verified 2026-12-02) are in `support_transformer/results/sf_run12_lg_pen05/` (`model_2.pth`, `norm.npz`). Nearly every Sep job hard-codes `key_results/FINAL_MODEL/{model.pth,norm.npz}`, so repoint them if this folder goes.

### meeting_20260911 (2026-09-10 – 09-11): did any rival baseline or new ROI-free model beat ep2 on acq17 for the Sep 11 meeting?
- **Method:** All methods evaluated on acq17 at native 440 Hz, with ROI weights frozen from acq16:
  - Rival baselines: stock NICALab SUPPORT bs3/bs5, DeepVID v2 (closure), CellMincer (continued, and matched16).
  - New ROI-free "hybrid": local temporal-attention U-Net plus same-frame radius-5 Laine branch, random init, 30k updates.
  - Context-conditioned current-frame spatial attention, seeds s0 and s1, plus a fixed-Gaussian control.
- **Result (SUMMARY.md, ROI7 quiet noise / quiet threshold crossings):**

  | method | ROI7 quiet noise | quiet threshold crossings |
  |---|---|---|
  | input | 122.414 | 2 |
  | epoch2 | 78.452 | 1 |
  | support_stock_bs3 | 77.807 | 0 |
  | support_stock_bs5 | 49.691 | 0 |
  | deepvidv2_closure | 112.834 | 2 |
  | cellmincer_continued | 107.050 | 1 |
  | cellmincer_matched16 | 114.495 | 2 |
  | hybrid | 33.039 | 0 |
  | spatial_fixed_control | 70.451 | 0 |
  | spatial_attention_s0 | 74.775 | 2 |
  | spatial_attention_s1 | 73.102 | 2 |

  - Spatial attention: minimum valley ratios 0.803/0.787, which fail the agreed screen.
- **Finding:**
  - The hybrid fails exact maxima at 1651/1655 and 2909, with negative valleys, so it "has not beaten epoch2 on burst preservation".
  - Spatial attention "does not beat epoch2".
  - None of the baselines is certified converged.
- **Rerun:** `jobs/meeting_20260910/` (train_hybrid.py, continue_baselines.py, evaluate.py, dashboard sbatch files) and `jobs/closure_20260911/`. Per-method `metrics.json` and `traces.npz` are only inside this folder.

### multifov_20260917 (2026-09-17): does pooling Run11+Run12, or a correction penalty, give a new two-branch model that beats ep2 and is ROI-free at inference?
- **Method:**
  - Four arms, 40,000 updates each: `single_s0` (Run12 acq1–15), `pooled_s0` (Run11+12), `single_pen05_s0` and `pooled_pen05_s0`, the last two adding 0.5·mean(C²) on the correction.
  - Model: content-anchored temporal queries plus a radius-5 same-frame Laine correction. Batch 4 of 160 px crops, AdamW 1e-4, loss 0.5 L1 + 0.5 MSE.
  - Masks were used only for crop/event sampling. Checkpoint selection used unpenalized recon loss on 64 acq16 crops.
  - The folder also holds the 68-movie corpus audit, the Run14/Run16 re-alignment (`aligned/`, 57 GB), lab-weighting traces and the ROI-weight prep (`roi_weighted_training/`).
- **Result:**
  - Final validation: single 0.8164129891, pooled 0.8167066760, single_pen 0.8192325234, pooled_pen 0.8187511377.
  - Frozen simulation on sim_run12like, PSNR_all / SSIM (best and last scored identically):

    | arm | PSNR_all (dB) | SSIM |
    |---|---|---|
    | noisy input | 12.401 | — |
    | reference ep2 | 16.592 | 0.4207 |
    | single_s0 | 24.081 | 0.5476 |
    | pooled_s0 | 22.847 | 0.4575 |
    | single_pen05_s0 | 26.436 | 0.7628 |
    | pooled_pen05_s0 | 26.257 | 0.7326 |

  - Patch seams: held-out penalty models show adjacent-pixel jumps at 16 px boundaries 2.3–2.8× non-boundary jumps (≈1 in raw).
- **Finding:** "Tiny noisy-objective differences do not establish event fidelity or epoch2 improvement." No waveform verdict was recorded. The same evening this line was superseded by the ROI-weighted coverage_20260917 A/B/C plan (`ROI_WEIGHTED_MODEL_PLAN.md`).
- **Rerun:**
  - `jobs/multifov_20260917/{train_pilot,train_full,train_penalty,evaluate_sim,evaluate_real}.sbatch`.
  - `aligned/` is regenerable from `data/raw_runs/run14`, `run16` via `prepare_aligned.sbatch` (array).
  - Keep `training_inputs/` and `corpus/` (132 MB); later experiments read them.
  - The sim datasets `sim/datasets/sim_run12like` and `sim_easy` were already deleted on 2026-09-25.

### coverage_20260917 (2026-09-17 – 09-18): does full temporal coverage plus an overlap decoder (B), or ROI correlation-weighted trace/change losses (C), give a better general denoiser?
- **Method:**
  - Three arms, all trained from scratch with dim 384, depth 6, heads 6 and a 192×2 decoder: A = ContentTwoBranch; B = overlap decoder; C = B plus fixed correlation-weighted trace and adjacent-change losses.
  - Data: pooled Run11+12 acq1–15 (30 movies), 2 full temporal passes (132,000 unique frames), 44,010 updates.
  - Sampling: 160 px crops, 50% ROI-centred. No arm is ROI-free in training.
- **Result:**
  - Final noisy-validation loss: A 0.8072868, B 0.8106731, C 0.8374897.
  - acq17 trace screen (`dashboard_trace_screen.json`), quiet MAD/√2:

    | trace | raw | ep2 | A | C |
    |---|---|---|---|---|
    | ROI7 | 122.448 | 78.522 | 19.185 | 123.497 |
    | ROI13 | 98.755 | 63.845 | 18.241 | 105.674 |

  - Doublets: ep2 2/2; A 0/2, with negative valleys and peaks ≈0.46–0.54 of ep2; C 2/2, but valley depth 0.728/0.855 of ep2.
  - B (audited later in `dense_20260919/existing_B`, step 44010): on Run14 it was blurred with stripe/grid artifacts and flat-interior SD ≈11.7 ADU; it missed both Run12 doublets.
- **Finding:** Keep ep2. "A oversmooths fast structure, C preserves separation but does not beat the noise/event tradeoff." B "does not rescue A/C family". Closed negative. These were not controlled single-change tests against ep2, since capacity, crops, initialization, loss and decoder all changed at once.
- **Rerun:** `jobs/coverage_20260917/train_{A,B,C}.sbatch`. They need `multifov_20260917/training_inputs/` and `multifov_20260917/roi_weighted_training/*_weights.npz` (C). A's first attempt failed (`A_failed_17936331`) and was rerun as job 17936601.

### ep2_general_20260918 + ep2_context_20260918 + dashboard_rqg_20260918 (2026-09-18): R vs Q vs G — does replacing absolute spatial queries with content-derived queries (Q), plus recording-context maps (G), stop the model memorizing Run12 anatomy?
- **Method:**
  - All three use the ep2 architecture: 121M, temporal 768×12, decoder 384×4, Laine 48/r5, full FOV padded to 192×480.
    - **R:** original absolute queries.
    - **Q:** content-derived per-patch queries plus a shared bias, with no absolute spatial codes.
    - **G:** Q plus eight cross-fitted raw-recording statistic maps, using zero-initialized bounded multiplicative conditioning with target-quarter + 32-frame exclusion.
  - Training: warm start from `sf_run12_spatial_blind_tsf_pilot`, ep2 norm. Original ROI trace 2 / amp 1 / event repeats and correction L2 0.5. One coverage pass of Run12 acq1–15 (66,000 frames + event repeats = 127,690 examples, 15,962 updates), AdamW 1e-4, cosine schedule.
  - `dashboard_rqg_20260918` contains only symlinks to R/Q/G plus a CPU render (job 17951142) of the raw/ep2/R/Q/G dashboards.
- **Result:**
  - acq17 (`HELDOUT_PROGRESS_SCREEN.json`):

    | model | ROI7 quiet MAD | ROI13 quiet MAD | ROI7 doublet valleys (ADU, all 2/2 exact) |
    |---|---|---|---|
    | ep2 | 78.453 | 63.794 | 633.79 / 462.00 |
    | R | 81.852 | 52.774 | 511.81 / 451.99 |
    | Q | 76.116 | 39.461 | 546.44 / 547.47 |
    | G | 70.409 | 39.212 | 544.45 / 573.48 |

  - Seam phase-10 peaks for Q/G: x max/median 2.862/2.816, y 3.488/3.429, against ep2 x 1.162 / y 1.322 and R x 1.149 / y 1.362.
  - Relative RMS after a 16 px shift: R 0.78037, Q 0.03619, G 0.03976. After a 4 px shift: R 0.39868, Q 0.40698, G 0.40647.
- **Finding:**
  - User visual verdict (Sep 18): R looks sharp and good; Q and G have clear blocks/patches and are not acceptable.
  - Then frozen R on Run11 (`run11_R_transfer_20260918`) painted Run12 cells. High-pass correlation with Run12 was 0.81557 against 0.01795 with the actual Run11; flat input gave 0.85243. So R is a same-recording reference only.
- **Rerun:** `jobs/ep2_general_20260918/train_{R,Q}.sbatch` and `jobs/ep2_context_20260918/train_G.sbatch` (render: `jobs/dashboard_rqg_20260918/render.py`). They need the multifov manifest.
  - ⚠ `ep2_general_20260918/R/best.pt` is the init checkpoint for Q_blocks R_content, twobranch_simtrain R_sim, R_simulation warmR and flip_test. Its `dashboard_outputs/` hold cached ep2 movies reused by later renders.

### dense_20260919 (2026-09-19 – 09-23): does a small fully-convolutional dense two-branch model (no positions/queries) fix anatomy painting, and do ROI losses matter?
- **Method:**
  - Model: scratch stride-1 shared temporal conv (32 ch, dilations 1,2,4,2,1) plus Laine 48/r5 with pointwise fusion; spatial_pen 0.5.
  - Data: all 66,000 Run12 acq1–15 frames, uniform, 2 passes, 16,500 updates, LR 1e-4.
  - Arms: D0 (no ROI losses), Droi (ROI trace 2 / amp 1), and follow-ups D0_lr1e3 (LR 1e-3) and D0_free (no context-mean shortcut, default output init).
  - Also: the existing_B audit, and an inspection of the old v3c dense head.
- **Result:**
  - Simulation (voltage_v2, 12 sets), PSNR_all / SSIM / median amp ratio / doublets resolved:

    | arm | PSNR_all | SSIM | median amp ratio | doublets resolved |
    |---|---|---|---|---|
    | noisy | 9.08 | 0.0278 | 1.005 | 49.9% |
    | ep2 | 14.21 | 0.3137 | 0.034 | 17.8% |
    | D0 | 19.38 | 0.7280 | 0.163 | 3.9% |
    | Droi | 19.28 | 0.6908 | 0.278 | 26.0% |

  - Real acq17 ROI7 valleys (ADU) and quiet MAD (2026-09-23 ledger quietMAD, on which ep2 = 58.99):

    | arm | valleys | quiet MAD |
    |---|---|---|
    | D0 | −3.91 / −60.39 | 17.78 |
    | Droi | 515.69 / 305.47 | 63.48 |
    | D0_lr1e3 | 71.865 / 47.570 | — |
    | D0_free | −64.901 / −172.056 | — |

  - Painting check: flat-input interior SD for D0 was 6.1e-05 ADU; outputs follow the actual input anatomy (0.545 on Run12, 0.422 on Run11).
- **Finding:**
  - Flattening recurs on a third architecture: removing ROI losses destroyed the real doublets.
  - The 2026-09-23 entry (later) withdraws "ep2 flattens" and "no arm beats raw" as simulation artifacts, and declares the voltage_v2 PSNR/SSIM rankings unusable because of spatial out-of-distribution DC offset.
  - Dense convs fixed painting but not waveforms.
  - User verdict (Sep 23): D0_free/D0_lr1e3 are less blurry, but doublets are "a huge issue"; they are diagnostics only.
- **Rerun:** `jobs/dense_20260919/train_{D0,Droi,D0_lr1e3,D0_free}.sbatch` and `audit.sbatch`. They need the multifov manifest. Simulation data in `data/sim/voltage_v2_20260917` (kept).

### R_per_fov_20260923 (2026-09-23 – 09-24): how good is a fresh R trained on each recording itself (Run11, Run16, old FOV)?
- **Method:**
  - Same R 121M architecture and objective (ROI losses + event repeats) with **fresh random init** and per-recording train-only normalization.
  - Native full FOV, padded to 192×512 / 192×656 / 160×384.
  - Split: train acq1–15, dev 16, eval 17 (old FOV: train 1–48, dev 49, eval 50).
  - Budget: one coverage pass. Run11 15,101 steps; Run16 15,960; old FOV 25,893 (105,536 frames).
- **Result:**
  - Claude audit 2026-09-25: the Run11-trained R ("R_local") follows the Run11 mean anatomy at corr 0.808, against 0.004 for the Run12 template.
  - Flat-input output std for the Run11 R was 195 ADU.
  - No doublet scoring: Run11 has no annotated doublets.
- **Finding:** Distinct per-FOV baselines (same-recording training is faithful to its own anatomy). They do not answer zero-shot transfer. No further verdict recorded.
- **Rerun:** `jobs/R_per_fov_20260923/{run11,run16,oldfov,render}.sbatch`. They need `multifov_20260917` (manifest/corpus) and `aligned/run16`.

### qdense_20260923 (2026-09-23 – 09-24): does a dense image decoder (H), with or without a frozen DINOv2 prior (F), remove Q's patch blocks?
- **Method:**
  - All arms are R/Q 121M-family.
    - **Q:** matched content-query / patch-head control.
    - **H:** shared dense temporal decoder (384→64 conv3, four bilinear 2× conv3 stages), no absolute spatial codes.
    - **F:** H plus frozen DINOv2-S/14 mean-image features through a zero-init adapter.
  - Training: pilot torso, readouts reset. Original ROI trace 2 / amp 1 / event repeats. Run12 acq1–15, 127,690 examples / 15,962 updates, seed 20260923, AdamW 1e-4, cosine schedule.
- **Result:**
  - acq17 (`RESULTS_SCREEN.json`); both ROI7 doublets keep exact peaks in Q/H/F:

    | metric | ep2 | Q | H | F |
    |---|---|---|---|---|
    | ROI7 quiet MAD | 78.453 | 70.549 | 73.642 | 73.455 |
    | ROI13 quiet MAD | 63.794 | 36.882 | 40.971 | 42.137 |
    | ROI7 doublet valleys (ADU) | 633.785 / 461.997 | 554.055 / 553.755 | 532.482 / 553.855 | 523.205 / 604.250 |
    | seam phase max/median x/y | — | 2.755 / 3.280 | 1.151 / 1.672 | 1.159 / 1.700 |
    | flat-input interior SD (ADU) | — | 57.46 | 6.39 | 6.40 |

  - Simulation (12 sets), PSNR/SSIM: Q 18.7946/0.48405, H 15.8837/0.58057, F 15.9557/0.59489.
- **Finding:** User verdict: Q/H/F are "extreme failures". Q shows literal blocks; H/F are "fluid and blurry". The dense head reduced the seam metric but solved nothing; there was no DINO benefit. Closed negative.
- **Rerun:** `jobs/qdense_20260923/{train,eval}_{Q,H,F}.sbatch`. They need the multifov manifest and `external/dinov2_weights` (kept).
  - ⚠ `qdense_20260923/Q/best.pt` is the init for q_phase, Q_blocks Q_long/Q_refine and flip_test.

### run12_scratch_20260924 + R_simulation_20260924 (2026-09-24): does R still paint Run12 anatomy when trained from genuine random init, and how do warm and scratch R score on simulation?
- **Method:**
  - Scratch R: R architecture with all 121.35M parameters from constructor init and no pretrained weights. Schedule matched to warm R: seed 20260918, 66,000 frames + event repeats = 127,690 examples / 15,962 updates, ROI trace 2 / amp 1 / correction 0.5, ep2 norm.
  - R_simulation: frozen scoring of warm R (`ep2_general R/best.pt`) and scratch R on the 12 voltage_v2 simulation sets.
- **Result:**
  - Scratch R final dev loss 0.7893255.
  - acq17 ROI7: quiet MAD 84.035, valleys 674.559/702.834 (exact). Warm R: 81.852, 511.809/451.990.
  - Run11 anatomy probe: high-pass correlation with actual Run11 −0.000324, with Run12 0.882984; flat input vs Run12 0.865349.
  - Simulation, all 12 sets, PSNR / SSIM / amp / doublets:

    | model | PSNR | SSIM | amp | doublets |
    |---|---|---|---|---|
    | ep2 | 14.2097 | 0.31365 | 0.0351 | 0.17805 |
    | warmR | 14.3911 | 0.35667 | 0.09158 | 0.37246 |
    | scratchR | 12.6120 | 0.27257 | 0.10882 | 0.38290 |

- **Finding:**
  - Painting persists without pretrained ancestry: it comes from the architecture/objective, not the warm start.
  - User visual verdict: scratch R "looks fine overall", but acq17 ROI7 spikes "look like a flash". The native audit confirms broad interior filling at both doublets.
  - Not promoted.
- **Rerun:** `jobs/run12_scratch_20260924/train_R.sbatch` and `jobs/R_simulation_20260924/evaluate.sbatch`. R_simulation needs `ep2_general_20260918/R/best.pt` and `run12_scratch_20260924/R/best.pt`, both of which will be deleted.

### q_phase_20260924 + Q_blocks_20260924 (2026-09-24 – 09-25): can Q's patch blocks be removed by phase-averaging at inference, longer training, a native-pixel refiner, or giving R content queries?
- **Method:**
  - q_phase: frozen qdense Q with no training. Temporal branch run at 4 phase offsets (0,0)/(0,8)/(8,0)/(8,8), aligned and averaged. Its subfolder `R/` is the phase-averaged **Q** (a renderer alias), not R.
  - Q_blocks: three arms, each planned for 6 more coverage passes (95,772 updates), ReduceLROnPlateau from LR 3e-5 (min 1e-6), original ROI objective.
    - **Q_long:** continues qdense Q.
    - **Q_refine:** Q plus a zero-init temporal-only native-pixel residual CNN (3×3, dilations 1,2,4,1; 16 ch; receptive field 17).
    - **R_content:** starts from R best with input-derived queries and spatial codes disabled.
- **Result:**
  - q_phase, Run11 high-pass correlation: Q 0.496626 → phaseQ 0.597311 (Run12 template 0.023908 → 0.021178).
  - Native-pixel boundary jump x/y: raw 0.980/1.004, R 1.133/1.124, original Q 2.855/3.141, phaseQ 1.766/1.805. phaseQ acq17 valleys 532.061/553.863.
  - Q_blocks at the two-pass review (step 31,924):

    | arm | seam x / y | valleys (ADU) |
    |---|---|---|
    | Q_long | 2.633 / 2.871 | 531.089 / 379.353 |
    | Q_refine | 1.553 / 1.679 | 527.876 / 394.405 |
    | R_content | 2.684 / 2.933 | 583.367 / 475.362 |

  - R_content followed Run11 at corr 0.4024 against 0.0167 for the Run12 template.
- **Finding:**
  - phaseQ still shows visible blocks and blur.
  - Q_refine cuts seams about 41%, but is visually soft with blocks remaining; extra training did not remove the blocks and made the second valley shallower.
  - "No overall winner"; no model reached R/ep2 quality together with generalization.
  - The runs stopped at steps 45,000–48,700 of 95,772 (2–3 passes). No record of why was found.
- **Rerun:** `jobs/q_phase_20260924/evaluate.sbatch` and `jobs/Q_blocks_20260924/worker.sbatch`. They need `qdense_20260923/Q/best.pt` and `ep2_general_20260918/R/best.pt` (both deleted).

### measurement_20260924 + principles_20260924 (2026-09-24): on a controlled simulation with clean truth, which training principle (clean oracle, SURE/UNSURE, learned noise L2R, structure/context terms) preserves doublets?
- **Method:**
  - Model: shared 38,577-parameter full-resolution current + 8-context CNN with no positions.
  - Data: `data/sim/measurement_20260924`, 8 train / 2 val / 2 test movies of 512×180×468 at 440 Hz with 19 cells. Known 3×3 correlated Gaussian noise; norm 559.484619.
  - Budget: 4 passes, 8,192 updates. ROI-free.
  - Arms: 4 in `measurement_*` (oracle_visible, oracle_blind, sure, unsure) and 7 in `principles_*` (oracle_structure, sure_joint, sure_structure, l2r_joint, l2r_structure, sure_context, sure_context_structure).
- **Result** (`principles_20260924/COMPLETE_RESULTS.json`; two test scenes; PSNR / SSIM / median all-event amp / strict doublets out of 125):

  | arm | PSNR | SSIM | median amp | strict doublets |
  |---|---|---|---|---|
  | oracle_blind | 34.0846 | 0.9420 | 0.1666 | 1 |
  | oracle_visible | 34.4862 | 0.9414 | 0.2897 | 26 |
  | sure | 33.9868 | 0.9350 | 0.2964 | 37 |
  | unsure | 33.5054 | 0.9242 | 0.2796 | 15 |
  | sure_joint | 33.9533 | 0.9340 | 0.2999 | 38 |
  | oracle_structure | 34.4511 | 0.9433 | 0.3016 | 25 |
  | sure_structure | 34.0795 | 0.9374 | 0.3090 | 27 |
  | sure_context | 33.9420 | 0.9341 | 0.2968 | 38 |
  | sure_context_structure | 34.0811 | 0.9375 | 0.3075 | 27 |
  | l2r_joint | 31.0846 | 0.7872 | 0.3663 | 71 |
  | l2r_structure | 32.2323 | 0.8623 | 0.2670 | 19 |

- **Finding:**
  - Change-error ("structure") loss improves image averages but hurts doublets. The context guide gives no meaningful gain. A visible current frame beats blind. L2R is noisier with more events.
  - "Not winners": every arm strongly attenuates events. This was a one-seed, 4-pass screen.
  - Claude audit: these sim-trained arms follow Run11 anatomy (0.79–0.81) but flatten the real acq17 doublets (valleys −109 to +96).
- **Rerun:** `jobs/measurement_20260924/{prepare,worker,evaluate}.sbatch` and `jobs/principles_20260924/{worker,evaluate}.sbatch`. The sim data is kept.
  - ⚠ `measurement_20260924/oracle_visible/final.pt` is the resume point for current_filter oracle_long.

### twobranch_simtrain_20260924 (2026-09-24 – 09-25): trained with clean-target supervision on the same simulation, does the real two-branch model keep events, and does initialization matter?
- **Method:** Full 121.35M two-branch model, supervised clean-MSE with no ROI losses, trained on the measurement_20260924 sim. 4 passes, 8,192 updates, 4,096 frames. Three inits: `epoch2_sim` (FINAL_MODEL), `R_sim` (`ep2_general R/best.pt`), `scratch_sim` (random).
- **Result** (two test scenes; PSNR / SSIM / median all-event amp / strict doublets out of 125):

  | init | PSNR | SSIM | median amp | strict doublets |
  |---|---|---|---|---|
  | epoch2_sim | 21.8875 | 0.61458 | 0.05611 | 35 |
  | R_sim | 21.8921 | 0.62763 | 0.07404 | 38 |
  | scratch_sim | 26.4526 | 0.73120 | 0.60051 | 82 |

  - scratch_sim: flat interior SD 23.91 ADU, shift 119.2 ADU, test00 erasure RMSE 58.99.
- **Finding:** At this budget scratch beats warm starts, but fixed queries remain and there is no freedom from inpainting. The native image audit showed distorted cell shape despite better spike counts. Not promoted.
- **Rerun:** `jobs/twobranch_simtrain_20260924/worker.sbatch`. R_sim needs `ep2_general_20260918/R/best.pt` (deleted).

### l2r_run12_20260924 (2026-09-24): does the learned-noise L2R objective (best sim doublet count) work when trained on real Run12?
- **Method:** Small native-pixel CNN (the l2r_joint model, not the transformer) plus a learned monotone 3×3 noise model, random init. All 66,000 Run12 acq1–15 frames, 4 passes, 132,000 updates. No ROI loss, sampling, masks or GT.
- **Result:** On acq17:

  | model | ROI7 quiet MAD | ROI7 valleys (ADU) |
  |---|---|---|
  | L2R direct | 107.275 | 421.543 / 498.749 (exact peaks) |
  | L2R MC5 | 100.649 | — |
  | ep2 | 78.453 | 633.785 / 461.997 |
  | R | 81.851 | — |

  - Flat input → 0 ADU; max shift error 0.00410 ADU.
- **Finding:** User visual verdict (Sep 24): it "looks essentially not denoised". Rejected for insufficient denoising.
- **Rerun:** `jobs/l2r_run12_20260924/{worker,render}.sbatch`. They need the multifov manifest.

### current_filter_20260924 (2026-09-24 – 09-25): can a convex current-frame filter (weights guided by other quarters of the movie) keep events at good noise, and is the small oracle just undertrained?
- **Method:**
  - Filter: a 2-layer 3×3 guide CNN produces softmax weights over 105 current-frame offsets (radius 12, centre included) at every native pixel. Output is a non-negative convex combination of current-frame values only.
  - Arms: `filter_oracle` (clean MSE) and `filter_sure` (exact conditional SURE with the known 3×3 covariance), each 4 passes / 8,192 updates. `oracle_long` resumes measurement oracle_visible and runs 12 more passes (16 total).
  - Data: the measurement_20260924 sim.
- **Result** (PSNR / SSIM / median all-event amp / strict doublets out of 125):

  | arm | PSNR | SSIM | median amp | strict doublets |
  |---|---|---|---|---|
  | filter_oracle | 26.63847 | 0.566304 | 0.926057 | 87 |
  | filter_sure | 26.63759 | 0.566271 | 0.925973 | 87 |
  | oracle_long | 36.22328 | 0.972046 | 0.232589 | 38 |
  | oracle_visible (4-pass) | 34.486 | 0.941376 | 0.289727 | 26 |

- **Finding:** The filters keep amplitude but are grainy, with weak image quality (worse grain than L2R in NATIVE_REVIEW.png); not promoted to Run12. Longer training gives cleaner anatomy but still attenuates events, so undertraining is not the fix. "No overall new replacement for ep2/R."
- **Rerun:** `jobs/current_filter_20260924/{prepare,worker}.sbatch`. oracle_long needs `measurement_20260924/oracle_visible/final.pt` (deleted).

### epoch2_equivariance_20260924 (2026-09-24 – 09-25): does fine-tuning ep2 with flip/translation augmentation, or an equivariance consistency loss, stop the Run12-template memorization?
- **Method:** Start from ep2 (all weights, fixed queries kept). LR 1e-5, 2 coverage passes (31,924 updates), all 66,000 Run12 frames + event repeats, original ROI losses. Arms: `control` (original objective), `augment` (native + jointly translated/flipped views), `equivariant` (augment + 0.1 paired-output consistency).
- **Result:**
  - acq17 (all doublets exact):

    | arm | ROI7 quiet noise | valleys (ADU) |
    |---|---|---|
    | ep2 | 78.453 | 633.785 / 461.997 |
    | control | 86.044 | 528.095 / 271.582 |
    | augment | 93.444 | 601.056 / 616.926 |
    | equivariant | 92.874 | 599.781 / 588.297 |

  - 8-frame Run11 probe:

    | arm | corr with Run12 template | corr with actual Run11 | flat-input std (ADU) |
    |---|---|---|---|
    | control | 0.712906 | 0.017921 | 299.84 |
    | augment | 0.045747 | −0.019872 | 128.44 |
    | equivariant | 0.040271 | −0.027003 | 121.49 |

- **Finding:** Template memorization is reduced, but Run11 and flat outputs become large blocky/blurry patterns: 16×16 mosaics, not recovered Run11 cells. Run12 ROI traces are noisier. The consistency loss is not a clear winner over augmentation alone. No replacement.
- **Rerun:** `jobs/epoch2_equivariance_20260924/worker.sbatch`. It needs `FINAL_MODEL` and the multifov manifest.
  - ⚠ `equivariant/best.pt` is used by flip_test.

### auto_roi_train_20260925 (2026-09-25): from random init, do automatic (Cellpose-derived) ROI masks work as well as the manual masks for R's ROI losses?
- **Method:**
  - Scratch R (121,353,281 parameters, constructor init, no checkpoint). Arms: `auto_mean` (26 automatic ROIs), `auto_bg` (18 background-corrected automatic ROIs), `manual` (19 masks). Only the ROI loss weights differ.
  - Shared sampler from the automatic ROIs. One coverage pass: 126,914 examples / 15,865 updates, AdamW 1e-4, cosine schedule, ep2 norm.
  - Masks were read from `key_results/experiments/auto_roi_20260925` (not on the delete list).
- **Result:** acq17 (all exact):

  | arm | ROI7 quiet MAD | ROI13 quiet MAD | valleys (ADU) |
  |---|---|---|---|
  | auto_mean | 83.654 | 56.03 | 557.18 / 561.15 |
  | auto_bg | 86.552 | 55.252 | 562.88 / 535.12 |
  | manual | 80.955 | 52.271 | 652.05 / 635.01 |
  | ep2 | 78.453 | — | — |
  | R | 81.852 | — | — |

  - auto_bg counterfactual on acq5: flat-interior std 215.93 ADU.
- **Finding:** No verdict recorded. The memory notes, TRIED_LEDGER and later session files were searched. The design note says it is "not an inpainting fix claim": fixed queries remain.
- **Rerun:** `jobs/auto_roi_train_20260925/{prepare,worker,render}.sbatch`. They need the multifov manifest.

### epoch2_per_fov_20260925 (2026-09-25): ep2-recipe fits on each recording's native geometry (Run11, Run14, Run16, old FOV), plus frozen Run12 models on Run14
- **Method:** Pilot warm start; original ep2 objective with ROI/event weighting. 3 full-frame coverage passes on a 10-pass cosine horizon. Query/position tensors re-initialized only where the geometry changed.
- **Result:** No result. Jobs 18510857/862/868 and the Run14 transfer job 18510734 FAILED (exit 1) around 08:53. Old-FOV job 18510962 FAILED (0:53). Scratch quota was at 100.01%. Last progress before the failure: Run11 800/45,303, Run14 800/48,510, Run16 400/47,880. `transfer_run14` holds partial tifs.
- **Finding:** Never rerun. Superseded by the user's switch to automatic segmentation first.
- **Rerun:** `jobs/epoch2_per_fov_20260925/{cpu,gpu}.sbatch`. They need `multifov_20260917/aligned/run14,run16` and the manifest.

### flip_test_20260925 (2026-09-25): when the input is flipped, does each model's output anatomy follow the input?
- **Method:** Paired stress test on acq17 (416 native frames) with horizontal and vertical flips, restored afterwards. Models: ep2, R, Q, equivariant.
- **Result:**

  | model | input-anatomy HP corr, original → H / V flip | paired output relative RMS (H / V) |
  |---|---|---|
  | ep2 | 0.852 → −0.014 / −0.025 | 1.133 / 1.001 |
  | R | 0.861 → −0.023 / −0.017 | 1.035 / 0.909 |
  | Q | 0.742 → 0.548 / 0.527 | 0.343 / 0.361 |
  | equivariant | 0.833 → 0.130 / 0.114 | 0.417 / 0.433 |

- **Finding:** ep2 and R draw the wrong layout; Q partly follows the input but is blocky; equivariant is blurred and blocky. Both ROI7 doublets keep exact peaks under every flip and model, so peak metrics alone are misleading when the anatomy is wrong. No model was shown to stop inpainting.
- **Rerun:** `jobs/flip_test_20260925/worker.sbatch`. It needs `ep2_general R/best.pt`, `qdense Q/best.pt` and `epoch2_equivariance equivariant/best.pt` (all deleted). The result ZIP is `figs/dashboard/run12_00017_flip_test_20260925_lite.zip`.

### pixel_readout_20260925 (2026-09-25): does replacing the 16×16 patch output head with a shared per-pixel readout remove patch painting?
- **Method:**
  - Models: transformer encoder (16 px tokens). Instead of a patch head, 64 interpolated contextual features plus 32 native temporal features from 8 neighbouring frames feed a shared pointwise output, plus a same-frame Laine 32 correction.
  - Settings: input-derived queries, whole-FOV flips/translations, automatic training-mean masks used for losses only. 33,000 updates planned, AdamW 1e-4.
  - Arms: `Q_aug` (Q patch-head control), `pixel_run12`, `pixel_pool` (Run12 + Run14).
- **Result:** No result. A user-authorized pause around 11:40 on Sep 25 cancelled Q_aug at 14,800/33,000, pixel_pool at 13,500 and pixel_run12 at 14,400. No later resume was found in the notes.
- **Finding:** Untested. At initialization the flat-interior SD was 0.0 for the pixel arms and 1.22076 (normalized) for Q_aug, a structural check only.
- **Rerun:** `jobs/pixel_readout_20260925/{prepare,worker,render}.sbatch`; resume commands are in `memory/sessions/2026-09-25_pixel_readout_execution.md`. The resumable `last.pt` files are inside this folder, so a rerun after deletion must restart from scratch. pixel_pool needs `multifov_20260917/aligned/run14`.

### optosynth_twobranch_20260930 (2026-09-30 – 10-06): on CellMincer's public Optosynth simulation, how does the two-branch model compare with published CellMincer/SUPPORT/DeepVID outputs, frozen or trained there?
- **Method:**
  - Model: the unmodified 121,353,281-parameter ep2 two-branch.
  - Arms:
    - `epoch2_frozen` (zero-shot).
    - `epoch2_opto` (warm from FINAL_MODEL).
    - `scratch_opto`.
    - The trained arms used supervised clean MSE on scenes 1–3, all Q levels (84,000 frames), 2 passes, 84,000 updates, batch 2, AdamW 1e-4, cosine schedule.
  - Test on scenes 4 and 5. One-ruler `score.py` using CellMincer's ROI PSNR gain.
  - Diagnostics in `diag_why/` and `diag_trainvstest.json`.
- **Result:** Mean ROI PSNR gain on held-out scenes 4–5:

  | method | mean ROI PSNR gain |
  |---|---|
  | scratch_opto | −16.5 dB |
  | epoch2_opto | −16.7 dB |
  | epoch2_frozen | −16.6 dB |
  | CellMincer | +23 dB |
  | SUPPORT | +22 dB |

  - DeepVID's published outputs are uint16 on a different intensity scale with a 1-frame lag, and its gain is negative (the paper also shows a negative DeepVID gain); per-row values are in `report_data.json`. The frozen ep2's error is about 100% static: output anatomy high-pass corr with clean is −0.02.
  - Train scene 1 vs held-out scene 5: anatomy r 0.99 vs 0.01.
- **Finding:** Training does not help. The fixed-position-query transformer memorizes scene anatomy even with clean supervision: the same failure as on Run11. Closed negative. Suggested next step (not run): a position-free Q / dense arm.
  - The 09-30 note says "R/best.pt was deleted in 09-25 cleanup, so no R arm". On disk, `ep2_general_20260918/R/best.pt` is present (dated 2026-09-18), and the cleanup record lists it as *retained*, so that note is wrong.
- **Rerun:** `jobs/optosynth_twobranch_20260930/{worker,score}.sbatch`, diagnostics in `diag/`. Data: `data/public_voltage_20260923/CellMincer/Optosynth` (kept). The follow-ups (fast_sim_twobranch_20261006, optosynth_perscene_20261007) are separate folders.

**Sources:**
- Experiment folders: `key_results/experiments/<name>/` (RESULTS_SUMMARY, COMPLETE_RESULTS, HELDOUT_PROGRESS_SCREEN, RESULTS_SCREEN, COMPLETED_COMPARISON, real_metrics, TRAINING_DONE, progress, config JSONs; multifov `EXPERIMENT.md` and `LAB_WEIGHTING_AND_VIDEO_AUDIT.md`; raw_sample_oracle `guard_band_brick16/*_report.json`).
- Jobs and logs: `jobs/<name>/`, `jobs/logs/vd_b1p_b3frozen.15604955.out`.
- Ledgers: `key_results/TRIED_LEDGER.md` (Sep sections, lines ~2590–2800) and `TRIED_LEDGER.json`, `key_results/TWOBRANCH_CONFIG_LEDGER.md`, `key_results/OPEN_DIRECTIONS.md` §B1, `key_results/FINAL_MODEL/README.md`, `key_results/meeting_20260911/{SUMMARY,PAPER_AND_EXECUTION}.md`.
- Notes: `memory/STATE.md`, `memory/b1prime-block3frozen-gate-failure.md`, `memory/brick16-gate-failed.md`, `memory/tried-ledger-exists.md`, `memory/ladder-disk-bloat-and-lock-trap.md`, `memory/sessions/2026-09-{10,17,18,22,23,24,25,30}*.md`, `memory/sessions/2026-10-06_optosynth_why_fail.md`.

---

## C. October 2026

All Run12 "acq 17" numbers below are on Run12 acquisition 00017 and use the one-ruler (`scripts/analysis/score_one_ruler.py`, hand roistack, 33 events frozen on the model input) unless stated. Columns are amp / bg σ / d′. `split` and `rimR7` come from `rim2.py`: split-half spike-map correlation against raw, and the ROI-7 rim/interior ratio.

**Dependency warning: kept code reads files inside folders on this deletion list.** Copy these out before deleting:
- `key_results/experiments/noroi_20261023/oneruler_00017.json` is the frozen 33-event list. Kept scorers read it through `--events_from`: `jobs/footprints_20261030/mf_tiny_var.sbatch` and `jobs/ablate_20261101/tiny_pipe.sbatch`, among others.
- `key_results/experiments/noroi_20261023/eval_windows.json` is also read by kept code.
- `key_results/experiments/rim_20261025/rim2.py` and `rim_metric.py` are the shape scorers called by 12 kept job scripts, among them `whole_20261029/whole.sbatch`, `footprints_20261030/*.sbatch` and `ablate_20261101/tiny_pipe.sbatch`.
- `key_results/experiments/rim_20261025/ep2_parts.npz` feeds the schematic builders in `jobs/schematic_20261029` and `jobs/film_20261016/schem`.
- Comparison-page dashboards and `jobs/coverage_20261102` read `whole_20261029/ctrl/denoised_00017_ep2.tif`, the `heldout_20261029/*` movies and `simple_method_20261029/*.tif`.

### bandsplit_gain_render (built 2026-08-10/11; only score files remain): how quiet can the July band-split get while keeping full ROI-7 topology?
- **Method:** No training (CPU, 14–30 s per acquisition). out = gauss_t(low, s) + g·(high − gauss_t(high, s)), with s = 1.0 frame (f_3dB 58.3 Hz) and g = 0.80 / 0.90. No spatial mask. Run12 acqs 00005 and 00017.
  - low = `sf_run12_yfloor_4400_splataligned_to_session` (blind TimeSformer).
  - high = `sf_run12_block3_spatial_n2n_v2_ep44` (Block3 spatial N2N).
- **Result** (`s1_g*/fp_gate_scores.json`; columns are ROI-7 amp gain / topology / bg median pixel σ (00017) / FP per silent cell):
  - s1_g0.80: 0.645 / 4/4 / 95.0 / 11.92
  - s1_g0.90: 0.666 / 4/4 / 106.9 / 11.46
  - v1_pilot: 0.794 / 4/4 / 83.3 / 21.0
  - input: 1.0 / 4/4 / 486.7 / 12.69
  - ROI-7 trace σ (memo): g0.80 41.5 / 42.3, g0.90 46.7 / 47.5, against the rejected smooth_s2 at 58.5 / 60.5.
- **Finding:** `memory/the-grain-vs-spike-frontier.md`: g = 0.80 is the floor, because below it topology falls to 3/4. The memo also says "if g=0.80 still reads as noisy, the band-split is finished." TRIED_LEDGER records that the whole band-split family was later visually rejected.
- **Rerun:** NOT reproducible.
  - `key_results/experiments/spatial_n2n/fuse_bandsplit_gain.py` and `jobs/render_gain_panels.sbatch` both still exist.
  - Both band source run dirs are already gone; STATE 2026-10-29 says they were deleted in the Sept cleanup.

### fast_sim_twobranch_20261006 (2026-10-06): does the two-branch model denoise the public FAST simulation when trained and tested on it?
- **Method:**
  - Data: FAST sim (Zenodo 15872025, NAOMi, 1 kHz). Four movies of 1000×490×490 with spike widths 2/4/6/8 ms.
  - Spatial split: train rows 0–299, a gap at rows 300–309, test rows 310–489.
  - Model: epoch-2 two-branch architecture (dim 768, depth 12, `spatial_blind`, bs_radius 5). Supervised clean-target MSE, 40,000 steps, batch 2, random 180×468 crops.
  - Arms: `scratch_fast` (random init), `epoch2_fast` (init `key_results/FINAL_MODEL/model.pth`) and `epoch2_frozen` (zero-shot).
- **Result** (`scores/<arm>/<w>ms.json`; columns are ROI PSNR gain / full-frame gain, in dB): epoch2_frozen 13.2 / 10.1, scratch_fast 19.4 / 25.7, epoch2_fast 19.2 / 25.0. These hold across 2/4/6/8 ms.
  - `trace_r_hp_median` is about 0 for every arm, raw included (|r| ≤ 0.05).
  - `spike_amp_ratio_median` is also about 0 for every trained arm (|x| ≤ 0.15).
- **Finding:** FAST's clean spikes are tiny: the clean temporal SD is at most 0.16 against a per-pixel noise of 40. The gains are static-anatomy denoising only; "Not a spike benchmark" (session 2026-10-06).
- **Rerun:** `jobs/fast_sim_twobranch_20261006/worker.sbatch <ARM>`, preceded by `prep.py` and followed by `score.py`.
  - Data `data/public_voltage_20260923/FAST/sim` and the FINAL_MODEL init are kept.
  - The trained weights and prepped npy files are deleted.

### optosynth_perscene_20261007 (2026-10-07; audit 2026-10-14): does training on each Optosynth scene by itself fix the cross-scene failure?
- **Method:**
  - Data: CellMincer Optosynth (`data/public_voltage_20260923/CellMincer/Optosynth`), held-out scenes 4 and 5, all 4 photon levels (Q).
  - All arms warm-start from FINAL_MODEL with AdamW 1e-4 cosine (lr_min 1e-5) and batch 2.
  - `sup_time_s4/s5`: clean MSE on frames 0–4999, 20,000 steps.
  - `self_s4/s5`: noisy target over the whole 7,000-frame movie behind the 9×9 blind spot, 28,000 steps.
  - Scored on frames 5000–6999 only.
- **Result** (session 2026-10-07; columns are Q5/Q10/Q50/Q200 dB | mean | trace_hp r | spike amp | anatomy r | static share):
  - self: 9.22/7.86/2.31/−3.54 | 3.96 | 0.520 | 0.45 | 0.992 | 0.63
  - sup_time: 8.98/7.24/1.04/−4.98 | 3.07 | 0.507 | 0.43 | 0.990 | 0.68
  - CellMincer: mean 21.79 | 0.902 | 0.94
  - SUPPORT: mean 20.36 | 0.921 | 0.71
  - Cross-scene runs: epoch2_opto −16.9, frozen −16.5
  - raw trace_hp r: 0.606
- **Finding:** Per-scene training fixes the memorisation (anatomy r 0.99), but ours stays about 18 dB behind the rivals and halves spikes. Supervised is no better than self-supervised, so the limit looks like architecture fidelity (untested hypothesis).
  - The 10-14 audit (`key_results/audit_optosynth_20261014`) found no scoring bug: ours has gain about 0.5 on all dynamics.
  - With gain fitted, ours reaches 16.3 dB, about the same as gain-fitted raw at 16.1, against CellMincer at 26.0.
- **Rerun:** `jobs/optosynth_perscene_20261007/worker.sbatch <ARM>`, `score.py` and `render.sbatch`. The init (FINAL_MODEL) is kept. The trained `final.pt` weights are only in the deleted folder.

### animation_20261011 (2026-10-11 → 10-14): explainer film of the two-branch model, built from the real internals of the per-recording model
- **Method:**
  - Model: `sf_pr_run12_00017`, with stage A `blindA/model_9` and stage B `ep2B/model_3`.
  - Inputs: frame 1651, manual ROI 7.
  - `extract.py` dumps the raw strip, attention (12 blocks), decoder, 32 S channels, C, T and the output to `assets/`. `deep.py` writes `deep/deep.json` with the attention, conv, fusion and loss math.
  - Film: https://claude.ai/artifact/R4Uz1dBQ9Xm7UUxjvJmpdC
- **Result (verification checks, not a benchmark):**
  - Checks: the live recon equals the stored yfloor (diff 0.0), and the manual forward pass equals the model (0.0).
  - ROI-7 ADU: raw 3180, T 1318, C +1747, out 3065, stage A 1393.
  - Pixel (78,275): T 1483 + C 1666 = 3149, against raw 3132.
  - Frame-1651 loss terms: 0.7615 / 0.0057 / 0.0057 / 0.0324, total 0.7947.
- **Finding** (session 10-14):
  - The measured blind square is 9×9.
  - The saliency gate fires on 5.5% of pixels.
  - C is not spike-only: +317 ADU in quiet frame 1500, and mean |C| is 55 at events against 42 in quiet frames.
  - Block-6 head-4 time attention puts 0.00 on frames t+1..t+4.
- **Rerun:** `jobs/animation_20261011/{extract.py,deep.py}` (CPU, torch121). The assets also feed `figs/diagrams/work/composite.py` and the film builders.

### intuition_20261023 (2026-10-23): does the PI's explicit "background T + blind-spot structured residual" pipeline keep spikes?
- **Method:**
  - T = stage-A blind TimeSformer `sf_pr_run12_00017_blindA/model_9` (kept), run over all 4,400 frames. Residual r = raw − T.
  - S1: `LaineBlindSpot` (ch 48, bs_radius 5, so a measured 9×9 blind square) plus a 1×1 head on r/912.69, 102k params. Loss 0.85·L1 + 0.15·L2, AdamW 5e-4, 20 epochs, batch 8.
  - S2: S1 + 0.5·mean(s²).
  - S0: box5(r).
  - Output y = T + s. Job 20712567 (H200, 24 min).
- **Result** (columns are amp / bg σ / d′ / FP per silent cell (gate) / FP at raw 3σ):
  - S1: 0.113 / 69.4 / 1.99 / 17.46 / 0.00
  - S2: 0.073 / 39.9 / 2.27 / 22.77 / 0.00
  - S0: 0.951 / 279.5 / 4.11 / 13.54 / 3.08
  - T alone: 0.034 / 2.9 / 15.1
  - shipped two-branch: 0.960 / 12.7 / 86.5 / 112.54 / 0.00
  - raw: 1.00 / 552.3 / 2.22 / 12.69
- **Finding:** NEGATIVE as built (TRIED_LEDGER).
  - The learned s keeps no spikes. It learns a −110 ADU offset (the L1 median of a skewed r) plus scan-line stripes.
  - Inside its own output, s is as large on silent cells as at events.
  - box5 keeps spikes but is only a blur. The shipped model dominates.
- **Rerun:** `jobs/intuition_20261023/pipeline.sbatch` (`train_residual.py`, `score.py`, `figures.py`). `T_stageA_00017.tif` is in the deleted folder; regenerate it with `support_transformer/infer.py` from blindA/model_9.

### noroi_20261023 + sf_r12a17_{ctrl,noroi,nomask,stageA_steps}_20261023 (2026-10-23): what do the ROI losses and masks contribute, epoch by epoch?
- **Method:** Stage B of `jobs/ep2recipe_20260925/pr.sbatch`, copied verbatim. Init `sf_pr_run12_00017_blindA/model_9` plus its norm, 10-epoch cosine schedule, all epochs kept.
  - ctrl: the exact recipe.
  - noroi: `--roi_trace_w 0 --roi_amp_w 0`, Cellpose 50/50 sampler kept.
  - nomask: also drops `--event_roistack` and sets `--event_fraction 0`.
  - stageA_steps: film only.
  - Loss terms are computed on 64 fixed windows (`eval_epochs.py`).
- **Result:**
  - ctrl: amp 0.70 (ep0) → 0.928 (ep6; bg 17.1, d′ 40.6) → 0.900 (ep9). bg σ rises monotonically from 8.1 to 17.7. d′ peaks at 71.7 (ep1). C carries about 0.8 of the ROI-7 event height.
  - ctrl ep3 = 0.895 / 13.9, against shipped ep3 0.877 / 12.7.
  - noroi: amp 0.054 → 0.808 (ep8) at bg about 7.7. C share 0.02. L_trace 0.024 vs 0.003 for ctrl.
  - nomask: amp 0.025–0.070, bg 2.5–6.4.
  - Canonical FP gate: 22–130 per silent cell for every model (raw 12.69). At raw's 3σ threshold, every model scores 0.00.
- **Finding** (RESULTS.md):
  - The ROI trace/amp losses are what make C carry single-frame spike height.
  - Without them, T paints bursts from neighbour frames, and isolated events are lost (ROI 4 0.01, ROI 17 0.21).
  - With no masks at all, the model is a flattener.
  - No epoch passes amp ≥ 0.90 with gate FP ≤ raw (an own-σ threshold artifact). At the fixed raw threshold, the best is ctrl ep6.
  - Later (10-29 loss math): the cell terms are not blind-spot-safe. In quiet frames ctrl copies cell-mean noise (slope 0.62) vs noroi 0.07 and nomask 0.05.
- **Rerun:** `jobs/noroi_20261023/{run.sbatch,score.sbatch,steps.sbatch,eval_epochs.py,fp_gate_00017.py}`. The init is kept. See the dependency warning for `oneruler_00017.json` and `eval_windows.json`.

### maskfree_20261025 + sf_r12a17_M1–M13_20261025 (2026-10-25): can the model denoise and keep fast spikes with no ROI masks and no event frames?
- **Method:** No `--event_roistack`, `--event_fraction 0`, ROI weights 0, init blindA model_9, 10 epochs, epochs 3/6/9 scored.
  - M1 `spatial_pen` 0; M2 `spatial_pen` 0.1; M3 M1 + `spike_w` 0; M4 random init.
  - M6: `train_patchtrace.py --patch_trace_w 2 --patch_size 20 --patch_n 32` (FAST's P operator, means over random 20×20 squares). M7: M6 with pen 0.
  - M8: M7 with w 6. M9: priced C off-event only. M10: 12 px × 64 squares. M11: M8 + M9.
  - M12: M8 + `--flicker_w 1 --flicker_maskfree 1`. M13: M7 + the same flicker.
  - M5: upstream SUPPORT, bs 3, 110-min cap.
- **Result** (ep9; amp / bg σ / d′):
  - M1–M4: amp ≤ 0.13.
  - M6: 0.351 / 30.8 / 8.0
  - M7: 0.637 / 59.2 / 7.3
  - M8: 0.705 / 91.7 / 5.4 (ROI 4 0.65)
  - M9: 0.365 / 31.1 / 8.4
  - M10: 0.674 / 90.3 / 5.3
  - M11: 0.508 / 58.9 / 6.0
  - M12: 0.624 / 25.1 / 18.1 (ROI 4 0.51, ROI 7 0.60, ROI 17 0.67)
  - M13: 0.196 / 15.3 / 9.4
  - M5 SUPPORT (35.4 epochs): 0.722 / 344.1 / 1.4
  - References: ctrl ep6 0.928 / 17.1 / 40.6; shipped 0.877 / 12.7 / 50.0 (ROI 4 0.20). FP at the raw threshold is 0.00 for every M1–M11 run, 0.31 for SUPPORT, and 0 for M12 (per the session note).
- **Finding:** Without patch-trace, every mask-free variant flattens. Patch-trace makes C carry spikes, but amplitude trades directly against noise.
  - M12 was the best mask-free result at the time: visually clean, doublet 2/2.
  - Nothing matches masked ctrl (0.93 at bg 17).
  - The patch-trace runs keep ROI 4, which the masked models miss.
- **Rerun:** `jobs/maskfree_20261025/run.sbatch` (VD_RUN=M1..M13), `support.sbatch` (M5), `score*.sbatch` and `report.py`. The trainer `support_transformer/train_patchtrace.py` is kept, and so is the init.

### lattice_20261025 (2026-10-25): does multi-frame sample-level ("lattice") fusion reconstruction beat per-frame reconstruction?
- **Method:** No training; 44-task CPU array plus post-processing.
  - For each frame t, B_t = adaptive_yfloor reconstruction of the pooled raw samples of frames t−4..t+4, excluding t.
  - r = own samples − B_t; R_t = reconstruction of r; Y_s = B_t + G_s(R_t).
  - Control C_s = 8-frame mean of per-frame reconstructions + G_s(residual).
  - The post-processing reproduces the model input exactly (max diff 0.0).
- **Result** (amp / bg / d′ / FP at raw threshold):
  - Y_1.0: 1.013 / 352.8 / 2.0 / 5.92
  - Y_2.0: 0.982 / 246.8 / 2.8 / 1.77
  - B_t: 0.441 / 141.2 / 2.3
  - C_1.0: 0.990 / 345.4 / 2.0 / 5.54
  - C_2.0: 0.956 / 228.9 / 3.0 / 1.46
  - raw: 1.0 / 552.3 / 1.3 / 12.69
- **Finding:** Sample pooling adds no measurable information: the control ties or beats it. With 8× samples the adaptive kernel shrinks to its floor. Not a denoiser replacement (learned models reach bg 8–17). Untested: using B_t / Y_s as a denoiser input.
- **Rerun:** `jobs/lattice_20261025/{run.sbatch,score.sbatch,score_ctrl.sbatch}` (`lattice.py`, `post.py`, `control.py`). Needs raw Run12 samples and the stored session-shift npz.

### rim_20261025 + sf_r12a17_M14–M17_20261025 (+ X1–X4) (2026-10-25/26): why do SUPPORT and ep2 light the membrane ("rim") while ours paints the whole cell, and can a mask-free run get ep2's shape?
- **Method:** Metric `rim2.py`.
  - M14 / M15 = M12 with `bs_radius` 4 (7×7) / 3 (5×5).
  - M16 / M17 = M12 with patch-trace replaced by `--local_trace_w 6 --local_size 3/5`.
  - X1 / X2: ep2 recipe on acqs 1–16, mask-free (patch-trace w6 + mask-free flicker), pen 0 / 0.5. Init `sf_run12_spatial_blind_tsf_pilot`, stopped at ep3, tested on held-out acq 17.
  - X3 = X1 + bs_radius 3. X4 = X1 + bs_radius 4 + flicker 2.
- **Result** (`rim2_scores.json`; split / rimR7 / bg):
  - raw: 0.20 / 1.11 / 474
  - ep2 FINAL_MODEL: 0.44 / 1.16 / 10.0
  - shipped: 0.24 / 0.95 / 10.9
  - ctrl ep6: 0.28 / 1.01 / 15.0
  - M12: 0.18 / 0.66
  - M14: 0.27 / 0.71
  - M15: 0.30 / 0.74
  - M16: 0.16 / 0.67
  - M17: 0.11 / 0.75
  - One-ruler at ep9: M14 0.66 / 21.8 / 21.9; M15 0.69 / 42.1 / 11.7; M16 0.24 / 22.0 / 7.2; M17 0.49 / 157.9 / 2.2.
  - X1 ep3: 0.801 / 48.8 / 11.5, ROI 7 0.89, ROI 4 0.71, split 0.25, rimR7 0.79.
  - X2 ep3: 0.744 / 44.2 / 12.1, split 0.31, rimR7 0.85.
  - X3/X4: ep0–3 movies were written but no recorded score was found. Checked `oneruler_X.json`, `rim2_X.json`, `score_X.log`, STATE and sessions.
- **Finding:** The local-trace hypothesis is wrong. Nothing mask-free reaches ep2 (split 0.44, bg 10).
  - Data volume raises amplitude; a small hole raises shape slightly.
  - X1 is visually the closest to ep2 (ring at ROI 7) but has a dashed top-row artefact.
  - The 10-29 "ring pinpoint" found that shape follows a pixel-loss-pretrained C and 16-recording stage B, and that mask type barely matters.
- **Rerun:** `jobs/maskfree_20261025/run.sbatch` (M14–M17), `jobs/rim_20261025/{multi.sbatch,ep2_parts.sbatch}`. The X checkpoints `sf_r12multi_X*` are not on this list. See the dependency warning for `rim2.py` and `ep2_parts.npz`.

### v1rates_20261028 + sf_v1_{330,440,608}Hz_*_ep2B, sf_v1_880Hz_00003_ep2B (2026-10-28/29): does the shipped per-recording recipe work across the user's new V1 frame-rate series?
- **Method:**
  - Data (`data/raw_runs/new_800hz_20261028`; 30 s each, plain adaptive reconstruction, user-provided roistacks):
    - 330 Hz acq 00006: 9,900×336×880, 88 ROIs
    - 440 Hz acq 00001: 13,200×240×640, 74 ROIs
    - 608 Hz acq 00002: 18,240×160×440, 22 ROIs
    - 880 Hz acq 00003: 26,400×96×336, 21 ROIs
  - Stage A: blind TimeSformer, 10 epochs, random init (`*_blindA`, kept).
  - Stage B: two-branch (bs_radius 5, `event_fraction` 0.5, trace 2 / amp 1 / boost 12, pen 0.5, `spike_w` 4), stopped after ep3 (`*_ep2B`, deleted).
- **Result** (`jobs/v1rates_20261028/score/<rate>.json`; stage B amp = median out/raw at raw 5σ ROI events):
  - amp: 330 0.90, 440 0.83, 608 0.93, 880 0.91 (stage A: 0.04 / 0.01 / 0.05 / 0.31)
  - bg σ, raw → B: 634 → 20.9, 352 → 12.3, 630 → 11.8, 434 → 27.4
  - In-cell trace noise kept by B (330/440/880): 63 / 51 / 50% (Run12 shipped 37%, ep2 52%)
  - Fine detail kept by B: 330 60%, 440 90%, 880 93%
- **Finding:** Background σ overstates trace denoising. Stage B fills cells as blobs (330 Hz), and at 440 Hz the glow spills past the ROI.
  - The user dropped 440 Hz (its ROI outlines don't match the visible cells) and focused on 880 Hz.
- **Rerun:** `jobs/v1rates_20261028/pr.sbatch` (VD_ACQ / VD_RATE / VD_BS). It skips stage A when blindA exists. The denoised stage A/B movies stay in the kept folder.

### sf_v1_880Hz_00003_{B_*, pixA2_*, B3_*} (2026-10-29): fixing 880 Hz stripes/flicker and in-cell noise
- **Method:** Stage B from the kept blindA.
  - `fix.sbatch` arms:
    - bs3: 5×5 hole.
    - noroi: cell terms off.
    - noroi_bs3: both of the above.
    - labspk / labspk_noroi: sampler driven by lab dF/F spikes ±3 frames.
    - labw: lab spikes plus lab correlation weights (`v1rates_20261028/lab_weights`).
    - nomask.
    - m12: the Run12 mask-free M12 recipe.
  - `fix3.sbatch`:
    - p3: a pixel-loss-only A2 stage before stage B (`pixA2_*`; bs 2, lr 5e-5, 3 epochs).
    - fs: `--flicker_w 1 --stripe_w 1`.
    - p3fs: both.
    - p3fs_long: p3fs stopped after ep8.
    - p3fspen2: p3fs with `spatial_pen` 2.0.
- **Result** (`score_880_fix*.json`; columns are amp5σ / amp_lab / trace noise vs raw / flicker / bg):
  - B: 0.91 / 0.49 / 0.51 / 53 / 27.9 (stripes 15.5%)
  - bs3: 0.95 / 0.57 / 0.57 / 70
  - noroi: 0.94 / 0.11 / 0.13 / 55
  - labspk: 0.86 / 0.56 / 0.58 / 58
  - labspk_noroi: 0.40 / 0.10 / 0.11
  - labw: 0.96 / 0.57 / 0.65 / 69 / 16.5
  - nomask: 0.33 / 0.09 / 0.10 / 56 / 35
  - m12: 0.65 / 0.37 / 0.30 / 56 / 24 (stripes 20%)
  - p3: 0.93 / 0.38 / 0.41 / 56
  - fs: 0.86 / 0.44 / 0.44 / 39 / 22.3 (stripes 5.7%)
  - p3fs: 0.88 / 0.30 / 0.26 / 37
  - p3fs_long: 0.90 / 0.36 / 0.32 / 42
  - p3fspen2: 0.82 / 0.17 / 0.14 / 27
  - stage A: 0.31 / 0.04 / 0.08 / 6.9
- **Finding** (STATE 10-29):
  - The cell terms keep about half the in-cell noise together with about half the lab-spike height.
  - Stripes and flicker come from the CNN branch.
  - fs is the best balance. The pixel-first stage does not help at 880 Hz. No variant gets near stage A's flicker of 6.9.
- **Rerun:** `jobs/v1rates_20261028/{fix.sbatch,fix3.sbatch}` plus `score/score_880_fix*.py`. The p3 B runs need their own A2, which is deleted too, so rerun the whole chain.

### heldout_20261029 + sf_r12a17_heldout_*_20261029 (2026-10-29): what if a cell's mask is missing, and which loss terms matter, on single-recording Run12 acq 17?
- **Method:** The shipped per-recording stage B (init blindA model_9, Cellpose masks), stopped after ep3.
  - `heldout.sbatch` (`--roi_subset` removes cells from both the cell terms and the sampler):
    - hold7: Cellpose cell 6 = hand ROI 7.
    - holdall: cells 6/1/13/8 = ROIs 7/5/8/15.
  - `terms.sbatch`:
    - noamp: AW 0.
    - notrace: TW 0.
    - nosampler: `event_fraction` 0.
    - nopen: pen 0.
    - labw: `roi_weightstack` from `heldout_20261029/lab_weights`.
    - repeat4: `--event_repeat 4`.
- **Result** (amp / bg / d′ (split / rimR7)):
  - shipped: 0.88 / 12.7 / 50 (0.24 / 0.95)
  - hold7: 0.903 / 19.9 / 34.6, ROI 7 0.72 (masked 0.98)
  - holdall: 0.327 / 15.9 / 16.0, ROIs 5/7/8/15 at 0.15/0.33/0.34/0.37
  - nosampler: 0.68 / 20.3 / 25 (0.24 / 0.74)
  - noamp: 0.84 / 10.6 / 59 (0.27 / 0.97)
  - notrace: 0.90 / 10.6 / 66 (0.27 / 0.99)
  - nopen: 0.90 / 39.0 / 17 (0.23 / 0.90)
  - labw: 1.03 / 12.5 / 60 (0.25 / 0.79)
  - repeat4: 0.798 / 13.1 / 45.6 (0.25 / 0.75)
- **Finding:** Removing a cell's mask costs that cell its spike height; other ROIs are unaffected. labw gives more height and more fill.
  - The later whole_20261029 runs show that these single-recording conclusions do not transfer to 16 recordings.
  - Earlier evidence: `memory/mask-buys-amplitude-not-timing.md`.
- **Rerun:** `jobs/heldout_20261029/{heldout.sbatch,terms.sbatch}` (VD_NAME / VD_HOLD / VD_TW / VD_AW / VD_EF / VD_PEN / VD_WS / VD_ER).
  - The init is kept.
  - The labw weight tif is only in the deleted folder. It can be refit with `jobs/v1rates_20261028/score/fit_lab_weights.py`.

### simple_method_20261029 (2026-10-29): can a non-learned "background + significant structured residual" method do the job?
- **Method:** `simple_method.py`:
  - B = per-pixel Butterworth 10 Hz low-pass + 1 px Gaussian.
  - r = raw − B; g = Gaussian(r, ss).
  - Keep g·clip(|g|/sd_frame − k, 0, 1); y = B + kept.
  - Variants:
    - a: ss 2, k 3.
    - b: 3 px, k 2.5.
    - c: k 2.
    - T-Gate (`simple_T.sbatch`): B = stage-A T (blindA model_9), sb 0, ss 2, k 2.
- **Result:**
  - a: 0.510 / 4.74 / 75.1
  - b: 0.622 / 4.84 / 96.3
  - c: 0.671 / 5.17 / 94.1 (ROI 7 0.87, ROI 4 0.53)
  - no gate: 0.926 / 216.6 / 3.1
  - T-Gate: 0.851 / 3.54 / 178.1; ROIs 4/5/7/8/15 at 0.76/0.83/0.92/0.85/0.81; split 0.31, rimR7 0.93
  - stage-A T alone: 0.031 / 2.93
- **Finding:** T-Gate gave the best spike-height/background trade by the numbers and is fully mask-free.
  - But the user judged its dashboard as "looks horrible": drop it from presentations and keep it only as a number.
  - The 880 Hz T-Gate movie (`v1rates_20261028/tgate_20261029`) was made but never scored.
- **Rerun:** `jobs/simple_method_20261029/{run.sh,run_b.sh,simple_T.sbatch,tgate_880.sbatch,tgate_any.py}`. Regenerate `stageA_T_00017.tif` from blindA model_9.

### bandsplit_20261029 (2026-10-29): band-split v2, mixing a 16-recording blind transformer low band with today's models
- **Method:** out = gauss_t(T16, 1.4) + (HIGH − gauss_t(HIGH, 1.4)).
  - T16 = `sf_run12_yfloor_4400/model_11` (kept), re-inferred on the current acq-17 input.
  - HIGH = ep2 (FINAL_MODEL) or the shipped per-recording movie.
  - Jobs 21350159 and 21351156.
- **Result** (amp / bg / cell / d′ / split / rimR7):
  - T16: 0.262 / 5.5 / 13.5 / 31 / 0.44 / 1.00
  - bs_T16_ep2: 0.621 / 13.2 / 75 / 31 / 0.42 / 0.95
  - bs_T16_shipped: 0.673 / 12.4 / 42 / 37 / 0.39 / 0.94
  - Sources for comparison: ep2 0.805, shipped 0.877.
- **Finding:** The crossover costs spike height relative to its fast-band source, but improves shipped's shape (split 0.24 → 0.39). No later verdict found.
- **Rerun:** `jobs/bandsplit_20261029/bandsplit.sbatch` (`bandsplit_v2.py`). All inputs are kept.

### whole_20261029 + sf_run12_whole_*_20261029 (2026-10-29): do the acq-17 single-recording conclusions hold in ep2's full 16-recording setup?
- **Method:** `whole.sbatch`: ep2's exact final-stage recipe (`jobs/ep2recipe_20260925/train.sbatch`).
  - Run12 acqs 1–16, hand 19-ROI masks.
  - Init `sf_run12_spatial_blind_tsf_pilot/model_best.pth` (kept). Stopped at model_2, tested on held-out acq 17.
  - One change per VAR:
    - ctrl
    - labw: lab weights fitted on acq 16 with hand masks.
    - repeat4
    - nosampler
    - notrace
    - noamp
    - nopen
    - hold7
    - holdall: ROIs 5/7/8/15.
  - About 3.4 h each.
- **Result** (amp / bg / cell / d′ / split / rimR7):
  - ctrl: 0.806 / 14.4 / 92 / 40 / 0.44 / 1.12 (ep2: 0.805 / 13.7 / 79 / 39 / 0.44 / 1.16)
  - labw: 0.878 / 13.9 / 85 / 43 / 0.44 / 1.10
  - repeat4: 0.901 / 12.3 / 99 / 50 / 0.44 / 1.12
  - nosampler: 0.884 / 11.0 / 92 / 53 / 0.40 / 0.91
  - notrace: 0.755 / 13.6 / 63 / 40 / 0.42 / 1.10
  - noamp: 0.741 / 15.8 / 85 / 34 / 0.43 / 1.04
  - nopen: 0.936 / 33.6 / 120 / 21 / 0.37 / 1.03
  - hold7: ROI 7 0.83 (ctrl 1.01)
  - holdall: ROIs 5/8/15 at 0.31/0.40/0.35, ROI 7 0.93
- **Finding** (STATE 10-29 17:00):
  - Every term matters in the 16-recording setting.
  - repeat4 is best: +10 points, lower bg, ring kept. labw adds +7 points.
  - nosampler loses the ring. The spatial penalty is essential (bg ×2.3 without it).
  - The single-recording conclusions do not transfer.
- **Rerun:** `jobs/whole_20261029/whole.sbatch` (VD_VAR). The init is kept.
  - The labw weight tif lives in the deleted folder; refit log: `jobs/whole_20261029/fit_lab_weights.log`.
  - The ctrl movie is used by kept dashboards (see the dependency warning).

### footprints_20261030 design + sf_run12_fp_v2_K30_s2.5_noedge_w{0,1}_20261030 (2026-10-30): can data-derived NMF footprints replace hand masks?
- **Method:** Spike-band NMF on raw Run12 training acqs, with acq 17 held out.
  - v1 (per-pixel threshold, acqs 8 + 16): K40_t0.25 (26 kept, hand cover 0.088) and K60_t0.25 (24 kept, cover 0.471). Rejected as pixel speckle.
  - v2 (Gaussian smoothing before a 3σ cut, all 16 acqs; hand cover / median IoU):
    - K30 σ1.5 z3: 0.34 / 0.06
    - K50 σ1.5: 0.37 / 0.08
    - **K30 σ2.5 z3: 0.58 / 0.54 (chosen)**
    - K40 σ1.5 z4: 0.27 / 0
    - K50 σ2.5 z3: cover 0.583, no IoU recorded
  - Chosen set `v2_K30_s2.5_noedge` = 16 footprints. It matches 10/19 hand ROIs at IoU > 0.3 and misses ROIs 4, 6 and 17.
  - Later sets:
    - `run12_K30_s2.5_cellonly` (contrast ≥ 1.2)
    - `run12_sharp_K30_s2.0_t0.4`
    - `run12_dend_z3/z4` (unblurred maps, z > 3/4, connected)
    - per-dataset `run11/14/16`, `v1_608/v1_880_K30_s2.5[_cellonly]`
  - `whole_fp.sbatch` = ep2 recipe with footprints in place of hand masks for both the cell terms and the sampler: w1 weighted, w0 plain.
- **Result:**
  - fp_v2 w1: 0.823 / 12.6 / 42.8, split 0.41, rimR7 1.07
  - fp_v2 w0: 0.799 / 14.1 / 38.6, split 0.42, rimR7 1.10
  - Hand-mask whole ctrl: 0.806 / 14.4 / 40.1
- **Finding:** After this, the footprint settings were frozen (K30, thr 0.25, σ 2.5, z 3, border filter). The user accepts footprints that don't match hand ROIs.
  - Caveats: σ 2.5 was chosen using hand-ROI IoU (a mild leak), and the fp_v2 runs start from the pilot, whose sampler used hand masks. So they are not fully mask-free.
  - What won: dendrite footprints (`run12_dend_z4`) by 10-30. On 11-01, overlapping footprints were found to cause blotchy in-cell texture, so a merged set (14 → 9) was adopted.
- **Rerun:** `jobs/footprints_20261030/{nmf.sbatch,nmf_footprints.py,nmf_sharp.sbatch,nmf_any.sbatch,cell_filter.py,dendrite/dend_footprints.py,whole_fp.sbatch}`. The footprint sets stay in the kept folder.

### sf_run12_smallT_small_{A,A2,B}_20261030 (2026-10-30): how much of the 121M-parameter temporal transformer is needed?
- **Method:** `smallT.sbatch`, using ep2's three-step lineage with a small transformer (dim 192, depth 4, heads 4).
  - A: blind, 6 epochs, 16 recordings, no masks.
  - A2: pixel-loss-only CNN, bs 2, lr 5e-5, 3 epochs × 1,600 frames (hand-mask sampler).
  - B: ep2 recipe with hand masks, stopped at model_2; tested on acq 17.
  - The tiny arm (dim 96, depth 2) is kept and is not part of this deletion.
- **Result** (`footprints_20261030/runs/smallT_small/{oneruler,rim2}.json`):
  - small B: 0.818 / 16.9 / 37.9, split 0.427, rimR7 1.165
  - small stage A: 0.407 / 5.4 / 50.8
  - Comparators: tiny 0.861 / 13.8 / 47.0 (split 0.455, rimR7 1.175); big whole ctrl 0.806 / 14.4 / 40.1
- **Finding:** No written verdict for "small" was found in STATE or the sessions. The tiny model became the base of every later tiny / mask-free pipeline.
- **Rerun:** `jobs/footprints_20261030/smallT.sbatch` with VD_SIZE=small. It trains from scratch, so there is no deleted init.

### sf_run12_maskfree_{tiny,big}_* + sf_maskfree_{run11,run14,run16,v1_608,v1_880,v1_880_fs}_cell_* (2026-10-30): a fully mask-free pipeline on Run12 and other datasets
- **Method:**
  - Run12 (`mf_pipeline.sbatch`):
    - A, no masks: tiny = `sf_run12_smallT_tiny_A_20261030/model_5`; big = `sf_run12_yfloor_4400/model_11`. Both are kept.
    - A2: pixel loss, spike windows chosen from footprint traces.
    - B: ep2 recipe with cell terms and sampler on footprints (`v2_K30_s2.5_noedge`), stopped at model_2.
  - Other datasets (`mf_any.sbatch`): fixed settings plus the cell-contrast filter.
    - V1 runs are per-recording: A = `sf_v1_*_blindA`, stopped at ep3.
    - run11/14/16 use the tiny model: A = `sf_run1x_maskfree_tiny_A` (kept), tested on acq 17.
    - The _fs variant adds flicker/stripe weights.
- **Result:**
  - Run12 tiny: 0.870 / 13.7 / 45.9 (split 0.40, rimR7 1.02, ROI 4 0.21) vs hand-mask tiny 0.861 / 13.8 / 47.0
  - Run12 big: 0.772 / 13.8 / 37.4
  - run11: 0.857 / 13.9 / 44.8 (per-recording Cellpose 0.814 / 12.3 / 54.4)
  - run14: 0.877 / 9.5 / 47.0
  - run16: 0.706 / 57.7 / 9.4 (Cellpose 0.360 / 22.4 / 14.3)
  - v1_608: 0.731 / 13.5 / 33.3 (masks 0.918 / 12.1 / 45.8)
  - v1_880: 0.709 / 28.6 / 12.6 and fs 0.486 / 23.6 / 11.7 (masks 0.90 / 28.0 / 15.9; fs_masks 0.835 / 22.5 / 18.5)
- **Finding:** On Run12, fully mask-free tiny matches tiny with hand masks; big is worse than tiny. The pipeline is weaker on 608/880 Hz and run16 (open problem as of 11-01).
  - Footprint-average flicker: tiny 95 vs ctrl 65 (raw 126).
- **Rerun:** `jobs/footprints_20261030/{mf_pipeline.sbatch,mf_any.sbatch,datasets.sh,nmf_any.sbatch}`. A2 and B are both deleted, and every A is kept.

### sf_run12_mft_*_20261030 (incl. mft_dff*) (2026-10-30): which footprint, weighting, sampling or target choices improve the fully mask-free tiny model?
- **Method:** `mf_tiny_var.sbatch`: A = `smallT_tiny_A/model_5` (kept) → A2 → B, stopped at model_2, tested on acq 17.
  - Variants:
    - rep4: `v2_K30_s2.5_noedge` + ER 4.
    - lab: lab weights fitted inside the footprints on raw acq 16.
    - lab_rep4.
    - sharp: `run12_sharp_K30_s2.0_t0.4`.
    - cell: the `run12_K30_s2.5_cellonly` set.
    - cell_lab_rep4.
    - dend_rep4: `run12_dend_z4`, 14 sources, ER 4.
  - dF/F runs (`dff/mf_dff.sbatch` + `train_dff.py`):
    - All three reuse mft_cell's A2 and train against a cleaned footprint trace target (LP15 + z > 3.5 spikes + background fit).
    - dff: `roi_trace_w` 0, `dff_trace_w` 2.
    - dff_amp.
    - dff_rep4.
- **Result** (amp / bg / d′ (footprint-average flicker)):
  - rep4: 0.887 / 9.6 / 67.4 (101)
  - lab: 0.910 / 11.7 / 54.8 (94)
  - lab_rep4: 0.944 / 9.8 / 66.0 (96)
  - cell: 0.923 / 15.2 / 42.3 (93)
  - cell_lab_rep4: 0.890 / 10.6 / 59.1 (91)
  - sharp: 0.816 / 11.7 / 49.2 (81)
  - dend_rep4: 0.956 / 10.4 / 66.5 (88)
  - dff: 0.737 / 20.0 / 25.1 (33)
  - dff_amp: 0.730 / 16.9 / 30.3 (15)
  - dff_rep4: 0.727 / 22.7 / 22.5 (32)
  - ctrl flicker: 65
- **Finding:** Oversampling does not fix the footprint pumping. The dF/F target kills flicker but cuts spikes. dend_rep4 had the best amp.
  - 11-01 found that overlapping footprints paint blotchy in-cell texture (ROI 7 up to 290 vs ctrl 78), so merging them was adopted (TRIED_LEDGER).
  - ROI 4 is still missed (0.07–0.17).
- **Rerun:** `jobs/footprints_20261030/{mf_tiny_var.sbatch,dff/mf_dff.sbatch,dff/precompute_dff_targets.py}`. The dF/F targets are in the kept folder.
  - **The mft_dff* B runs start from `sf_run12_mft_cell_A2_20261030/model_2`, which is deleted; rerun mft_cell first.**

### sf_v1_880_d880_blob_rep4_* (2026-11-02) + sf_v1_880_fpm_k60{,_edge,_edge_c11}_* (2026-11-03): can more or dendritic footprints close the 880 Hz mask-free gap?
- **Method:** 880 Hz acq 00003, per-recording big model: A = `sf_v1_880Hz_00003_blindA/model_9` (kept) → A2 (3 epochs) → B (stopped at ep3), event_repeat 4.
  - blob_rep4: control run with cell-filtered blob footprints (`jobs/dend880_20261102/train880.sbatch`; the dend_merged_rep4 run is kept).
  - fpm ladder (`jobs/fp880more_20261103/train.sbatch`): each rung makes one change, then applies dendrite z4 + 20% merge.
    - k60: K 60, strict border, contrast 1.2.
    - k60_edge: a border footprint is dropped only if ≥ 50% of it lies in the edge band.
    - c11: contrast 1.1 (hand-informed).
  - Merged footprint counts: 8 / 8 / 14.
- **Result** (one-ruler, 104 events):
  - blob_rep4: 0.645 / 27.8 / 12.27
  - dend_merged_rep4: 0.742 / 29.4 / 12.97
  - k60: 0.780 / 27.2 / 14.0
  - k60_edge: 0.729 / 29.1 / 12.7
  - k60_edge_c11: 0.786 / 28.1 / 14.3
  - hand masks: 0.90 / 28.0 / 15.9
  - Dendrite/soma retention: blob 0.48/0.83, dend_merged 0.54/0.92, k60 0.59/0.94, hand 0.50/0.76
- **Finding:** The overall +0.04 is within the ~0.06 run-to-run spread. Gains follow coverage: ROI 12 goes from 0.19 to 0.86.
  - Cells that fire 1–4 times are never found by NMF: this is the 880 Hz mask-free limit.
  - Best balance: k60, which uses only fully mask-free choices.
- **Rerun:** the scripts above. The footprint sets are in the kept `dend880_20261102` and `fp880more_20261103/sets`. No deleted init.

Sources:
- experiment folders: RESULTS.md, oneruler*/rim2*/fp_gate*/footprints.json
- `jobs/<exp>/*.sbatch` headers and submissions.txt
- `jobs/v1rates_20261028/score/*.json`
- `memory/STATE.md` (lines 17–69, 1018–1256)
- `memory/sessions/2026-10-06` through `2026-11-11` (`*.md`)
- `memory/the-grain-vs-spike-frontier.md`
- `key_results/TRIED_LEDGER.md`

---

## D. November 2026 (ablations around the final recipe)

Common setup, unless an entry says otherwise. Run12 runs use the tiny pipeline `jobs/ablate_20261101/tiny_pipe.sbatch`: tiny model (7.7M params), trained on acqs 1-16. Stages are A (blind, no masks, 6 epochs) → A2 (bs2, pixel loss, 3 epochs × 1600 frames) → B (ep2 recipe with cell terms, stopped at model_2). Each run is scored on held-out acq 17 with the one ruler (`scripts/analysis/score_one_ruler.py`: 33 raw-detected events across 8 hand ROIs). The metrics are amp (spike height kept vs raw), amp_p25, bg sigma and d'. "ER4" means `--event_repeat 4`; "ER0" means the 50/50 spike sampler. Per-run JSONs are in `key_results/experiments/ablate_20261101/runs/<name>/{oneruler.json,rim2.json}`. Checkpoints are in `support_transformer/results/sf_run12_abl_<name>_{A2,B}_20261101`. The exact env vars for each run are in `jobs/ablate_20261101/submissions.txt`.

Kept comparators (amp / amp_p25 / bg / d'):
- dend_merged_rep4 (merged NMF footprints, ER4): .878 / .774 / 12.2 / 50.2
- rc_k19 (all 19 hand ROIs, ER0): .839 / .799 / 13.0 / 45.4
- hand19_rep4 (hand ROIs, ER4): .897 / .765 / 10.4 / 59.7
- nmf_cofire_rep4 (co-firing footprints, ER4): .954 / .847 / 9.1 / 76.8
- rc_k0 (no masks): .620 / .400 / 33.9 / 12.8

### tiny_p8 (A_p8), p8_hand, p8_dend_rep4 (2026-11-01): Does a transformer patch of 8 (instead of 16) keep dendrite spikes?
- **Method:** This run trained its own patch-8 stage A (`sf_run12_abl_tiny_p8_A_20261101`, 6 epochs, 39 min/epoch on A100, about 3.7x the patch-16 step). It then trained two arms on that A:
  - p8_hand: all 19 hand ROIs, ER0. Comparator: smallT_tiny.
  - p8_dend_rep4: overlapping `run12_dend_z4` footprints, ER4. Comparator: mft_dend_rep4.
  - Dendrite eval was `jobs/ablate_20261101/dend_eval.py`: soma vs dendrite spike retention on processes more than 8 px from the blob footprint, plus 16-px and 8-px seam indices.
- **Result (one ruler):**
  - p8_hand .893 / p25 .762 / bg 14.3 / d' 43.9, vs smallT_tiny .861 / 13.8 / 47.0.
  - p8_dend_rep4 .917 / .791 / 9.9 / 67.8, vs mft_dend_rep4 .956 / 10.4 / 66.5.
- **Result (dendrite eval, `dend_eval_p8.json`):**
  - dend_retention_pooled: p8_hand .505 vs p16 .500; p8_dend_rep4 .380 vs p16 .537.
  - Soma retention: .861 / .915 (p8) vs .821 / .915 (p16).
  - seam8only: 1.62 / 1.51 (p8) vs 1.29 / 1.26 (p16).
  - ROI 7 in-cell blotch for p8_dend_rep4: 284, unchanged.
- **Finding:** NEGATIVE, closed (STATE 2026-11-01; TRIED_LEDGER). Patch 8 brings no dendrite gain and the seam grid simply moves to 8 px. Streaming speed fell to 120/86 fr/s (H200/L40S), vs 215/232 at patch 16.
- **Rerun:** Use the A_p8 / p8_hand / p8_dend_rep4 lines in `jobs/ablate_20261101/submit.sh` (VD_PATCH=8). Footprints come from `key_results/experiments/footprints_20261030/run12_dend_z4`. The patch-8 stage A and both A2s are lost; `runs/A_p8/` is already empty.

### coverage_20261102 (2026-11-02): Is spiking activity (e.g. branches) missing outside the NMF footprints?
- **Method:** All cpu_short jobs on Run12 (`jobs/coverage_20261102/submissions.txt`):
  - v1: per-pixel counts of +4σ minus −4σ events (`coverage.json`).
  - v2: 2-px local correlation image.
  - v3: CNMF-E-style blurred DoG correlation at 3 / 5 px.
  - Spike-triggered response maps (`residual_sta.py`) on held-out acq 17: 29 events from 8 cells, baseline t−30..t−6 minus a no-spike control at ±60/90 frames, 1.5 px blur. Pixels were picked on half of the events and measured on the other half.
- **Result:**
  - v1 is INVALID. Run12 fast-band noise is positively skewed (2.8M vs ~400 events per acq), so the map shows scan-line stripes and border rows. Do not use its numbers, e.g. share_of_activity_inside_footprints .001.
  - v2 shows no cells (inside hand ROIs .042 vs outside .040). v3 also shows no cells.
  - Spike-triggered maps: responsive pixels inside the merged footprints (+2 px) vs outside were 572 / 53 and 483 / 90 for the two halves, i.e. about 90% inside.
  - Response kept inside / outside footprints: ctrl .83 / .85, tiny hand .91 / .90, rc_k0 .86 / 1.05, mft_dend_rep4 .88 / 1.00, dend_merged_rep4 .84 / 1.05 (`sta/residual_sta.json`).
- **Finding:** No branch-shaped missing activity was found, and the removed maps (raw − denoised) look like noise. Limit: the test only sees activity locked to these 8 cells' spikes. The known loss remains the processes of footprint cells (dendrite retention ~.5 vs soma .82-.92).
- **Rerun:** `jobs/coverage_20261102/{coverage.sbatch, corr_ms.sbatch, sta.sbatch, render.sbatch}`. All outputs are in the folder being deleted.

### fp880more_20261103 (2026-11-03): Do more mask-free NMF footprints close the 880 Hz gap to hand masks?
- **Method:** V1 880 Hz, acq 00003, per-recording big model: `sf_v1_880Hz_00003_blindA` model_9 → A2 3 epochs → B stopped at epoch 3, ER4. The ladder changes one thing per rung, and every rung then gets dendrite z4 + 20%-overlap merge:
  - k60: K 60, strict border, cell filter c1.2.
  - k60_edge: drop a footprint at the border only if ≥ 50% of it is in the edge band.
  - k60_edge_c11: also cell filter 1.1. This rung is hand-informed: the threshold was chosen after seeing which footprints sat on hand ROIs.
  - Footprint counts after merge: 8 / 8 / 14. Hand ROIs ≥ 30% covered: 7 / 9 / 10 of 21.
- **Result (one ruler, 104 events):**
  - k60 .780 / bg 27.2 / d' 14.0; k60_edge .729 / 29.1 / 12.7; k60_edge_c11 .786 / 28.1 / 14.3.
  - Comparators: dend_merged_rep4 .742 / 29.4 / 12.97; blob_rep4 .645 / 27.8 / 12.27; hand stageB_masks .90 / 28.0 / 15.9.
  - Per cell: ROI 12 .19 → .86 / .81 / .82; ROI 11 .41 → .83 (c11 only); ROI 14 .73 → 1.03 / 1.01 (edge / c11).
  - Dendrite / soma retention: k60 .59 / .94, vs dend_merged_rep4 .54 / .92.
- **Finding:** The overall +.04 is within the ~.06 run-to-run spread, but per-cell gains track coverage. k60 is the best fully mask-free balance. ROIs 2, 6, 10, 15, 16, 17 and 20 (amp .02-.55) have ~0 coverage in every set and fire only 1-4 times, which is the remaining 880 mask-free limit. No seed repeats (STATE 2026-11-03).
- **Rerun:** `jobs/fp880more_20261103/submit.sh` (build → train ×3 → eval + dash). The footprint sets (`sets/`, `nmf_K60/`) are deleted with the folder; `build.sbatch` rebuilds them.

### recon_noisemap_20261104 (2026-11-04): Would the recon's per-pixel, per-frame noise map help the denoiser as an extra input?
- **Method:** cpu_short job 21888349 on Run12 acq 17, frames 0-599, using exact adaptive_yfloor weights (parity with the model input 0.0). It asked four questions:
  - Q1: is the noise map frame-varying?
  - Q2: does it predict the measured input noise?
  - Q3: does the output noise of rc_k19 / rc_k0 / dend_merged_rep4 / causal_dend_merged_rep4 follow v_t?
  - Q4: what is the upper bound for inverse-variance weighting over t±4?
- **Result:**
  - Q1: 44% of log-variance is frame-to-frame; per pixel, worst/best frame is 2.33x.
  - Q2: input noise follows the map with slope 1.07.
  - Q3: output slopes are −.01 / +.08 / +.02 / −.01.
  - Q4: median 2.5% variance reduction (p95 6.6%).
- **Finding:** Gate FAILED on Q3 and Q4. The noise-map input channel is CLOSED and no GPU run was made.
- **Rerun:** `jobs/recon_noisemap_20261104/noisemap_diag.sbatch`. It needs the Run12 acq-17 raw scans and the four kept models' outputs.

### bs4_20261104 + bs4_dend_merged_rep4 (2026-11-04): Does a smaller blind-spot hole (7x7) bring dendrite spikes back?
- **Method:** One change vs dend_merged_rep4: stage-B bs_radius 5 → 4 (hidden square 9x9 → 7x7). It used the same A2 (`sf_run12_abl_dend_merged_rep4_A2_20261101`), the merged footprints and ER4. A new metric, `passthrough.py`, measures same-frame pass-through g(0,0).
- **Result (bs4 vs bs5):**
  - amp .884 / .878; amp_p25 .820 / .774; bg 33.8 / 12.2; d' 19.1 / 50.2.
  - Dendrite retention .531 / .584; soma .856 / .861.
  - In-cell texture median 81 / 52; g(0,0) .0071 / .0012; stage-B loss .7846 / .7873.
- **Finding:** GATE FAILED. The 7x7 hole lowers the loss by copying frame-t noise from the newly visible ring, and dendrite retention does not rise. Sample-level held-out training was therefore dropped (PLAN 2026-11-04 19:10). Single seed.
- **Rerun:** `jobs/bs4_20261104/submit.sh` (tiny_pipe with VD_BS=4, then eval.sbatch → summary.json). Full table in `RESULTS.md`.

### leak_20261111 (2026-11-11): Are the stage-B cell trace/amp terms blind at the cell level?
- **Method:** Run12 acq 17, with the merged footprints split into 16-px checkerboard halves.
  - First probe (`leak_probe.py`): regress the output half-A average on the raw half-A average over quiet frames, comparing a normal pass with a pass where half A is hidden. Models: dend_merged_rep4, rc_k19 and rc_k0.
  - v2 (`crosshalf_eval.py`): each half drops pixels within 4 px of the other half, and events (z > 4) are detected on the other half; 16 cases, 73 events.
- **Result (first probe):** quiet-frame copy slope, normal vs half-A hidden: dend_merged_rep4 .416 vs .056; rc_k19 .369 vs .073; rc_k0 .100 vs .073. That gives leaks of .32 / .28 / .02.
- **Result (cross-half v2):**
  - copy_slope: .097-.101 for cell-term models, vs rc_k0 .044 and split .032.
  - amp_cross: dend .89, rerun .91, causal .90, tiny_hand .82, rc_k19 .72, rc_k0 .34, split .30.
  - d_cross: dend 2.47, causal 2.52, rerun 2.43, tiny_hand 2.26, rc_k19 2.14, split 1.32, rc_k0 1.24, raw 1.01.
- **Finding:** The first probe's 32% leak is INFLATED (correlated neighbour pixels at the half boundary). The later cross-half result, which supersedes it, is a real but modest leak (~5% of a half-cell's raw noise), and the cell terms' spike retention is genuine.
- **Rerun:** `jobs/leak_20261111/{leak.sbatch, crosshalf.sbatch}`. crosshalf reads the acq-17 tifs in `ablate_20261101/runs/`; the split and rerun tifs go with this deletion.

### split_dend_merged_rep4, split2_dend_merged_rep4, dend_merged_rep4_rerun (2026-11-11): Can cell terms computed on a hidden half (cell-level blind) keep spikes without the leak?
- **Method:** All three reuse dend_merged_rep4's A2, the merged footprints and ER4, so only stage B differs.
  - split: `--split_cell_terms 0.5` (input half A hidden on 50% of samples; with `--split_tile 16 --split_guard 4`).
  - split2: `--split_cell_terms 1.0 --split_two_pass 1` (main input untouched; cell terms come from a second pass with half A hidden).
  - rerun: identical recipe, to measure run-to-run spread.
- **Result (one ruler):** split .620 / .352 / 25.6 / 15.8; split2 .649 / .353 / 26.1 / 16.6; rerun .896 / .783 / 13.0 / 47.2 (orig .878 / 12.2 / 50.2).
  - split collapses covered-ROI trace sigma from 58-110 to 18-29 and speckle from 54-108 to 21-33, but amp_cross falls to .30.
- **Finding:** Both split variants are NEGATIVE: they behave like having no cell terms at all.
- **Rerun:** `jobs/ablate_20261101/submit_split_20261111.sh` (split + rerun) and the split2 lines in submissions.txt. Texture/noise are in `ablate_20261101/visual/perroi_{speckle,noise}_split.json`.

### framesigma_20261111 + fsig_dend_merged_rep4 (2026-11-11): Does a frame-aware NMF threshold give different or better footprints?
- **Method:** Event cut V' = max(g − 3·sd·s(t), 0), where s(t) is the per-frame MAD of g/sd, over Run12 acqs 1-16. Then NMF K30 → border → cell filter 1.2 → fp_any dendrite + merge (cpu job 22755839). fsig_dend_merged_rep4 trained a new A2 + B on these footprints with ER4.
- **Result:**
  - s(t) after the blur: p5-p95 .89-1.09, lag-12 autocorrelation .49.
  - V nonzero .439% → .428%.
  - Footprints 16 → 16 (best IoU .83-1.00); the same 10 hand ROIs are covered; merged to 9 again.
  - fsig_dend_merged_rep4: .913 / .803 / 10.8 / 58.7.
- **Finding:** No effect, because the blur already averages out the lattice. Together with the rerun, it puts the spread of identical recipes at d' 47-59 and amp .88-.91.
- **Rerun:** `jobs/framesigma_20261111/fs.sbatch`, then tiny_pipe with VD_MASK=fp pointing at `framesigma_20261111/fp/dend_z4_merged` (deleted; rebuilt by fs.sbatch).

### sf_all_nocell / er0 / rep2 / blob (2026-11-12) and sf_all_er0_v1_440 (2026-11-13): One-change ablations of the current recipe on other recordings
- **Method:** `jobs/alldata_20261111/submit_ablate.sh` → `train.sbatch` with VAR set to one of:
  - nocell: no cell trace/amp terms; the footprint sampler is kept.
  - er0: event_repeat 0.
  - rep2: replicate of the current recipe.
  - blob: cell-filtered footprints without dendrite redraw or merge, with its own A2.
  - Planned for run11, run14 and run16, plus run12 nocell / er0.
  - Separately, er0_v1_440 (V1 440 Hz acq 00001, big per-recording model, B model_3) is the NMF ER0 arm of a sampler 2x2.
- **Result:** No recorded result for the 11-12 ablations.
  - The logs (`jobs/logs/vd_all_{nocell,er0,rep2,blob}_*`) stop in epoch 0 at 2026-11-12 18:42, and the run11/run16 logs are empty.
  - /scratch hit its 5 TB quota at 18:43 (2026-11-13 session note).
  - The checkpoint dirs hold only norm/event_flags, there is no `alldata_20261111/runs/*/oneruler.json`, and the runs were never resubmitted.
  - er0_v1_440: 1.178 / .823 / 9.58 / 73.1. Comparators: NMF ER4 cur_v1_440 1.043 / .539 / 11.2 / 51.6; hand ER4 .637 / 18.9 / 22.2; hand ER0 .738 / 19.1 / 24.2.
- **Finding:** On V1 440 the 50/50 sampler is slightly better for both NMF and hand footprints, the opposite of Run12. NMF beats hand by a wide margin at the same recipe. Heights > 1 are overshoot (2026-11-17 note).
- **Rerun:** `submit_ablate.sh DS:VAR`, plus the 2026-11-13 lines of `jobs/alldata_20261111/submissions.txt` for er0_v1_440.

### nmf_merged_rep0, hand_cover50, nmf_cover50 (2026-11-13): Which spike sampler works best: 4x extra repeats (ER4), 50/50 (ER0) or exactly 50% per batch?
- **Method:**
  - nmf_merged_rep0 is the merged footprints with ER0 (A2 from dend_merged_rep4). It completes the Run12 2x2 with rc_k19, hand19_rep4 and dend_merged_rep4.
  - cover50 uses a new `--event_cover 0.5` sampler: each batch has exactly 50% spike windows, quiet windows are drawn without replacement, ER0, A2s reused.
- **Result:**
  - nmf_merged_rep0 .849 / .666 / 13.8 / 41.8, 26/33 spikes kept, ROI 7 spread .161.
  - hand_cover50 .841 / .752 / 14.4 / 42.1, 28/33 kept.
  - nmf_cover50 .821 / .707 / 13.5 / 42.5, 30/33 kept (`support_cmp_20261113/extra_new.json`).
- **Finding:** "Samplers: ER4 best". cover50 is no better than ER0 (2026-11-13 note, 11-16 section). hand19_rep4's ROI 7 spread of .122 vs .176-.178 for NMF ER4 shows that the flash comes from the footprints, not the sampler. On V1 440 the order reverses (previous entry).
- **Rerun:** tiny_pipe with the env vars logged in submissions.txt (2026-11-13 12:43 and 13:31).

### hand_s2, hand_s3, nmf_s2, nmf_s3 (2026-11-13), hand_rep4_s3 (2026-11-16): How large is the seed spread? (Matching past-only seeds are kept.)
- **Method:** Same A and A2 as before, new stage B only. hand runs use ER0 with rc_k19's A2; nmf runs use ER4 with dend_merged_rep4's A2. hand_rep4_s3 uses hand ROIs, ER4 and rc_k19's A2.
- **Result:**
  - hand_s2 .857 / .761 / 14.0 / 46.3 and hand_s3 .840 / .721 / 13.2 / 45.6, vs rc_k19 .839 / 13.0.
  - nmf_s2 .948 / .832 / 12.3 / 53.5 and nmf_s3 .870 / .818 / 13.3 / 47.6, vs dend_merged_rep4 .878 / 12.2 (rerun .896 / 13.0).
  - hand_rep4_s3 .897 / .825 / 10.3 / 66.0, 30/33 kept, ROI 7 spread .114, vs hand19_rep4 .897 / 10.4.
- **Finding:** With hand masks, past-only is worse (bg 18.7-21.7 vs 13.0-14.0). With NMF, past-only has consistently lower bg (9.7-11.1 vs 12.2-13.3). Hand past-only with ER4 scored bg 19.0 / 18.9 / 19.3 vs 10.4 / 10.9 / 10.3, so the sampler is not the cause (11-16 note).
- **Rerun:** tiny_pipe with the env vars in submissions.txt (2026-11-13 13:07; 2026-11-16 13:05).

### nmf_regions_rep4 (2026-11-13): Do region cell terms (core / edge / ring per footprint) remove the footprint-wide "flash"?
- **Method:** `jobs/regions_20261113/build_regions.py` splits the 9 merged footprints into 27 regions:
  - core: NMF weight ≥ 0.5 × peak.
  - edge: the rest of the footprint.
  - ring: 3-12 px outside, excluding all footprints dilated by 3 px. The ring term makes the denoised ring follow raw.
  - Regions under 15 px are dropped. Trained with ER4 and dend_merged_rep4's A2.
- **Result:** .900 / .793 / 11.1 / 59.6, 30/33 kept, ROI 7 ring spread .174 (raw .095; hand ~.11-.12; NMF merged ~.18).
- **Finding:** The flash is NOT fixed by regions (".174 vs .18", 11-16 note). The co-firing footprints (nmf_cofire_rep4, spread .148) superseded this approach.
- **Rerun:** `build_regions.sbatch`, then tiny_pipe with VD_MASK=fp pointing at `ablate_20261101/footprints_dend_merged_regions`.

### hand/nmf_tsal2, hand/nmf_long9, hand/nmf_k8win (2026-11-13): Professor-feedback recipe checks
- **Method:** Each check is one change vs ER4 (A2 from rc_k19 for hand, from dend_merged_rep4 for NMF):
  - tsal2: `--saliency_time 2`, i.e. saliency = max_j 0.5^|j|·sal(t+j).
  - long9: stage B run to epoch 9 (VD_BSTOP=9), scored at epochs 2 / 5 / 9.
  - k8win: intended as a 17-frame window with its own stage A (`gen_plan_20261113.tsv`).

| run | amp / p25 / bg / d' | kept, ROI7 spread |
|---|---|---|
| hand_tsal2 | .923 / .850 / 9.7 / 68.2 | 30/33, .109 |
| nmf_tsal2 | .899 / .808 / 11.5 / 53.5 | 31/33, .191 |
| hand_long9 ep2 / ep5 / ep9 | .923 / .876 / .866 amp; bg 10.9 / 11.0 / 12.4 | - |
| nmf_long9 ep2 / ep5 / ep9 | .900 / .869 / .853 amp; bg 11.3 / 18.5 / 22.2 | - |
| hand_k8win | .911 / .815 / 10.9 / 57.7 | 29/33, .121 |
| nmf_k8win | .905 / .871 / 10.3 / 64.5 | 30/33, .188 |

- **Finding:** tsal2 is within run spread with slightly lower bg. long9 gets worse with more epochs, so stage B keeps stopping at ep2.
  - The 2026-11-13 note concludes "17-frame window: no height gain", but the k8win logs show k=4 / T=9, stage A `sf_run12_smallT_tiny_A_20261030`, and an A2 dir literally named `support_transformer/results/k8` (hand ROI subset) that nmf_k8win reused.
  - No `sf_run12_tiny_k8_A_20261113` exists. So the 17-frame window was never actually tested.
- **Rerun:** tiny_pipe with the env vars in submissions.txt (2026-11-13 16:48). The `.tsv` columns did not map as intended for k8win: the `k8` value was passed as VD_A2 (A2 = `k8`) and the window stayed at k=4, so the intended VD_K=8 and stage A must be set by hand.

### nmf_iter1_cofire, nmf_iter1_merged (2026-11-16): Are footprints found on DENOISED training movies better?
- **Method:** `jobs/next_20261116/iterate.sbatch` denoises acqs 1-16 with dend_merged_rep4. It then reruns NMF K30 → cell filter → dendrites + merge, and applies the co-firing merge/split (activity judged on raw). Both runs are trained with ER4 and dend_merged_rep4's A2.
- **Result:**
  - iter1_cofire .831 / .716 / 9.8 / 61.1, 29/33 kept, ROI 7 spread .139.
  - iter1_merged .747 / .652 / 28.2 / 19.2, 30/33 kept, spread .208.
  - Comparator nmf_cofire_rep4: .954 / .847 / 9.1 / 76.8, spread .148.
- **Finding:** Not better: the components join neighbouring cells (2-4 hand cells each). The decision was to keep raw-based footprints with the co-firing rule.
- **Rerun:** `iterate.sbatch`, then tiny_pipe (2026-11-16 13:12). Footprints are in `next_20261116/iter1/`.

### flash_cofire_rep5, flash_halo2 / 8 / 32 (2026-11-23): Does a halo price reduce the flash around co-firing footprints?
- **Method:** New `--halo_pen W` (with `--halo_inner 2 --halo_outer 12`) adds an L2 price on the spatial ŷ-HF in a ring 2-12 px outside the footprints. The recipe is otherwise nmf_cofire_rep4 (co-firing footprints, ER4, A2 from dend_merged_rep4). Arms: W = 0 (a repeat), 2, 8 and 32.
- **Result:**
  - rep5 .953 / .865 / 9.5 / 78.0; halo2 .968 / .865 / 6.5 / 108.0; halo8 .949 / .805 / 6.9 / 99.9.
  - halo32: no result. Its log stops in B epoch 0 at 2026-11-23 21:51.
- **Finding:** No recorded flash result. The scoring job (`jobs/flash_20261123/flash_score.py`) never wrote `flash_20261123/flash_run12.json`, and no log for it exists. No note gives a verdict. Halo2/8 have lower one-ruler bg than rep5 / nmf_cofire_rep4 (6.5-6.9 vs 9.1-9.5) at amp .968 / .949 vs .953 / .954; halo8 amp_p25 is .805 vs .865. No halo strength was picked: the best_20261123 runs used HALO=0.
- **Rerun:** tiny_pipe with `VD_BX='--halo_pen W'` (2026-11-23 15:21), then flash_score.sbatch.

Sources: `key_results/experiments/{ablate_20261101/runs/*/oneruler*.json, ablate_20261101/dend_eval_p8.json, bs4_20261104/RESULTS.md, recon_noisemap_20261104/RESULTS.md, fp880more_20261103/summary.json, framesigma_20261111/{report,compare}.json, leak_20261111/{leak,crosshalf}.json, coverage_20261102/sta/residual_sta.json, alldata_20261111/{summary.md,runs/*}, support_cmp_20261113/extra_new.json, next_20261116/extra_final.json}`; `jobs/ablate_20261101/{submit.sh,submissions.txt,tiny_pipe.sbatch*,gen_plan_20261113.tsv}`; `jobs/logs/vd_abl_*`, `vd_all_*`; `memory/STATE.md` (2026-11-01 to 11-04, 11-11); `memory/PLAN.md`; `memory/sessions/2026-11-{01,03,04,11,13,23}_*.md`; `key_results/TRIED_LEDGER.md`.

---


- **v1rates 880 Hz fix variants (2026-10-29):** the `fix_20261029/` and `fix3_20261029/` stage-B movies (noroi, nomask, m12, labw, labspk, bs3, p3fspen, pfs*) were deleted on 2026-12-02; their score files remain in those folders. `fix3_20261029/880Hz_00003_fs_stageB_denoised.tif` is kept: it is the 880 Hz hand-mask comparator used by the dend880 dashboard and `jobs/footprints_20261030/datasets.sh`.

# TRIED LEDGER — everything attempted on this project

Machine-generated 2026-08-20 from all 106 memory files, 22 key_results ledgers, 162 training-run
directories, 277 sbatch hypothesis blocks, every cloned external repo, and every machine-readable
score table. **765 distinct entries**, 660 backed by a measurement. 556 high-stakes verdicts were
then adversarially re-checked against on-disk evidence; **20 came back wrong or unsupported** —
those are listed at the bottom and are the ones to trust least.

Full structured data (with per-entry evidence pointers): `key_results/TRIED_LEDGER.json`.

**READ THIS BEFORE PROPOSING ANY METHOD.** If it is here with ⛔ it has been tried and closed.

| verdict | n | meaning |
|---|---|---|
| ✅ live-or-won | 138 | currently believed to work |
| 🔨 built-not-judged | 38 | exists, never judged by eye |
| ⚠️ confounded-inconclusive | 11 | result exists but >1 variable changed — REDO cleanly |
| 🆕 untried-proposed | 65 | proposed, never run |
| 👁️⛔ visually-rejected | 24 | scored fine, user rejected the look |
| ⛔ closed-negative | 382 | tried, measured, does not work |
| 📦 superseded | 97 | replaced by something later |
| ❓ unknown | 10 | unclear from the record |

## Reconstruction  (94)

### ✅ live-or-won (18)

- **2-3 Hz Butterworth high-pass (flicker fix)** — Zero-phase Butterworth high-pass along time per pixel, replacing de-cardio.
  - → THE FIX. 2 Hz HP = 555x flicker kill at 99.6% spike amplitude kept; 3 Hz = 56,000x at 99.2%. Full engine preprocess_recon.py validated on 4 recon methods: drift down 57x (hp2) / 3000x (hp3), line noise down 15x, spike band (>5 Hz) 93-95% kept.
  - `flicker-decardio-broken.md`
- **60/120 Hz line-noise notch** _(asserted)_ — Notch filter on the ROI trace to remove mains hum identified as the cause of ROI oscillation.
  - → Preserves 99.2% of spikes while removing the oscillation.
  - `memory file line-noise-notch.md; /scratch/vsp7230/Voltage_Denoising/fft_line_noise.py`
- **60/120/180 Hz mains notch** — Zero-phase IIR notch (iirnotch Q=30, filtfilt) along time per pixel, applied in-pipeline before recon.
  - → WORKS. 60 Hz 6.5x -> 0.6x, 120 Hz 4.1x -> 0.6x, spike amplitude retained 99.2% (median 19 ROIs). Necessary because blind-spot denoisers treat a deterministic 60 Hz tone as signal. Origin is upstream: 60 Hz is 2782x background in the RAW pre-recon trace.
  - `line-noise-notch.md, pipeline-correctness-audit.md`
- **adaptive kernel recon (adaptive_yfloor + sy4)** — Gaussian kernel with local density-adaptive bandwidth h = max(c*d_k, hmin), plus EOD flat-field destripe (sy4).
  - → THE PHASE-1 WINNER. acq00050 CNR 3.55 / bg 2.8 / edge_snr 21.9 / banding 0.99 vs splat 0.98/11.2/6.1/1.45. On run12 acq00017 stripe6 0.640 (lab) -> 0.113. All downstream denoising is built on it.
  - `project-arc-and-priorities.md, recon-method-comparison.md, new-runs-roi-gt-assets.md`
- **adaptive_yfloor + sy4 EOD de-stripe reconstruction (run12/14/16)** — The headline reconstruction: adaptive kernel with a y-floor (vrecon registry params k=6, m=40, c=0.5, hmin=0.5, hymin=0.65) followed by the sy4 EOD f…
  - → This is the shipped recon for the whole run12/run11 denoising program: data_run12_yfloor_sessionaligned_reflectpad16. Note recorded: the unaligned data_run12_yfloor frame is offset ~(2,1) px from the session-aligned frame, which would mis-place the ROI masks used by the roi_trace/roi_amp losses and by the scorer.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/recon_yfloor_run12_array.sbatch, batch_adaptive_yfloor065_run12.sbatch, recon_yfloor_run_array.sbatch, recon_raw_runs_t…`
- **adaptive_yfloor recon (+ eodclean sy4 destripe)** — Adaptive-bandwidth scattered-sample interpolation of the raw 440 Hz resonant+EOD scan; the winning Phase-1 reconstruction and the input to every Phas…
  - → Is the 'input' row of every scoreboard: topology 4/4, amp 1.000, ROI-7 quiet-block σ 122.41 (00017) / 129.17 (00005), background median-pixel σ 486.67 (00017) / 540.13 (00005), FP 12.69 per silent cell (165 total over 13 silent ROIs). Under the successive-difference-MAD estimator instead: bg σ 542.5 (00017) / 491.5 (0…
  - `/scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/bandsplit_masked/masked_s1.4_v2ep44_d6f2.5/fp_gate_scores.json; /scratch/vsp7230/Voltage_Denoising/figs/r…`
- **destripe_gaussx / deband_scan** — Estimate the stripe by smoothing ALONG x (sigma 20), remove the slow vertical trend (sigma 8), subtract; deband_scan adds a mild y-smooth (sigma 1.0)…
  - → THE WORKING FIX for the 3p5 period-6 lines: stripe_index@6 1.0 -> 0.02 and the lines are gone in a zoomed crop. Later given mode='mirror' to kill a residual edge stripe (stripe6 0.11 -> 0.045, zero signal loss).
  - `3p5-lines-fix.md, run12-eodfix-timesformer.md`
- **eo-accelerated-2p (shohamlab, private)** — The lab's own acquisition/reconstruction repository, cloned at /scratch/vsp7230/eo-accelerated-2p (HEAD c9789ed, 2026-06-01). Source of splatting.py,…
  - → CLONED AND MINED - this is the reference implementation, not a candidate method. Facts extracted that are still load-bearing: the recon's real 'denoising' is bias_correction (256-bin affine EOD-intensity flatten) plus optional isotropisation and optional kalman_denoise, and default reconstruct() does NOT motion-correc…
  - `/scratch/vsp7230/eo-accelerated-2p (git HEAD c9789ed); memory gt-recon-dependence.md, recon-pipeline.md`
- **EOD flat-field / geometry calibration + validation** — Generate EOD gain maps from raw run means, sweep the flat-field mean, calibrate the EOD geometry, and validate the y-floor both spatially and TEMPORA…
  - → Produced the sy4 flat-field used by the shipped recon and the validation figures under voltage-imaging-recon/figures/means/. Related closed finding: the period-6 x-varying stripe is fixed by destripe_gaussx; an FFT notch was REJECTED (always check a zoom).
  - `/scratch/vsp7230/Voltage_Denoising/jobs/eod_flatfield_raw_run.sbatch, validate_eod_flatfield{,_full,_sy4_full}.sbatch, validate_eod_yfloor.sbatch, validate_yfl…`
- **line-noise notch (60/120 Hz mains)** — Notch the mains hum found in the ROI oscillation.
  - → The ROI oscillation is 60/120 Hz mains hum and the notch preserves 99.2% of spikes.
  - `memory line-noise-notch; fft_line_noise.py`
- **Line-noise notch (60/120 Hz)** — Notch filter for the ROI oscillation identified as 60/120 Hz mains hum.
  - → Preserves 99.2% of spikes while removing the hum — a rare free win. (Distinct from the recon stripe, where FFT notching was rejected.) Also measured: the two-branch model REMOVES 60 Hz on its own (raw 1.1% of band power -> 0.04%).
  - `memory line-noise-notch.md; /scratch/vsp7230/Voltage_Denoising/fft_line_noise.py; jobs/sf_infer_notch.sbatch`
- **motion correction / session alignment of the reconstruction** — Recover the lab's per-frame subpixel Fourier shifts by phase correlation and apply them to the adaptive reconstruction.
  - → Reproduces the lab-aligned splat at median correlation 0.999321 (00017) / 0.999204 (00005). Motion is major for 00005 (median 3.58 px, max 8.97) and modest for 00017 (0.381 / 1.432). Per-frame motion AT the reference events is 0.02-0.04 px (00005) and 0.00-0.02 px (00017), so rigid motion cannot manufacture a spikelet…
  - `archive_superseded/PROJECT_MEMORY.md; experiments/motion_diagnosis/; memory motion-audit-2026-07-26`
- **per-frame reconstruct-then-average vs single mean-cloud** — Whether the smooth reference MIP comes from interpolating one time-averaged sample cloud or from reconstructing each frame's OWN positions and averag…
  - → PER-FRAME AVERAGING is what the lab's own reference scripts do for EVERY method, and a single frozen cloud bakes the scan-row sampling pattern into the mean. BUT the later measured refinement: single-cloud GAUSSIAN at high navg is essentially equivalent at matched frame count (sharp 12.0 vs 11.9, visually identical) a…
  - `recon-reference-deliverable.md, kriging-gui.md`
- **period-6 x-varying stripe fix (destripe_gaussx)** — Remove the 3p5 dataset's period-6 x-varying stripe.
  - → destripe_gaussx works; the FFT-notch alternative was REJECTED (always check a zoom before accepting a frequency-domain fix).
  - `memory 3p5-lines-fix`
- **raw adaptive_yfloor+sy4 reconstruction (baseline input)** — The Phase-1 winner: Gaussian splat with local density-adaptive bandwidth, y-floor + eod_sy4 flat-field, session-aligned; it is the input to every Pha…
  - → Canonical scorer on run12 00017: topology 4/4, ampGain 1.000, ROI-7 sigma 138.4, bg median-pixel sigma 486.7, FP 12.69 per silent cell. On the score_reference_free ruler: bg 551.7, in-cell 836.2. run11 00017 raw: bg 495.3, in-cell 735.3.
  - `key_results/METHOD_REGISTRY.md; key_results/ACTIVE_METHOD_COMPARISON.md; key_results/TWOBRANCH_CONFIG_LEDGER.md`
- **Reconstruction: adaptive kernel (the winner)** — Phase-1 reconstruction comparison of splat / idw / kriging / adaptive / adaptive_sharp on acq00050 (2200 f, 19 ROIs, true CNR) and 3p5 (4400 f).
  - → acq00050: splat CNR 0.98 / bg 11.2 / edge_snr 6.1 / banding 1.45; idw 3.47/2.9/21.1/1.00; kriging 3.89/2.5/19.3/1.02; ADAPTIVE 3.55/2.8/21.9/0.99 (best all-around); adaptive_sharp 3.17/3.4/20.0/1.00. Scattered recon gives 3.5-4x higher CNR, 4-5x cleaner background, banding gone. On 3p5 all methods TIE (edge_snr 6.3-8.…
  - `memory recon-method-comparison.md; meeting/RESULTS_2026-07-10.md; jobs/recon_adaptive_all.sbatch, recon_menu.sbatch`
- **Reconstruction: yfloor + destripe_gaussx (the run12 canonical stage)** — The adaptive_yfloor recon with EOD destriping (sy4), session alignment and reflect-pad 16, which became the canonical run12 training input (data_run1…
  - → Fixes the period-6 x-varying stripe. FFT-notch for it was REJECTED (always check a zoom). Measured later: BANDING IS THE RECON, NOT THE DENOISER — band/pixel ratio 0.049 raw vs 0.040 FINAL, i.e. unchanged; no denoiser tuning removes the horizontal lines. But the FLICKER near ROIs IS the denoiser's: in-cell σ 138.4 raw…
  - `memory banding-is-recon-not-denoiser.md, 3p5-lines-fix.md; jobs/recon_yfloor_run12_array.sbatch, jobs/validate_eod_flatfield_sy4_full.sbatch`
- **session alignment (splataligned_to_session, reflectpad16)** — Registers each acquisition's reconstruction into one session coordinate root with 16 px reflect padding; the canonical pre-denoising data root for ru…
  - → Certification status PASS: all 17 acquisitions present, all 4400 frames, all shifts inside the 16 px pad, max shift 11.08 px, median-of-median splat reproduction correlation 0.99893, min 0.9454, exactly 1 flagged frame (00010 f1936, 1.34e-5 of frames). Sharpness ratio median 1.179 but below 1.0 for 00004/00006/00007/0…
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/motion_diagnosis/run12_sessionaligned_reflectpad16_certification.json`

### 🔨 built-not-judged (2)

- **local ordinary kriging (variogram nugget/sill/range)** — True LOCAL OK with a batched Lagrange system over cached kNN neighbours, exposed in the kriging GUI.
  - → Bar-free like RBF but sharper at ~30% nugget (Laplacian-std 54 vs RBF-gaussian's 26). Identified as 'the regime to hunt' but never promoted to a full-movie recon or scored downstream.
  - `kriging-gui.md`
- **VoltSFR (shohamlab, private)** — The lab's own state-space (Kalman/RTS) motion-correction package for voltage imaging. Present at external/VoltSFR as a git submodule pinned to VoltSF…
  - → RUN - 80 acquisitions motion-corrected into recon_train_adaptive_sharp_mc/ (~39 GB, 2026-07-20) - but with WRONG defaults, and never re-run. INSTITUTIONAL LANDMINE: the older direct wrapper defaulted to dt=1/30, peak radius 2, initial cutoff 0.125, 8 iterations, 16 px max shift, instead of the copied run12 lab setting…
  - `/scratch/vsp7230/Voltage_Denoising/external/VoltSFR; jobs/voltsfr_mc_adaptive_sharp_all.sbatch; recon_train_adaptive_sharp_mc/; key_results/archive_superseded/…`

### ⚠️ confounded-inconclusive (1)

- **VoltSFR splat-alignment transfer to recon (fft_shift)** — Recover shifts by phase-correlating _splatted vs _splatted_aligned, then apply the same shift to the adaptive-yfloor recon.
  - → CONFOUNDED by a circular-Fourier-shift bug: fft_shift is unpadded, so at 00005's 8.97 px max shift opposite-edge content wraps into a 4-9 px border on 13/17 acqs — and ROIs 9/10/11 (the SILENT cells the FP gate is calibrated on) sit 1-4 px from the border. 32.4% of ROI10's trace sigma is wrap. Fix = pad 16 reflect bef…
  - `motion-audit-2026-07-26.md`

### 🆕 untried-proposed (14)

- **EOD y-density linearisation at frame_samples** _(asserted)_ — Undo the arcsine EOD y-dwell at the source (as reso_temporal_fill_fraction already does for x), the principled cure for the period-6 stripe.
  - → Identified as the recon-level fix that would remove the stripe for ALL methods with no post-hoc blur. NOT BUILT.
  - `3p5-lines-fix.md, recon-method-comparison.md`
- **joint low-rank + sparse recon (RPCA inside the recon loop)** _(asserted)_ — ADMM fitting the scattered samples with a nuclear-norm background plus L1 sparse spike term, coupling frames during reconstruction.
  - → Listed as ceiling-raiser #2, medium-high cost, never run. Named risk: the nuclear norm can absorb a weak-cell spike into the low-rank term.
  - `key_results/recon_methods_research_2026-07-08.md`
- **Motion-correction packages surveyed but never installed** — NoRMCorre, suite2p, Flow-Registration, VoxelMorph - the standard registration engines named by the 2026-06-02 deep-research survey.
  - → SURVEYED, NEVER INSTALLED, AND NOW LARGELY MOOT. The survey confirmed the register-then-denoise ordering (VolPy/CaImAn) which validates the existing pipeline order, and recommended NoRMCorre (rigid, max_shifts=5px, high-pass spatial pre-filter gSig_filt=(3,3)) as the voltage standard. But direct measurement closed the…
  - `memory methods-survey.md; memory motion-correction-noop.md`
- **multi-frame lattice-fusion recon** _(asserted)_ — Fuse W~5-9 frames' complementary EOD sample clouds into one dense static-structure image S, then add each frame's sparse residual r_t; the spike live…
  - → The #1 recommendation of the 38-agent recon-methods research (the ONLY untapped information is CROSS-FRAME: the EOD lattice rotates phase each frame and per-frame recon throws that away). NEVER BUILT.
  - → BUILT 2026-10-25 (key_results/experiments/lattice_20261025/RESULTS.md): sample-level B_t (8 neighbour frames pooled, t excluded) + G_s(residual recon): amp .98 @ bg 247 (s=2), d' 2.8 vs raw 1.3; a per-frame-recon control (8-frame recon mean + G_s residual) ties/beats it (bg 229, d' 3.0, FP 1.46 vs 1.77). Sample-level fusion adds no measurable info; 15-20x noisier than learned denoisers.
  - `recon-deconv-and-menu.md`
- **multi-frame lattice-fusion reconstruction (structure + sparse spike residual)** _(asserted)_ — Fuse the complementary EOD sample positions of a W-frame window into one dense cloud for a low-noise static structure image, then estimate each frame…
  - → Ranked the #1 ceiling-raiser in the 2026-07-08 recon research report because it adds real photons rather than a smoothness prior; never implemented. Downgraded for 3p5 where sampling is locked frame-to-frame so there is no complementary coverage to fuse.
  - `key_results/recon_methods_research_2026-07-08.md; memory recon-method-comparison`
- **natural-neighbor (Sibson) interpolation** — Voronoi/Sibson natural-neighbour scattered interpolation; proven for kHz resonant 2P (Liu 2023).
  - → NEVER RUN — the `naturalneighbor` package will not build in torch121 (C++ build failure), twice. Still nominally open.
  - `methods-survey.md, recon-image-quality.md, recon-blindspot-sweep.md`
- **non-stationary / anisotropic adaptive kriging** _(asserted)_ — Per-neighbourhood variogram length-scale and anisotropy instead of one global eps.
  - → Classified a smarter frontier slide bounded by the same ceiling; low-medium cost; not run.
  - `key_results/recon_methods_research_2026-07-08.md`
- **NUFFT / gridding libraries surveyed but never installed** _(asserted)_ — torchkbnufft, FINUFFT, Fessler's NUFFT toolbox, and MATLAB scatteredInterpolant('natural') - candidate replacements for Gaussian splatting as the sca…
  - → SURVEYED, NEVER INSTALLED. Kaiser-Bessel is the field-standard gridding interpolator with ~order-of-magnitude lower error than naive sinc/LS-NUFFT, and natural-neighbour (Voronoi/Sibson) is proven for kHz resonant 2P (Liu et al., Sci Adv 2023, 256^2 @ 1 kHz). IMPORTANT CAVEAT recorded at the time: MRI gridding is k-sp…
  - `memory methods-survey.md; memory recon-blindspot-sweep.md`
- **PnP/RED variational recon with a 3D denoiser prior** _(asserted)_ — Variational reconstruction with explicit sample fidelity plus an implicit prior from a spatio-temporal denoiser.
  - → Ceiling-raiser #3 only if the prior is temporal; the 2D per-frame DRUNet form was explicitly rejected as a frontier slide that rounds off the 1-frame spike as an outlier. Never run.
  - `key_results/recon_methods_research_2026-07-08.md`
- **recon blind-spot feed sweep (18 kernels) -> gauss sigma0.25 + gaussian impute** — Swept the whole reconstruction kernel menu scored on what a spatial blind-spot denoiser needs: low lag-1 spatial noise correlation and no holes.
  - → Winner gauss sigma0.25 + gaussian-impute: lag-1 corr 0.105 at 0.0% holes, vs the lab's 0.240 / 3.3%. Delaunay-linear 0.312, Clough-Tocher 0.372 (rings, std 330), kaiser 0.171/11.8% holes. The corr-vs-holes tradeoff is fundamental; only sharp-kernel+imputation breaks it. Never retrained on.
  - `memory recon-blindspot-sweep; recon_menu.py; figs/recon_menu_00050.png`
- **Reconstruction blind-spot sweep (18 kernels)** — Swept the entire recon menu scored for what a SPATIAL blind-spot denoiser needs: spatially independent noise (low lag-1 corr of the temporal-differen…
  - → WINNER gauss σ0.25 + gaussian-impute = 0.105 corr / 0.0% holes, beating the lab's production splat (~gauss σ0.75) at 0.240 / 3.3%. NN-impute 0.143/0%. Delaunay-linear 0.312/0.7% (WORSE than lab); CloughTocher cubic 0.372 + ringing (std 330); gauss σ1.5 0.484, and + Richardson-Lucy 0.517 (deconv AMPLIFIES correlation);…
  - `memory recon-blindspot-sweep.md; /scratch/vsp7230/Voltage_Denoising/recon_menu.py; figs/recon_menu_00050.png`
- **SEA-RAFT** — Efficient RAFT successor (princeton-vl), cloned at /scratch/vsp7230/methods/SEA-RAFT on 2026-06-02.
  - → CLONED ONLY - never run. Its only reference in the project is the docstring of denoise/raft_register.py ('METHOD 5: RAFT / SEA-RAFT motion correction'); no sbatch, no log, no output tif, no score anywhere. Given the plain-RAFT negative (sharpness 749 -> 144) and the measured ~0.10 px residual within-acquisition motion…
  - `/scratch/vsp7230/methods/SEA-RAFT (clean git tree, no local files); grep of *.py/*.sbatch returns only denoise/raft_register.py`
- **sharp kernel + light imputation (gauss sigma0.25 + gaussian-impute)** — Winner of the 18-method recon sweep scored specifically for what a spatial blind-spot denoiser needs: low adjacent-pixel noise correlation and zero h…
  - → lag-1 spatial noise corr 0.105 at 0% holes, vs the lab splat's 0.240 / 3.3%. The only kernel that breaks the corr-vs-holes tradeoff. NEVER retrained on — the ~20% imputed pixels are fake, and only a retrain+score settles it.
  - `recon-blindspot-sweep.md`
- **structure-guided (bilateral/guided) scattered interpolation** _(asserted)_ — Modulate interpolation weights by similarity to the high-SNR temporal-mean guide image.
  - → Classified a better frontier point, not a ceiling raise; low implementation cost; risk that the spike-blind guide suppresses spike energy at guide edges. Not run.
  - `key_results/recon_methods_research_2026-07-08.md`

### ⛔ closed-negative (42)

- **anti-stripe KT (stripe-penalty lambda sweep + coherent penalty)** — KT trained with an added FFT vertical-frequency stripe-band penalty; lambda 0.25 / 0.5 / 1.0 plus a 'coherent' penalty variant.
  - → THREAD DEAD. lambda=1.0 kills the stripe (5.71 -> 2.31) but over-smooths (sharp 22.85 -> 1.28) and spike-SNR DROPS BELOW vanilla KT (1.52 vs 1.84). The best coherent variant still fails: full-mean stripe 2.58 > tps 1.97, spike-SNR 1.74. Fundamental trade, not tuning.
  - `neural-interp-2026-06-25.md`
- **anti-stripe KT (stripe-penalty training, lambda sweep + coherent penalty)** — KT trained with an added FFT stripe-band penalty (lambda 0.25 / 0.5 / 1.0 and a coherent variant) to remove the scanline stripe.
  - → Stripe 5.71 -> 2.31 (lambda 1.0) but mean-image sharpness collapses to 1.28 vs tps 12.2, and spike-SNR 1.52 < vanilla KT 1.84. Best coherent variant: full-mean stripe 2.58, sharp 1.5, spike-SNR 1.74. No lambda clears the spike gate - the destripe penalty always over-smooths.
  - `memory neural-interp-2026-06-25`
- **Clough-Tocher cubic / cubic / lanczos recon kernels** — Sharp negative-lobe interpolation/resampling kernels applied as recon kernels.
  - → DESTROY spikes: spk-SNR ~1.2, detect 7-21%, despite ~1.9x noise reduction; ringing injects noise into the ROI trace. Clough-Tocher also overshoots (std 330) and has lag-1 noise corr 0.372 (worse than lab).
  - `session-state.md, recon-blindspot-sweep.md, gt-recon-dependence.md`
- **cosmetic upsampling vs real 3x super-resolution** _(asserted)_ — Two arms on 00050: (a) COSMETIC -- 3x Lanczos upscale of the current best denoised result, with native 1x and nearest-3x references so the true block…
  - → Ran and rendered four comparison mp4s. This is the demonstration that resolution has to come from the sample cloud, not from interpolation of the output.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/upsample_test.sbatch`
- **de-cardio / de-flicker filter** _(asserted)_ — Attempt to remove low-frequency flicker attributed to cardiac motion.
  - → Near no-op — flicker is broadband below 0.8 Hz, not cardiac-periodic. A ~2 Hz high-pass is the working fix.
  - `memory file flicker-decardio-broken.md; /scratch/vsp7230/Voltage_Denoising/deflicker.py`
- **De-cardio / de-flicker filtering** — Attempt to remove the slow flicker and cardiac component from the traces.
  - → BROKEN: the flicker is broadband below 0.8 Hz and the de-cardio step is a near no-op. The working fix is a ~2 Hz high-pass. Separately, the 6.4 s drift visible in the movies is an ACQUISITION artifact, not ours — a 1.5σ step appears identically in raw (1.49), blind (1.55) and band-split (1.54); removable by regressing…
  - `memory flicker-decardio-broken.md; /scratch/vsp7230/Voltage_Denoising/deflicker.py, flicker_diag.py; key_results/METHODS_TRIED.md Slide 11`
- **de-cardio / flicker removal** — Remove the slow global flicker attributed to cardiac motion.
  - → Flicker is broadband below 0.8 Hz; the de-cardio step is a near no-op and a high-pass at ~2 Hz is the actual fix.
  - `memory flicker-decardio-broken`
- **de-cardio common-mode regression (0.8-8 Hz)** — Regress out the band-limited (0.8-8 Hz) common-mode from every pixel, intended to kill the visible low-frequency flicker.
  - → NEAR NO-OP AND MARGINALLY HARMFUL. Drift band reduction 1.02x, its own 0.8-2 Hz target band only 1.16x; visible flicker-band ROI std went UP 2.34 -> 2.52. Root cause: the flicker peaks at 0.43-0.64 Hz, BELOW the regression band, and is only ~62% common-mode. It also INJECTS spurious 88.5 Hz (11x) and 139 Hz (17x) peak…
  - `flicker-decardio-broken.md, pipeline-correctness-audit.md`
- **EOD-phase harmonic subtraction (phase stabilization)** — Cross-fitted subtraction of EOD-phase-locked harmonics (h1, h2, h4) from the reconstruction to remove scan-phase artefacts.
  - → NEAR NO-OP on jitter. ROI-7 crop jitter: input 773.16, h1 772.39, h2 773.56, h4 776.06 (vs TimeSformer 15.14). Phase-locked high-pass energy fraction is only 0.0143 / 0.0163 / 0.0184 for h1/h2/h4. Event retention 100.9% / 100.9% / 100.5% — it preserves events but removes almost no noise. Phase increment 0.283 cycles/f…
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/phase_stabilization/run12_00017_phase_stabilization.json`
- **eod_intensity_correction (bias_correction)** — The lab's 256-bin affine EOD-position-binned intensity flattening, hypothesised as the cause of the period-6 stripe.
  - → REFUTED. Applying it left stripe_index UNCHANGED (splat 1.059 -> 1.063, idw 0.852 -> 0.881, corr 0.995). The stripe is positional (arcsine EOD y-dwell, 730 vs 450 samples/row = 1.6x density modulation), not a per-spot gain problem.
  - `3p5-lines-fix.md`
- **FFT notch for the period-6 stripe** _(asserted)_ — Frequency-domain notch to remove the x-varying period-6 line artefact in 3p5 data.
  - → REJECTED on visual zoom inspection; the working fix is destripe_gaussx applied at reconstruction.
  - `memory file 3p5-lines-fix.md`
- **FFT-notch / NUFFT / row-subtraction destriping at recon** — Frequency-domain removal of the period-6 / 0.1 cyc/px scan stripe.
  - → REJECTED: NUFFT reproduces the stripe (so it is not a density artifact), the 2D FFT notch is ineffective or worse, row-subtraction has no effect, source flat-field changes stripe 5.71 -> 5.80 i.e. nothing. The stripe is genuine sampling-lattice structure in the raw samples; notching eats real signal at the same freque…
  - `memory neural-interp-2026-06-25, 3p5-lines-fix; key_results/recon_methods_research_2026-07-08.md`
- **FFT-notch destriping (notch_destripe / harmonic_notch)** — 2D FFT notch at the stripe frequency (kx~0 line) to remove the recon's horizontal lines.
  - → REJECTED. stripe_index fell to ~0.1 but the lines were STILL PLAINLY VISIBLE on a zoomed crop (the stripe varies across x so its energy is not on the kx~0 line). Standing lesson: stripe_index is a poor visual proxy; always look at a zoomed crop.
  - `3p5-lines-fix.md, neural-interp-2026-06-25.md`
- **full reconstruction-kernel menu** — Mean-image sweep of the whole interpolation menu -- box, linear, epanechnikov, cubic, lanczos2/3, gauss, kaiser, jinc, plus Delaunay and Clough-Toche…
  - → Established that splatting injects a 0.1 cyc/px stripe while scattered interpolation is stripe-free, and that the winner of the blind-spot sweep is sharp gauss + impute (fancy algorithms all lose). RL/Wiener deblur is NEGATIVE across all 4 recons, with spike-SNR pinned near 3.5.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/recon_menu.sbatch, recon_full_00050.sbatch, recon_interp_full.sbatch, recon_train_interp.sbatch, gt_spikes_vs_kernel.sb…`
- **full-frame global ordinary kriging (pykrige)** — Global OK solve over the whole frame instead of local windows.
  - → Intractable - approximately 90 GB OOM. RBF-local is the validated stand-in. Explicitly listed 'don't revisit'.
  - `key_results/recon_methods_research_2026-07-08.md`
- **Kaiser-Bessel gridding kernel** — The MRI/NUFFT-standard gridding kernel, suggested by the deep-research survey, applied as a splat kernel.
  - → No better than gaussian: lag-1 noise corr 0.171 with 11.8% holes. True k-space NUFFT does not transfer because our sampling is in the SPATIAL domain. torchkbnufft would not pip-install (C++ build fails).
  - `recon-blindspot-sweep.md, methods-survey.md`
- **Kriging Transformer (KT) attention neural process** — Attention neural process over the scattered sample cloud with masked-sample NLL self-supervision (425k params).
  - → Held-out RMSE 113.96 (+17.4% vs k-mean) but reproduces the 0.1 cyc/px scanline stripe (stripe index 5.71) and spike-SNR only 1.84 vs clean-recon 3.5. Flat-field made no difference (5.71 -> 5.80).
  - `memory neural-interp-2026-06-25`
- **Kriging Transformer (KT) neural interpolation** — Attention neural process: per-frame sample cloud as context, Fourier pos features, masked-sample NLL self-supervised objective, 425k params.
  - → Held-out RMSE +17.4% vs k-mean, but mean image STRIPES (stripe 5.7) and spike-SNR only 1.84 vs clean recons' ~3.5. Reproduces the scanline stripe because it queries a fixed grid from a scanline-structured cloud.
  - `neural-interp-2026-06-25.md`
- **lab rigid motion correction (rigid_align_series)** — The lab's within-acquisition integer-pixel phase-correlation rigid alignment (_splatted -> _splatted_aligned).
  - → A NO-OP in the delivered old-FOV data: _splatted_aligned is BIT-IDENTICAL to _splatted (mean|diff| 0.0000, zero shift) on 5 acqs tested. Within-acq residual motion is ~0.10 px AC-RMS. SCOPE WARNING: in data/raw_runs/run12 the two stages are NOT equal (max|diff| 12517-28254).
  - `motion-correction-noop.md`
- **Motion correction / RAFT registration** — Registration audit plus RAFT optical-flow registration before denoising.
  - → The lab's _splatted_aligned is BIT-IDENTICAL to _splatted — motion correction is a no-op at that stage; only _aligned_to_session actually registers. RAFT registration scored NEGATIVE. Rigid motion CANNOT fake a spikelet (0.16σ), which closes the 'is it motion?' objection to the reference events.
  - `memory motion-correction-noop.md, motion-audit-2026-07-26.md; /scratch/vsp7230/Voltage_Denoising/denoise/raft_register.py; jobs/raft_register_00050.sbatch; key…`
- **motion-correction stage A/B (splatted_aligned vs aligned_to_session)** — Train the same factorized TimeSformer recipe on the aligned_to_session stage (session-level registration) instead of the lab's _splatted_aligned, as …
  - → The lab's _splatted_aligned is BIT-IDENTICAL to _splatted, i.e. the lab motion correction is a no-op; only _aligned_to_session actually registers. Rigid motion CANNOT fake a spikelet (0.16 sigma). Caveat on the spread job: only 00050 was held out, so 00004/00019/00069/00075 show training-fit behaviour, not a held-out …
  - `/scratch/vsp7230/Voltage_Denoising/jobs/sf_v3fact_a2s.sbatch, jobs/sf_a2s_otheracq.sbatch; memory motion-correction-noop, motion-audit-2026-07-26`
- **nearest / Voronoi k=1 recon** — Two different things sharing the name: splat-to-nearest-grid-cell, and Voronoi k=1 nearest-neighbour interpolation.
  - → Splat-nearest stripes 474x; Voronoi NN is stripe-free. Nearest keeps most raw amplitude (105-114%) but grain sinks SNR to 4.40 (ROI5) / 3.23 (all-ROI); 53% holes in the blind-spot sweep and 17% spike keep after holes.
  - `recon-image-quality.md, recon-blindspot-sweep.md, recon-deconv-and-menu.md`
- **Neural interpolation for reconstruction** _(asserted)_ — Learned neural interpolation of the scattered EOD samples as a replacement for the lab's splat/scatter pipeline.
  - → CLOSED, NEGATIVE: neural interpolation does not beat the lab pipeline.
  - `memory neural-interp-2026-06-25.md; jobs/recon_train_interp.sbatch, jobs/recon_interp_full.sbatch`
- **notch + de-cardio cleaned reconstruction** — Apply a 60/120/180 Hz line-noise NOTCH to channel 0 BEFORE reconstruction and remove 0.8-8 Hz cardiorespiratory common mode after it, then both train…
  - → The ROI oscillation IS 60/120 Hz mains hum and the notch preserves 99.2% of spikes. But the de-cardio half is a near no-op -- flicker is broadband below 0.8 Hz and a ~2 Hz high-pass is the actual fix. TimeSformer trained on clean recons reached 10.55x noise reduction at only 12.4% spike keep.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/recon_clean.sbatch, recon_clean_all.sbatch, recon_interp_notch.sbatch, sf_infer_notch.sbatch, sf_infer_clean.sbatch, sf…`
- **NUFFT / finufft density-compensated gridding** — Non-uniform FFT gridding, tried as a stripe fix (is the stripe a density artifact?).
  - → Reproduces the stripe exactly -> the stripe is NOT a density artifact. Also rejected at the recon-menu level as 'eats real signal'.
  - `neural-interp-2026-06-25.md, recon-deconv-and-menu.md`
- **pykrige global ordinary kriging** — True global OK with an auto-fitted variogram, as a parity check against scipy RBF.
  - → Cannot run on a full frame (108k samples -> ~90 GB dense solve). On a dense patch, a single 440 Hz frame is noise-dominated so the auto-variogram finds ~zero autocorrelation and collapses to the global mean (flat gray). Conclusion: scipy RBF is legitimate kriging-family; no reason to switch.
  - `session-state.md`
- **RAFT (princeton-vl) de-jitter** — Pretrained optical-flow network cloned at /scratch/vsp7230/methods/RAFT (weights downloaded, models.zip 82 MB, HEAD 2888e15); wrapper denoise/raft_re…
  - → RUN, NEGATIVE. Zero-shot on splatted 00050 (2200 frames, 20 iters): per-frame shift magnitude median 1.453 px, max 26.889 px. Jitter (flicker) 92.78 -> 70.76, BUT mean-image sharpness (var of Laplacian) collapsed 749.20 -> 144.37 = warp noise blurring the anatomy. Lab _splatted_aligned scored identically to raw input …
  - `/scratch/vsp7230/Voltage_Denoising/jobs/logs/vd_raft_00050.10106908.out; denoise/raft_register.py; results/raft/raft_global_00050.tif`
- **RAFT optical-flow de-jitter** — Register the PRE-aligned recon (_splatted) frame-to-temporal-mean with pretrained RAFT (raft-sintel) and warp sub-pixel, then compare residual jitter…
  - → NEGATIVE. 00050 has essentially no bulk motion (_splatted_aligned is bit-identical to _splatted; flicker 92.8 / sharpness 749 identical). Zero-shot RAFT cut flicker 92.8 -> 70.8 but BLURRED the mean (sharpness 749 -> 144) = warp noise.
  - `five-method-denoiser-push.md · /scratch/vsp7230/Voltage_Denoising/jobs/raft_register_00050.sbatch; memory five-method-denoiser-push`
- **RAFT optical-flow de-jitter (register-then-denoise)** — Zero-shot RAFT registration of the splatted movie before denoising.
  - → NEGATIVE: acq00050 has essentially no bulk motion (splatted_aligned == splatted on flicker 92.8 / sharpness 749), and RAFT cut flicker 92.8 -> 70.8 while blurring the mean image 749 -> 144, i.e. warp noise.
  - `memory five-method-denoiser-push; figs/gif_raft_compare_00050.gif`
- **Recon deblur / deconvolution (RL, Wiener, unsharp)** — Post-reconstruction deblurring with Richardson-Lucy (fitted PSF σ1.30), Wiener and unsharp masking, across all four recon methods.
  - → NEGATIVE across all four recons on both axes: spike-SNR pinned at ~3.5, and on the visual axis every deblur LOWERS CNR because grain re-lights faster than cells sharpen. Use epsilon ~1.0 or idw for a sharper image instead. Do not deconvolve.
  - `memory recon-deconv-and-menu.md, recon-method-comparison.md; /scratch/vsp7230/Voltage_Denoising/deblur.py; jobs/deblur_panels.sbatch`
- **recon kernel WIDTH sweep (13 kernels)** — nearest + gauss sigma{0.25,0.5,0.75,1.0,1.5} + kaiser/tri x3 widths + box, all scored on the spike-vs-SNR frontier.
  - → Kernel SHAPE is irrelevant — at matched width gauss ~ kaiser ~ tri ~ box collapse to the same frontier point. WIDTH buys almost nothing: widest smooth kernel gives 1.16x noise reduction at 84% keep / 71% detect. THE RECON KERNEL IS A DEAD END FOR NOISE REDUCTION.
  - `session-state.md`
- **recon spatial edge-SNR table (INR, DeepKriging, ConvCNP, ktas, ST-KT, KT)** — Learned / neural interpolation reconstructions scored on CNR, cell SNR, bg SNR and FWHM against the lab pipeline.
  - → DeepKriging CNR 2.153 but cellSNR 0.547 and FWHM 10.15 (blurred); INR CNR 0.228, cellSNR 1.878, FWHM 7.45; ConvCNP CNR 0.040, cellSNR 0.128, FWHM 1.477; LAB kriging CNR 0.081, FWHM 1.965; LAB idw CNR 0.051, cellSNR 0.0067, bgSNR 0.0, FWHM 1.439; LAB nearest and RBF-tps cellSNR 0.0. No neural interpolator beats the lab…
  - `/scratch/vsp7230/Voltage_Denoising/figs/recon_spatial_table_00050.json`
- **recon x denoiser matrix (kriging / idw / nearest)** ⚠️**VERIFIER-FLAGGED** — Train and/or infer the TimeSformer and the lab ViT on each of three full-movie reconstruction kernels so the recon-model matrix is filled: sf_recon_t…
  - → Training-recon std ~97.3 is right (the sd5963 ViT norm.npz is mean 73.16 / std 97.35, per memory/session-state.md), and kriging 41.7 and idw 82.6 are right (memory/session-state.md:23 records recon_00050_krige-gauss... mean 75.9 / std 41.7 and recon_00050_idw mean 75.9 / std 82.6). But 'nearest 43.9 with mean 13.2' is…
  - `/scratch/vsp7230/Voltage_Denoising/jobs/sf_recon_train.sbatch, sf_recon_train_ddp.sbatch, sf_recon_sweep.sbatch, vit_recon_sweep.sbatch, vit_recon_train_ddp.sb…`
- **Richardson-Lucy / Wiener deblur post-reconstruction** — Per-frame 2D spatial deconvolution of the reconstructed image with a fitted Gaussian PSF.
  - → NEGATIVE across all 4 recons: spike-SNR pinned ~3.5 for every variant (kriging 3.51, all RL/Wiener 3.44-3.49). Correctly-fitted PSF sigma*=0.90px gives only +2% ceiling; naive sigma 2.0 creates blob artifacts. Also raises spatial noise correlation (0.484 -> 0.517).
  - `memory recon-deconv-and-menu, recon-blindspot-sweep; rl_deconv.py`
- **Richardson-Lucy deconvolution post-recon** — Per-frame 2D RL deconvolution of kriging/splat/idw with a fitted Gaussian PSF (sigma* 0.90 then 1.30 px).
  - → DEFINITIVELY NEGATIVE across all 3 smooth recons. spk-SNR pinned ~3.5 (kriging 3.51 -> RL 3.44-3.49); all-ROI detect CRASHES 78-89% -> 55.6-67%. Big-PSF RL (sigma 2.0) invents low-freq blob artifacts. It amplifies signal and noise together.
  - `recon-deconv-and-menu.md, recon-method-comparison.md, session-2026-07-07-recon-spike.md`
- **RL / Wiener deblur of the reconstruction** _(asserted)_ — Richardson-Lucy and Wiener deconvolution applied post-reconstruction to sharpen cells.
  - → Negative across all four reconstructions; spike SNR stayed pinned at ~3.5.
  - `memory file recon-deconv-and-menu.md; /scratch/vsp7230/Voltage_Denoising/deblur.py`
- **row-subtraction destripe / wavelet-FFT / median-x destripe / source flat-field** — Four alternative destripe operators tried against gauss-x.
  - → All underperform; gauss-x won on the zoomed crop. Source flat-field also had no effect (KT stripe 5.71 raw -> 5.80 flat-fielded).
  - `3p5-lines-fix.md, neural-interp-2026-06-25.md`
- **SKI-GP / KISS-GP (gpytorch)** _(asserted)_ — Scalable structured-kernel-interpolation Gaussian process as a kriging upgrade.
  - → Over-smooths. Dropped without a full score.
  - `neural-interp-2026-06-25.md`
- **ST-KT / ConvCNP / DeepKriging / INR hash-grid** — Four more learned interpolators: spatio-temporal KT, convolutional conditional neural process, DeepKriging coordinate net, instant-NGP-style implicit…
  - → ALL WORSE than classical. spike-SNR: ConvCNP 2.87, ST-KT 2.58, INR 0.52, DeepKriging 0.23 (classical tps/pipe-kriging 3.51-3.61). Coordinate methods (DK/INR) blur (FWHM 10.2 / 7.5 px) and HALLUCINATE background temporal structure (bgSNR 0.61 / 1.77 vs 0.00 for faithful recons).
  - `neural-interp-2026-06-25.md`
- **ST-KT / ConvCNP / DeepKriging / INR neural interpolators** — Four further learned interpolators: spatio-temporal KT, ConvCNP, coordinate MLP DeepKriging, and hash-grid INR.
  - → ST-KT +16.9% RMSE, stripe 3.9, spike-SNR 2.58; ConvCNP +2.6%, spike-SNR 2.87; DeepKriging -3.6% RMSE, sharp 1.4, spike-SNR 0.23, bgSNR 0.61; INR -3.2%, sharp 2.2, spike-SNR 0.52, bgSNR 1.77. Coordinate methods hallucinate background structure (bgSNR is a hallucination index).
  - `memory neural-interp-2026-06-25`
- **thin-plate-spline (tps) / local-OK mean-cloud interpolation** — Classical RBF-tps and local ordinary kriging on the scattered cloud, evaluated as the clean+sharp recon candidate.
  - → Stripe-free (1.4-1.97 vs splat 3.5), sharpness local-OK 47.6 / tps 40.2, spike-SNR 3.51 - merely TIES the lab pipeline (idw 3.74, krig-notch 3.61, nearest 3.55, kriging 3.54). No recon built beat the lab pipeline.
  - `memory neural-interp-2026-06-25, recon-image-quality`
- **Wiener deconvolution post-recon** — Wiener deblur applied to splat/kriging/idw recons.
  - → Negative — does not even raise the amplitude ceiling (98.5%); idw+Wiener ROI5 4.66 vs idw 4.62 is within noise and reverses on the population (3.20 < 3.37).
  - `recon-deconv-and-menu.md`

### 📦 superseded (16)

- **adaptive_sharp** — Adaptive kernel with the smallest bandwidth floor (hmin 0.3), i.e. the sharpest adaptive variant.
  - → Sharpest-looking but grainiest: sigma 11.8 (highest of all methods, ties splat 11.76); its low ROI5 spike-SNR is grain, not a bug (amplitude 39.2 is mid-pack). Its edge-SNR 'trophy' only survives under the grain-rewarding raw-Laplacian metric.
  - `recon-method-comparison.md`
- **adaptive_sharp reconstruction** — Adaptive-bandwidth splat with the smallest bandwidth (hmin 0.3), i.e. the sharp end of the frontier.
  - → acq00050 CNR 3.17 / bg 3.4 / edge_snr 20.0. Its low ROI5 spike-SNR is grain not a bug: amplitude 39.2 is mid-pack while sigma 11.8 is the highest of all methods. Wins edge-SNR only under the grain-rewarding raw-Laplacian/bg-noise variant.
  - `memory recon-method-comparison`
- **IDW (k12 p2)** — Inverse-distance-weighted scattered interpolation.
  - → Stripe-free, sharper than kriging: CNR 3.47 / bg 2.9 / edge_snr 21.1; keeps 93% of spike amplitude (best all-around across 19 ROIs); fitted effective blur 0.60 px vs kriging 1.30.
  - `recon-method-comparison.md, recon-deconv-and-menu.md`
- **idw scattered reconstruction** — Inverse-distance-weighted kNN interpolation of the per-frame scattered sample cloud.
  - → acq00050: CNR 3.47 / bg 2.9 / edge_snr 21.1 / banding 1.00. Best spike-SNR of the deconvolution comparison (3.65, +12.9% ceiling, detect 81%) - 'better recon = a sharper kernel, not deconvolving a blurry one'. On 3p5 it ties every other method.
  - `memory recon-method-comparison, recon-deconv-and-menu`
- **kriging (RBF gaussian eps1.78 nug1 k24)** — Scattered-data RBF interpolation (scipy RBFInterpolator, local k=24) queried on the output grid; the pipeline's 'kriging'.
  - → Stripe-free but the BLURRIEST interpolant (mean-image lapVar 0.53 vs tps 3.75). CNR 3.89 / bg 2.5 / edge_snr 19.3. Best on strong isolated ROI5 (spk-SNR 4.97) but keeps only 82% of spike amplitude across all 19 ROIs.
  - `recon-method-comparison.md, recon-deconv-and-menu.md, recon-image-quality.md`
- **kriging / RBF reconstruction sweeps** — Local ordinary kriging (scipy RBF) sweeps on 00050: an array over the NUGGET (0 = exact interpolation through heavy denoising), a length-scale (epsil…
  - → Kriging with gaussian eps 1.78, nugget 1, kNN 24 became the branch CV optimum and the drop-in kriging stack for the recon x model matrix. Later closure: the default kernel must be RBF GAUSSIAN -- thin_plate_spline was the real cause of the 'blocky' look. Superseded as the headline by the adaptive recon.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/recon_kriging.sbatch, kriging_mean_sweep.sbatch, tps_recon.sbatch, recon_sweep_more.sbatch; memory kriging-gui`
- **lab splat-only reconstruction** — Nearest/splat rasterisation of scattered samples, the lab's original reconstruction.
  - → Injects a periodic stripe: stripe metric 14.21 (OLD_FOV3 8X), 12.31 (FOV2), 10.04 (FOV4), 11.10 (FOV1) versus ~1.1–1.5 for every scattered-interpolation config on the same FOV. Highest 'sharp' score (15.4–225.9) is the stripe, not resolution.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/recon_param_sweep/metrics.csv`
- **PyKrige 1.7.3** _(asserted)_ — External Gaussian-process/kriging library installed into torch121, used to validate the in-house kriging reconstruction backend (kriging_pykrige_pari…
  - → INSTALLED AND USED for parity checking in Phase 1. Relevant standing fact from that work: the GUI's default kernel must be RBF gaussian - thin_plate_spline was the real cause of the 'blocky' output that was originally blamed on the algorithm. Phase 1 itself is CLOSED (adaptive_yfloor + sy4 won and is the input to ever…
  - `/scratch/vsp7230/miniconda3/envs/torch121/lib/python3.11/site-packages/pykrige-1.7.3.dist-info; /scratch/vsp7230/Voltage_Denoising/kriging_pykrige_parity.py; m…`
- **RBF / ordinary-kriging recon menu (tps, gauss, mq, linear, ok_gauss, ok_exp, ok…** — Seven scattered-interpolation kernels swept over five FOVs as candidate reconstructions.
  - → All remove the splat stripe (stripe 1.09–4.91 vs splat's 5.8–14.2). rbf_gauss is the smoothest (sharp 3.8–23.0, hf_frac 1.6e-5–3.1e-4); rbf_tps the sharpest (12.97–70.57) but has the highest hf_frac. No kernel wins on spike SNR — see recon_snr_table.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/recon_param_sweep/metrics.csv`
- **RBF-gaussian kriging reconstruction** — Local ordinary-kriging / RBF-gaussian interpolation of the scattered cloud (eps 1.78, nugget 1).
  - → acq00050 CNR 3.89 / bg 2.5 / edge_snr 19.3 - wins CNR only by being softest; on 3p5 it is the blurriest (edge_snr 6.3 vs 8.2-8.6) and was dropped. Mean-image sharpness krige_g 0.55, the blurriest of all scattered methods.
  - `memory recon-method-comparison, recon-image-quality`
- **sf_v3a_fact_{kriging,kriging_clean,idw,nearest} (recon x model sweep)** — The same factorized TimeSformer trained separately on each reconstruction stage — kriging, kriging on the notch/de-cardio 'clean' recons, IDW, and ne…
  - → Established the recon x model matrix. The recon-side conclusion is independent and settled: scattered interpolation (idw/kriging/adaptive) beats splatting decisively on acq00050 (CNR 3.5-4x higher, bg 4-5x cleaner, banding gone) but all methods TIE on 3p5, because acq00050's stripe is splat's own injected kernel artif…
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_v3a_fact_{kriging,kriging_clean,idw,nearest}/; jobs/sf_recon_sweep.sbatch, jobs/vit_recon_tra…`
- **splat (lab Gaussian gridding)** — The lab's production reconstruction: scatter resonant+EOD samples onto an upsampled grid via np.bincount + gaussian_filter(sigma 0.25px, upsample 3),…
  - → Baseline. acq00050 true CNR 0.98 / bg 11.2 / edge_snr 6.1 / banding 1.45. Injects a 0.1 cyc/px horizontal stripe (STRIPE index 474-580x vs interpolators' 1.4-1.6x).
  - `recon-method-comparison.md, recon-image-quality.md, recon-pipeline.md`
- **splat-to-grid reconstruction (lab production, ~gauss sigma0.75)** — Bin scattered samples onto the grid then apply a kernel; the lab's production reconstruction.
  - → acq00050 with true CNR: CNR 0.98, bg 11.2, edge_snr 6.1, banding 1.45 - grainy AND striped, decisively beaten by scattered interpolation (CNR 3.5-4x higher, bg 4-5x cleaner). Injects a 0.1 cyc/px horizontal stripe (STRIPE index: linear 580x, nearest-splat 474x, gauss0.75 69x vs kriging 1.5x / idw 1.4x). Lag-1 spatial …
  - `memory recon-method-comparison, recon-image-quality, recon-blindspot-sweep`
- **thin-plate-spline (tps) recon** — Scale-free RBF (thin_plate_spline) scattered interpolation on the sample cloud.
  - → Sharpest clean candidate on the MEAN cloud (sharp 3.40-40.2, stripe 1.4) and was shipped once as recon_00050_krige-tps. Honest re-score: spike-SNR 3.51 only TIES the lab pipeline (idw 3.74, krig-notch 3.61). In the GUI as the default kernel it was the true cause of 'blocky' (single-cloud TPS lapStd 13.0/47.7 vs gaussi…
  - `neural-interp-2026-06-25.md, kriging-gui.md, recon-image-quality.md`
- **TV / compressed-sensing recon (recon_tv)** _(unclear)_ — Total-variation regularised reconstruction from scattered samples (the professor's idea), coded into recon_methods.py.
  - → Coded but never benchmarked, then DELETED from the voltage-imaging-recon repo in the 2026-07-13 presentation-scoping pass (the TV metric panel was kept). Reasoned to be a spike-killer by the same logic as low-rank.
  - `voltage-imaging-recon-handoff.md, recon-blindspot-sweep.md`
- **VoltSFR motion-correction sweep on adaptive_sharp** — Sweep the VoltSFR motion-correction parameters on 00050 -- regularisation q (1000 / 10000 / 100000), dt fixed at 1/440 s, 4 iterations, crop 128x256 …
  - → Produced recon_train_adaptive_sharp_mc and _mc_dt440_med5 stages and TimeSformer runs on both. Context that limits the value: 00050 has essentially no bulk motion, the lab's own alignment is a no-op, and rigid motion cannot fake a spikelet (0.16 sigma).
  - `/scratch/vsp7230/Voltage_Denoising/jobs/voltsfr_mc_adaptive_sharp_00050_sweep.sbatch, voltsfr_mc_adaptive_sharp_all.sbatch, voltsfr_mc_adaptive_sharp_dt440_med…`

### ❓ unknown (1)

- **denoise-in-RAW-then-splat** _(unclear)_ — Two variants of a novel ordering -- denoise BEFORE the reconstruction, in the raw scan-buffer domain where the noise is white so plain N2V/blind-spot…
  - → Both jobs written and run on held-out 00050. No score for either raw-domain arm appears in the sources read.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/raw_denoise_splat_00050.sbatch, jobs/raw_tsf_splat_00050.sbatch`

## External denoisers (cloned/run)  (93)

### ✅ live-or-won (2)

- **BM4D / BM3D VST sweeps (the sighted ceiling)** — VST + BM4D tuning on 00050 full FOV/full length: a sigma array (0.05-2.0, log-scale, bracketing the post-VST noise std), a non-sigma knob sweep at si…
  - → BM4D-3D VST at sigma 0.5 = 81% spike keep / 1.33x noise -- the best VERIFIED trade on the board; at another operating point 90.7% keep / 1.36x with detect% 61.5 -> 88.5. Compare the blind TimeSformer at 6.6% keep / 38.5x. The Gaussian temporal low-pass 'wall' caps any time-only smoother at 45%@1.93x falling to 0.7%.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/bm4d_sweep.sbatch, bm4d_ceiling.sbatch, bm4d_param_sweep.sbatch, bm4d_18.sbatch, bm4d_two.sbatch, bm3d_perimage.sbatch;…`
- **kornia / kornia_rs** — Differentiable computer-vision library installed with `pip --no-deps` into torch121 (kornia 0.8.3, kornia_rs 0.1.14) purely as a hard dependency of t…
  - → INSTALLED as infrastructure; it is not itself a method. Recorded only because a fresh env will fail to run methods/TeD without it, and --no-deps was deliberate to avoid disturbing the torch 2.9 stack.
  - `/scratch/vsp7230/miniconda3/envs/torch121/lib/python3.11/site-packages/kornia-0.8.3.dist-info; memory five-method-denoiser-push.md`

### 🔨 built-not-judged (5)

- **Restormer guard-band N2N (restormer_guard_n2n)** — Same-frame Restormer trained on the independent guard-band photon-split arms (A->B / B->A), the controlled transformer counterpart to the in-house Sp…
  - → BUILT, RUN ON RUN12 AND SCORED, but never entered the METHOD_REGISTRY and never got a verdict. Full-movie scores: ROI-7 sigma 72.8 (00005) / 67.2 (00017) against input 137.4 / 138.7, median-ROI sigma 35.9 / 37.8 against input 103.6 / 105.4 - quieter than both spatial CNNs (block3 87.9/84.3, guard02 83.3/81.3) though n…
  - `/scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/restormer_guard_n2n/full_movies/full_movie_scores.json; .../event_previews/restormer_n2n_event_scores.jso…`
- **SUPPORT_shoham with Tom's config** _(unclear)_ — The collaborator's SUPPORT fork run under his own configuration (torchrun, training_size 20, dataset_key adaptive_sharp) on 20 fixed adaptive_sharp a…
  - → Run and rendered; a companion job re-scores Tom's outputs on our frontier for a head-to-head against our SUPPORTFormer. No head-to-head number appears in the sources read.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/support_shoham_adaptive_sharp_tomcfg.sbatch, jobs/score_shoham.sbatch`
- **TeD (temporal-gradient-empowered SSL)** — TeD (PhotoniX 2025): rTG-guided Neighbor2Neighbor with a Swin core, per-movie on acq 00050 splatted_aligned, train -> infer -> score -> gif.
  - → 40 epochs: noise reduction 2.09x, detect 58.3%, spike SNR 3.31, spike keep 43.2% -- 'decent middle'. Gif rendered but never visually judged.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/ted_00050.sbatch; memory five-method-denoiser-push`
- **UDVD** — Unsupervised Deep Video Denoiser (sreyas-mohan/udvd, blind-spot multi-frame CNN); cloned at denoise/UDVD HEAD 7374e5b, no source patches; driver writ…
  - → RUN AND SCORED: fine-tuned from the repo's own pretrained/fluoro_micro.pt for 5,000 steps on a 20-acquisition adaptive_sharp pool, inferred 00050. RESULT: noise_red 1.37x, spk_keep 68.1%, detect 47.9%, spk_SNR 3.00 (raw 3.23); ROI-5 view 1.27x / amp_keep 73.6% / detect 90.9%. That is one of the best spike-keeping numb…
  - `/scratch/vsp7230/Voltage_Denoising/jobs/logs/vd_udvd_adash.14650080.out; jobs/udvd_adaptive_sharp_00050.sbatch; denoise/results_udvd/udvd_adaptive_sharp_pool20…`
- **UDVD fine-tune** _(unclear)_ — UDVD initialised from its pretrained fluoro_micro.pt checkpoint and fine-tuned 5000 steps (batch 4, patch 128, lr 1e-4) on 20 adaptive_sharp acquisit…
  - → Run to completion with a ROI panel; no frontier number recorded in the sources read.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/udvd_adaptive_sharp_00050.sbatch, /scratch/vsp7230/Voltage_Denoising/denoise/run_udvd_adash.py`

### ⚠️ confounded-inconclusive (1)

- **SUPPORT (NICALab, proper training)** — 2D U-Net + hole-convolution SPATIAL blind spot that keeps same-frame evidence, trained 500 epochs on random 128x128 patches with flips/rotations.
  - → Local numbers are all invalid or negative: the original run trained 3 epochs in 24 s (flat loss); SUPPORT-100 on splatted_aligned scored 11.4x noise reduction at 2.1% spike keep and diverged to NaN after ep33; the family table lists 0.3% spike retention. The proper 400-epoch run12 jobs (14750704 bs_size 3/5, 14750705)…
  - `archive_superseded/PROJECT_MEMORY.md; archive_superseded/SESSION_MEMORY.md; key_results/METHODS_TRIED.md Slide 4`

### 🆕 untried-proposed (9)

- **A4 Noise2Same** _(asserted)_ — Drop J-invariance; invariance regulariser plus unmasked reconstruction.
  - → Never run — listed as the least differentiated of the four A-family options, gated on A1–A3 disappointing (they did).
  - `/scratch/vsp7230/Voltage_Denoising/key_results/OPEN_DIRECTIONS.md section A4`
- **D2b SpikePursuit / VolPy iterative refinement** _(asserted)_ — Alternate spike times -> refine spatial filter -> whitened matched filter -> better spikes.
  - → Never run. Gated by the spike census: only 6 of 19 cells fire, with 1-2 events each outside ROI 7 (ROI 7 has 7), so it can only be an ROI-7 trace extractor, not a 19-cell denoiser. D1/D2 already failed the general improvement gate.
  - `key_results/OPEN_DIRECTIONS.md D2b; key_results/CAMPAIGN_STATUS_20260806.md · /scratch/vsp7230/Voltage_Denoising/key_results/OPEN_DIRECTIONS.md section D2b`
- **DENDRO / DENDRO-lite** _(asserted)_ — 3D anatomy + microscope forward model + local spatial bases inverted per frame, then a lightweight self-supervised denoiser on the inferred voltages.
  - → NOT run - it needs a 3D dendritic tree and a calibrated 3D-to-2D microscope operator that do not exist in this workspace, and D2 covered only its local-basis intuition. The honest 2D adaptation ('DENDRO-lite': invert ROI/PSF bases against the raw scattered-sample operator, then denoise coefficient traces) is designed …
  - `key_results/ARCHITECTURE_METHOD_TRANSFER_AND_ARTIFACT_STATUS_20260806.md section 4`
- **funimag (Paninski PMD/superpixel package)** — pip-installed into /scratch/vsp7230/miniconda3/envs/torch121 (funimag-0.0.1). The Paninski-lab functional-imaging compression/demixing package - the …
  - → INSTALLED, NEVER USED. `grep -rln funimag` over the entire Voltage_Denoising tree returns zero hits (no .py, no notebook, no sbatch). Since the in-house local_pmd.py already measured the family at 11.7x noise reduction / ~1% spikes kept, there is no open question it would answer - flagging it only so nobody mistakes i…
  - `/scratch/vsp7230/miniconda3/envs/torch121/lib/python3.11/site-packages/funimag-0.0.1.dist-info; grep of the repo returns no importers`
- **LG-BPN / PUCA / SwinIA / TBSN correlation-aware spatial backbones** — Dense low-correlation local sampling plus global dilated blocks (LG-BPN), patch-unshuffle J-invariance (PUCA), and exact/directional attention blind …
  - → Only LG-BPN has any local number, as a band-split high band: arch_lgbpn_s14 4/4, amp 0.791, sigma 87.8, bg 74.0, FP 29.08 - worse than block3 on ROI sigma and much worse on FP. The rest are untried; the recommended controlled ladder is Block3 control -> NAFNet/U-Net -> LG-BPN or PUCA -> SwinIA/TBSN under identical arm…
  - `key_results/SELF_SUPERVISED_REVIEW_METHOD_TRIAGE_20260807.md; key_results/METHOD_REGISTRY.md`
- **NAFNet / modern residual U-Net controlled backbone** — A centre-visible, data-efficient large-receptive-field CNN as the next non-transformer comparison at matched arms and parameter budget.
  - → Never given a matched run12 trial. The only NAFNet number on disk is the band-split high-band swap, which diverged (1/4, amp 8.206, sigma 14692.9, FP 210.31). Listed as rung 2 of the recommended backbone ladder.
  - `key_results/SELF_SUPERVISED_REVIEW_METHOD_TRIAGE_20260807.md; key_results/METHOD_REGISTRY.md`
- **Poisson non-local PCA (arXiv 1206.0338)** _(asserted)_ — Direct Poisson log-likelihood exponential-family PCA with non-local K-means patch clustering (Anscombe VST explicitly fails at low counts).
  - → READ, NOT BUILT. Its low-rank core is exactly the documented spike-killer, so it can only be used as a sighted Poisson baseline + residual add-back, or by stealing just the Poisson-NLL loss. Agenda item #6, never reached.
  - `reference-materials.md, spike-preservation-push.md`
- **Positive2Negative consistency** _(asserted)_ — Preserve the full observation, estimate noise from independent arm residuals, construct multiple re-noised observations and require denoised consiste…
  - → Ranked a high-priority pilot in the 2026 CVIU triage and never run. Conditional: promising only if the learned re-noising model passes held-out residual covariance tests.
  - `key_results/SELF_SUPERVISED_REVIEW_METHOD_TRIAGE_20260807.md`
- **U-projection re-denoising** _(asserted)_ — The one idea lifted out of maskNMF: after high-pass differencing amplifies HF noise, project the result back onto a spatial basis U (Z~ = U(U'U)^-1 U…
  - → NEVER BUILT. Explicitly aimed at the high band where all the grain lives. Must use a basis that is NOT PMD (PMD is the proven spike-killer).
  - `masknmf-closed-negative.md, project-arc-and-priorities.md`

### ⛔ closed-negative (57)

- **A2 Laine 2019 predictive posterior** — Network emits p(x|context) plus a fixed observation-noise model; centre-visible closed-form posterior, arm-averaged at inference. No mask, no ring.
  - → Amplitude works, noise fails. 4/4 topology, amplitude gain 0.935, ROI-7 σ 117.4, bg σ 273.6, FP 21.92/silent cell (285), ROI/background texture ratio 1.915×. Retains too much noise and invents events.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/laine_a2/method_posterior_armavg/fp_gate_scores.json`
- **BM4D / VST+BM4D and temporal Gaussian baselines** — Classical baselines: BM4D with and without a variance-stabilising transform (several parameter sweeps and a ceiling calculation), and plain temporal …
  - → VST+BM4D and band-pass were among the classical winners on the denoising-results scoreboard, and BM4D beat the whole transformer stack on the spike axis. The temporal Gaussians are pure references. SVD / PMD low-rank methods kill spikes outright.
  - `/scratch/vsp7230/Voltage_Denoising/denoise/results_temporal/; jobs/bm4d_{18,ceiling,param_sweep,run12_00017,sweep,two}.sbatch, bm4d_ceiling.py, bm4d_sweep.py; …`
- **CellMincer** — Broad Institute self-supervised voltage denoiser (frame-wise 2-D U-Net + global multiscale spatiotemporal autocorrelation conditioning + pixelwise te…
  - → RUN AND SCORED on both FOVs, and the source tree is NOW GONE. Old FOV 00050: ~1.38x noise reduction / 67% event-amplitude retention, visibly grainy. run12 pool10 (20k steps, warm-started): topo 4/4, amp 0.773, ROI-7 sigma00017 110.6, bg sigma 387.8, FP 11.77/silent cell. run12 radius2 (2% sparse targets dilated to 5x5…
  - `cellmincer-sigma-and-fp-are-one-property.md, denoiser-setup.md, raw-split-architecture.md · /scratch/vsp7230/Voltage_Denoising/key_results/experiments/cellminc…`
- **CellMincer (pool10 and radius2)** — Broad Institute CellMincer voltage-imaging denoiser, run on run12.
  - → pool10: 4/4, amp 0.773, ROI-7 σ 110.6 (quiet 108.52), bg σ 387.8, FP 11.77/silent cell — barely denoises. radius2 (blind radius 2): 4/4, amp 0.556, σ 31.9 (quiet 26.43), bg σ 154.3, FP 40.15/silent cell — halves the spike and fabricates events.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/cellmincer_run12/*/fp_gate_scores.json`
- **CellMincer on run12, radius-0 control (pool10)** — CellMincer preprocessed and trained on run12 itself (not resumed from the old-FOV run, whose inputs are 2200x150x382 and cannot be scored by the run1…
  - → roi7 full-trace sigma 110.6 on 00017 (raw 138.4), bg median-px sigma 387.8 (raw 486.7), topology 4/4. Barely denoises; well behind the band split at 56.9 and the two-branch family. FP per-ROI counts similar to raw.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/cellmincer_run12_pool10.sbatch; key_results/experiments/cellmincer_run12/cellmincer_pool10/fp_gate_scores.json`
- **CellMincer radius-2 (5x5 hole) repaired run** — The assumption-corrected CellMincer: 2% target centres expanded to 5x5 input holes so the measured lag-1/lag-2 post-splat ring is hidden, 10k-step fi…
  - → 4/4 topology but amp collapses to 0.556, ROI-7 sigma 31.9, bg 154.3, FP 40.15 per silent cell. Radius 2 hides 38.75% of input pixels while retaining 410 sparse loss targets per batch.
  - `key_results/METHOD_REGISTRY.md; key_results/CAMPAIGN_STATUS_20260806.md`
- **CellMincer run12 (pool10 and radius2)** — CellMincer trained on run12 in two configs: temporal pooling 10 and blind radius 2.
  - → pool10: amp 0.773, 4/4, bg σ 407.11/387.81, FP 11.77 — keeps amplitude, barely denoises. radius2: amp 0.556, 4/4, bg σ 116.73/154.31, FP 40.15 — denoises and halves the spike with a very high FP. Published spike-keep elsewhere in this project: 67%.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/cellmincer_run12/cellmincer_{pool10,radius2}/fp_gate_scores.json; jobs/cellmincer_run12_pool10.sbatch`
- **CellMincer run12 radius-0 control (cellmincer_run12_pool10)** — Conditional 2D U-Net per frame + global multiscale spatiotemporal autocorrelation features + pixelwise temporal 1D convs; sparse-pixel masking with t…
  - → 4/4 topology, amp 0.773, ROI-7 sigma 110.6, bg sigma 387.8, FP 11.77, texture ratio 1.67. Older old-FOV evidence: ~1.38-1.4x noise reduction at ~67% spike retention, judged too grainy/timid. Audit found CellMincer's documented occlusion_radius was never read, so all prior runs exposed the correlated ring.
  - `key_results/METHOD_REGISTRY.md; key_results/experiments/cellmincer_run12/RUN_STATUS.md`
- **D1/D2 semi-NMF (SGPMD-NMF family)** _(asserted)_ — Constrained/semi-NMF demixing initialised from detected footprints (Xie 2020 SGPMD-NMF absorbed into our D1/D2).
  - → CLOSED NEGATIVE on three axes including 59.1x ROI/background texture ratio; its visible defect is a shimmer identical in appearance to the two-branch family's. Recorded in key_results/NMF_CLOSURE.md.
  - `masknmf-closed-negative.md, a1-posterior-closed-negative.md`
- **DeepVID** — Self-supervised voltage-imaging denoiser, run on old-FOV acq 00050 against 48 GT spikes.
  - → On splatted_aligned: σ 7.4519 vs raw 10.4191, noise_red only 1.40×, spike_amp 26.97 vs 38.81, spike SNR 3.57 vs 3.69, detect 79.2% vs 90.6%, spike_keep 69.5%. On adaptive_sharp: σ 0.3576, noise_red 29.87×, spike_keep 3.2%, detect 28.1% — behaviour is entirely recon-dependent. Best spike-keeper of the external stack on…
  - `/scratch/vsp7230/Voltage_Denoising/results/frontier_denoisers_00050.txt; /scratch/vsp7230/Voltage_Denoising/results/score_deepvid_00050.txt; /scratch/vsp7230/V…`
- **DIP / IDR / CVF-SID / MPI / DDM2 diffusion / TTT-MIM / Diff-Unmix** _(asserted)_ — The iterative and image-specific families from CVIU Table 5.
  - → All triaged low priority or rejected: DIP's early stopping is ambiguous without clean validation; IDR risks accumulating the temporal smoothing already seen; MPI does not exploit the available independent arms; diffusion methods carry mismatched priors, expensive inference and unacceptable generative hallucination wit…
  - `key_results/SELF_SUPERVISED_REVIEW_METHOD_TRIAGE_20260807.md Table 5`
- **FAST** — The FAST denoiser run on adaptive_sharp 00050 via its own config/main.py, with a custom float inference wrapper (denoise/infer_fast_float.py) because…
  - → FATAL for this data: FAST's own adjacent-pixel sampler run on OUR noise field measures r = +0.463 (our reconstruction) / +0.292 (lab splat) against a validity tolerance of |r| < 0.05. N2N with correlated pairs converges to s + r.n1 — the network deliberately copies fraction r of its input noise — capping noise reducti…
  - `/scratch/vsp7230/Voltage_Denoising/denoise/FAST/, denoise/infer_fast_float.py; memory fast-method-audit.md, n2n-spatial-correlation-fatal.md · /scratch/vsp7230…`
- **FAST (FDU-donglab, Nat Commun 2025)** — 'FrAme-multiplexed SpatioTemporal' self-supervised denoiser; cloned at denoise/FAST HEAD 6f92663. Real architecture (read from the instantiation, not…
  - → RUN AND SCORED on adaptive_sharp 00050 (pilot5, Epoch_5): noise_red 9.53x, spk_keep 8.7%, detect 35.4%, spk_SNR 2.67 (raw 3.23); ROI-5 view 8.48x / amp_keep 16.6%. Listed in DEEP_RESEARCH_BRIEF negative table as '9.53x / 8.7% kept - reject'. TWO PATCHES, both institutional: (1) denoise/FAST/datasets/__init__.py is a l…
  - `/scratch/vsp7230/Voltage_Denoising/jobs/logs/vd_fast_adash.14650625.out and .14650079.out; denoise/FAST/datasets/__init__.py; denoise/infer_fast_float.py; memo…`
- **FAST (FrAme-multiplexed SpatioTemporal, Nat Comms 2025)** — 13.5k-param 2D U-Net (3 levels x 64 maps, one skip), temporal window C=4 fed as channels, N2N + projection + self-consistency losses; no temporal bli…
  - → Old-FOV pilot only: ~9.53x noise reduction at 8.7% spike retention - rejected. Never run on run12. Its uint16 output cast destroys 11.7% of the output std and floors 17.9% of samples; its 2x2 adjacent-pixel sampler is invalid on this data. Its own paper reports that for spike widths below 6 ms all five competing self-…
  - `memory fast-method-audit; denoise/FAST; denoise/infer_fast_float.py`
- **FAST (FrAme-multiplexed SpatioTemporal, Nat Commun 2025)** — 13,572-param 2D U-Net (3 levels x 64 maps, ONE skip, grouped convs), temporal window C=4 fed as channels, no temporal blind spot, three-term loss (N2…
  - → CANNOT BE APPLIED AS-IS: its 2x2 adjacent-pixel sampler is invalid here (adjacent-pixel noise corr +0.463 measured with FAST's OWN sampler(), 9x over its |r|<0.05 tolerance). Also its test.py casts float output to uint16 (rms error 11.7% of output std; 17.9% of samples floored to 0). Its 2P voltage validation is entir…
  - `fast-method-audit.md, n2n-spatial-correlation-fatal.md, no-post-support-sota-wave.md`
- **high-band architecture swap: LG-BPN** — LG-BPN (large-kernel blind-spot network) as the band-split high-band arm.
  - → 4/4, amp 0.791, ROI-7 σ 87.8 (quiet 77.61), bg σ 74.0 — the quietest background of the arch group — but FP 29.08/silent cell (378), nearly 3× raw.
  - `/scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/bandsplit_arch/arch_lgbpn_s14/fp_gate_scores.json`
- **high-band architecture swap: NAFNet** — NAFNet as the band-split high-band arm.
  - → BLEW UP. 1/4 topology, amp 8.206, ROI-7 σ 14692.9 (quiet 17455.6), bg σ 25464.3, FP 210.31/silent cell (2734 events). Diverged, not a tuning issue.
  - `/scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/bandsplit_arch/arch_nafnet_s14/fp_gate_scores.json`
- **Mamba (alxndrTL/mamba.py)** — Pure-PyTorch Mamba selective state-space implementation (pscan, no mamba-ssm CUDA build) cloned at /scratch/vsp7230/methods/mamba.py; used as the bac…
  - → RUN AND SCORED three ways. mamba_b on splatted_aligned 00050: noise_red 2.73x, spk_keep 34.1%, detect 65.1%, spk_SNR 3.42. mamba_adaptive_d2_192 (40 epochs, adaptive recon): ROI-5 noise_red 2.79x, amp_keep 41.8%, detect 81.8%, SNR 5.60. mamba_d2_256 (8.08M params, dim 256/6 layers) was CANCELLED at epoch 13/50 after 1…
  - `/scratch/vsp7230/Voltage_Denoising/jobs/logs/vd_mamba_00050.10113607.out, vd_mamba_adapt.14223832.out, vd_mamba_big.10163038.out; /scratch/vsp7230/methods/mamb…`
- **Mamba (bidirectional temporal SSM + N2N)** — Pure-PyTorch Mamba SSM adapted as a temporal denoiser, 0.33M params, 40 epochs.
  - → 2.73x / 65.1% detect / spk-SNR 3.42 / 34.1% keep — the noise-cutter zone, sheds spikes. Did not break the wall.
  - `session-state.md, five-method-denoiser-push.md`
- **Mamba / state-space temporal denoiser** — Bidirectional temporal state-space model trained with N2N supervision.
  - → About 2.79x noise reduction at about 41.8% spike amplitude - insufficient. A state-space backbone does not fix missing-centre supervision; do not prioritise another blind temporal version.
  - `memory five-method-denoiser-push; archive_superseded/PROJECT_MEMORY.md`
- **maskNMF** — Paninski-lab pipeline (compress via PMD -> sparsen via OASIS -> re-denoise via U-projection -> detect via Mask R-CNN -> demix via constrained NMF). N…
  - → CLOSED WITHOUT IMPLEMENTATION, and the reason is the paper's own premise: 'the observed fluorescence signals are temporally much slower than the underlying action potentials'. At 440 Hz our spike is 1.6-2.3 ms FWHM ~= ONE frame, already maximally sparse in time, so the OASIS AR(1) calcium deconvolution its sparsen sta…
  - `memory masknmf-closed-negative; key_results/METHOD_ARCHITECTURE_LOSS_TABLE.md section B · /scratch/vsp7230/Voltage_Denoising/nihpp-2023.09.14.557777v1.pdf; mem…`
- **maskNMF (Pasarkar/Paninski 2023)** — PMD compress -> OASIS AR(1) sparsen -> U-projection re-denoise -> Mask R-CNN detect -> constrained NMF demix.
  - → CLOSED FROM THE PAPER ITSELF. Its sparsen stage is CALCIUM deconvolution premised on fluorescence being slower than the action potential; our 1-frame spike is already maximally sparse in time, so g->0 degenerates to identity. Its detector needs Bessel optics + an EM library we do not have, its demix stage IS the alrea…
  - `masknmf-closed-negative.md`
- **maskNMF / OASIS sparsening** _(asserted)_ — Evaluated maskNMF's sparsening step for adoption.
  - → CLOSED NEGATIVE on inspection: its sparsening is OASIS AR(1) CALCIUM deconvolution, premised on fluorescence being slower than spikes. Our 1-frame spikes violate that premise outright, and the paper itself redirects voltage users to Xie 2023 = our D1/D2. Only the U-projection idea is worth keeping.
  - `memory masknmf-closed-negative.md`
- **Neighbor2Neighbor / FAST adjacent-pixel N2N** — Train f(sub-image G1) -> G2 from adjacent-pixel subsamples of the same frame.
  - → Structurally invalid here. Running FAST's own sampler on our noise field gives correlation r = +0.463 (our reconstruction) and +0.292 (lab splatted) against a validity tolerance of |r| < 0.05, capping noise reduction at 1/r = 2.16x regardless of capacity - and more capacity makes it worse. Raw pre-splat fast-axis corr…
  - `key_results/METHODS_TRIED.md Slide 7 C1; memory n2n-spatial-correlation-fatal`
- **NMF demixing for ROI-free masks (rank 30/60/120)** — NMF on the high-passed, rectified movie to recover cell footprints without hand-drawn ROIs.
  - → 1 of 19 labelled ROIs recovered at EVERY rank; temporal L1 (1e-6, 1e-5) changed nothing. Rank-60 explains only 21.4% of variance; per-ROI mass enrichment is 1.4-2.5x (no concentration) for 17 of 19 — the two exceptions are the positive control (ROI7 9.8x, the one cell that actually fires). Activity-based demixing reco…
  - `context-cannot-predict-spikes.md`
- **PMD / local low-rank** — Penalized matrix decomposition (Buchanan 2018), the compression stage of maskNMF and SGPMD-NMF.
  - → 11.7x noise reduction at ~1% spikes kept. Spikes are sparse transients, not low-rank — they are the discarded variance tail. PROVEN SPIKE-KILLER; do not use as a spatial basis.
  - `denoising-results.md, masknmf-closed-negative.md`
- **PMD / local low-rank (local_pmd, PMD-val)** — Patchwise penalized matrix decomposition, optionally followed by NMF.
  - → The aggressive local PMD point gives about 11.7x noise reduction at about 1% spike retention - low-rank selection classifies rare voltage events as noise. Reusable only for cautious compression/initialisation with an explicit spike-preservation gate; do not import calcium-tuned rank thresholds.
  - `key_results/METHOD_ARCHITECTURE_LOSS_TABLE.md; memory denoising-results`
- **Poisson NLPCA - Gaussian control arm (poisson_nlpca_gauss)** — Byte-identical estimator with the Poisson/VST observation model removed (signed ADU treated as homoscedastic Gaussian).
  - → 4/4, ampGain 0.9572, bg sigma 242.01 (2.011x reduction), FP 12.23 - below raw's 12.69, texture 1.656. Better than the Poisson arm on every axis. Not competitive with the champion (which reaches 111.89x on the same field), but a clean, non-damaging estimator whose non-local grouping and low-rank machinery are reusable …
  - `key_results/POISSON_NLPCA_CLOSURE.md; key_results/METHOD_REGISTRY.md`
- **Poisson NLPCA with generalised-Anscombe VST** — Patch-based non-local PCA denoising in a variance-stabilised (Poisson) domain, patch 6, stride 3, K=24, rank 2.
  - → 4/4 topology, amplitude 0.943, ROI-7 σ 125.6 (quiet 119.69), bg σ 286.6 (00017) / 306.4 (00005), FP 14.23/silent cell, texture ratio 1.553. Background reduction only 1.698×. Forward clamp fraction 0.0067, inverse floor fraction 0.0097.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/poisson_nlpca/method_vst/fp_gate_scores.json; .../vst_vs_gaussian_verdict.json`
- **Poisson NLPCA, Gaussian arm (the control)** — Same NLPCA without the variance-stabilising transform.
  - → THE GAUSSIAN ARM BEATS THE POISSON ONE. 4/4, amplitude 0.957 (vs VST 0.943), ROI-7 σ 129.6, bg σ 242.0 (00017) / 255.0 (00005), FP 12.23/silent cell (vs 14.23), bg reduction 2.011× vs VST's 1.698×. So the Poisson model buys nothing here.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/poisson_nlpca/method_gauss/fp_gate_scores.json; .../vst_vs_gaussian_verdict.json`
- **Poisson non-local PCA - VST arm (poisson_nlpca_vst)** — Non-local patch grouping + local low-rank estimation under a generalised Anscombe VST fitted from the measured per-acquisition photon-transfer curve …
  - → CLOSED NEGATIVE, and the Poisson model made it strictly WORSE than its own control: 4/4 topology, ampGain 0.9427, bg sigma 286.59 (1.698x reduction vs the Gaussian arm's 2.011x), FP 14.23 per silent cell - ABOVE raw's 12.69 - texture ratio 1.553. Same ordering on 00005 (1.763x vs 2.118x).
  - `key_results/POISSON_NLPCA_CLOSURE.md section 4.2; key_results/METHOD_REGISTRY.md`
- **Poisson non-local PCA closure** — Salmon et al. 2012 Poisson NLPCA run for real on FULL 4400 frames of both acquisitions, in a controlled A/B whose only difference is the observation …
  - → CLOSED NEGATIVE twice over. Model level: 17.4-26.9% of samples convert to NEGATIVE photon counts where the Poisson log-likelihood is -inf, and any offset low enough to remove them contradicts the measured PTC slope by 8.3-11.9x; noise is correlated (+0.386 raw fast axis; +0.379/+0.553 post-recon) so a per-pixel indepe…
  - `/scratch/vsp7230/Voltage_Denoising/jobs/poisson_nlpca_closure.sbatch; key_results/POISSON_NLPCA_CLOSURE.md`
- **poisson_nlpca (VST and Gauss variants)** — Poisson non-local PCA closure experiment, two noise-model variants.
  - → gauss: amp 0.957, 4/4, bg σ 255.04/242.01, FP 12.23. vst: amp 0.943, 4/4, bg σ 306.38/286.59, FP 14.23. Keeps amplitude and barely denoises — it never reaches a useful noise floor.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/poisson_nlpca/method_{gauss,vst}/fp_gate_scores.json; jobs/poisson_nlpca_closure.sbatch`
- **post-SUPPORT SOTA wave (FAST-as-method, TeD, Neighbor2Mean, ZS-N2N, MFMDenoiser…** _(asserted)_ — A ~380-record survey across OpenAlex, Semantic Scholar, Europe PMC, arXiv and forward citations, screening for anything that beats SUPPORT on 1-frame…
  - → ALL CLOSED WITHOUT GPU-HOURS. The N2N family is refuted at the assumption level; TAG-SPARK needs a TAG lens; SPEND requires signal correlated in all domains (false for a 1-frame spike); Frames2Residual is structurally our refuted RAW-SPLIT; Neuroimage Denoiser's target is the raw noisy frame so its optimum is the IDEN…
  - `no-post-support-sota-wave.md`
- **Recorrupted2Recorrupted (r2r) α = 1.00 / 0.50 / 0.25** — R2R self-supervised denoising at three recorruption strengths.
  - → a100: 4/4, amp 0.674, σ 60.1, bg σ 139.6 (median-px) / 140.29–138.64 (succ-diff MAD), FP 8.92/silent cell — the single best FP in the registry. a050: 3/4, amp 0.663, σ 98.2, bg 351.7, FP 11.15. a025: 2/4, amp 0.599, σ 128.5, bg 471.1, FP 11.85. R2R confirmed viable at α=1 (≈ block3_v2ep44) but not better.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/METHOD_REGISTRY.md; /scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/bandsplit_rescue/full_movies/backgroun…`
- **Restormer + StructN2V (restormer_ss)** — Restormer transformer backbone (swz30/Restormer cloned at /scratch/vsp7230/methods/Restormer, imported directly from basicsr/models/archs/restormer_a…
  - → RUN AND SCORED on splatted_aligned 00050: noise_red 6.65x, spk_keep 23.5%, detect 60.4%, spk_SNR 4.76 - i.e. it RAISES absolute spike SNR above raw's 3.67, the only method in the project to do so. DEEP_RESEARCH_BRIEF records the same family as 'SUPPORT + Restormer (GT) 6.6x / 26%, 3.7 -> 5.5 spike SNR' and 'Restormer …
  - `/scratch/vsp7230/Voltage_Denoising/jobs/logs/vd_restormer.10268193.out; support_transformer/restormer_ss.py; key_results/DEEP_RESEARCH_BRIEF.md:186,194`
- **Restormer guard N2N** — Restormer transformer trained as sample-split N2N on the guard arms.
  - → Best validation MSE 0.04248. 4/4 topology but amplitude gain only 0.521 and dip retention 0.422; bg σ 95.03 (00005) / 95.11 (00017), cell σ 104.1/106.5, ROI-7 σ 141.5. Halves every spike for a background no quieter than block3.
  - `/scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/restormer_guard_n2n/training_report.json; .../full_movies/full_movie_scores.json; .../bandsplit_rescue/sc…`
- **SGPMD-NMF** _(asserted)_ — Superpixel-guided PMD followed by NMF demixing, designed for voltage imaging.
  - → Not run locally. Its activity-derived superpixels face the same sparse-event census that defeated unsupervised NMF (13/19 cells silent), and our aggressive PMD point destroyed spikes. Reusable: its background model, staged initialization and voltage-specific signed trace extraction - D1 is its second half.
  - `key_results/METHOD_ARCHITECTURE_LOSS_TABLE.md; key_results/CAMPAIGN_STATUS_20260806.md`
- **SGPMD-NMF (Xie 2020/2023)** — The voltage-imaging PMD+NMF pipeline that maskNMF itself redirects voltage users to. Never cloned; its second half (footprint-supervised temporal dem…
  - → CLOSED. D1 (19 fixed anatomical spatial columns + 19 neuropil annuli + global illumination + degree-3 Legendre background = 49 columns, cond(G) 5.64, ridge 1e-8) and D2 (ROI-anchored localized semi-NMF, the maskNMF/LocaNMF family) both run correctly on the full 4,400 frames of 00017 and 00005 and both fail the accepta…
  - `/scratch/vsp7230/Voltage_Denoising/key_results/NMF_CLOSURE.md; key_results/METHOD_REGISTRY.md (NMF D1/D2 sections)`
- **SUPPORT (denoise/results_support*, 6 runs)** — The published SUPPORT denoiser run six ways: vd_a2s (aligned_to_session), splatted_aligned, pi1_e20 (20 epochs), pi1_lr5, run12_yfloor_bs3 (blind-spo…
  - → All six produced saved_models + logs + tensorboard; a2s, splatted_aligned and shoham also produced denoised movies. Scored spike keep: SUPPORT 0.3% — one of the worst on the spike axis. CRITICAL CONTEXT (2026-08-19): every voltage dataset in the SUPPORT paper is camera-based (1P widefield / light-sheet / SIM), ZERO 2P…
  - `/scratch/vsp7230/Voltage_Denoising/denoise/results_support*/; jobs/support_{00050,pi1_e20,pi1_lr5,run12_proper,shoham_adaptive_sharp_tomcfg}.sbatch; memory no-…`
- **SUPPORT (NICALab)** — Spatiotemporal blind-spot self-supervised denoiser (Eom et al., Nat Methods 2023); cloned repo at denoise/SUPPORT, upstream HEAD 9fba0f4, patched and…
  - → RUN AND SCORED, repeatedly negative. sd5963 SUPPORT-100 on splatted_aligned 00050: noise_red 11.39x, spk_keep 2.1%, spk_SNR 0.89 (raw 3.69), detect 1.1%, lag +8. Earlier under-trained run (3 acq, 20 ep): 2.3x / ~12%. METHODS_TRIED quotes SUPPORT spike retention 0.3%. PATCH APPLIED (still in working tree, `git diff src…
  - `/scratch/vsp7230/Voltage_Denoising/denoise/SUPPORT (git diff src/train.py); /scratch/vsp7230/Voltage_Denoising/results/frontier_denoisers_00050.txt; /scratch/v…`
- **SUPPORT (NICALab, original)** — The published self-supervised spatiotemporal blind-spot CNN for voltage imaging (2D U-Net over neighbours + hole-conv blind stack on the centre frame…
  - → Trained here repeatedly and never worked: 3-acq/20-epoch run 2.3x noise / ~12% spikes; the lab's 100-acq run DIVERGED TO NaN at ep33 (fp16 AMP, no grad clip, lr 5e-4) and scored 11.4x / 2.1% keep. Its own author (Tom Warnet) says the loss PLATEAUS WITHIN 1 EPOCH on this data and he never kept weights. 2026-08-19: SUPP…
  - `denoising-results.md, denoiser-setup.md, no-post-support-sota-wave.md`
- **SUPPORT (stock, support100)** — Stock SUPPORT applied to old-FOV acq 00050.
  - → σ 0.9152, noise_red 11.39×, spike_amp 0.807 vs raw 38.81, spike SNR 0.89 vs 3.69, detect 1.1% vs 90.6%, spike_keep 2.1% — the worst spike preservation of any method scored.
  - `/scratch/vsp7230/Voltage_Denoising/results/frontier_denoisers_00050.txt`
- **SUPPORT_shoham (shohamlab/SUPPORT, Tom Warnet fork)** — Tom Warnet's lab fork of SUPPORT (+83 files / +16k LOC over NICALab@9fba0f4: EOD phase-conditioning, zarr loaders, splatting loss, multi-node DDP), c…
  - → RUN AND SCORED with Tom's exact published params (--training_size 20 --patch_size 221 100 100 --patch_interval 200 100 100 --input_frames 221 --bs_size 5 5 --depth 5, 20 adaptive_sharp acqs, held-out 00050), job 14650077, 2026-07-23. RESULT: noise_red 34.27x, spk_keep 0.3%, detect 0.0%, spk_SNR 0.39 (raw 3.34); ROI-5 …
  - `/scratch/vsp7230/Voltage_Denoising/jobs/logs/vd_sup_adash.14650077.out; /scratch/vsp7230/Voltage_Denoising/jobs/support_shoham_adaptive_sharp_tomcfg.sbatch; de…`
- **SUPPORT_shoham (Tom's fork: learnable splat + FiLM phase-conditioning)** ⚠️**VERIFIER-FLAGGED** — The lab fork adding EOD-phase conditioning, learnable splatting, zarr loaders and DDP.
  - → CONFOUNDED — its 0.3%-keep / 34x score measures a network trained for 3 EPOCHS IN 24 SECONDS (EPOCHS=${1:-3} launched with no argument; loss 0.8836 -> 0.8801 = degenerate constant predictor). It is however the only CNN denoiser with low jitter (jit_global 0.56 vs every patch-ViT's 0.9-1.1). Relaunched properly 2026-07…
  - `spike-smoothing-mechanism.md, supportformer.md, denoiser-setup.md`
- **SVD / PMD low-rank denoising** _(asserted)_ — Penalised matrix decomposition and SVD-based low-rank denoising.
  - → Kill spikes. Recorded as negative in the denoising-results ledger.
  - `memory file denoising-results.md`
- **SVD rank-1 (Gavish-Donoho)** — Optimal-hard-threshold singular value truncation on the movie.
  - → ~4x noise reduction at ~0% spikes — flat, kills all dynamics.
  - `denoising-results.md`
- **SVD rank-1 (Gavish-Donoho) truncation** — Global low-rank truncation of the movie.
  - → ~4x noise reduction at ~0% spikes kept - flat, kills all dynamics. Low-rank truncation is structurally a spike killer because the spike IS the discarded variance tail.
  - `memory denoising-results, denoiser-menu-spike-axis`
- **TeD** — Temporal-gradient-guided self-supervised denoiser (BoomLab-wlee, official PhotoniX 2025 code); cloned at /scratch/vsp7230/methods/TeD. kornia + korni…
  - → RUN AND SCORED, 40 epochs per-movie on 00050: noise_red 2.09x, spk_keep 43.2%, detect 58.3%, spk_SNR 3.31. PATCH/ADAPTER (institutional): methods/TeD/ted_train.py + ted_infer.py were written because the upstream DataFolder re-reads the whole tif on every __getitem__ and sets __len__ = number of files - unusable for on…
  - `/scratch/vsp7230/Voltage_Denoising/denoise/results_ted/; jobs/ted_00050.sbatch · /scratch/vsp7230/Voltage_Denoising/jobs/logs/vd_ted_00050.10110689.out; /scrat…`
- **TeD (PhotoniX 2025)** — Official TeD code with rTG guard + N2N sampling, 40 epochs per-movie on 00050.
  - → 2.09x / 58.3% detect / spk-SNR 3.31 / 43.2% keep — 'decent middle'. Later CLOSED at the assumption level by the 2026-08-19 survey as N2N-family.
  - `five-method-denoiser-push.md, no-post-support-sota-wave.md`
- **TV-temporal / deflicker med3 / Kalman** — Total-variation temporal denoising and simple deflicker filters, run through the silent-cell FP scorer.
  - → TV-temporal is FP-SAFE BUT TIMID: 85% keep at only 1.2x noise, 0 silent FP — it is safe only by shrinking everything, blind to real-vs-fake. deflicker med3 / Kalman are listed among the KILL-spike methods.
  - `raw-split-architecture.md, denoiser-menu-spike-axis.md`
- **UDVD (udvd_adaptive_sharp_pool20_ft5k)** ⚠️**VERIFIER-FLAGGED** — UDVD unsupervised video denoiser fine-tuned 5k steps on the adaptive_sharp recon with pooling 20; step checkpoints every 1000 up to final.
  - → Change to 'run, output rendered, never scored'. The '3–8% keep band' is inherited from the temporal-blind family generally (blind 6.6%, DeepVID 3%, ViT 0.1%), not measured on this checkpoint. Nobody should re-close or re-open UDVD on this basis without scoring the tif that already exists — which is cheap, since the mo…
  - `/scratch/vsp7230/Voltage_Denoising/denoise/results_udvd/udvd_adaptive_sharp_pool20_ft5k/; jobs/udvd_adaptive_sharp_00050.sbatch; denoise/run_udvd_adash.py`
- **universal-threshold wavelet shrinkage** — Textbook sigma*sqrt(2 ln N) threshold, soft and hard, DWT and SWT.
  - → FAILS HERE — ~10% spikes kept at ~3x noise, because spike SNR ~4 makes the universal threshold 0.54 approximately EQUAL to the spike amplitude 0.55. Confirmed real (not a DWT shift artifact) by re-running shift-invariant SWT to the same 10%. Fix is to drop the threshold to 0.3-0.5x universal.
  - `denoising-results.md`
- **ViT recon sweep (vit_{kriging,idw,nearest,splatted_aligned}_recon + hybrid_spat…** — Temporal ViT trained on each reconstruction stage plus an adaptive_sharp spatial-hybrid arm, DDP, eval_every 5, prune_keep 10.
  - → kriging/idw kept model_0/10/18/19/best; splatted_aligned kept model_0/4/5/best; vit_nearest_recon is EMPTY. The ViT arm is the temporal-blind end of the frontier: 27-42x noise reduction at 3-8% spike keep, and 0.1% retention on the spikelet metric. LANDMINE from this family: corr(input, output) ~ 0.30 for EVERY method…
  - `/scratch/vsp7230/Voltage_Denoising/denoise/results_vit/; jobs/vit_recon_train_ddp.sbatch, jobs/vit_adaptive_sharp_hybrid.sbatch; memory recon-model-ddp-sweep.md`
- **VST + BM4D** — Variance-stabilising transform followed by BM4D block-matching 4D denoising, σ=0.5.
  - → THE BEST CLASSICAL RESULT ON THE OLD FOV: σ 7.8469 vs raw 10.68, noise_red 1.36×, spike_amp 31.39 vs 34.60, spike SNR 3.94 vs raw 3.23 (the only method that IMPROVES SNR), detect 88.5% vs 61.5%, spike_keep 90.7%. Modest denoising but it does not eat the spike.
  - `/scratch/vsp7230/Voltage_Denoising/figs/sighted_check/sighted_scores_00050.txt`
- **VST + BM4D (generalised Anscombe -> BM4D-3D)** — Variance-stabilising transform followed by BM4D block-matching 3D collaborative filtering.
  - → 1.67x noise reduction at ~40% spikes kept on acq_00011; at low sigma=0.5 on acq00050 81% spike retention at 1.33-1.36x. The retention is real but bought by barely denoising - the user's verdict on the panel was that it looks like the raw movie.
  - `memory denoising-results, denoiser-menu-spike-axis; archive_superseded/PROJECT_MEMORY.md`
- **Wiener + Robust PCA** _(unclear)_ — Empirical per-pixel Wiener filtering and Robust PCA (spikes land in the sparse term) on splatted_aligned 00050, rank 40, 40 iterations, then scored o…
  - → Run as one of the four arms of the spike-probe frontier alongside blind TimeSformer, CellMincer and Restormer StructN2V. Low-rank truncation is on the KILL-spike list by construction (the spike is the discarded variance tail); no separate winning number recorded.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/wiener_rpca.sbatch, jobs/spike_probes_00050.sbatch`

### 📦 superseded (17)

- **BM4D-3D with generalized Anscombe VST** — Classical collaborative-filtering 3D block matching after a variance-stabilising transform; sigma is a clean dial.
  - → AN HONEST 'BOTH' METHOD and a shippable baseline: sigma0.5 = 1.33-1.36x noise / 81-90.7% spike keep / 88.5% detect (ABOVE raw's 61.5) / ZERO silent-cell FP. sigma1.0 = 3.11x / 37% / 0 FP; sigma2.0 = 3.59x / 23% / 0 FP. It NEVER hallucinates but caps at modest noise reduction. Never pursued past the baseline.
  - `raw-split-architecture.md, denoiser-menu-spike-axis.md, denoising-results.md`
- **Butterworth band-pass 2-100 Hz** — Zero-phase band-pass filtering of the ROI traces.
  - → 1.5x noise reduction at ~50% spikes kept - the best spike preservation among the classical temporal filters in the 2026-05-29 sweep. Low-pass 80 Hz 1.6x/43%; low-pass 30 Hz 2.5x/15%.
  - `memory denoising-results`
- **CellMincer on the old FOV (00050 family)** — Per-movie self-supervised CellMincer (Broad) on acq 00050 splatted_aligned and later on the adaptive and adaptive_sharp recons: preprocess (detrend +…
  - → ~67% event-amplitude retention for ~1.4x noise reduction, visibly grainy. Cannot be indexed at the run12 reference events (2200 frames, 150x382), which is why the run12 rebuild exists.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/cellmincer_00050.sbatch, cellmincer_adaptive_00050.sbatch, cellmincer_adaptive_sharp_pool20.sbatch, cellmincer_param.sb…`
- **DeepVID v2** — Voltage-specific self-supervised denoiser (bu-cisl, Neurophotonics 2024): 0.5% sparse blind pixels in the CENTRE frame with loss only there, plus N=7…
  - → RUN AND SCORED, and it WON the old-FOV spike frontier: per-movie on 00050, reg off, 6 epochs -> noise_red 1.40x, spk_keep 69.5%, detect 79.2%, spk_SNR 3.57 against raw 3.69 (essentially intact), lag +7, corr 0.990. It beat every sd5963 DL model and every classical filter of the day. PATCHES: torch 2.9 fixes in source/…
  - `denoising-results.md, deepvid-v2-closest-published-match.md, denoiser-setup.md · memory denoising-results; archive_superseded/PROJECT_MEMORY.md; key_results/ME…`
- **fixed SUPPORT (fp32 + grad clip + NaN skip)** — SUPPORT (spatial blind-spot denoiser) with the upstream fp16-AMP NaN bug fixed -- drop --use_amp, add grad-clip 1.0 and a NaN-skip patch in src/train…
  - → The upstream config had overflowed to NaN and permanently killed the prior run at epoch 33 with the loss frozen at 0.88; the fix trains. SUPPORTFormer-family scores sit at the bottom of the spike axis (support100 = 2.1% keep). Superseded by the in-house SUPPORTFormer lineage and then by the two-branch family.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/support_00050.sbatch, jobs/support_pi1_e20.sbatch, jobs/support_pi1_lr5.sbatch`
- **LocaNMF** _(asserted)_ — Localized semi-NMF with nonnegative spatial and signed temporal components anchored to atlas regions.
  - → Not run as such; its formulation (semi-NMF + soft localization) was extracted and implemented as D2, which closed negative. Its data are widefield calcium, not sparse somatic voltage, so it is not a drop-in tool.
  - `key_results/METHOD_ARCHITECTURE_LOSS_TABLE.md section B`
- **Mamba (6 runs)** — Six Mamba state-space denoiser configs: mamba_a (aborted, norm only), mamba_b, mamba_c, mamba_d2_192, mamba_d2_256, mamba_adaptive_d2_192.
  - → Five produced last.pth; mamba_a holds only norm.npz. Only one inferred movie on disk (denoised_mamba_b.tif). Never entered the run12 scoreboard.
  - `/scratch/vsp7230/Voltage_Denoising/denoise/results_mamba/; jobs/mamba_{00050,adaptive_00050,big}.sbatch`
- **Restormer (self-supervised, 'SUPPORT_restormer')** _(unclear)_ — A self-supervised Restormer transformer (restormer_ss.py), sighted (sees frame t).
  - → The 3-30-26 deliverables Pareto winner: 6.6x noise reduction, 26% spikes kept, absolute spike-SNR 5.5 > raw 3.7 (the only method that RAISES spike-SNR). Separately scored spike_kept 0.32 at 4.85x. In the FP toolbox check it HALLUCINATES (26% keep / 6.8x / 4 silent FP). CAVEAT: the 0.32/4.85x numbers exist only in PNGs…
  - `deliverables-3-30-26.md, spike-preservation-push.md, denoiser-menu-spike-axis.md, raw-split-architecture.md`
- **Restormer StructN2V (spatial blind spot)** _(unclear)_ — Restormer backbone trained self-supervised via StructN2V with radius-1 ring corruption (unbiased on 1 px-correlated noise); single-frame SPATIAL deno…
  - → Recorded at 0.32 spike keep / 4.85x noise reduction, but that number exists only in PNGs and memory, not in any on-disk table -- flagged as unconfirmed. Used as a probe arm in the spike-probe frontier.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/restormer_ss_00050.sbatch, jobs/restormer_adaptive_00050.sbatch; memory denoiser-menu-spike-axis`
- **restormer_adaptive_00050 / restormer_ss / raw_restormer** — Restormer trained three ways: on the adaptive recon of acq00050 (3 checkpoints), self-supervised (model_7 + denoised movie), and directly on RAW pre-…
  - → raw_restormer holds ONLY norm.npz — the raw-domain run never produced a checkpoint. The other two completed but never entered the run12 scoreboard.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/{restormer_adaptive_00050,restormer_ss,raw_restormer}/; jobs/restormer_{adaptive,ss}_00050.sbatc…`
- **Savitzky-Golay / band-pass / low-pass classical filters ('the wall')** — savgol w7p4 and w5p3; Butterworth band-pass 2-100 Hz filtfilt; low-pass at 80 and 30 Hz; and a Gaussian temporal low-pass ladder as the explicit ceil…
  - → savgol w7p4 1.28x / 59% keep (best non-wavelet); band-pass 2-100 Hz 1.5x / ~50% (best spike preservation of the original sweep); low-pass 80 Hz 1.6x / 43%; low-pass 30 Hz 2.5x / 15%. THE WALL: Gaussian temporal low-pass runs 45% keep at 1.93x down to 0.7% — the ceiling of ANY time-only smoother, because a 1-frame spik…
  - `denoising-results.md, denoiser-menu-spike-axis.md, session-state.md`
- **Savitzky-Golay temporal smoothing (w7 p4, w5 p3)** — Local polynomial temporal smoothing.
  - → w7 p4: 1.28x noise reduction at 59% spikes kept - best non-wavelet zero-shot method. w5 p3: 1.37x / 52%.
  - `memory denoising-results`
- **SRDTrans** — Self-supervised spatial-redundancy transformer (Neighbor2Neighbor sub-sampling + spatiotemporal transformer), per-movie on acq 00050 splatted_aligned…
  - → RUN AND SCORED, per-movie on 00050 splatted_aligned, 20 epochs (checkpoints pth/vd50_202606030031/E_01..E_20, promoted to pth/vd50_final): noise_red 3.26x, spk_keep 31.1%, detect 61.9%, spk_SNR 3.70 (raw 3.67 - SNR intact). An earlier 2-acq/5-epoch run gave 2.9x / ~29%. Verdict in DEEP_RESEARCH_BRIEF negative table: '…
  - `five-method-denoiser-push.md, raw-split-architecture.md · memory five-method-denoiser-push, denoising-results · /scratch/vsp7230/Voltage_Denoising/denoise/resu…`
- **SWT shift-invariant wavelet hard threshold k=0.3** — Stationary (shift-invariant) wavelet thresholding applied 1-D along time to the 19 ROI traces, with a hand-tuned threshold well below universal.
  - → ZERO-SHOT FRONTIER CHAMPION of its day: 1.47x noise reduction at 74% spikes kept, dominating band-pass (same noise, +24 points of spike). k=0.5 gives 2.24x / 53%. It wins because it denoises by coefficient sparsity, NOT temporal blur. NEVER APPLIED PER-PIXEL to make a movie (would need SWT on ~57k pixel traces); offer…
  - `denoising-results.md, session-state.md`
- **SWT shift-invariant wavelet shrinkage (hard, k=0.3 / k=0.5)** — Stationary wavelet thresholding at a fraction of the universal threshold.
  - → k=0.3: 1.47x noise reduction at 74% spikes kept - the zero-shot frontier champion on acq_00011, dominating band-pass. k=0.5: 2.24x / 53%. The textbook UNIVERSAL threshold (k=1.0) fails at ~10% spikes because sigma*sqrt(2 ln N) ~= 0.54 ~= the spike amplitude 0.55. Never frontier-scored on run12.
  - `memory denoising-results; make_swt_movie.py`
- **TeD (rTG temporal guard)** — PhotoniX-2025 temporal denoiser with an rTG guard, run per-movie on acq00050.
  - → 40 epochs: 2.09x noise reduction, 58.3% detect, spk-SNR 3.31, 43.2% spike kept - a decent middle of the frontier. Never taken to run12.
  - `memory five-method-denoiser-push`
- **VST + BM4D (bm4d 4.2.5 pip package)** — Generalized-Anscombe variance-stabilising transform (per-pixel mean/variance gain fit + closed-form unbiased inverse) followed by BM4D block-matching…
  - → RUN AND SWEPT - the best VERIFIED classical trade on the frontier. Two-stage 3D, win=100 stride=50, on 00050 (raw spk_SNR 3.67, detect 90.6%): sigma_psd 0.05 -> 0.94x / 104.7%; 0.10 -> 0.95x / 104.4%; 0.25 -> 0.97x / 103.0%; 0.50 -> 1.33x / 81.2% with spk_SNR 3.94 (ABOVE raw) and detect 88.5%; 1.0 -> 3.03x / 33.0%; 2.…
  - `/scratch/vsp7230/Voltage_Denoising/jobs/logs/vd_bm4dceil.10655319_{0..5}.out, vd_bm4d_sweep.10267582_6.out, vd_sighted_score.14749397.out, vd_bm4d_run12.147496…`

### ❓ unknown (2)

- **BM4D on run12 00017 (the doublet test)** _(unclear)_ — BM4D-3D VST applied to run12 acq00017 -- the acquisition carrying the ROI-7 doublet -- to ask whether a SIGHTED local filter resolves the two peaks 4…
  - → Job written and run; no verdict on the doublet recorded in the sources read.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/bm4d_run12_00017.sbatch`
- **Mamba / SSM denoiser** _(unclear)_ — Bidirectional temporal state-space backbone with N2N self-supervision (pure-PyTorch pscan, no mamba-ssm CUDA build), per-movie on 00050. Scaled varia…
  - → Trained and inferred on splatted_aligned and adaptive recons. No frontier number appears in any of the machine-readable on-disk tables; the memory record leaves it as 'running'. Not a spike keeper by construction (temporal SSM).
  - `/scratch/vsp7230/Voltage_Denoising/jobs/mamba_00050.sbatch, jobs/mamba_big.sbatch, jobs/mamba_adaptive_00050.sbatch`

## In-house denoisers  (76)

### ✅ live-or-won (3)

- **Block3 spatial N2N v2 epoch 44 (block3_v2ep44)** — Retrained symmetric A→B / B→A sample-split N2N on block3p8_012 vs block3p8_456 arms; this is the high band of the band-split champion. It IS directio…
  - → 4/4 topology, amp 0.679, ROI-7 σ 59.4, bg σ 135.3, FP 10.15/silent cell. Bare-arm scores dip 0.8463/0.8433, σ 62.26/59.64, bg 135.99. Two measured defects: kernel never frozen (arm median h 0.964 px vs full recon 0.594 px, 1.62× wider) and only 37.5% photons/arm when 50% clears the same independence gate.
  - `key_results/METHOD_REGISTRY.md; key_results/METHODS_TRIED.md session 2026-08-05; memory b1-is-the-champion · /scratch/vsp7230/Voltage_Denoising/key_results/MET…`
- **two-branch v3 bs4 (approved by eye)** — Two-branch model: factorized TimeSformer temporal branch + Laine spatial blind-spot conv branch fused 1×1, blind-spot radius 4, epoch 0.
  - → THE FIRST OUTPUT THE USER APPROVED (2026-08-12), preferred over the quieter bs5, named by movie. 4/4 topology, amp 1.038–1.04, ROI-7 quiet σ 101.93, bg σ 54.4, FP 40.54/silent cell — the WORST FP in the project. Every 'CLOSED' verdict argued from FP is overruled by this.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/twobranch_v2/twobranch_v3_bs4/fp_gate_scores.json; /scratch/vsp7230/Voltage_Denoising/key_results/TW…`
- **twobranch_v3_bs4 epoch 0 - THE APPROVED RENDER** — Two-branch v3, factorized backbone, k4, bs_radius 4, spatial_pen 0.0, epoch 0 of 10.
  - → bgSigma17 54.4, amp 1.038, topology 4/4, FP 40.5 per silent cell. On 2026-08-12 the user approved this by eye on the 8-row ALL19_CROPS page - the first approved output since the whole band-split family was visually rejected - and preferred it over the quieter bs5. It also scores among the WORST FP in the project, whic…
  - `key_results/TWOBRANCH_CONFIG_LEDGER.md; memory twobranch-selector-picks-epoch0; figs/roi_panels/run12_00017_twobranch_v3_bs4_ROIpanel_CLEAN_full4400.mp4`

### 🔨 built-not-judged (5)

- **gain sweep with the A3 arm as high band** _(unclear)_ — Same crossover-sigma x high-band-gain grid but substituting the A3 Blind2Unblind arm for block3 as the high band, because A3 standalone had the best …
  - → 14 cells built (s in {1, 1.4}, g 0.40-1.00) under figs/roi7_explorer/bandsplit_gain_a3/. No promotion or acceptance verdict recorded in the sources read; the whole band-split family was visually rejected shortly after.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/gain_sweep_a3.sbatch; figs/roi7_explorer/bandsplit_gain_a3/`
- **sf_run12_lg_pen05 epoch 2 = FINAL_MODEL** — Two-branch, bs_radius 5, spatial_pen L2 0.5, 10-epoch schedule, checkpoint model_2.pth shipped to key_results/FINAL_MODEL/.
  - → BEST MEASURED CONFIG: bg sigma 9.7 on held-out 00017 at amplitude 1.029 and 4/4 topology, vs raw 486.7; FP 29.6; ROI-7 sigma 90.9 (first time the family moved IN-CELL noise; bs4 was 113.4, raw 138.4). Its bg-sigma-by-epoch is a U (14.17 / 11.42 / 9.73 / 11.71 / 11.44 / 10.94), minimum at epoch 2. *** IT HAS NEVER BEEN…
  - `twobranch-lever-sweep-spatial-pen.md, why-training-adds-invented-texture.md, banding-is-recon-not-denoiser.md · /scratch/vsp7230/Voltage_Denoising/key_results/…`
- **sf_ssl_fov{1..4}_splat (4 per-FOV SSL runs)** — The self-supervised arm of the same per-FOV deliverable pipeline (kriging recon -> SF SSL train+infer -> ViT SSL train+infer -> dF mp4), splat input …
  - → All four completed with model_11 + model_best.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_ssl_fov*/; jobs/dn_new_fov.sbatch, jobs/dn_splat_sf.sbatch`
- **sf_std_fov{1..4}_{splat,krig} (8 per-FOV runs)** — Per-FOV self-supervised standard TimeSformer for the 3-30-26 deliverables: one training per (FOV, reconstruction) pair on the lab splat and on a fres…
  - → All eight completed (model_11 + model_best + norm each) and produced denoised tifs + ROI-panel mp4s in figs/deliverables_3-30-26/denoised/. Shipped as deliverables, not as denoiser research.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_std_fov*/; jobs/dn_new_std.sbatch; memory deliverables-3-30-26.md`
- **SUPPORTFormer v1 (hole-conv blind spot + transformer temporal encoder)** — Faithful SUPPORT two-stream design with the temporal-context U-Net replaced by a ViT encoder over neighbour frames; SUPPORT's ConvHole2D spatial stre…
  - → Cancelled at ~epoch 4, NEVER SCORED. Superseded by v2/v3.
  - `supportformer.md, session-state.md`

### 🆕 untried-proposed (1)

- **arch_block3_s14** — An alternate block3 architecture variant fused at s=1.4.
  - → THE ONE METHOD GENUINELY OFF THE SIGMA-VS-AMPLITUDE FRONTIER: sigma 56.7, amp 0.811, FP 11.92, 4/4 — it DOMINATES smooth_s2 (58.5 / 0.730) on BOTH sigma and amplitude, losing only on FP, the gate now known to be backwards. Flagged 'should be re-examined before anything else on the board'. Never was.
  - `cellmincer-sigma-and-fp-are-one-property.md`

### 👁️⛔ visually-rejected (11)

- **band-split (sigma x gain) grid sweep** — Track C, zero GPU: out = gauss_t(low,s) + g*(high - gauss_t(high,s)), filling the (s,g) grid on tifs already on disk. 3 sigmas x 6 gains = 18 cells, …
  - → Exactly one cell passes all four gates: s2_g0.90 -- texture 1.021, ROI-7 sigma 52.76, FP 10.615, topology 4/4. Quietest 4/4 cell is s1_g0.80 at sigma 41.54 (FP 11.92, 3/4 gates). g<=0.70 drops to 3/4 topology everywhere. Grain falls ~3x faster than amplitude (elasticity 2.8-3.2). LANDMINE: the FP gate runs BACKWARDS o…
  - `/scratch/vsp7230/Voltage_Denoising/jobs/bandsplit_gain_sweep.sbatch; figs/roi7_explorer/bandsplit_gain/gain_sweep_table.md`
- **band-split fusion, UNMASKED smooth s1.4** — out = gauss_t(blind_TSF, 1.4) + (block3_v2ep44 - gauss_t(block3_v2ep44, 1.4)) -- a fixed 41.7 Hz frequency crossover between a clean-but-spike-killin…
  - → dip 0.9416/0.8602, roi7 sigma 58.25/56.91, bg median-px sigma 129.1, FP 10.615/silent cell, texture ratio 1.019x, topology 4/4, amp gain 0.713. Best-scoring family for a long time. Visual verdict: 'VERY GRAINY' (s1.4) and then 'still very noisy' (s2). The accept threshold for ROI-7 sigma is below ~56, lower than the f…
  - `/scratch/vsp7230/Voltage_Denoising/jobs/promote_smooth_bandsplit.sbatch; figs/roi7_explorer/bandsplit_smooth/*/fp_gate_scores.json`
- **band-split hybrid with TV / NL-means spatial residual** — Method 1 of the five-method push: replace the fast Gaussian in the residual branch of the ViT + spatial-denoised-residual hybrid with edge-preserving…
  - → USER REJECTED the look -- 'completely cooked', the residual stays grainy -- despite metrically beating the ViT (flicker 92.8 -> 37 at gauss sigma 1.0 down to 11.7 at sigma 4.0, keeping 74-94% detect). Dropped.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/hybrid_residual_00050.sbatch; memory five-method-denoiser-push`
- **band-split smooth crossover s1.4 (smooth_s1.4_v2ep44) — unmasked** — low = gauss_t(blind,1.4), high = block3_v2ep44 − gauss_t(block3_v2ep44,1.4); the unmasked band-split.
  - → 4/4 topology, amp 0.713, ROI-7 σ 56.9 (quiet 52.52), bg σ 129.09 (00017) / 129.11 (00005) median-pixel, FP 10.62/silent cell. Dip 0.9416 (00005) / 0.8602 (00017).
  - `/scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/bandsplit_smooth/smooth_s1.4_v2ep44/fp_gate_scores.json`
- **band-split smooth crossover s=1.4 (the old champion's core)** — Post-hoc frequency split, no training: low = gauss_t(blind_TSF, σ=1.4 frames) [42 Hz -3 dB], high = block3_v2ep44 - gauss_t(block3_v2ep44, 1.4), out …
  - → topology 4/4, dip retention 0.942/0.860, ROI-7 σ 56.8 (raw 138.7), FP 10.62 — fewer fabricated spikes than doing nothing. Canonical row smooth_bandsplit_s14: amp 0.713, bg σ 129.11/129.09. A brick-wall split leaves a boxy plateau artifact; the Gaussian crossover removed it AND improved every metric. User verdict on th…
  - `/scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/bandsplit_smooth/smooth_s1.4_v2ep44/fp_gate_scores.json; key_results/METHODS_TRIED.md Slide 9`
- **hybrid ViT + spatially-denoised residual** — Add a spatially denoised residual back onto the over-smoothed ViT output.
  - → Metrically beat ViT (flicker 92.8 -> 37 at gauss sigma 1.0, down to 11.7 at sigma 4.0, keeping 74-94% detect) but the USER REJECTED the look - 'completely cooked', the residual stays grainy. Dropped.
  - `memory five-method-denoiser-push, vit-look-and-hybrid-plan`
- **masked band-split d6f2.5 (masked_s1.4_v2ep44_d6f2.5) — the old champion** — Same band-split, with the high band pasted only inside ROIs dilated 6 px, feather 2.5.
  - → 4/4 topology, amp 0.713, ROI-7 σ 56.9, FP 10.62/silent cell. Background σ is estimator-dependent: 4.35 (00017) / 4.91 (00005) under median_pixel_sigma (quiet block, border-16), but 2.42 (00005) / 2.10 (00017) under succ-diff MAD with bg_dilate_px=8. Halves every spike (amp ~0.55–0.71). Dip 0.942/0.860 and ROI-7 σ 58.2…
  - `/scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/bandsplit_masked/masked_s1.4_v2ep44_d6f2.5/fp_gate_scores.json; /scratch/vsp7230/Voltage_Denoising/figs/r…`
- **smooth complementary band-split sigma=1.4 (smooth_s1.4_v2ep44)** — low = gauss_t(blind, 1.4 frames) + high = block3_v2ep44 minus its own matched low-pass; complementary by construction so the high path cannot fail to…
  - → 4/4 topology, dip 0.9416/0.8602, ROI-7 sigma 58.25/56.85, amp 0.713, bg sigma 129.1-129.67, FP 10.62 per silent cell (below raw's 12.69), ROI/background texture ratio 1.02x. The best spike/trace compromise ever measured - and the user's verdict was 'very grainy'.
  - `key_results/METHODS_TRIED.md Slide 9; key_results/METHOD_REGISTRY.md; key_results/ACTIVE_METHOD_COMPARISON.md`
- **smooth_s2 band-split** — Band-split with a wider σ=2 smooth crossover; the best-scoring method the project ever produced.
  - → FP 10.15/silent cell (best), texture ratio 1.02, amp 0.730, ROI-7 σ 51.65 quiet / 58.5 full, bg σ 133.1. User verdict 2026-08-11: 'still very noisy'. Third band-split variant rejected on grain — the accept threshold for ROI-7 σ is below ~56, lower than the family can reach.
  - `/scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/bandsplit_smooth/smooth_s2_v2ep44/fp_gate_scores.json; memory file smooth-s2-promoted.md`
- **smooth_s2 band-split (gain_s2_g1.00)** — The sigma=2 crossover band-split, the best-scoring band-split variant ever produced.
  - → FP 10.15, ROI/background texture 1.02, amp 0.730, 4/4 topology - and the user's verdict on 2026-08-11 was 'still very noisy'. Third band-split variant rejected on grain; the accept threshold for ROI-7 sigma is below ~56, lower than the family can reach.
  - `memory smooth-s2-promoted; key_results/METHOD_REGISTRY.md`
- **smooth_s2_v2ep44 (best-scoring method ever, rejected)** — Band-split with a σ=2 temporal crossover on the blind low band.
  - → Best-SCORING method the project ever produced: FP 10.15, texture ratio 1.02, amp 0.730, 4/4, ROI-7 σ 51.6, bg σ 133.26/133.11. User verdict 2026-08-11: 'STILL VERY NOISY.' Third band-split variant rejected on grain. Establishes the accept threshold for ROI-7 σ is BELOW ~56 — lower than the family can reach — and that …
  - `/scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/bandsplit_smooth/smooth_s2_v2ep44/fp_gate_scores.json; memory smooth-s2-promoted.md`

### ⛔ closed-negative (41)

- **A1 post-hoc Bayesian posterior (blind prior + raw measurement)** — Closed-form Gaussian posterior combining the blind prediction as prior mean with the raw frame as observation, variances from held-out silent frames.
  - → CLOSED NEGATIVE. The halo really is fixed (2.7 vs champion 82.2) but dip 0.717/0.520 vs the champion's 0.942/0.860 and FP 30.85 vs 10.62 (above the 21.00 that disqualified Block3 v1). Registry row: 4/4, amp 0.861, sigma 58.1, bg 30.5, FP 30.85.
  - `key_results/OPEN_DIRECTIONS.md section A1; figs/roi7_explorer/posterior_gated/posterior_gate_sweep.json; memory a1-posterior-closed-negative`
- **A1 post-hoc Bayesian posterior + gate sweep** — No training: out = mu_blind + w*(y_raw - mu_blind) with w = sig_p^2/(sig_p^2 + sig_n^2). Recalibration of the cross-arm matte that died in July, with…
  - → CLOSED NEGATIVE. The halo really is fixed (2.7 vs the champion's 82.2) and it still loses: dip 00017 0.520 vs champion 0.860, FP 30.85/cell vs 10.62. Gate decomposition: spatial extent is FREE (ext15 leaves dip exactly at 0.520/0.717 while halving bg 24.8->12.4); temporal persistence DESTROYS the spike (dip -> 0.241) …
  - `/scratch/vsp7230/Voltage_Denoising/jobs/posthoc_posterior.sbatch, jobs/posterior_gate_sweep.sbatch, jobs/posterior_diag.sbatch; key_results/OPEN_DIRECTIONS.md …`
- **A2 Laine predictive posterior** — Laine 2019's second idea: the network emits a predictive DISTRIBUTION p(x|context) from a radius-3 exact blind prior, combined in closed form with a …
  - → Amplitude works, noise fails: topology 4/4 and the 00017 2909-2911 peak-dip-peak preserved at mean amplitude gain 0.935 (the best on the decision table), but ROI-7 sigma 117.4, background pixel sigma 273.6, FP 21.92/silent cell (raw 12.69, unmasked smooth 10.62), ROI/background texture ratio 1.915x.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/laine_a2_predictive.sbatch (job 15450125); key_results/experiments/laine_a2/RESULTS.md`
- **A2 Laine predictive-distribution posterior (laine_a2_predictive)** — An 80.7k-param radius-3 exact-blind CNN emits Gaussian prior mean/variance; a fixed observation variance from independent block3 arms gives a closed-…
  - → Amplitude works, noise fails: 4/4 topology and the 2909-2911 event preserved at ampGain 0.935, but ROI-7 sigma 117.4, bg pixel sigma 273.6 (296.1 on 00005), FP 21.92 per silent cell, ROI/background texture 1.915x.
  - `key_results/METHOD_REGISTRY.md; key_results/experiments/laine_a2/RESULTS.md; key_results/OPEN_DIRECTIONS.md A2`
- **A3 Blind2Unblind (correlation-aware port)** — Retrain the high band with B2U's re-visible objective ||d_blind + beta*d_visible.detach()||^2 + eta*||d_blind||^2, beta=2 for the first 40% then ramp…
  - → Fused: roi7 full-trace sigma 108.39 (00017) / 109.06 (00005), topology 4/4, bg median-px sigma 409.4/450.8. Standalone it has the best dip (0.676 vs incumbent 0.588) and best amplitude (0.745 vs 0.713) but its fused ROI-7 sigma is 108.4 against the incumbent's 56.9 -- it keeps the spike and carries too much grain.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/blind2unblind_a3.sbatch; figs/roi7_explorer/bandsplit_a3/a3_blind2unblind/fp_gate_scores.json`
- **blind TimeSformer (temporal blind spot, sf_run12_yfloor_4400)** — 121M-param factorized TimeSformer predicting frame t from 8 neighbours with the centre frame entirely removed; the project's clean-looking baseline.
  - → Quietest movie ever produced and it destroys the spike: σ 8.03, noise_red 17.56×, spike_keep 38.73%, detect 0.667, spike SNR 15.22, FP 51.69/silent cell, topology 0/4, amplitude 0.462, dip retention 0.081. Fitted transfer H(0)=0.226, H(nyquist)=0.00046, FIR fit r²=0.182. Fitted kernel is a flat 8-tap boxcar of gain 0.…
  - `key_results/METHODS_TRIED.md Slides 4-5; key_results/METHOD_REGISTRY.md · /scratch/vsp7230/Voltage_Denoising/figs/run12_gt/run12_00017_scores.json; /scratch/vs…`
- **Block3 spatial N2N CNN v1 (sf_run12_block3_spatial_n2n_pilot)** — Same-frame spatial CNN with identity/centre path trained symmetrically A->B and B->A between independently reconstructed raw-sample arms.
  - → 4/4 topology, dip 0.920/0.857, ROI-7 sigma 84.2-84.3, bg sigma 83.3, amp 0.794, but FP 21.00 per silent cell - 65% MORE fabrication than doing nothing (raw 12.69). Adding the FP metric demoted this former champion.
  - `key_results/METHOD_REGISTRY.md; key_results/METHODS_TRIED.md Slides 7 and 9`
- **Block3 spatial N2N v1** — Same-frame spatial Noise2Noise CNN trained on independent guard arms, first version.
  - → dip 0.920/0.857 and 4/4 topology but FP/silent cell 21.00 vs raw input's 12.69 (+65%) -> DISQUALIFIED. Its ROI-7 sigma is 84.2-88.0, amp 0.794.
  - `session-2026-07-27-bandsplit-winner.md, maskfree-run12-flattens-spikes.md`
- **block3 spatial N2N v1 pilot (block3_v1)** — First sample-split spatial Noise2Noise on the block3p8 guard-band arms.
  - → 4/4 topology, amp 0.794, ROI-7 σ 84.2 (quiet 77.44), bg σ 83.3, FP 21.00/silent cell — DISQUALIFIED on FP (raw is 12.69). The canonical example of promoting on dip/σ alone.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/METHOD_REGISTRY.md; fp_gate 'v1_pilot' row present in every fp_gate_scores.json`
- **cm_bands (CellMincer band-split hybrids)** — Three band-split hybrids mixing CellMincer and block3 as low/high bands at σ 1.4, gain 1.0.
  - → cmlow_b3high: amp 0.711, 4/4, bg σ 135.81/140.37, FP 15.15 — the best of the three. blindlow_cmhigh: amp 0.558, 3/4, bg σ 112.01/146.63, FP 37.85. cmlow_cmhigh: amp 0.556, 4/4, bg σ 116.73/154.31, FP 40.15. None beats the block3-high champion.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/cm_bands/*/fp_gate_scores.json`
- **cross-arm Wiener gate sweep (20 variants)** — Wiener-gated add-back of the spike band, 20 parameter variants.
  - → Same failure as D2: the gate value at genuine events is only 0.218, so the output stays 78% blind. 0/4 topology at dip -0.35 to -0.52 despite reaching a beautiful σ 31.5.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/METHODS_TRIED.md Slide 8; jobs/wiener_rpca.sbatch`
- **cross-arm Wiener gate, 20-variant sweep** — Wiener-style gating of the same-frame residual onto the blind output.
  - → 0/4 topology across all 20 variants at dip -0.35 to -0.52 despite reaching per-pixel sigma 31.5. The gate value at genuine events is only 0.218, so the output stays 78% blind.
  - `key_results/METHODS_TRIED.md Slide 8; archive_superseded/roi7_explorer_PROJECT_MEMORY.md`
- **D1 footprint-supervised temporal demixing, binary mask arm (nmf_d1_mask)** — 19 fixed disjoint ROI columns + 19 annuli + mean-image illumination + degree-3 Legendre background, signed temporal least squares (49 columns, cond 5…
  - → 3/4 exact maxima (loses 00017 1651/1655), ampGain 0.634, ROI-7 sigma 56.9-57.15, bg 127.9, FP 13.69 per silent cell vs raw 12.69, texture 1.03x. Proven algebraically identical to ROI-mean-minus-fitted-background (max relative deviation 2.4e-6), so its entire content is the background model.
  - `key_results/NMF_CLOSURE.md; key_results/METHOD_REGISTRY.md`
- **D1 footprint-SUPERVISED temporal NMF** — Hand the anatomy over from roistack.tif and estimate ONLY the temporal component (SGPMD-NMF's actual structure, a linear estimation problem rather th…
  - → TRACE-ONLY NEGATIVE. Binary-mask D1: 3/4 exact maxima, ROI-7 sigma 56.9, amp gain 0.634, 13.69 FP/silent cell, texture 1.030x. Overlapping-PSF D1: 3/4, sigma 42.8, amplitude gain 0.483, 19.15 FP. Both lose the 1655 maximum and neither beats the annulus/direct trace on false positives. NOTE: the old fitted-pixel readou…
  - `/scratch/vsp7230/Voltage_Denoising/jobs/nmf_d1_footprint_supervised.sbatch; key_results/ACTIVE_METHOD_COMPARISON.md · /scratch/vsp7230/Voltage_Denoising/key_re…`
- **D1 overlapping-PSF arm (nmf_d1_psf)** — Each ROI dilated 3 px and weighted by the background-subtracted mean image so neighbouring footprints overlap and genuinely compete.
  - → 3/4 maxima, ampGain 0.483, ROI-7 sigma 42.78, FP 19.15, background sigma EXACTLY 0.00 and texture ratio 2.6e13 - it is a trace estimator painted over a still image, not a denoiser (coefficient/ROI-mean error 3.76e-7). The earlier 56.2 sigma / 14.00 FP render was a different quantity and was withdrawn.
  - `key_results/NMF_CLOSURE.md sections 3-4; key_results/METHOD_REGISTRY.md`
- **D1 post-hoc energy-gated add-back** — Gate the spike add-back on single-arm residual energy <d^2>.
  - → ~147 FALSE SPIKES PER SILENT CELL against the raw input's 0 in the same test. E[<d^2>] = Var(signal) + σ²/M, and that second term is an always-positive bias, so rectifying it manufactures events out of pure noise. Structural defect, not a threshold-tuning problem.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/METHODS_TRIED.md Slide 8 D1; memory raw-split-architecture.md`
- **D1 post-hoc energy-gated add-back (single-arm <d^2> gate)** — Paint spikes back onto the clean blind model wherever single-arm residual energy is high.
  - → REFUTED: ~147 false spikes per silent cell against raw's 0 in the same test. Structural, not a threshold problem - E[<d^2>] = Var(signal) + sigma^2/M, and rectifying that always-positive bias manufactures events out of pure noise.
  - `key_results/METHODS_TRIED.md Slide 8 D1; memory raw-split-architecture`
- **D2 cross-arm witness matte** — Fix D1's bias by gating on the CROSS-ARM product <d_A.d_B>, whose expectation is Var(signal) with no noise term — provably unbiased, verified E[E_hat…
  - → The movies look SUPERB, essentially blind-quality background — and all three score 0/4. matte 13x13x3: bg σ 7.5, ROI-7 σ 23.8/20.5, dip -0.022/-0.505. 17x17x3: 7.0, 24.0/20.5, -0.046/-0.521. 21x21x5: 6.1, 24.5/21.0, -0.043/-0.524. THE GATE IS UNBIASED AND IT NEVER OPENS: only 7.6% of the residual energy passes (mean w…
  - `/scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/block3_matte/matte_trace_scores.json; key_results/METHODS_TRIED.md Slide 8 D2`
- **D2 cross-arm witness matte (13x13x3, 17x17x3, 21x21x5)** — Provably unbiased gate on the cross-arm product <d_A . d_B>, used to blend block3 onto the blind output.
  - → Beautiful movies and 0/4 topology at every pooling size: matte 13x13x3 bg sigma 7.5, ROI-7 23.8/20.5, dip -0.022/-0.505; 17x17x3 bg 7.0, dip -0.046/-0.521; 21x21x5 bg 6.1, dip -0.043/-0.524. The gate never opens - only 7.6% of residual energy passes (mean weight 0.03, w>0.1 on 9% of pixels) so the output is blind plus…
  - `key_results/METHODS_TRIED.md Slide 8 D2; figs/roi7_explorer/block3_matte/matte_trace_scores.json`
- **D2 ROI-anchored localized semi-NMF** — Y_hp ~= C A + D B with adaptive A >= 0 localized to ROI supports, SIGNED voltage C, and explicit annular/global background components B,D -- combinin…
  - → NEGATIVE AS A DENOISER: 3/4 exact maxima, amplitude gain 0.643, ROI-7 sigma 56.95, 15.92 FP/cell, ROI/background grain 59.15x. The anchor 0.01/0.1/1, no-smoothing and raw-input controls do not rescue it. Useful as signed temporal demixing after another denoiser, not as a movie.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/nmf_d2_localized_seminmf.sbatch; key_results/experiments/nmf_d2/RESULTS.md · /scratch/vsp7230/Voltage_Denoising/key_res…`
- **D2 ROI-anchored localized semi-NMF (nmf_d2_seminmf)** — Y_hp ~= CA + DB with A>=0 localized to ROI supports (dilated 6 px), signed C, fixed 30-component background basis; 8 outer alternations of ridge LS a…
  - → 3/4 maxima, ampGain 0.643, ROI-7 sigma 56.89-56.95, FP 15.92 (17.46 on its own results-JSON ruler), ROI/background grain 59.15x on 00017 and 57.36x on 00005 - the same family as the rejected masked band-split (69.8x). Explains 15.75% of the band-split high-pass variance but only 0.66% of the RAW movie, where it RAISES…
  - `key_results/NMF_CLOSURE.md; key_results/experiments/nmf_d2/RESULTS.md`
- **D3 unsupervised NMF for footprint discovery** — Rank sweep (30/60/120) of NMF on the high-passed rectified movie, asked to DISCOVER cell footprints without hand-drawn ROIs -- motivated by the misse…
  - → CLOSED, MEASURED. 1 of 19 labelled ROIs recovered at EVERY rank (rank30: 3 components survive, 373 iterations; rank60: 2 survive, 155 iterations; rank120: 4 survive, 2 iterations). Rank-60 explains only 21.4% of variance. Per-ROI mass enrichment 1.42–2.51× for 17 of 19 ROIs; the two exceptions are the positive control…
  - `/scratch/vsp7230/Voltage_Denoising/jobs/nmf_demix.sbatch (job 15196763); key_results/OPEN_DIRECTIONS.md section D3 · /scratch/vsp7230/Voltage_Denoising/figs/ro…`
- **de-flicker post-processing sweep (incl. Kalman)** — Apply each de-flicker method (median3, Kalman with a gain parameter, etc.) to an already-denoised movie, then score + render a ROI-waveform mp4 per m…
  - → Closed by the frequency analysis: flicker is broadband below 0.8 Hz, de-cardio is a near no-op and a ~2 Hz high-pass is the real fix. de-flicker med3 / Kalman are on the KILL-spike list.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/deflicker_sweep.sbatch, jobs/kalman_one.sbatch; memory flicker-decardio-broken`
- **E2 post-hoc frame interpolation** — 4× linear temporal interpolation as a way to recover sub-frame spike structure.
  - → CLOSED: 4x linear interpolation moved the ROI-7 peak 1445.9 -> 1412.5, losing 2.3%. No learned interpolator can do better in principle - the noise is temporally WHITE (silent-frame autocorr lag 1-4 = +0.012, +0.003, +0.001, -0.001), so there is no temporal correlation to exploit, and every centre-excluding interpolato…
  - `key_results/OPEN_DIRECTIONS.md section E2; memory context-cannot-predict-spikes · /scratch/vsp7230/Voltage_Denoising/key_results/OPEN_DIRECTIONS.md section E2`
- **guard02 spatial N2N** ⚠️**VERIFIER-FLAGGED** — Sample-split N2N on the guard4_0 / guard4_2 arm pair.
  - → 3/4 topology, ROI-7 sigma 170.8, absolute retention 0.765. bg sigma is 92.6 (00005) / 98.6 (00017) under estimator A (background_sigma_scores.json), cell sigma 132.0/134.9. The '91.7' in circulation is the scoreboard_table.txt sigBG column, a different ruler — do not pair it with the 98.6.
  - `/scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/bandsplit_rescue/scoreboard_table.txt; .../full_movies/background_sigma_scores.json`
- **nmf_d1 (footprint-supervised NMF demixing)** — D1 of the NMF closure campaign: footprint-supervised demixing, two variants (demixed band-split and PSF band-split).
  - → nmf_d1_mask: amp 0.634, 3/4, bg σ 127.9/127.91, FP 13.69. nmf_d1_psf: amp 0.483, 3/4, bg σ 0.00/0.00 (fully synthesised background), FP 19.15. Both break topology. CLOSED NEGATIVE as a denoising improvement.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/nmf_d1/method_d1_{demixed,psf}_bandsplit/fp_gate_scores.json; jobs/nmf_d1_footprint_supervised.sbatch`
- **nmf_d2 (adaptive localized semi-NMF)** — D2 of the NMF closure: adaptive localized semi-NMF.
  - → amp 0.643, 3/4, bg σ 0.70/0.71, FP 15.92. Ultra-quiet by synthesising the background, breaks topology. CLOSED NEGATIVE.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/nmf_d2/method_primary/fp_gate_scores.json; jobs/nmf_d2_localized_seminmf.sbatch`
- **PMD / low-rank (local_pmd.py; trefide never cloned)** — The core of Penalized Matrix Decomposition without the TV/spline penalties - overlapping 32x32 spatial patches, per-patch SVD truncated at the Gavish…
  - → RUN AND SCORED: PMD / local low-rank = 11.7x noise reduction at ~1% spikes kept; SVD rank-1 (Gavish-Donoho) ~4x at ~0% - both flat. Structural reason: a 1-frame spike IS the discarded variance tail, so low-rank truncation kills it by construction. This is the measurement that closes the whole low-rank family (SVD, PMD…
  - `/scratch/vsp7230/Voltage_Denoising/local_pmd.py; memory denoising-results.md; key_results/DEEP_RESEARCH_BRIEF.md:200`
- **R2R (recorrupted2recorrupted) alpha arms** — Three recorruption strengths of a same-frame spatial N2N: alpha=1.0 (the CONTROL -- reproduces the plain A->B objective exactly, so it measures the f…
  - → a100: dip 0.805, roi7 sigma 60.1, FP 8.92/silent cell vs raw 12.69 -- the first model to fabricate FEWER events than its own input, 4/4 topology. a050: highest 00017 retention measured (0.932) but sigma 98.2 and 3/4 topology. a025: sigma 128.5 vs input 137.4 (barely denoising), 2/4 topology. a050/a025 were called dead…
  - `/scratch/vsp7230/Voltage_Denoising/jobs/render_r2r_panel.sbatch, jobs/render_r2r_alpha_panels.sbatch`
- **sf_run12_a3_blind2unblind** — A3: Blind2Unblind ported to spatially correlated noise, retraining the band-split HIGH band with B2U's re-visible objective ||d_blind + beta*d_visibl…
  - → a3_blind2unblind: amp 0.745, 4/4, bg σ 450.78 / 409.35, ROI-7 σ 102.8, FP 11.54. Barely denoises. Its own gain sweep (bandsplit_gain_a3, 13 variants s1/s1.4 x g0.40-1.00) spans amp 0.572-0.717 at bg σ 154-386 — the whole family sits far above the champion's noise.
  - `/scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/bandsplit_a3/a3_blind2unblind/fp_gate_scores.json; figs/roi7_explorer/bandsplit_gain_a3/; jobs/blind2unbl…`
- **sf_run12_laine_a2_predictive** — A2: Laine 2019 full retrain — the network emits a predictive DISTRIBUTION p(x|context) rather than a point estimate, combined with the noise model p(…
  - → Topology 4/4 and the 00017 2909-2911 peak-dip-peak preserved at amp 0.935 — the AMPLITUDE half works. But ROI-7 σ 117.4, background pixel σ 273.58, FP 21.92/silent cell (raw 12.69, unmasked smooth 10.62), ROI/background texture ratio 1.915x. Its precision sweep (pvs000/0125/025/050/100) trades amplitude against noise …
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/laine_a2/{method_posterior_armavg,precision_sweep/*}/fp_gate_scores.json; key_results/experiments/la…`
- **sf_run12_tgn2n_tcnn (temporal guard-N2N, TCNN)** — C4: temporal guard-band N2N with a centre-VISIBLE temporal CNN, k=4. 84 checkpoints.
  - → amp 0.661, topology 3/4, bgσ17 78.66, ROI-7 σ 22.4-22.8, FP 12.69, dip retention 0.023. Clean and EMPTY — one of the five formulations that land on the same wall at σ ~22.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_tgn2n_tcnn/{scores,fp_gate_scores}.json`
- **sf_run12_tgn2n_vit (temporal guard-N2N, ViT)** — Same temporal guard-N2N with a ViT temporal backbone, k=4. 78 checkpoints.
  - → amp 0.560, topology 3/4, bgσ17 230.55, FP 9.38. Worse than the TCNN version on every axis except FP.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_tgn2n_vit/{scores,fp_gate_scores}.json`
- **sf_run12_yfloor_4400 (blind TimeSformer headline)** — The run12 blind TimeSformer trained on the FULL 4400-frame adaptive_yfloor recon, train 00001-16 / hold 00017, 12 epochs. This is the pre-ROI checkpo…
  - → Beautiful movies, ROI-7 σ 21.9 vs raw 138.7 (6.3x) — the only output anyone judged visually satisfactory — and it DESTROYS the spikes: dip retention -0.249 / -0.608, topology 0/4. Scored as blind_tsf_negative: amp 0.462, 0/4, bgσ17 5.25, FP 53.5. Its fitted temporal kernel is a flat 8-tap boxcar, gain 0.497, first nul…
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_yfloor_4400/; sf_run12_yfloor_4400_splataligned_to_session/fp_gate_scores.json; key_res…`
- **spike_preserve_run12 (training-free add-back)** _(unclear)_ ⚠️**VERIFIER-FLAGGED** — Training-free spike-preserve: detect at 4.5σ on the raw recon (distance 4, medwin 91, pool 5, edge_pad 1) and add the masked spike back on top of the…
  - → The closure is by family analogy, not by measurement of this method: it was never put through score_spatial_n2n_v2.py and has no fp_gate_scores.json. Its own report does flag the risk — `"silent_bit_identical": false`, i.e. it modified all ten silent ROIs — but nobody counted the fabricated events. Call it 'unscored o…
  - `/scratch/vsp7230/Voltage_Denoising/jobs/spike_preserve_run12.sbatch; spike_preserve_run12.py; figs/roi7_explorer/preserve_00017_report.json`
- **SUPPORTFormer v3 / blind TimeSformer (model_v3.py, sf_v3a_fact)** — ViT-style temporal query-decoder over neighbour frames, centre frame dropped entirely (ctx = cat(x[:,:center], x[:,center+1:])), factorized (TimeSfor…
  - → THE PROJECT'S CLEANEST-LOOKING OUTPUT and a structural dead end. It is DeepInterpolation, not SUPPORT — the architecture the SUPPORT paper was written to refute. Dip retention -0.249/-0.608, topology 0/4, 0 of 25 peak-dip-peak events kept (8 ghosted +-1 frame, 17 lost). bg sigma 6.2/5.5, ROI-7 sigma 21.9. User: 'looks…
  - `spike-smoothing-mechanism.md, session-2026-07-27-bandsplit-winner.md, blind-model-is-a-boxcar.md`
- **swap the band-split high band to r2r_a100** — Replace block3_v2ep44 with the R2R alpha=1.0 arm as the high band at sigmas 1.0/1.4/2.0, on the argument that R2R standalone is quieter than Block3 v…
  - → CLOSED, not an upgrade. Composite comparison: r2r wins 00005 dip by +0.010 (0.9514 vs 0.9416), LOSES 00017 dip by -0.031 (0.8296 vs 0.8602), ties roi7 sigma (56.84 vs 56.85), loses bg sigma (133.58 vs 129.67) and ties FP exactly (10.615/cell, 138 total). The earlier 'strictly better' claim had read only the 00005 colu…
  - `/scratch/vsp7230/Voltage_Denoising/jobs/build_r2r_bandsplit.sbatch; key_results/OPEN_DIRECTIONS.md section C4`
- **temporal ViT / MAE-ST family (temporal, multitask, VideoMAE-pretrained)** — Temporal blind-spot ViT denoisers, with a multitask variant adding a spatial blind spot.
  - → Over-smoothing: temporal-100 38.6x noise reduction / 6.8% spike kept / detect 15.6%; +VideoMAE-pretrain 27.0x / 7.5%; multitask+pre 42.5x / 3.4% / spk-SNR 1.72 / detect 12.5%. The 'glowing spikes' look is spike-blind by design. Family table lists temporal ViT at 0.1% retention.
  - `memory denoising-results, denoiser-menu-spike-axis`
- **unsupervised NMF for footprint discovery (D0/D3, ranks 30/60/120)** — Nonnegative low-rank factorisation of the high-passed rectified movie asked to discover the cell footprints.
  - → CLOSED: 1 of 19 labelled ROIs recovered at every rank; rank 60 explains only 21.4% of variance; per-ROI mass enrichment 1.4-2.5x for 17 of 19, with ROI 7 at 9.8x and ROI 0 at 4.4x - it finds exactly the cells with activity. Temporal L1 (1e-6, 1e-5) changed nothing. Two bugs not to repeat: sklearn tol is relative to th…
  - `key_results/OPEN_DIRECTIONS.md D3; key_results/NMF_CLOSURE.md; figs/roi7_explorer/nmf_demix.py`
- **ViT temporal blind-spot (MAE-ST, vit_splatted_aligned_100)** ⚠️**VERIFIER-FLAGGED** — ViT-Base (768/12/12) spatio-temporal masked autoencoder predicting the noisy CENTRE frame from 8 temporal neighbours; the whole centre frame is hidde…
  - → 27-42x noise reduction and 3-8% spike keep / 12-16% detect are correct (denoising-results.md full-movie 48-spike rescore: temporal-100 38.6x/6.8%/15.6%, +pretrain 27.0x/7.5%/15.6%, multitask 42.5x/3.4%/12.5%). But 'spk-SNR ~1.2' comes from the earlier [600,1000] 8-spike window, which the SAME memory file explicitly su…
  - `denoising-results.md, vit-look-and-hybrid-plan.md, visual-judgment-rule.md`
- **ViT variants on old FOV (vit_temporal / vit_pre / vit_mt)** — Three ViT denoiser configurations scored on acq 00050 against 48 GT spikes.
  - → All three annihilate the spike: vit_temporal σ 0.2700, noise_red 38.59×, spike_keep 6.8%, detect 15.6%; vit_pre σ 0.3864, 26.96×, 7.5%, 15.6%; vit_mt σ 0.2454, 42.47×, 3.4%, 12.5%, spike SNR 1.72 (below raw's 3.69).
  - `/scratch/vsp7230/Voltage_Denoising/results/frontier_denoisers_00050.txt`

### 📦 superseded (14)

- **bandsplit_block3_fc45** — A band-split variant used as the Pareto reference that dominated the R2R alpha 0.5 arm.
  - → Retention 1.032/1.017 at ROI-7 sigma 81.9/78.4 and pixel sigma 158.7/154.4 - higher retention, lower trace noise and 3.8x lower pixel noise than r2r a050.
  - `archive_superseded/roi7_explorer_PROJECT_MEMORY.md; provenance-only`
- **blind TimeSformer on run12 adaptive_yfloor, full 4400** — v3 factorized blind TimeSformer trained on ALL 4400 frames of the de-striped run12 headline recon (the prior sf_run12_yfloor capped at --max_frames 2…
  - → model_11 is the pre-ROI blind checkpoint used as the warm start for the whole mask-free line. Measured character: centre_tap +0.000, H(220)/H(0) = -0.332 (it INVERTS a 220 Hz doublet), bg sigma 3.85; the fitted kernel is a flat 8-tap boxcar, gain 0.497, null at 49 Hz. Standalone it scores 0/4 topology and 53.54 FP per…
  - `/scratch/vsp7230/Voltage_Denoising/jobs/sf_run12_yfloor_4400.sbatch, jobs/sf_run12_yfloor.sbatch; jobs/bandsplit_gain_sweep.sbatch header`
- **Block3 v2 @ep44 (B1 sample-split N2N)** — SpatialResidualCNN width 64 depth 10 (21x21 RF), symmetric A->B / B->A same-frame N2N on the block3p8 guard-band arms. THIS IS the champion band-spli…
  - → dip 0.846/0.843, ROI-7 sigma 59.6, FP 10.15-11.00, 4/4. Epoch ladder over 62 checkpoints shows ep44 is a GENUINE peak (dip 0.782/0.593/0.698/0.651/0.842/0.881/0.800 at ep 2/4/8/15/30/44/60) — the disk crash accidentally stopped the run at the best checkpoint, and the 'early epoch is better' hypothesis is REFUTED. Two …
  - `b1-is-the-champion.md, session-2026-07-27-bandsplit-winner.md`
- **raw_tsf (TimeSformer on raw pre-splat data)** — TimeSformer trained directly on the RAW scan stream before reconstruction (k 4, frame_stride 8), rather than on a reconstructed movie.
  - → model_3.pth + denoised_raw_00050.tif produced. Notable because the +0.931 fast-axis noise correlation lives in the RAW domain and essentially no other model in this project has ever trained there — relevant to the untried anisotropic blind-spot direction.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/raw_tsf/; jobs/raw_tsf_splat_00050.sbatch`
- **sf_run12_block3_spatial_n2n_pilot (Block3 v1)** — Guard-arm sample-split N2N (C2): split raw photon samples into two arms sharing zero noise using a guard band (n%4==0 vs n%4==2, discarding the bound…
  - → The old 'champion': dip retention 0.920/0.857, topology 4/4, ROI-7 σ 84.3 — and FP 21.00 per silent cell, i.e. 65% MORE fabrication than the raw input's 12.69. Adding the FP metric demoted our own prior best. Canonical row: amp 0.794, 4/4, bgσ17 83.27, FP 21.0.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_block3_spatial_n2n_pilot/fp_gate_scores.json; key_results/METHODS_TRIED.md Slide 7`
- **sf_run12_block3_spatial_n2n_v2 (Block3 v2, 60 epoch)** — The full 60-epoch guard-band sample-split N2N on the 94 GB corpus (16 acq, 00017 held out, 128 chunks, 65,536 frames, --pair block3, event-exclusion …
  - → Epoch 44 is the deliverable and IS the band-split champion's high band. block3_v2ep44: amp 0.679, 4/4, bgσ17 135.34, FP 10.15. Two documented defects: the arm reconstruction kernel was never frozen (arm median h 0.964 px vs the full recon's 0.594 px, 1.62x wider), and each arm keeps only 37.5% of photons when a 50% br…
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_block3_spatial_n2n_v2/ and _v2_ep44/{scores,fp_gate_scores}.json; memory b1-is-the-cham…`
- **sf_run12_eodclean_adaptive_sharp_b** _(unclear)_ — run12 TimeSformer trained on the EOD-cleaned adaptive_sharp recon stage (before the yfloor/destripe recon became canonical).
  - → model_11 + model_best + denoised_00017.tif + an early-epoch preview. No canonical scoreboard row; superseded by the adaptive_yfloor lineage.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_eodclean_adaptive_sharp_b/; jobs/sf_run12_eodclean.sbatch`
- **sf_run12_guard02_spatial_n2n_pilot** _(unclear)_ — Guard-band-02 corpus pilot for the spatial N2N family (best.pt + last.pt + both inferred acqs + training_report.json).
  - → Produced movies and a training report but no fp_gate_scores.json — never put on the canonical scoreboard.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_guard02_spatial_n2n_pilot/`
- **sf_run12_yfloor (pilot, sub-4400)** _(unclear)_ — First run12 adaptive_yfloor blind TimeSformer pilot before the full 4400-frame run.
  - → Only model_0 + model_best on disk; superseded within days by sf_run12_yfloor_4400. No scoreboard row.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_yfloor/; jobs/sf_run12_yfloor.sbatch`
- **sf_v3a_fact (factorized TimeSformer, old FOV acq00050)** — The founding factorized-backbone SUPPORTFormer/TimeSformer run on the old-FOV splatted_aligned data, 12 epochs, dim 768 / depth_tf 12 / heads 12 / pa…
  - → 6 checkpoints + inferred movies for splat, idw and kriging inputs. This is the architecture the whole in-house lineage descends from. Scored elsewhere as the temporal-blind end of the frontier: 27-42x noise reduction at 3-8% spike keep.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_v3a_fact/; jobs/sf_v3fact_00050.sbatch; memory timesformer-factorized-runs.md`
- **sf_v3a_fact_adaptive_sharp family (7 dirs)** — The factorized TimeSformer on the adaptive_sharp recon, with seven arms: plain, _adv (adversarial), _mc and _mc_dt440_med5 (motion-corrected, dt 440,…
  - → Five produced checkpoints and movies; _gated_spkw3_adv and _gated_spkw3_p62 hold ONLY norm.npz (aborted / cancelled cross-account duplicates). The p60/p62 suffixes are SLURM account labels (pr60_tandon_priority / pr62_general), not method differences. None entered the run12 scoreboard.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_v3a_fact_adaptive_sharp*/; jobs/sf_adaptive_sharp_{train_1gpu,train_ddp,mc_train_ddp,mc_dt440…`
- **SUPPORTFormer v2 (ViT-Base + Laine rotated half-plane blind spot, 91.8M)** — Stream A = ViT-Base warm-started from VideoMAE; Stream B = Laine et al. 2019 rotated-half-plane blind spot over 4 rotations + 1x1 mix.
  - → 1.32x noise / 64.1% detect / 70.9% spike keep — landed in the spike-keeper zone with a weak noise cut. ROOT CAUSE FOUND: its blind spot LEAKED — shift_down(x,1) excludes only the centre while the measured noise autocorr is lag-1 0.27h/0.22v (dead by lag-2), so the net rebuilt ~1/4 of the centre's noise from correlated…
  - `supportformer.md, session-state.md`
- **two-branch v1 pilot (TimeSformer + Laine spatial-blind, bs_radius 2)** — 121.35M params: the proven centre-frame-excluding temporal TimeSformer PLUS a Laine spatial-blind branch that DOES see the centre frame, pointwise 1x…
  - → THE AMPLITUDE PROBLEM SOLVED, THE NOISE FLOOR PROBLEM REPLACED IT. Keeps 68-134% of amplitude (blind: 33-57%) and 106-111% of event energy at 2.53x noise / 57.1% keep — but its noise floor is 57.7 counts vs blind's 14.5 (4x worse), so the same event reads 17.6 sigma instead of 36.6. That 4x IS the 'jittery' look. CONF…
  - `spatial-blind-two-branch-result.md`
- **two-branch v2 bs3 (10-epoch full sweep)** — The two-branch model at bs_radius=3, all 10 epochs inferred and scored.
  - → CLOSED ON FP AT THE TIME (later overruled): FP 27.92 (ep0) monotonically down to 14.46 (ep9), SATURATED by ep6 — the best possible checkpoint is still ~14% worse than not denoising (raw 12.69). bg sigma rises monotonically 97.1 -> 154.5 and centre tap climbs 0.597 -> 1.079 (past 1.0 = the blind spot LEAKS and the mode…
  - `twobranch-selector-picks-epoch0.md`

### ❓ unknown (1)

- **sf_spk_fov1_olf_splat / sf_spk_fov4_vis_splat (ABORTED)** — Spike-preserving arm of the per-FOV deliverable pipeline (--spike_w 4.0 --l1_frac 0.5, 12 epochs).
  - → BOTH hold ONLY norm.npz — the training never produced a checkpoint. The sbatch header records that an earlier generation of these jobs was killed by a relative-symlink bug; these two never recovered.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_spk_fov{1_olf,4_vis}_splat/; jobs/dn_new_spike.sbatch`

## Architecture variants  (132)

### ✅ live-or-won (3)

- **sf_run12_twobranch_v3_bs4 (THE APPROVED RENDER)** — Two-branch v3, bs_radius 4, 10 epochs, spatial_pen 0. Epoch 0 is the checkpoint the user approved by eye on 2026-08-12 — the first approval since the…
  - → ep0: bgσ17 54.4, amp 1.038, 4/4, FP 40.5 — one of the two worst FP scores in the project, which overturned every prior 'CLOSED' verdict that had been argued from FP. He preferred bs4 over the quieter bs5, named by movie. This is the visual reference every later row must beat by eye. model_0..9 + model_selected.pth exi…
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_twobranch_v3_bs4/; key_results/experiments/twobranch_v2/twobranch_v3_bs4/fp_gate_scores…`
- **two-branch bs_radius series (bs4, bs5)** — Widen the Laine half-plane blind spot from 3 to 4 and 5 rows (the ONE knob; it already acts purely along y, so the 'anisotropic ring' fix was already…
  - → THE LEAK HYPOTHESIS CONFIRMED — centre tap runaway is killed (bs3 reaches 1.079, bs4 tops at 0.773, bs5 is FLAT 0.587-0.653). Background grain improves 3.2x monotonically (bg sigma 00017: 97.1 -> 54.4 -> 30.2), corroborated outside the metric set by ROI-panel encodes shrinking 133 -> 94.6 -> 62.9 MB at fixed CRF. FP g…
  - `twobranch-selector-picks-epoch0.md, the-grain-vs-spike-frontier.md`
- **twobranch_v3_bs4 (the approved render)** — Two-branch, bs_radius 4, 10-epoch run; the movie the user approved by eye on 2026-08-12 was rendered from EPOCH 0 OF 10 (md5-verified: model_selected…
  - → bgsigma17 54.4, amp 1.038, topology 4/4, FP 40.5/silent cell (the WORST FP in the project). First approved output since the entire band-split family was visually rejected. User preferred it over the quieter bs5 (bgsigma17 30.2, amp 0.999, 4/4, FP 49.2). Per-epoch bg sigma bs4: 54.40/54.71/55.90/65.31/.../75.44; bs5: 3…
  - `/scratch/vsp7230/Voltage_Denoising/jobs/twobranch_long_run.sbatch header (md5s); key_results/TWOBRANCH_CONFIG_LEDGER.md`

### 🔨 built-not-judged (4)

- **26M-parameter finish-line Restormer attention run** — Standard-size Restormer taking (A, blind T, A-T) and emitting A + correction, trained symmetric N2N on all 17 acquisitions with the four scored event…
  - → NEVER LANDED - preprocessing completed but no training checkpoint was ever produced. It is untested, not refuted.
  - `key_results/METHODS_TRIED.md Slide 11 item 6; archive_superseded/roi7_explorer_PROJECT_MEMORY.md`
- **cross-fit mask-free raw residual (motion-regressed)** — Held-out raw residual maps with motion regression, no ROI footprint multiplied into the output; ROIs only nominate diagnostic tiles and temporal matc…
  - → At the selected operating point (combined threshold 5.5, half threshold 2.0, motion limit 2.0 px): silent trigger total 0, active triggers 14, anchor coverage 11/14 (78.6%), event-complex coverage 8/8 (100%). Selection swept 90 settings maximising complex-then-anchor coverage among zero-silent-trigger settings.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/raw_sample_oracle/run12_00017_crossfit_maskfree_report.json; .../run12_00017_raw_crossfit_motion_aud…`
- **spikeonvit (frozen ViT + trainable gated Laine spike head)** _(unclear)_ — Stage A: freeze the proven-smooth sd5963 ep99 ViT, train only a 0.10M-param gated Laine spike head on top; optional Stage B low-LR joint unfreeze.
  - → LAUNCHED (job 10261686). NO SCORE RECORDED. Conceptually superseded by the two-branch model, which is the same idea trained jointly.
  - `session-state.md, supportformer.md`
- **v3c conv decoder (patch head -> bilinear-upsample + 3x3 conv)** _(unclear)_ — Replace the ViT patch Linear head + _unpatchify with a dense conv decoder to remove patch-boundary seam jitter (every patch-ViT sits at jit_global 0.…
  - → BUILT AND LAUNCHED (sf_v3c_spike, job 10303445) as a clean A/B vs sf_v3a_spike. NO RESULT RECORDED anywhere in memory.
  - `supportformer.md`

### ⚠️ confounded-inconclusive (1)

- **cross-arm Wiener matte (⟨d_A·d_B⟩ weighting)** — Build a per-pixel weight w = relu(S − λ·σ_null)/⟨d_A²⟩ from the cross-arm product S = ⟨d_A·d_B⟩ over a spatial pooling window, and use it to add the …
  - → Verdict recorded as 'PROCEED, with one named casualty'. Recommended window 25×25×1; irreducible floor E[S]/E[dA²] 0.0066, w_mean on silent pixels 0.0134, rectification bias 0.0068 (rect/floor 1.03). Single-arm bias sits at 11.6 null-σ while the cross-arm mean is 0.076 null-σ — the cross-arm estimator is the correct on…
  - `/scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/crossarm_wiener/RECOMMENDATION.json; .../step6_fp.json; /scratch/vsp7230/Voltage_Denoising/figs/roi7_expl…`

### 🆕 untried-proposed (8)

- **A6 conditional blind-spot network (continuous centre visibility)** _(asserted)_ — One network conditioned on a continuous visibility/reliability variable spanning the blind-to-visible axis.
  - → Speculative, never implemented. Named risk: without calibrated uncertainty it simply learns the MSE-average compromise that already failed.
  - `key_results/OPEN_DIRECTIONS.md A6; key_results/METHOD_ARCHITECTURE_LOSS_TABLE.md · /scratch/vsp7230/Voltage_Denoising/key_results/OPEN_DIRECTIONS.md section A6`
- **Anisotropic (structN2V) blind spot** _(asserted)_ — PROPOSED, NEVER TRIED. Upstream SUPPORT ships bs_size=[1,19] — a 1 px tall, 19 px wide horizontal blind LINE — at three call sites, a deliberate over…
  - → NOT RUN. We pay signal on the clean (slow) axis while still leaking on the dirty (fast) one. Two caveats on the record: structN2V's criterion is that the mask cover the SUPPORT of the autocorrelation, not its lag-1 value, so if recon really is dead by lag-2 then bs_radius 5 already covers it and the recon-domain win m…
  - `memory anisotropic-blind-spot-never-tried.md; /scratch/vsp7230/Voltage_Denoising/denoise/SUPPORT/colab/functions.py:46,134,210; denoise/SUPPORT/model/SUPPORT.p…`
- **attack the band-split's low band** — Replace the blind low band, which is what sets the composite's false positives.
  - → Never done, and the measurement that motivates it is decisive: swapping the high-band arm changed standalone FP from 8.92 to 21.00 and left the split's FP at 10.62, identical to three significant figures. Any attempt to cut FP in the split must change the low band.
  - `key_results/METHODS_TRIED.md Slide 12; key_results/OPEN_DIRECTIONS.md C4`
- **CIVET (synthetic-injection contrastive)** _(asserted)_ — Runner-up of the 6-proposal architecture design workflow: train a discriminator on synthetically injected spikes.
  - → NEVER BUILT. Lost to RAW-SPLIT/GW because only the latter's anti-hallucination guarantee is a LOSS OPTIMUM rather than a tuned gate.
  - `raw-split-architecture.md`
- **correlation-conditioned probabilistic fusion model (recommended synthesis)** _(asserted)_ — Temporal prior encoder emitting mu/var, a radius-3 Laine/U-Net same-frame branch, an independent-arm centre measurement with var_obs, autocorrelation…
  - → Designed, never built. Explicitly not a third large backbone; the named risks are overconfident prior variance, noise-model mismatch, and the fusion head shrinking the rare branch (which is exactly what killed the learned fusion at coefficient 0.105).
  - `key_results/ARCHITECTURE_METHOD_TRANSFER_AND_ARTIFACT_STATUS_20260806.md section 6; key_results/METHOD_ARCHITECTURE_LOSS_TABLE.md section C`
- **H0/H1 log-likelihood-ratio spike detector on the reconstructed movie** _(asserted)_ — Put the intelligence in statistical detection rather than learned denoising, as two independent 2026 top-tier 2P-voltage papers do (FlatMux uses Cell…
  - → PROPOSED, NOT BUILT. Argued to be 'a better week than another spatial_pen sweep' because it emits the FP/FN numbers our scoreboard lacks instead of a sigma that runs backwards. Notable that both papers use NO learned denoiser at all.
  - `no-post-support-sota-wave.md`
- **posterior sampling instead of the conditional mean (GAP / perception-distortion)** _(asserted)_ — Replace the mean estimator with a shot-noise posterior sampler (GAP, Krull WACV 2024), on the Blau-Michaeli argument that mean-distortion and percept…
  - → PROPOSED, NOT BUILT, AND FLAGGED RISKY — pushing toward the perceptual end is exactly what hallucinates coherent texture (it also explains why more training invents flicker), and a sampler can hallucinate spikes. spatial_pen is characterised as an ad hoc traversal of this known frontier.
  - `flattening-is-the-l2-optimum.md`
- **RAW-SPLIT/GW (guarded cross-half N2N on pre-splat samples)** — Within a cell region, split its RAW scattered photon samples into halves A/B sharing zero noise (guard the lag-1 fast-axis correlation), use the cros…
  - → KILL-SWITCH PASSED EMPIRICALLY: on silent samples lag1 +0.328 (guarded/dropped), lag2 +0.040, lag>=3 -0.004, cross-line -0.007; sqrt(M) pooling law slope -0.84 (ideal -1); sigma_null 126 with worst silent excursion 6.5 sigma vs ROI5 spike 23 sigma -> ~8 sigma threshold gives 0 silent FP, categorically unlike the refut…
  - `raw-split-architecture.md`

### 👁️⛔ visually-rejected (5)

- **band-split smooth crossover s=1.4 (smooth_s1.4_v2ep44)** — out = gauss_t(blind, sigma=1.4 frames) + (block3 - gauss_t(block3, 1.4)) — complementary by construction, no ringing.
  - → The best DEFENSIBLE denoiser of its era: dip 0.942/0.860, 4/4 topology, ROI-7 sigma 56.8, FP 10.62 vs raw 12.69. Beats Block3 v1 on retention AND noise AND fabrication at once. VISUALLY REJECTED by the user: 'very grainy'. Amplitude ~0.55 — it halves every spike.
  - `session-2026-07-27-bandsplit-winner.md, the-grain-vs-spike-frontier.md`
- **gated_spatial three-variant wave (architecture / event-loss / context-aug)** — Bounded blind-safe spatial fusion out = temporal + gate*residual_scale*tanh(spatial_correction) with a frozen temporal trunk (102,337 of 121M params …
  - → Held-out 00017: architecture-only 4.48x ROI noise reduction, pixel jitter 173.03, 44.1% spike kept, 23.4 FP/cell, doublets 0/6/0; event-loss 3.00x, jitter 200.68, 60.8% kept, 28.5 FP, 2/4/0; context-aug 3.44x, jitter 156.75, 55.0% kept, 22.0 FP, 1/5/0. All rejected visually for shimmer. Post-hoc alpha 0.15 scaling giv…
  - `archive_superseded/SESSION_MEMORY.md; experiments/gated_spatial/HELDOUT_RESULTS.md; provenance-only`
- **hard-gated spike-preserve add-back (spike_preserve_run12.py)** — out = blind_base + spike_mask * avgpool5(recon - base), painted over the detected ROI footprint at 4.5-sigma-detected frames +-1, training-free array…
  - → POSITIVE ON PAPER, KILLED BY EYE. ROI7 spike 12.2 sigma -> blind 6.1 -> preserve 12.1 = 99% kept vs blind's 50%; firing cells 3-50% -> 99-118%; silent-cell fabrication ZERO BY CONSTRUCTION. But the user saw OVERSHOOT (a wide event the blind model already flashed at ~10 sigma became a ~25 sigma needle). A learned denoi…
  - `run12-roi7-explorer.md`
- **hybrid v1 soft-threshold residual add-back** — sign(r_pool)*relu(|r_pool| - k*MAD) added back to the denoised base.
  - → USER REJECTED THE LOOK ('completely cooked'). The bipolar soft threshold re-adds noise wiggles as big as a weak spike. Superseded by the matched-filter version, which was then itself refuted.
  - `spike-preservation-push.md, five-method-denoiser-push.md`
- **smooth_s2 (= s2_g1.00)** ⚠️**VERIFIER-FLAGGED** — Band-split with a wider Gaussian crossover, sigma=2 frames, unmasked.
  - → FP 10.15 = 132 events vs RAW's 165 events (12.69/cell), not 138. 138 is the old champion masked_d6 / s1.4_g1.00 count. Everything else checks: 4/4, amp 0.7305, ROI-7 sigma 58.49, texture ratio 1.02, user verdict 'still very noisy' 2026-08-11.
  - `smooth-s2-promoted.md, the-grain-vs-spike-frontier.md`

### ⛔ closed-negative (78)

- **A1 post-hoc Bayesian posterior** — Prior mean = blind output, measurement = raw recon, prior variance from HELD-OUT SILENT FRAMES (explicitly not residual energy at events). x_hat = (σ…
  - → The halo IS fixed — 2.7 vs the champion's 82.2, the acceptance test it was built for — and it still loses: dip 0.717/0.520 vs 0.942/0.860, FP 30.85 vs 10.62 (above the 21.00 that disqualified Block3 v1). Canonical row a1_posterior_negative: amp 0.861, 4/4, bg σ 75.12/30.53, FP 30.85. Its extent gate is reusable (dip E…
  - `a1-posterior-closed-negative.md · /scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/posthoc_posterior/fp_gate_scores.json; figs/roi7_explorer/posterior_gat…`
- **A5 footprint-conditioned FiLM denoiser (a5_footprint_film)** — The proven same-frame spatial N2N CNN, FiLM-modulated after every hidden layer by a soft ROI footprint map, so masking happens inside one generator w…
  - → Seam fix works, noise fails: 4/4 topology at ampGain 0.828, grain ratio 69.83x -> 1.511x, but ROI-7 sigma 75.2 vs unmasked smooth's 56.9, FP 13.85 vs 10.62, bg 101.1. Both MP4s and frozen ALL19 pages verified.
  - `key_results/METHOD_REGISTRY.md; key_results/experiments/spatial_n2n/A5_RESULTS.md`
- **A5 footprint-conditioned FiLM network** — Feed the ROI footprint as an extra input channel / FiLM conditioning so masking happens inside the network — the structural fix for the halo.
  - → Seam fixed, noise fails. 4/4 topology, amplitude gain 0.828, ROI-7 σ 75.2 (quiet 71.68), bg σ 101.1, FP 13.85/silent cell (180), texture ratio still 1.511× vs smooth's 1.019×. The hard paste boundary is gone but both σ and FP are worse than unmasked smooth (56.9, 10.62).
  - `/scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/bandsplit_a5/a5_footprint_film/fp_gate_scores.json; /scratch/vsp7230/Voltage_Denoising/key_results/experi…`
- **A5 footprint-conditioned network (FiLM)** — Direct structural fix for the mask seam: hand the ROI footprint to the NETWORK as per-pixel FiLM conditioning (the way FFDNet is handed a noise-level…
  - → The hard paste boundary IS gone, but noise fails: topology 4/4, amplitude gain 0.828, ROI-7 sigma 75.2 (00017) vs unmasked smooth's 56.9, FP 13.85/silent cell vs 10.62, ROI/background texture ratio 1.511x vs smooth's 1.019x. FiLM footprint conditioning is reusable; this trained output is not the final denoiser. Honest…
  - `/scratch/vsp7230/Voltage_Denoising/jobs/a5_footprint_conditioned.sbatch; key_results/experiments/spatial_n2n/A5_RESULTS.md`
- **adaptive aperture** — Learned adaptive temporal aperture over the context window.
  - → 0/4 topology (0/2 on the earlier scoring), dip -0.24, amp 0.502, sigma 22.7, bg 78.9, FP 18.15. Its learned kernel is non-negative, sums to 1, width 5.44 frames -> first null ~81 Hz -> inverts 110 Hz by construction.
  - `key_results/METHOD_REGISTRY.md; archive_superseded/roi7_explorer_PROJECT_MEMORY.md`
- **adaptive aperture (sf_run12_adaptive_aperture)** — Learn a per-sample temporal aperture instead of a fixed context window.
  - → 0/2 topology, dip -0.24. Its learned kernel is non-negative, sums to 1, median width 5.44 frames -> first null ~81 Hz -> it inverts the 110 Hz doublet BY CONSTRUCTION. (Its scoring step had also crashed on a missing --output flag, which is why it looked unfinished.)
  - `session-2026-07-27-bandsplit-winner.md · /scratch/vsp7230/Voltage_Denoising/key_results/METHOD_REGISTRY.md; /scratch/vsp7230/Voltage_Denoising/figs/roi7_explor…`
- **band-split high-band ARCHITECTURE swap (wide / block3 / LG-BPN / NAFNet)** — Replace the high-band network with alternative same-frame backbones at fixed band-split geometry.
  - → arch_wide_s14 4/4 amp 0.786 sigma 59.7 bg 125.3 FP 11.15; arch_block3_s14 4/4 0.811/56.7/127.7/11.92; arch_lgbpn_s14 4/4 0.791/87.8/74.0/FP 29.08; arch_nafnet_s14 DIVERGED - 1/4 topology, amp 8.206, sigma 14692.9, bg 25464.3, FP 210.31.
  - `key_results/METHOD_REGISTRY.md`
- **band-split high-band arm swap to r2r_a100 (C4)** — Replace block3_v2ep44 as the high-band arm with the Recorrupted2Recorrupted α=1.0 model.
  - → NOT an upgrade. Composite dip 0.9514/0.8296 vs block3's 0.9416/0.8602 — wins 00005 by +0.010, loses 00017 by −0.031; ROI-7 σ 59.22/56.84 ties; bg σ 133.58 vs 129.67 (worse); FP ties exactly at 138 total / 10.615 per cell.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/OPEN_DIRECTIONS.md section C4; /scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/bandsplit_smooth/smooth_s1.…`
- **bs_radius sweep (4 / 5 / 6 / 7 / 8)** — Blind-spot radius of the Laine spatial branch.
  - → Real but second-order and expensive. bs6 ep3 bg 26.0 / amp 1.010 / FP 38.0; bs7 (6-ep) ep1 22.3 / 0.979 / 48.6; bs7 (10-ep) ep2 19.7 / 0.975 / FP 49.6 (worst in project); bs8 ep3 18.0 / 0.967 / 33.5. Three of four 10-epoch long runs were spent on this axis before the lever sweep finished. The ledger's earlier 'extend …
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/twobranch_v2/{tb_lv_bs6,tb_lv_bs7,lg_bs7,lg_bs8_h3}/fp_gate_scores.json`
  - 2026-11-04 tiny-pipe bs4 vs bs5 (same A2 init, merged footprints, ER 4, Run12 acq 17): bs4 bg 33.8 vs 12.2, d' 19.1 vs 50.2, dendrite retention .531 vs .584 (no gain), in-cell texture median 81 vs 52, same-frame pass-through g00 .0071 vs .0012. Smaller hole = noise, not dendrites. `key_results/experiments/bs4_20261104/RESULTS.md`
- **CellMincer band recombination (blind-low + CM-high; CM-low + block3-high)** — Try to keep CellMincer's best-in-project noise floor by taking only one of its bands and pairing it with another method's.
  - → DOES NOT WORK, STRUCTURALLY. Take its high band -> you keep sigma 30.4 AND FP 37.85 AND topology falls to 3/4. Take its low band -> sigma goes back to 57.2 AND FP gets worse than the incumbent (15.15 vs 10.62). Its quietness and its false positives are the same property. The control (CM-low + CM-high) reproduces CellM…
  - `cellmincer-sigma-and-fp-are-one-property.md`
- **CellMincer × block3 band mixing (cm_bands)** — Three composites mixing CellMincer and block3/blind outputs as low and high bands at σ=1.4, g=1.0.
  - → cmlow_b3high 4/4, amp 0.71, ROI-7 quiet σ 50.76, bg 140.4, FP 15.15 — the only one that keeps topology and it is worse than the plain band-split (FP 10.62). blindlow_cmhigh 3/4, amp 0.56, bg 146.6, FP 37.85. cmlow_cmhigh 4/4, amp 0.56, bg 154.3, FP 40.15 (identical to cellmincer_radius2).
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/cm_bands/*/fp_gate_scores.json`
- **center_mode=gated / --spike_head** — out += sigmoid(gate) * spike_head(blind_spot(x[:,center])) — fuse a spatial-blind read of the noisy centre frame onto the finished temporal predictio…
  - → BREAKS DENOISING. spike_w {3,6,12} ALL give spike_kept ~0.95 at only ~1.3x noise = NEAR-IDENTITY, and w12@5ep == w3@2ep so it is not undertraining. The spatial blind spot seals a pixel's own value but still reads same-frame neighbours, reinjecting that frame's per-pixel noise. On run12 the gated arm scored 21% keep at…
  - `spike-preservation-push.md, run12-eodfix-timesformer.md, spike-smoothing-mechanism.md`
- **centre-visible spatial N2N ep5 (session)** — Spatial Noise2Noise trained with the centre pixel visible, epoch 5.
  - → σ 29.32, amp 178.4 (spike_keep 23.68%), spike SNR 5.55, detect 0.667, noise_red 4.70×, FP 11.54/silent cell — best FP of the three rows in that file but keeps under a quarter of the spike.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/exact_frame_score/run12_00017_scores.json`
- **centre-visible TimeSformer pilot (121M, job 14807252)** — Full centre-visible TimeSformer warm-started from the blind checkpoint and trained on guard arms A/B.
  - → 0/4 strict topology on all four reference events; the output rises smoothly through each peak-dip-peak. Validation objective 2.7329286 -> 2.7329749 across the two epochs, train contrast MSE 1.0895234 -> 1.0894824 i.e. no learning of the intended term. Pilot covered frames 0-511 and contained none of the four reference…
  - `archive_superseded/roi7_explorer_PROJECT_MEMORY.md; provenance-only`
- **cross-arm MATTE (block3_matte)** — out = blind + w*(block3 - blind) with w gated on the UNBIASED cross-arm product (E=0 on silent by construction).
  - → The gate is provably unbiased AND STILL FAILS BECAUSE IT NEVER OPENS: only 7.6% of residual energy passes (w_mean 0.03), so output = blind + rounding error and it inherits blind's inverted doublets — 0/4 topology at every kernel size (13x13x3, 17x17x3, 21x21x5). LESSON: 'unbiased' constrains WHERE a gate fires, not HO…
  - `session-2026-07-27-bandsplit-winner.md`
- **cross-arm Wiener gate (20 variants)** — Gate the block3-vs-blind residual on a cross-arm Wiener statistic.
  - → ALL 20 VARIANTS FAIL: 0/2 topology, dip -0.35 to -0.52, despite reaching blind-level per-pixel sigma 31.5. It is clean because it COLLAPSES BACK ONTO BLIND — w at real events is only 0.218 (vs 0.013 on silent pixels: good separation, useless magnitude), so out = T + 0.22(S-T) stays 78% inverted. The denominator is dom…
  - `session-2026-07-27-bandsplit-winner.md`
- **deep plain CNN for receptive field (b3_rf_d21 / d42)** — Scale SpatialResidualCNN (the block3 high-band backbone) from depth 10 to depth 21/42 to enlarge the same-frame receptive field.
  - → DOES NOT TRAIN AT ALL. d21's output is BIT-IDENTICAL to its input (correlation 1.00000000 at 3 frames; max abs diff 1.156 on a signal spanning ~3000); d42's MSE is pinned at 0.0878 from step 500 with no descent. Cause: plain 3x3 conv+SiLU stack with no skips, no norm, zero-init output head -> gradient dies past depth …
  - `deep-plain-cnn-does-not-train.md · memory file deep-plain-cnn-does-not-train.md`
- **deep plain CNN receptive-field ladder (b3_rf_d21 / d42)** — Scale a plain same-frame CNN to depth 21 and 42 to buy receptive field.
  - → DOES NOT TRAIN: b3_rf_d21's output is bit-identical to its input (corr 1.00000000) and d42's MSE is flat from step 500. No skips/norm plus zero-init output means the gradient dies past depth ~10. An identity model still scores '4/4, dip 1.000' - always diff a new method against its input.
  - `memory deep-plain-cnn-does-not-train`
- **explicit event-branch pilot** — A dedicated positive-event output branch with ROI-footprint gating.
  - → Effectively identical to the blind TimeSformer and rejected: 17.73x noise reduction, 38.0% amplitude, 66.7% detect, 51.5 FP/cell, doublets 1/4/1 (blind: 17.56x, 38.7%, 66.7%, 51.7, 1/4/1).
  - `archive_superseded/PROJECT_MEMORY.md; provenance-only`
- **gate_sparse_t5_w100 and gate_sparse_t2_w050** — Two sparse-gate spatial correction variants scored on the canonical gate.
  - → t5_w100: 2/4, amp 0.518, sigma 19.4, bg 7.7, FP 64.23. t2_w050: 3/4, amp 0.618, sigma 29.9, bg 20.8, FP 76.08 - the best topology of the family at the worst FP in the registry at the time.
  - `key_results/METHOD_REGISTRY.md`
- **gated fusion — architecture only (sf_run12_gate_b02_t1_s075_arch)** — Gated spatial branch added to the frozen blind TimeSformer, architecture change only, no event loss.
  - → ROI noise reduction 4.48×, full-frame pixel jitter 173.03 (23.6× blind), spike kept 44.1%, detection 100%, spike SNR 10.48, FP 23.4/silent cell, doublets 0 resolved / 6 merged / 0 erased.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/gated_spatial/HELDOUT_RESULTS.md; .../JITTER_RESULTS.json`
- **gated Laine spike residual fused into the image** — Step 2 of the v3 plan: output = temporal_baseline + sigmoid(gate)*spike_head(centre_frame), so spikes appear in the denoised MOVIE and not only on tr…
  - → The gated run saturated its gate and STILL merged the ROI-7 doublet -- which is why the later partial-mask pilot deliberately warm-started from the blind checkpoint instead of the gated one. Spike-loss-weighting alone is a proven dud: the temporal blind spot drops the centre frame, so a 1-frame spike is unrecoverable …
  - `/scratch/vsp7230/Voltage_Denoising/jobs/sf_v3c_spike_00050.sbatch, sf_v3spike_00050.sbatch, spikeonvit_00050.sbatch; jobs/spike_aware_partialmask_pilot.sbatch …`
- **gated same-frame pathway, 9 gate variants** — Gate a same-frame correction onto the blind prediction with a learned/heuristic gate.
  - → No effect on spike preservation across all nine variants. The gate saturated near 1 and the epoch-4 preview still merged the ROI7 doublet; approximate noise reduction fell 4.04x -> 2.87x while max event z moved only 7.91 -> 8.22.
  - `key_results/METHODS_TRIED.md Slide 6; archive_superseded/PROJECT_MEMORY.md`
- **guard02 contrast / learned TimeSformer fusion (cw05, cw2, cw8, learned)** — Learned or contrast-weighted fusion of the guard02 spatial output with the frozen TimeSformer.
  - → ALL FOUR 0/4 TOPOLOGY. contrast_cw8 amp 0.432, σ 14.6, bg 15.8, FP 29.38; learned amp 0.478, σ 16.9, bg 18.0, FP 32.08; cw05 amp 0.471, σ 17.6, bg 16.9, FP 33.38; cw2 amp 0.464, σ 17.1, bg 15.4, FP 33.69. Quiet and empty.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/METHOD_REGISTRY.md`
- **high-band architecture swap: wide CNN** — Replace the block3 high-band arm with a wider CNN at the same band-split σ=1.4.
  - → 4/4, amp 0.786, ROI-7 σ 59.7 (quiet 53.93), bg σ 125.3, FP 11.15/silent cell. Marginally better FP than block3_s14 (11.92) at slightly lower amplitude.
  - `/scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/bandsplit_arch/arch_wide_s14/fp_gate_scores.json`
- **high-band backbone sweep (Track A)** — Change EXACTLY ONE thing about the shipped band split -- the backbone that produces the high band -- holding corpus, pair (block3), sampling, normali…
  - → No architecture beat the incumbent. Fused ROI-7 sigma on 00017: block3 (control) 56.74, wide 59.70, LG-BPN 87.81, NAFNet DIVERGED at 14693 with 1/4 topology and bg median-px sigma 25464. Background median-px sigma: block3 127.7, wide 125.3, LG-BPN 74.0, NAFNet 25464. Acceptance gate was texture ~1.0 AND roi7 sigma < 5…
  - `/scratch/vsp7230/Voltage_Denoising/jobs/highband_arch_sweep.sbatch; figs/roi7_explorer/bandsplit_arch/*/fp_gate_scores.json`
- **joint-ViT backbone instead of factorized TimeSformer (tb_lv_vit)** — Swap the divided space-time factorized attention for joint space-time ViT attention.
  - → LOST. bg 33.4, amp 0.981, 4/4, FP 35.2 — at equal budget the joint backbone is worse than factorized on background. Its bs3-lever siblings score bg 90.2 (ep0, FP 30.6) and 138.3 (ep9, FP 17.9).
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/twobranch_v2/tb_lv_vit/fp_gate_scores.json; .../twobranch_vit_joint_bs3_levers*/fp_gate_scores.json`
- **k=100 long temporal window (201-frame context)** — Factorized TimeSformer with k=100 (100 before + centre + 100 after) instead of k=4's 9-frame context; the sincos temporal pos-embed auto-sizes so no …
  - → Ran at enormous cost and produced a checkpoint (model_best, ep4). The later controlled test of the same idea inside the two-branch family (k 4 -> 8) showed more temporal context does nothing: bgsigma17 28.8, amp 0.995, FP 53.9.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/sf_v3fact_k100.sbatch, sf_v3fact_k100_ddp.sbatch, jobs/sf_movies_k100_a2s.sbatch`
- **learned residual out = A + r(A - T) (resid3)** — Feed the temporally unpredictable deviation from a frozen blind model into a learned correction.
  - → 2/4 topology at dip -0.003 (inverts two of four doublets); registry row amp 0.466, ROI-7 sigma 22.2, bg 132.5, FP 11.77. Predicted in advance: the blind base cancels algebraically leaving a raw identity plus a correction free to classify rare coherent transients as removable noise.
  - `key_results/METHODS_TRIED.md Slide 8 D3; key_results/METHOD_REGISTRY.md`
- **learned TimeSformer fusion (guard02) + contrast-fusion cw05/cw2/cw8 checkpoints** — Learned pointwise fusion of a temporal blind branch with a same-frame branch, trained on guard arms.
  - → All four score 0/4 topology on the canonical gate: learned_tsf_fusion amp 0.478, sigma 16.9, bg 18.0, FP 32.08; cw8 amp 0.432, sigma 14.6, FP 29.38; cw05 amp 0.471, FP 33.38; cw2 amp 0.464, FP 33.69. Clean and empty.
  - `key_results/METHOD_REGISTRY.md (B1 sample-split N2N section)`
- **LG-BPN (reimplemented, not cloned)** — Dilated-branch blind-spot network for real-world correlated noise. NOT cloned; written as LGBPNResidualCNN in key_results/experiments/spatial_n2n/arc…
  - → RUN AND SCORED, negative. arch_lgbpn_s14: topo 4/4, amp 0.791, sigma00017 87.8, bg sigma 74.0, FP 29.08/silent cell - nearly 3x the incumbent's FP (10.62) at worse sigma than the plain block3 CNN control (56.7 at amp 0.811). Its sibling controls in the same sweep: arch_wide_s14 (capacity control, ~4x params) 4/4 / 0.7…
  - `/scratch/vsp7230/Voltage_Denoising/key_results/METHOD_REGISTRY.md (band-split high-band ARCHITECTURE); key_results/experiments/spatial_n2n/archs.py`
- **lg_bs7 (blind-spot radius 7, 10-epoch)** — Radius-7 long run, scored at its best epoch and a later one.
  - → epoch 2: bgSigma17 19.7, amp 0.975, 4/4, FP 49.6 - the worst FP in the project. epoch 7 of the same run: 22.8, amp 0.956, 4/4, FP 27.5 - later epoch is worse on bg sigma, the right half of the training U.
  - `key_results/TWOBRANCH_CONFIG_LEDGER.md`
- **lg_bs7_h2 and lg_bs8_h3 (10-epoch radius runs)** — Two further 10-epoch long runs on the radius axis with different warm starts.
  - → lg_bs7_h2: 4/4, amp 0.98, ROI-7 quiet σ 100.83, bg σ 19.67 (00017) / 25.28 (00005), FP 49.62/silent cell. lg_bs8_h3: 4/4, amp 0.97, quiet σ 101.16, bg 17.96 / 21.96, FP 33.54. Both on the radius curve; both carry the family's worst FP.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/twobranch_v2/{lg_bs7_h2,lg_bs8_h3}/fp_gate_scores.json`
- **lg_bs7pen015 (spatial_pen 0.15 + bs_radius 7, 10-epoch)** — Combine the two live axes: a mild penalty with a larger blind-spot radius.
  - → epoch 3: bgSigma17 12.9, amp 0.972, 4/4, FP 25.2 - works, but loses to pen 0.5 alone at radius 5 (11.5). Combining the two axes bought nothing.
  - `key_results/TWOBRANCH_CONFIG_LEDGER.md`
- **low-band hybrid out = T + g(d) (box / gauss / median kernels)** — Explicit spatially-smoothed residual added to the blind TimeSformer base, kernel swept box9/15/21/29, gauss3/5/8, median9.
  - → Full trade curve measured. hyb_box9 amplitude gain 0.911, dip retention 0.895, ROI-7 σ 261.7, shimmer 377.4, 4/4; hyb_gauss3 0.903/0.863, σ 236.3; hyb_gauss5 0.828/0.704, σ 139.6; hyb_gauss8 0.731/0.447, σ 83.9; hyb_box29 0.699/0.369, 3/4; hyb_median9 0.857/0.838, 3/4. References: input 1.000/1.000 σ 983.6; blind_tsf …
  - `/scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/lowband_hybrid/final_decomposition.txt`
- **matched-filter residual add-back hybrid (hybrid_matched.py, k dial)** — Positive rectification + correlate the spatially-pooled residual with a triangular spike template + decoupled detect/reconstruct scales (sg_gate 3, s…
  - → BEST FRONTIER NUMBERS IN THE PROJECT AND ADVERSARIALLY REFUTED. mf_k2.0 = 46.5% spike keep at 8.64x noise, 89.1% detect, spk-SNR 14.5 (raw 3.67); on run12 k1.5 = 82% keep at 2.6x. THEN: the gate MANUFACTURES ~520x fake spikes — 136 FP/ROI vs raw's 0.26, and the three SILENT cells (ROI 9/12/14, zero GT) get 141/147/164…
  - `run12-eodfix-timesformer.md, spike-preservation-push.md`
- **NAFNet (reimplemented, not cloned)** — Residual U-Net with NAFBlocks (SimpleGate channel-split multiply instead of an activation, Simplified Channel Attention, LayerNorm2d). NOT cloned; wr…
  - → RUN AND SCORED - CATASTROPHIC. arch_nafnet_s14: topology 1/4, amp 8.206, sigma00017 14692.9, bg sigma 25464.3, FP 210.31/silent cell (n=2734). Against a raw input of amp 1.000 / sigma 138.4 / FP 12.69 this is a divergence, not a denoiser. Do not re-propose without first explaining the blow-up.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/METHOD_REGISTRY.md (band-split high-band ARCHITECTURE); key_results/experiments/spatial_n2n/archs.py`
- **preserve / free-restoration overlay** — Restore the input at detected active frames on top of the blind output (104 active frames of 4400).
  - → Restores 99–118% of the recon's per-ROI σ at active ROIs (ROI0 kept 1.012, ROI4 1.146, ROI5 1.128, ROI6 1.169, ROI7 0.992, ROI8 1.165, ROI15 1.094, ROI17 1.178) against blind fractions of 0.026–0.504. But silent ROIs are NOT bit-identical to blind, so the overlay leaks.
  - `/scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/preserve_00017_report.json`
- **RAW-SPLIT residual architecture T + spatial_denoise(A−T)** — Add a spatially denoised residual back on top of the temporally blind base.
  - → REFUTED — produces ~147 FP per silent cell. Also: single-arm ⟨d²⟩ is biased by σ²/M and must be replaced by the cross-arm ⟨d_A·d_B⟩.
  - `memory file raw-split-architecture.md; convention note in /scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/crossarm_wiener/cw_scoreboard.json`
- **Restormer same-frame residual N2N (5.88M params)** — 5,883,754-param Restormer emitting centre-frame identity plus a learned same-frame spatial correction, trained on guard02 arms.
  - → 4/4 exact topology (it fixed guard02's shallow 1655 endpoint) but retains only 40.5-43.9% of the input dip depth vs 85.7-92.0% for Block3, at ROI-7 sigma 67.2/72.8 vs Block3's 84.3/87.9 - about half the event contrast traded for 11-20% less noise. A larger model alone is not the answer.
  - `archive_superseded/roi7_explorer_PROJECT_MEMORY.md; figs/roi7_explorer/restormer_guard_n2n/; provenance-only`
- **sb_full3 (spatial-blind full arm)** — A spatial-blind arm variant scored on the canonical gate.
  - → 3/4 topology, amp 0.522, ROI-7 sigma 76.7, bg sigma 302.8, FP 9.31 per silent cell.
  - `key_results/METHOD_REGISTRY.md`
- **sb_full3 and resid3** — Full-spatial-blind variant and a residual-3 variant of the SUPPORTFormer stack.
  - → sb_full3 3/4, amp 0.522, σ 76.7, bg 302.8 (MAD 291.9/308.8), FP 9.31. resid3 2/4, amp 0.466, σ 22.2, bg 132.5 (MAD 137.5/142.8), FP 11.77.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/METHOD_REGISTRY.md`
- **sf_ada50_{blind_control,center_resid,center_gated,ctx_dropout,adapt_window}** ⚠️**VERIFIER-FLAGGED** — A controlled 5-way array on acq00050 adaptive, same factorized backbone and per-movie self-supervision, ONLY the centre-access / context policy chang…
  - → Downgrade from 'closed-negative' to 'run, never scored'. The conclusion attributed to this array — 'centre-access policy alone changes nothing decisive' — has no machine-readable table behind it anywhere on disk. It may well be true (the centre-access question is settled elsewhere by the gated-pathway and contrast-wei…
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_ada50_*/; jobs/sf_center_variants.sbatch`
- **sf_adaptive_full_{blind_control,center_resid,center_gated,ctx_dropout,adapt_win…** — The same 5-variant centre-access array scaled up to the FULL adaptive corpus (>=70 staged recon symlinks, held-out set 00010/00020/.../00080) instead…
  - → All five completed with model_best plus one late epoch (4/8/9/4/9). Same conclusion at scale.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_adaptive_full_*/; jobs/sf_adaptive_full_variants.sbatch`
- **sf_run12_a5_footprint_conditioned** — A5: the structural fix for the seam the user rejected on sight. Instead of blending two estimators with a feathered ROI mask (which produces a ~60x g…
  - → a5_footprint_film: amp 0.828, 4/4, bg σ 98.57 / 101.08, ROI-7 σ 71.7, FP 13.85. Preserves the requested 2909-2911 peak-dip-peak but does not clear the noise/false-event gate. Honest limit on every figure: A5 is still mask-dependent and cannot reveal an unlabelled cell.
  - `/scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/bandsplit_a5/a5_footprint_film/fp_gate_scores.json; support_transformer/results/sf_run12_a5_footprint_con…`
- **sf_run12_b3_rf_d21 (deep plain CNN, depth 21)** — Scale the Block3 spatial CNN's depth to 21 to buy receptive field. 65 epoch checkpoints saved.
  - → OUTPUT IS BIT-IDENTICAL TO ITS INPUT (corr 1.00000000) — its scores.json row is literally the input row: amp 1.000, 4/4, bgσ17 486.67, FP 12.69. No skips/norm plus zero-init output means the gradient dies past depth ~10. An identity model still scores '4/4, dip 1.000', so always diff a new method against its input.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_b3_rf_d21/scores.json (row v2_full_corpus); memory deep-plain-cnn-does-not-train.md`
- **sf_run12_b3_rf_d42 (deep plain CNN, depth 42)** — Same receptive-field scaling taken to depth 42.
  - → MSE flat from step 500. Only best.pt + epoch_001..003 + last.pt exist; never inferred, never scored. Same gradient-death mechanism as d21.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_b3_rf_d42/; memory deep-plain-cnn-does-not-train.md`
- **sf_run12_block3_arch_lgbpn** — LG-BPN backbone in the Block3 spatial N2N arm, band-split at σ 1.4.
  - → amp 0.791, 4/4, bg σ 80.22 / 74.01, ROI-7 σ 77.6, FP 29.08 — the worst FP of the four arch arms and no better than the Block3 baseline.
  - `/scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/bandsplit_arch/arch_lgbpn_s14/fp_gate_scores.json`
- **sf_run12_block3_arch_nafnet** — NAFNet backbone swapped into the Block3 spatial N2N arm, 65 checkpoints.
  - → DIVERGED CATASTROPHICALLY: amp 8.206, topology 1/4, bg σ 26216.94 / 25464.28, ROI-7 σ 17455.6, FP 210.31. Its numbers are three orders of magnitude off scale.
  - `/scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/bandsplit_arch/arch_nafnet_s14/fp_gate_scores.json; support_transformer/results/sf_run12_block3_arch_nafn…`
- **sf_run12_block3_arch_wide** — Widened Block3 spatial N2N arm, band-split at σ 1.4.
  - → amp 0.786, 4/4, bg σ 124.98 / 125.34, ROI-7 σ 53.9, FP 11.15 — statistically the same as the plain block3 arm (0.811 / 127.7 / 51.4 / 11.92). Width buys nothing.
  - `/scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/bandsplit_arch/arch_wide_s14/fp_gate_scores.json`
- **sf_run12_gate_b02_t1_s075_arch / _b02_t1_s100_eventloss / _b03_t2_s100_ctxaug** _(unclear)_ — Three gated-architecture run12 arms varying gate bias (b02/b03), threshold (t1/t2), scale (s075/s100) and what else is on: architecture change, event…
  - → Part of the 9-variant gated sweep recorded as 'no effect' on spike preservation. No fp_gate_scores.json was ever written for any of the three — built, inferred, never put on the canonical scoreboard.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_gate_b0{2_t1_s075_arch,2_t1_s100_eventloss,3_t2_s100_ctxaug}/; key_results/METHODS_TRIE…`
- **sf_run12_guard02_center_visible_timesformer_n2n** _(asserted)_ — 121M-parameter centre-VISIBLE TimeSformer trained N2N on the guard-band arms — the direct 'just give the centre back' test.
  - → Topology 0/4. Recorded in the loss/architecture family table as the centre-visible pilot that failed.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_guard02_center_visible_timesformer_n2n/ (model_1, model_2, model_best, training_report.…`
- **sf_run12_guard02_learned_timesformer_fusion** — Learned fusion of the TimeSformer temporal estimate and the guard-arm spatial estimate.
  - → amp 0.478, topology 0/4, bgσ17 18.05, FP 32.08. Clean and empty — sits exactly on the σ~22 / spikes-gone wall.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_guard02_learned_timesformer_fusion/fp_gate_scores.json`
- **sf_run12_lg_bs7 (radius 7, 10-epoch long run)** ⚠️**VERIFIER-FLAGGED** — One of four 10-epoch long runs launched on the bs_radius axis before the lever sweep had reported.
  - → ep2: bg sigma17 19.67, amp 0.975, 4/4, FP 49.6 — the worst FP among the two-branch configs, not the project. ep7: 22.82 / 0.956 / FP 27.5, i.e. the later epoch is worse on bg sigma but BETTER on FP, which is the backwards-gate signature again.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_lg_bs7/; key_results/experiments/twobranch_v2/lg_bs7{,_h2}/fp_gate_scores.json`
- **sf_run12_lg_bs8 (radius 8, 10-epoch)** — 10-epoch long run at bs_radius 8, the top of the radius series.
  - → ep3: bgσ17 17.96, amp 0.967, 4/4, FP 33.5. On the radius curve; still loses to pen 0.5 at radius 5.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_lg_bs8/; key_results/experiments/twobranch_v2/lg_bs8_h3/fp_gate_scores.json`
- **sf_run12_resid3 (learned residual)** — D3: learned residual out = A + r(A - T), where A is the raw arm and T the blind temporal estimate. Predicted in advance to fail because the blind bas…
  - → amp 0.466, topology 2/4, bgσ17 132.45, FP 11.77, dip -0.003 — it INVERTS two of the four doublets. Did exactly what was predicted.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_resid3/fp_gate_scores.json; key_results/METHODS_TRIED.md Slide 8 D3`
- **sf_run12_sb_full3 / sb_full / sb_mask05 / sb_spikew** — Four spatial-blind (sb_) run12 arms: full, full3, mask 0.5, and a spike-weighted variant.
  - → sb_full3 scored: amp 0.522, topology 3/4, bgσ17 302.79, FP 9.31. sb_full and sb_mask05 hold only model_0 + model_best and were never scored. sb_spikew is COMPLETELY EMPTY (0 files) — the job never wrote anything.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_sb_full3/fp_gate_scores.json; sf_run12_sb_{full,mask05,spikew}/`
- **sf_run12_tb_fin_pen05bs4 (winning penalty at radius 4)** — The decisive coupling test: spatial_pen 0.5 (the winner) applied at bs_radius 4 (the radius the user approved by eye), 6 epochs.
  - → ep4: bgσ17 32.54 vs 9.74 for the SAME penalty at radius 5 — 3.3x worse. amp 0.935, 4/4, FP 23.3. The penalty does NOT transfer to bs4; the approved radius and the working penalty are incompatible, so FINAL stays at bs5. Second and stronger of two demonstrations that combining the two live axes loses.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_tb_fin_pen05bs4/ (+ epoch_selection.json showing the H(220)/H(0) floor never cleared); …`
- **sf_run12_tb_lv_k8 (temporal window k 4 -> 8)** ⚠️**VERIFIER-FLAGGED** — Lever-fleet arm: double the TimeSformer temporal context, k 4 -> 8, 6 epochs.
  - → ep0: bg sigma17 28.82, amp 0.995, 4/4, FP 53.9 — the worst FP in the two-branch lever family, but NOT the worst measured (t2_w050 76.08, t5_w100 64.23 are higher). DEAD KNOB verdict unaffected.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_tb_lv_k8/; key_results/experiments/twobranch_v2/tb_lv_k8/fp_gate_scores.json`
- **sf_run12_tb_lv_vit (joint ViT backbone)** — Lever-fleet arm: swap the factorized TimeSformer backbone for a joint-attention ViT (with --init_factorized_as_joint key remap so the 113M encoder pa…
  - → ep3: bgσ17 33.44, amp 0.981, 4/4, FP 35.2. LOST — at equal budget the joint backbone is worse than factorized.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_tb_lv_vit/; key_results/experiments/twobranch_v2/tb_lv_vit/fp_gate_scores.json`
- **sf_run12_temporal_radius1 / 2 / 4** — Sweep of the temporal blind-spot radius (1, 2, 4 frames) at inference on the run12 blind model.
  - → radius1: amp 0.432, topology 0/4, bgσ17 14.35, FP 54.0. radius2 and radius4 hold only denoised_00017.tif + a local score file and were never put on the canonical scoreboard. Narrowing the temporal hole does not recover the spike.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_temporal_radius1/fp_gate_scores.json; sf_run12_temporal_radius{2,4}/; key_results/exper…`
- **sf_run12_twobranch_vit_joint_bs3_levers** — Joint-attention ViT backbone version of the v2 bs3 lever run.
  - → ep0: bgσ17 90.15, amp 1.039, 4/4, FP 30.6; ep9: bgσ17 138.30, amp 0.972, FP 17.9. Same degradation-with-training signature; the joint backbone never beat factorized.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_twobranch_vit_joint_bs3_levers/; key_results/experiments/twobranch_v2/twobranch_vit_joi…`
- **sf_run12_yf4400_gated** _(asserted)_ — Gated same-frame pathway on the run12 yfloor 4400 blind model (center_mode gated). Checkpoints model_2, model_4, model_5, model_best.
  - → The gate SATURATED and the model still merged the ROI-7 doublet — this is the failure that made the later partial-mask pilot warm-start from the plain blind checkpoint instead. One of the 9 gate variants recorded as 'no effect' in the loss/architecture family.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_yf4400_gated/ and sf_run12_yf4400_gated_ep5_splataligned_to_session/; jobs/spike_aware_…`
- **swap the band-split high band to r2r_a100 (smooth_s1.4_r2r_a100)** — Use the quieter, less-fabricating R2R alpha=1 arm as the high band instead of block3_v2ep44.
  - → CLOSED, not an upgrade: dip 0.9514/0.8296 vs 0.9416/0.8602 (wins 00005 by +0.010, loses 00017 by -0.031), ROI-7 sigma ties at 56.84/56.85, bg sigma worse (133.58 vs 129.67), FP identical at 10.615 (138 events). The band-split's fabrication is set entirely by the BLIND LOW BAND - swapping the high band moved standalone…
  - `key_results/OPEN_DIRECTIONS.md section C4; archive_superseded/roi7_explorer_PROJECT_MEMORY.md`
- **tb_lv_bs7 (blind-spot radius 7, 6-epoch)** — Radius-7 at the shorter budget.
  - → epoch 1: bgSigma17 22.3, amp 0.979, 4/4, FP 48.6.
  - `key_results/TWOBRANCH_CONFIG_LEDGER.md`
- **tb_lv_k8 (temporal window k 4 -> 8)** — Double the temporal context window.
  - → epoch 0: bgSigma17 28.8, amp 0.995, 4/4, FP 53.9 - NO GAIN. More temporal context does nothing.
  - `key_results/TWOBRANCH_CONFIG_LEDGER.md`
- **tb_lv_vit (factorized -> joint ViT backbone)** — Swap the factorized temporal-then-spatial attention for joint space-time attention at matched budget.
  - → epoch 3: bgSigma17 33.4, amp 0.981, 4/4, FP 35.2 - LOST. At equal budget the joint backbone is worse than factorized. (Active models: 121.35M factorized vs 92.99M joint.)
  - `key_results/TWOBRANCH_CONFIG_LEDGER.md; key_results/ARCHITECTURE_METHOD_TRANSFER_AND_ARTIFACT_STATUS_20260806.md`
- **temporal blind radius sweep (sf_run12_temporal_radius1)** — Shrink the temporal blind radius from 4 (9-tap) to 1 (3-tap) so fewer frames are excluded.
  - → MAKES IT WORSE. An ideal 3-tap leave-one-out kernel has H(Nyquist) = exactly -1.000; measured -0.450 vs the 9-tap's -0.017 — the most negative dip on the board, at 3x the noise. The temporal-radius axis is a CLOSED NEGATIVE.
  - `blind-model-is-a-boxcar.md`
- **temporal blind-spot radius sweep (radius 1 / 2 / 4)** — Widen the temporal hole around the predicted frame from ±1 to ±4.
  - → Radius 4 is indistinguishable from the standard blind model (full-frame pixel jitter 7.31 vs blind 7.34); radius 2 gives 11.60; radius 1 gives 21.05. Radius 1 scored: σ 16.14, spike amp 405.6, SNR 9.32, detect 0.667, FP 54.0/silent cell, 0/4 topology, amp 0.432. Narrowing the hole does not restore the spike.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/gated_spatial/JITTER_RESULTS.json; /scratch/vsp7230/Voltage_Denoising/key_results/experiments/result…`
- **temporal guard-N2N (tgn2n_tcnn, tgn2n_vit)** — Centre-visible temporal guard-arm Noise2Noise with a temporal CNN and a ViT variant.
  - → tgn2n_tcnn: 3/4, amp 0.661, ROI-7 sigma 22.4, bg 78.7, FP 12.69 - clean and empty, dip retention 0.023. tgn2n_vit: 3/4, amp 0.560, sigma 48.8, bg 230.6, FP 9.38.
  - `key_results/METHOD_REGISTRY.md; key_results/METHODS_TRIED.md Slide 10`
- **temporal window k 4 -> 8 (tb_lv_k8)** — Double the temporal context of the blind TimeSformer branch (9-frame -> 17-frame window), one lever changed against the approved-render config.
  - → bgsigma17 28.8, amp 0.995, 4/4, FP 53.9 -- no gain. More temporal context does nothing on this family. Dead knob.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/twobranch_lever_fleet.sbatch (VD_K=8); key_results/TWOBRANCH_CONFIG_LEDGER.md`
- **temporal window k = 8 (tb_lv_k8)** — Double the temporal context window from k=4 to k=8.
  - → DEAD KNOB. bg 28.8, amp 0.995, 4/4, FP 53.85 — no gain in background, worst-in-family FP. More temporal context does nothing.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/twobranch_v2/tb_lv_k8/fp_gate_scores.json`
- **temporal_radius1 (shrink the temporal blind radius)** — Reduce the temporal blind spot to radius 1 so the model sees closer neighbours.
  - → 0/4 topology, amp 0.432, ROI-7 sigma 61.5, bg 14.3, FP 54.00. Closed on theory too: an ideal 3-tap leave-one-out is a PERFECT doublet inverter, H(Nyq) = -1.000, and the measured arms are negative and 3x noisier.
  - `key_results/METHOD_REGISTRY.md; archive_superseded/SPIKE_PRESERVATION_FINDINGS.md`
- **temporally-guided N2N (tgn2n_vit / tgn2n_tcnn)** — Temporal-guidance N2N with either a ViT or a temporal-CNN guide branch.
  - → tgn2n_vit 3/4, amp 0.560, σ 48.8, bg σ 230.6 (median-px) / 216.5 (MAD), FP 9.38; tgn2n_tcnn 3/4, amp 0.661, σ 22.4, bg 78.7 / 79.5, FP 12.69. Both lose an event.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/METHOD_REGISTRY.md`
- **two-branch bs_radius 6 / 7 / 8** — Extend the radius series further, which twobranch-selector-picks-epoch0 had recommended as 'the obvious next move'.
  - → REFUTED AS THE IMPROVEMENT AXIS. Radius does work (bg sigma17 26.0 / 22.3 / 18.0 at r6/r7/r8) but spatial_pen 0.5 at radius 5 beats all of it (9.7), and the radius runs produced the project's WORST FP (48-50 at r7). Three of the four expensive 10-epoch runs went here off a 2-lever peek, costing ~44 GPU-h on the weak a…
  - `twobranch-lever-sweep-spatial-pen.md`
- **twobranch joint-ViT companion (bs3 levers)** — Controlled A/B against twobranch_v2_bs3_levers changing ONLY the encoder: factorized TimeSformer -> joint ViT (with --init_factorized_as_joint remap …
  - → ep0 H220/H0 +0.7060, bg 90.15, centre_tap +0.674; ep9 +0.7964 / 138.30 / +1.052. In the later 6-epoch lever sweep the same swap (tb_lv_vit) scored bgsigma17 33.4 / amp 0.981 / 4/4 / FP 35.2 vs factorized at pen 0.5 = 11.5. Joint backbone loses at equal budget.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/twobranch_vit_joint_run12.sbatch; key_results/TWOBRANCH_CONFIG_LEDGER.md row tb_lv_vit`
- **variable temporal window / context_dropout / adaptive kernel (denoiser-side)** — Three user-proposed levers: reweight or vary which neighbour frames the model sees.
  - → DEAD ON ARRIVAL for a centre-blind model — every variant only reweights NEIGHBOURS, and a blend of spike-free predictions is still spike-free. Only the recon-side adaptive bandwidth is a real (recon-scope) lever. The frontier moves only by changing what the net SEES, how spikes are RECOVERED, or post-hoc residual reco…
  - `spike-preservation-push.md`
- **ViT multitask (temporal + spatial blind spot)** — Adds an N2V-style spatial blind spot and ROI-mean auxiliary losses to the temporal-blind ViT, intended to also recover spikes.
  - → 3.4% spike keep — WORSE than the plain temporal ViT's 6.8%. 42.5x noise reduction, spk-SNR 1.72.
  - `denoising-results.md, denoiser-menu-spike-axis.md`

### 📦 superseded (31)

- **band-split hybrid, BRICK-WALL crossover (fc60)** — Hard frequency split at 60 Hz: low band from the blind TimeSformer, high band from block3.
  - → dip 0.963/0.909 at ROI-7 sigma 72.5 — best retention but the user caught a 'boxy plateau / artifact added back' at 00017 f1652-1653: pasting a high band onto a smooth low band rings. Replaced by the Gaussian complementary crossover, which fixed the artifact AND improved every metric.
  - `session-2026-07-27-bandsplit-winner.md`
- **Blind2Unblind (reimplemented, not cloned)** — CVPR 2022 'visible blind spots' method - masked pass + full pass coupled by a scheduled re-visible loss. NOT cloned; reimplemented in-house at key_re…
  - → BUILT, RUN ON RUN12 AND SCORED. a3_blind2unblind: topo 4/4, amp 0.745, sigma00017 108.4, bg sigma 409.4, FP 11.54/silent cell. Its 13-variant gain sweep (bandsplit_gain_a3) spans amp 0.572-0.714 at sigma 39.2-98.3 and FP 11.62-15.85 - i.e. it lands on the same sigma/amplitude frontier as everything else and never domi…
  - `/scratch/vsp7230/Voltage_Denoising/key_results/METHOD_REGISTRY.md (A3 + gain x A3 sections); key_results/experiments/spatial_n2n/; key_results/SELF_SUPERVISED_…`
- **brick-wall frequency band-split** — The first band-split used a hard frequency cut instead of a complementary Gaussian crossover.
  - → Leaves visible artifacts - a boxy plateau where the sharp high band is pasted onto the smooth low band. Replacing it with the complementary Gaussian crossover removed the artifact AND improved every metric.
  - `key_results/METHODS_TRIED.md Slide 9`
- **bs_radius sweep 6 / 7 / 8** — Laine blind-spot radius as a lever on the two-branch model, at 6 and 10 epoch budgets, spatial_pen 0.
  - → Real but second-order and expensive: bgsigma17 26.0 (r6) -> 22.3 (r7, 6ep) / 19.7 (r7, 10ep) -> 18.0 (r8), amplitude 1.010 / 0.979 / 0.975 / 0.967, all 4/4. But radius-7 rows carry FP 48.6-49.6 per silent cell, the worst in the project. Three of four 10-epoch long runs were spent on this axis before the lever sweep re…
  - `/scratch/vsp7230/Voltage_Denoising/jobs/twobranch_lever_fleet.sbatch (tb_lv_bs6/bs7, lg_bs7/lg_bs8); key_results/TWOBRANCH_CONFIG_LEDGER.md`
- **centre-access policy variants (5-way)** _(asserted)_ — Five controlled variants of the same factorized backbone differing ONLY in centre access and context policy: blind control (mask 0, dropout 0), centr…
  - → This is the sweep that mapped the blind-vs-sighted axis in-house. It resolved into the project's standing conclusion: temporal-blind kills the 1-frame spike structurally, sighted keeps it, and the gated middle saturates. Superseded by the two-branch architecture, which separates the two paths into branches instead of …
  - `/scratch/vsp7230/Voltage_Denoising/jobs/sf_center_variants.sbatch, jobs/sf_adaptive_full_variants.sbatch`
- **constrained event residual branch** _(asserted)_ — Freeze the clean temporal baseline (kriging or adaptive_sharp SUPPORTFormer) and learn a SMALL blind-spot same-frame residual only where the centre f…
  - → The mechanism test was deliberately small (4 acqs x 1200 frames, 2 epochs, 50/50 event-vs-quiet sampling). The loose control exists precisely because the constrained version was suspected of never opening its gate. No promotion followed; superseded by the two-branch fusion.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/sf_constrained_event_00050.sbatch, sf_constrained_event_loose_00050.sbatch, sf_adaptive_sharp_event_residual_1gpu.sbatc…`
- **joint-ViT vs factorized-TimeSformer encoder (v3 backbone A/B)** — Smooth-first v3 redesign run in two backbones on the same 72-acq / holdout-00050 protocol: sf_v3arch = ViT-style joint-attention temporal query-decod…
  - → The factorized run sf_v3a_fact is the one that became the project's blind baseline (model_11 = the 12-epoch converged snapshot). LANDMINE recorded: sf_v3a_fact is the REAL factorized run and must not be conflated with sf_v3f_p8. The joint backbone lost again later inside the two-branch family.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/sf_v3arch_00050.sbatch, sf_v3fact_00050.sbatch, sf_v3f_p8_00050.sbatch; memory timesformer-factorized-runs`
- **lg_bs8 (blind-spot radius 8, 10-epoch)** — The largest blind-spot radius tested.
  - → epoch 3: bgSigma17 18.0, amp 0.967, 4/4, FP 33.5 - on the radius curve.
  - `key_results/TWOBRANCH_CONFIG_LEDGER.md`
- **per-ROI gain map** — Replace the single global add-back gain with one gain per ROI, built from the ROI masks (zero GPU).
  - → FIXES AMPLITUDE, DOES NOT FIX HALLUCINATION: 96.4% keep, faithfulness error 0.07 vs 0.38; 15 of 16 ROIs needed >1.5x because the global gain was pinned by the one dominant cell ROI5. The FP problem is untouched, so it dies with the hybrid.
  - `run12-eodfix-timesformer.md, spike-preservation-push.md`
- **sf_krig_ce_pool4_tv035 / smoke_constrained_event / sov_a** _(unclear)_ — Constrained-event experiments on the kriging recon (pool 4, TV 0.35), the constrained-event smoke test, and 'spike-on-ViT' (sov_a: spike_w 8, l1_frac…
  - → Each produced event_best/event_last or a spike_last checkpoint; sov_a also produced denoised_00050.tif. All predate the canonical gate and were superseded by the run12 constrained-event pilots.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/{sf_krig_ce_pool4_tv035,smoke_constrained_event,sov_a}/; jobs/sf_constrained_event_00050.sbatch,…`
- **sf_run12_block3_arch_block3 (control)** — The unchanged Block3 architecture, retrained inside the arch sweep as the control arm.
  - → amp 0.811, 4/4, bg σ 126.94 / 127.73, ROI-7 σ 51.4, FP 11.92. The control the other three had to beat and none did.
  - `/scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/bandsplit_arch/arch_block3_s14/fp_gate_scores.json`
- **sf_run12_spatial_blind_tsf_pilot** — The founding two-branch pilot: TimeSformer predicts a temporal baseline without frame t, PLUS a Laine spatial blind-spot branch that SEES frame t but…
  - → Amplitude fixed (spike gain 68-134%) but the noise floor was 4x worse than the blind model. This is the run that established jitter and spike-preservation are the same axis, and it is the ancestor of everything in the live family.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_spatial_blind_tsf_pilot/ (model_0..2, model_best); jobs/spatial_blind_timesformer_run12…`
- **sf_run12_spike_aware_event_pilot** _(unclear)_ — Constrained-event mechanism test: a FROZEN blind model owns the smooth envelope while only a spatially blind, POSITIVE event branch trains (laine_ch …
  - → event_best.pth / event_last.pth + denoised_00017.tif produced; no canonical scoreboard row. Superseded by the spatial-blind two-branch which does the same job structurally.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_spike_aware_event_pilot/; jobs/spike_aware_event_pilot.sbatch`
- **sf_run12_spikekeep (center_mode=gated on run12)** — Open the same-frame pathway on run12 (center_mode=gated) so 1-frame spikes can reach the output, with centre corruption to block the identity shortcu…
  - → Produced sf_run12_yf4400_gated and sf_run12_sb_full3 (3 full-4400 epochs + both inferences). The gated line is the one recorded as saturating its gate while still merging the doublet. Superseded by the two-branch split.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/sf_run12_spikekeep.sbatch, jobs/sf_run12_arm.sbatch, jobs/build_gated_final_visuals.sbatch`
- **sf_run12_tb_lv_bs6 (blind-spot radius 6)** — Lever-fleet arm: bs_radius 4 -> 6 on the spatial-blind Laine branch, 6 epochs, spatial_pen 0.
  - → ep3: bgσ17 25.97, amp 1.010, 4/4, FP 38.0. On the radius curve (6 -> 7 -> 8 gives 26.0 -> 22.3 -> 18.0) but the radius axis is second-order and buys the worst FP in the project.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_tb_lv_bs6/; key_results/experiments/twobranch_v2/tb_lv_bs6/fp_gate_scores.json`
- **sf_run12_tb_lv_bs7 (blind-spot radius 7, 6 epoch)** — Lever-fleet arm: bs_radius 7, 6 epochs.
  - → ep1: bgσ17 22.26, amp 0.979, 4/4, FP 48.6 — among the worst FP in the project.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_tb_lv_bs7/; key_results/experiments/twobranch_v2/tb_lv_bs7/fp_gate_scores.json`
- **sf_run12_twobranch_v2_bs3_levers** — The earlier two-branch generation at bs_radius 3 with the lever set enabled; 12 checkpoints, epoch ladder scored ep1..ep9.
  - → ep0 row: bgσ17 97.13, amp 1.003, 4/4, FP 27.9. Epoch ladder ep1..ep8 shows bg σ rising 111.45 -> 153.88 while amp stays ~0.98-1.00; ep9 bgσ17 154.5, amp 0.982, FP 14.5. Superseded by v3 bs4/bs5.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_twobranch_v2_bs3_levers/; key_results/experiments/twobranch_v2/twobranch_v2_ep{1..8}/fp…`
- **sf_run12_twobranch_v3_bs5** — Sibling of bs4 at bs_radius 5, 10 epochs, spatial_pen 0.
  - → ep0/1: bgσ17 30.23, amp 0.999, 4/4, FP 49.2. Quieter than bs4 but the user preferred bs4 by eye.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_twobranch_v3_bs5/; key_results/experiments/twobranch_v2/twobranch_v3_bs5/fp_gate_scores…`
- **sf_v3c_spike / sf_v3c_adaptive_sharp_center_stripe_pilot** _(unclear)_ — v3c architecture (joint backbone + spike_head, spike_w 8, l1_frac 0.6) on acq00050, and a smaller v3c pilot (dim 512, depth_tf 8, heads 8) probing th…
  - → Both trained to completion with movies. The centre-stripe pilot fed the finding that the period-6 x-varying stripe is a RECON artifact fixed by destripe_gaussx, and that an FFT notch for it is REJECTED (always check a zoom).
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_v3c_{spike,adaptive_sharp_center_stripe_pilot}/; jobs/sf_v3c_spike_00050.sbatch, jobs/sf_adap…`
- **sf_v3f_p8 (patch size 8)** _(unclear)_ — Factorized TimeSformer with --patch 8 instead of 16 on acq00050 splatted_aligned.
  - → 3 checkpoints incl. a '_snap_apples' snapshot. Recorded in memory as the run that must NOT be conflated with sf_v3a_fact — sf_v3a_fact is the real factorized headline.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_v3f_p8/; jobs/sf_v3f_p8_00050.sbatch; memory timesformer-factorized-runs.md`
- **spatial-blind TimeSformer (two-branch v1 ancestor)** — Blind spot moved from the time axis to the space axis so the centre frame stays visible.
  - → σ 55.65, noise_red 2.53×, spike_keep 57.14%, detect 0.917, spike SNR 8.08, FP 15.0/silent cell — amplitude fixed relative to temporal-blind but the noise floor is ~4× worse.
  - `/scratch/vsp7230/Voltage_Denoising/figs/run12_gt/run12_00017_scores.json`
- **spatial-blind two-branch TimeSformer pilot (3 epochs, 1600 frames, bs_radius 2)** — The first two-branch run: frozen-topology blind temporal TimeSformer plus a Laine same-frame branch with radius-2 blind spot and pointwise fusion; ev…
  - → A large real win on every spike axis: noise_red 2.53x (from blind's 17.56x), spike amp kept 57.1% (from 38.7%), detect 91.7% (from 66.7%), silent FP 15.0/cell (from 51.7), zero erased doublets - but the ROI7 1651->1655 doublet is still MERGED (dip_frac 0.16 vs input 0.37) and 2909->2911 REGRESSED to 0.04 with 4 maxima…
  - `archive_superseded/PROJECT_MEMORY.md (job 14751479); archive_superseded/SESSION_MEMORY.md; key_results/CAMPAIGN_STATUS_20260806.md`
- **spatial_blind bs3 full run12 (ARM=base / ARM=gain)** — Successor to the bs2 pilot fixing three measured defects: bs_radius 2->3 (leak), full 4400 frames instead of 1600, and a signal-dominated loss term. …
  - → Leak arithmetic measured on this exact input (quiet block 200-560, succ-diff noise field, border 16): ACF C(0,1)=0.377 C(1,0)=0.552 C(1,1)=0.217, C(2,0)=0.121, C(2,1)=0.048. A linear predictor over the visible half-plane rebuilds R^2=0.041 of the target's own noise at r=2 and 0.0007 at r=3. ARM=gain was invalid: --roi…
  - `/scratch/vsp7230/Voltage_Denoising/jobs/spatial_blind_bs3_full_run12.sbatch; contradiction noted in jobs/twobranch_v2_levers_run12.sbatch header`
- **SUPPORTFormer v1 / v2 / v3 lineage** — In-house family: v1 = SUPPORT's hole-conv spatial blind spot with a TRANSFORMER temporal encoder replacing SUPPORT's U-Net; v2 = ViT-Base VideoMAE-pr…
  - → The whole transformer stack sits at the BOTTOM of the spike axis: SUPPORTFormer (support100) 2.1% keep, ViT-temporal 6.8%/38.6x, ViT-multitask blind-spot 3.4% (worse than temporal). Caveat: the canonical scorer's default reference is the SPLAT domain, which under-reports kriging-trained models (7% splat-ref vs ~79% kr…
  - `/scratch/vsp7230/Voltage_Denoising/jobs/support_transformer.sbatch, support_transformer_v2.sbatch, support_transformer_v3.sbatch; memory denoiser-menu-spike-ax…`
- **tb_lv_bs6 (blind-spot radius 6)** — Radius-6 point on the blind-spot curve.
  - → epoch 3: bgSigma17 26.0, amp 1.010, 4/4, FP 38.0.
  - `key_results/TWOBRANCH_CONFIG_LEDGER.md`
- **two-branch v3 bs5** — Same model at blind-spot radius 5.
  - → 4/4, amp 0.999–1.000, ROI-7 quiet σ 103.12, bg σ 30.23, FP 49.23/silent cell. Quieter than bs4 on background but the user preferred bs4.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/twobranch_v2/twobranch_v3_bs5/fp_gate_scores.json`
- **twobranch spatial-blind pilot (bs_radius 2)** — Temporal TimeSformer with the centre frame excluded, fused pointwise with a Laine spatial-blind-spot branch that DOES see the centre frame; 121.35 M …
  - → Amplitude problem SOLVED: 68-134% of spike kept vs blind's 33-57%. But noise floor 4x worse. Measured on the checkpoints: pilot model_2 centre_tap +0.950, H(220)/H(0) +0.626, bg sigma 265.9; blind model_11 centre_tap +0.000, H220/H0 -0.332, bg sigma 3.85 -- i.e. it passes 63% of a 220 Hz doublet where blind INVERTS it…
  - `/scratch/vsp7230/Voltage_Denoising/jobs/spatial_blind_timesformer_run12.sbatch (job 14751479); header of jobs/twobranch_v2_levers_run12.sbatch`
- **twobranch v2 bs3 lever runs (ep0 and ep9)** — The bs_radius-3 lever run at its first and last epochs, plus the joint-ViT counterpart.
  - → bs3 ep0: 4/4, amp 1.003, quiet σ 100.69, bg 97.13, FP 27.92. bs3 ep9: 4/4, amp 0.982, quiet σ 104.58, bg 154.5, FP 14.46 — background 1.6× worse after nine more epochs while FP halves. vit_joint bs3 ep0: 4/4, amp 1.039, bg 90.15, FP 30.62; ep9: 4/4, amp 0.972, bg 138.3, FP 17.92. Same U in both backbones.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/twobranch_v2/twobranch_v2_bs3_levers*/fp_gate_scores.json; .../twobranch_vit_joint_bs3_levers*/fp_ga…`
- **twobranch_v2_bs3_levers** — Direction 3: the two-branch model at bs_radius 3, full 4400 frames, 10 epochs, on the SESSION-ALIGNED data frame, with every spike lever in train.py …
  - → bg sigma monotone up across training: ep0 97.13 -> ep9 154.51; centre_tap +0.597 -> +1.079; H220/H0 +0.6049 -> +0.7108. select_epoch_transfer shipped ep0 by construction.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/twobranch_v2_levers_run12.sbatch; epoch_selection.json quoted in jobs/infer_latest_ckpt_promote.sbatch header`
- **twobranch_v2_bs3_levers (+ ep9) and twobranch_vit_joint_bs3_levers (+ ep9)** — The v2 two-branch runs at blind-spot radius 3 with all levers on, factorized vs joint-attention encoders, scored at two epochs.
  - → v2_bs3_levers: 4/4, amp 1.003, sigma 114.6, bg 97.1, FP 27.92; at ep9 4/4, 0.982, 116.8, 154.5, FP 14.46. vit_joint_bs3_levers: 4/4, 1.039, 120.9, 90.2, FP 30.62; at ep9 4/4, 0.972, 119.6, 138.3, FP 17.92. The only family at ~100% amplitude with 4/4, and it keeps ~100% of the noise too.
  - `key_results/METHOD_REGISTRY.md`
- **twobranch_v3_bs5 epoch 0/1** — The same v3 config at blind-spot radius 5.
  - → bgSigma17 30.2, amp 0.999, 4/4, FP 49.2 - quieter than bs4 but the user preferred bs4 by eye.
  - `key_results/TWOBRANCH_CONFIG_LEDGER.md; experiments/twobranch_v2/twobranch_v3_bs5/fp_gate_scores.json`

### ❓ unknown (2)

- **sf_run12_guard02_frozen_bandsplit_fc80** _(unclear)_ — Frozen band-split at crossover fc 80 Hz built from the guard-02 arms; inference-only dir (two denoised tifs, no checkpoints).
  - → Never scored on the canonical scoreboard — no scores file exists in the dir.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_guard02_frozen_bandsplit_fc80/`
- **the REAL SUPPORT on run12 (bs_size sweep)** _(unclear)_ — Train genuine SUPPORT (spatial blind spot on the centre frame, concat-fused with a U-Net over neighbour frames) on run12. Written because support_tra…
  - → Job written 2026-07-25 with the correct diagnosis of the v3 architecture. No score for the run12 SUPPORT sweep appears in the sources read.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/support_run12_proper.sbatch`

## Loss terms & levers  (94)

### ✅ live-or-won (9)

- **flicker penalty (--flicker_w)** — New train.py term penalising the spatially coherent deviation of the prediction from its own temporal baseline, BACKGROUND pixels only (--flicker_dil…
  - → Dominates on all three axes at once. r11_fl1 model_0: bg sigma 10.25, in-cell sigma 26.37, amp 0.947, vs the no-flicker control r11_sub15 model_0 at 14.34 / 67.03 / 0.815 and the prior best r11_l1_p15 ep0 at 13.6 / 68.9 / 0.838. In-cell/bg ratio 2.6x with amplitude UP = not the flattening trap. The penalty also stops …
  - `/scratch/vsp7230/Voltage_Denoising/jobs/run11_fruitful.sbatch; memory run11-flicker-penalty-wins`
- **run11 L1 vs L2 spatial-penalty norm** — A/B of the spatial penalty norm on the new run11 data, warm-started from FINAL_MODEL, 6 epochs, every epoch inferred.
  - → L1 @0.15 DOMINATES the shipped L2 @0.5 on every axis: bg σ 13.62 vs 39.04, in-cell σ 68.91 vs 83.22, amplitude 0.838 vs 0.796 (all ep0). L1 @0.05 is too weak — bg σ 49.69, worse than doing nothing new, so it is the coefficient not the norm (0.05→0.15 moves bg σ 3.6×). Epoch 0 wins in all three runs on BOTH axes; r11_b…
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/run11_pen/scores_00017.json`
- **run11 spatial_pen NORM A/B (L1 vs L2)** — Two-branch warm-started from FINAL_MODEL, retrained on run11 (17 acqs, 180x499, own norm.npz because --norm_from hard-errors on a different img_size)…
  - → L1 @ 0.15 DOMINATES the shipped L2 @ 0.5 on all three axes: bg sigma 13.6 vs 39.0, in-cell sigma and amplitude 0.838 vs 0.796. Not a trade. ep0 wins all three runs on both axes. Scored with score_reference_free.py (estimator A), which reads ~40% higher than the ledger's bgSig17 -- never mix the columns.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/run11_pen_fleet.sbatch; memory run11-l1-spatial-pen-wins`
- **sf_run12_lg_pen05 (= FINAL_MODEL, epoch 2)** ⚠️**VERIFIER-FLAGGED** — run12 two-branch v3 factorized, bs_radius 5, spatial_pen 0.5 L2, 10-epoch budget, warm-start from sf_run12_spatial_blind_tsf_pilot. Shipped as key_re…
  - → The ledger's own table contains at least three configs with amp > 1.000: twobranch_v3_bs4 ep0 at 1.038, tb_lv_bs6 at 1.010, and lg_pen05 at 1.029 - plus tb_lv_spen05_ep1 at 1.042, twobranch_vit_joint at 1.039 and twobranch_v2_bs3_levers at 1.003 in the fp_gate files. lg_pen05 is the only config that gains amplitude WH…
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_lg_pen05/; /scratch/vsp7230/Voltage_Denoising/key_results/experiments/twobranch_v2/lg_p…`
- **sf_run12_lg_pen05 epoch 2 = FINAL_MODEL (spatial_pen 0.5 L2, 10-epoch)** — Two-branch v3 at bs_radius 5 with the L2 spatial penalty at 0.5, trained 10 epochs, epoch 2 shipped.
  - → THE WINNER of the lever sweep: bgSigma17 9.7, amp 1.029 (the only config that GAINS amplitude), topology 4/4, FP 29.6, against raw 486.7. Its epoch curve is a U: bg sigma 14.17 -> 11.42 -> 9.73 then 11.71 / 11.44 / 10.94. Shipped at key_results/FINAL_MODEL/. NOT yet judged by eye against bs4.
  - `key_results/TWOBRANCH_CONFIG_LEDGER.md; key_results/FINAL_MODEL/`
- **spatial_pen (L2 spatial penalty on the Laine branch)** — Penalty pricing the spatial branch's output magnitude; the one knob in the two-branch family that moves the result.
  - → THE ONLY LIVE LEVER. bgσ17 walks 26.0 (pen 0) → 22.8 (0.05) → 18.3 (0.15) → 11.5 (0.5, 6 epoch) → 9.7 (0.5, 10 epoch, ep2) while amplitude goes UP to 1.029. Full rows: spen005 ep1 bg 22.8/amp 0.949/FP 26.7; spen015 ep4 18.3/0.985/23.2; spen05 ep5 11.5/0.951/23.9; spen05_ep1 11.4/1.04/28.0. Every other knob lands 26–33.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/TWOBRANCH_CONFIG_LEDGER.md; /scratch/vsp7230/Voltage_Denoising/key_results/experiments/twobranch_v2/tb_lv_spen*/…`
- **spatial_pen (L2, coefficient sweep 0.05 / 0.15 / 0.5 / 0.7 / 1.0 / 1.4 / 2.0)** — L1/L2 penalty on model.last_spatial_contribution — a sparsity price on the Laine spatial branch (branch OFF on background), not shrinkage.
  - → THE ONLY KNOB THAT MOVES ANYTHING. bg sigma17: pen0.05 22.8, pen0.15 18.3, pen0.5 9.7, pen0.7 10.8, pen1.0 10.4, pen1.4 9.4, pen2.0 9.5. AMPLITUDE FALLS OFF A SHELF above 0.5: 1.029 -> 0.935 -> 0.892 (3/4 topology) -> 0.915 -> 0.890 (2/4). THE CLIFF STARTS AT pen 1.0, not 2.0; treat everything >=0.7 as unsafe (pen 1.4…
  - `twobranch-lever-sweep-spatial-pen.md`
- **spatial_pen L1 norm at 0.15 (run11)** — Switch spatial_pen from L2 to L1 and sweep the coefficient on run11 (3 x 6-epoch runs warm-started from FINAL_MODEL).
  - → L1 @ 0.15 DOMINATES the shipped L2 @ 0.5 on EVERY axis: bg sigma 13.6 vs 39.0 (2.9x quieter), in-cell sigma 68.9 vs 83.2, amplitude 0.838 vs 0.796. L1 @ 0.05 is WORSE than not changing the norm at all (49.7 / 118.5 / 0.799) — it is the coefficient that matters, not the norm by itself. Epoch 0 wins all three runs on bg…
  - `run11-l1-spatial-pen-wins.md`
- **spatial_pen lever (the one live knob)** — --spatial_pen coefficient on the two-branch loss, swept 0.0 / 0.05 / 0.15 / 0.5 / 2.0 at 6 epochs and 0.5 at 10 epochs, all else at the approved-rend…
  - → The ONLY lever that moves the result. bgsigma17: 0.0->26 area, 0.05->22.8 (amp 0.949), 0.15->18.3 (amp 0.985), 0.5 @6ep->11.5 (amp 0.951), 0.5 @10ep ep2 -> 9.7 with amplitude UP at 1.029, 4/4 topology, FP 29.6. pen 2.0 -> bgsigma 9.5 but only 2/4 topology. Raw input reference: bg 486.7, amp 1.000.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/twobranch_lever_fleet.sbatch; key_results/TWOBRANCH_CONFIG_LEDGER.md`

### 🔨 built-not-judged (5)

- **flicker penalty (--flicker_w, background-only, 17 px box blur)** — Penalise the spatially COHERENT deviation of the prediction from its own temporal baseline, background pixels only (flicker_dilate 8), box blur 17 px…
  - → THE BIGGEST LEVER SINCE spatial_pen AND IT DOMINATES ON ALL THREE AXES AT ONCE: run11 held-out 00017 bg sigma 13.6 -> 10.25, in-cell sigma 68.9 -> 26.37 (2.6x quieter), amplitude 0.838 -> 0.947. NOT the flattening trap: in-cell/bg ratio is 2.6x and amplitude went UP. It also STOPS THE DRIFT (flat 10.25 -> 10.91 out to…
  - `run11-flicker-penalty-wins.md, loss-is-87pct-recon-term.md`
- **flicker penalty (--flicker_w, bg-only, 17 px blur)** — Penalise large-lag spatial coherence of the frame-to-frame residual over background pixels — aimed directly at the invented 16–24 px texture.
  - → THE BIGGEST LEVER SINCE spatial_pen; dominates on all three axes at once on run11 held-out 00017 (12 events): bg σ 14.34 → 10.25, in-cell σ 67.03 → 26.37, amplitude 0.815 → 0.947 (p25 0.868, p75 1.034). Sub-step rows: s3000 10.47/25.72/0.946; s14000 10.91/28.71/0.924. Not the flattening trap — in-cell/bg ratio 2.6× an…
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/run11_fruitful/parts/r11_fl1_0.json; .../r11_fl1_s3000.json; .../r11_fl1_s14000.json`
- **flicker penalty --flicker_w (background-only coherent-deviation penalty, 17 px …** — Penalise the spatially coherent deviation of the prediction from its own temporal baseline on background pixels only (flicker_dilate 8, box blur 17 p…
  - → THE BIGGEST LEVER SINCE spatial_pen and it dominates on all three axes at once (run11 held-out 00017, score_reference_free ruler): bg sigma 13.6 -> 10.25, in-cell sigma 68.9 -> 26.37 (2.6x quieter), amplitude 0.838 -> 0.947. Not the flattening trap - in-cell/bg is 2.6x and amplitude went UP. Untested on run12; flicker…
  - `memory run11-flicker-penalty-wins; key_results/experiments/run11_fruitful/; jobs/run11_fruitful.sbatch`
- **high-band GAIN sweep (g 0.50-1.00 x s in {1,1.4,2}, 18 variants)** — out = low + g*(high - lowpass(high)) — trade grain against amplitude continuously; pure arithmetic on two band tifs, zero GPU, 30 s/acq.
  - → THE SWEEP EXISTS (figs/roi7_explorer/bandsplit_gain/, all 18 scored) — do not re-propose it. FP improves MONOTONICALLY WITH GRAIN (s1_g0.50 FP 14.00 -> s2_g1.00 FP 10.15), so the FP-optimal variant is the noisiest one. g=0.80 is the floor: below it topology breaks to 3/4. Reachable quiet end at full topology = s1_g0.8…
  - `the-grain-vs-spike-frontier.md`
- **r11_fl1 (flicker penalty, run11)** — run11 two-branch trained with the NEW --flicker_w 1.0 penalty (coherent background deviation from own temporal baseline, box-blur 17 px, --flicker_di…
  - → model_0 (end ep0): bg σ 10.25, in-cell σ 26.37, amp 0.947 on run11 held-out 00017 (score_reference_free ruler; raw = 495.3 / 735.3 / 1.000). s3000 = 10.47/25.72/0.946; s14000 = 10.91/28.71/0.924. Dominates the prior best r11_l1_p15 ep0 (13.6/68.9/0.838) on ALL THREE axes at once. in-cell/bg = 2.6x, i.e. NOT the flatte…
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/r11_fl1/ (model_0 + model_s1000..s14000); /scratch/vsp7230/Voltage_Denoising/key_results/experim…`

### 🆕 untried-proposed (10)

- **A3 Blind2Unblind re-visible loss** — Paired masked and detached full-view passes with a scheduled re-visible residual coupling; the published method is ||d_blind + beta*d_visible_detache…
  - → NOT implemented as the published objective - the existing center_mask_prob / center_event_mask_boost flags are only Bernoulli corruption hooks and relabelling the two-branch run as A3 would be false. One a3_blind2unblind row does exist on the canonical gate: 4/4, amp 0.745, sigma 108.4, bg 409.4, FP 11.54. Its 3x3 adj…
  - `key_results/OPEN_DIRECTIONS.md A3; key_results/METHOD_REGISTRY.md; key_results/SELF_SUPERVISED_REVIEW_METHOD_TRIAGE_20260807.md · /scratch/vsp7230/Voltage_Deno…`
- **A4 Noise2Same (J-invariance regularizer)** _(asserted)_ — Unmasked reconstruction plus an invariance penalty instead of a hard blind spot.
  - → Never run. Deprioritised behind A2/A3 because a point-estimate loss can still choose conditional-mean smoothing as every local centre-visible pilot did; recommended only as an auxiliary term paired with valid arms and spectral model selection.
  - `key_results/OPEN_DIRECTIONS.md A4; key_results/METHOD_ARCHITECTURE_LOSS_TABLE.md section C`
- **flicker_w on run12 / flicker hyperparameter sweep** _(asserted)_ — PROPOSED. The flicker penalty has only ever been run on run11, at flicker_w = 1.0 and flicker_blur = 17, for 2 epochs. Untested: flicker_w != 1.0, fl…
  - → NOT RUN. If it transfers it replaces sf_run12_lg_pen05 as FINAL. Blocker on the record: --flicker_w currently REQUIRES --event_roistack (train.py:250) for its background definition, so the best lever available is itself mask-dependent — the background needs deriving from data first.
  - `memory run11-flicker-penalty-wins.md, maskfree-run12-flattens-spikes.md; /scratch/vsp7230/Voltage_Denoising/jobs/run11_fruitful.sbatch`
- **Inverse-propensity loss correction (CellMincer recipe)** _(asserted)_ — PROPOSED. Oversample bright crops to 50% of the batch AND correct the loss by the known constructed ratio, so the ESTIMATOR is unchanged and only com…
  - → NOT RUN. Directly targets the measured failure: importance sampling alone cannot move amplitude because it does not change what you estimate.
  - `memory flattening-is-the-l2-optimum.md (CellMincer, npj Imaging 2024)`
- **inverse-propensity loss correction (CellMincer)** _(asserted)_ — Oversample bright crops to 50% of the batch but CORRECT the loss by the known constructed ratio, so the estimator is unchanged and only compute is re…
  - → PROPOSED, NOT BUILT. Named as 'the mask-free attempt done right', on the argument that importance sampling alone changes where you spend compute but not what you estimate.
  - `flattening-is-the-l2-optimum.md`
- **L1 spatial_pen 0.15 → 0.3 → 0.6 at 10 epochs** _(asserted)_ — Next coefficient sweep for the L1 spatial penalty on run11, at the 10-epoch budget that won on run12 rather than 6.
  - → NOT YET RUN. Justified by 0.05 → 0.15 moving bg σ 3.6× (49.7 → 13.6), so the coefficient rather than the norm is the lever.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/TWOBRANCH_CONFIG_LEDGER.md run11 section`
- **make flicker_w mask-free** _(asserted)_ — Derive the background region for the flicker penalty from the data (e.g. temporally-stable, never-salient pixels) instead of the dilated roistack.
  - → NOT YET DONE. train.py:250 currently requires --event_roistack for --flicker_w, so the biggest lever found is mask-dependent.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/POSITION_AND_MASK_AUDIT_20260819.md section 4 and 5 item 4`
- **Posterior sampling instead of the conditional mean** _(asserted)_ — PROPOSED. Sample from the posterior rather than emitting its mean (e.g. GAP, Krull WACV 2024, shot-noise posterior sampling).
  - → NOT RUN. The perception-distortion tradeoff (Blau & Michaeli CVPR 2018) proves mean-distortion and perceptual quality are in inherent conflict — and it also EXPLAINS the invented-texture finding: pushing toward the perceptual end is exactly what hallucinates coherent texture, so spatial_pen is an ad hoc traversal of a…
  - `memory flattening-is-the-l2-optimum.md`
- **rescale the cross-arm witness gate** _(asserted)_ — Calibrate D2's unbiased gate, which is correctly LOCATED but wrong in magnitude.
  - → Never done. The separation is good (0.218 at events vs 0.013 on silent pixels); it is only the magnitude that is wrong, and calibration problems are fixable. Listed as next-step #2 in METHODS_TRIED.
  - `key_results/METHODS_TRIED.md Slide 12`
- **scale self-constraining loss L_SC (from FAST)** _(asserted)_ — PROPOSED. L_SC = ||f(G1(X)) - G1(f(X))||^2, an equivariance constraint that forbids an arbitrary output gain. Portable on its own — take the loss, NO…
  - → PROPOSED, NOT BUILT. Directly targets our observed failure mode, which is literally an arbitrary gain of 0.42. Portable on its own — explicitly do NOT take FAST's architecture or its L_ST with it.
  - `flattening-is-the-l2-optimum.md, no-post-support-sota-wave.md · memory flattening-is-the-l2-optimum.md (FAST, Nat Commun 2025)`

### 👁️⛔ visually-rejected (1)

- **band-split high-band GAIN sweep (18 variants, sigma 1/1.4/2 x gain 0.5-1.0)** — Scale the high band by a gain factor to trade grain against spike depth.
  - → The full frontier, all on one ruler: s2_g1.00 4/4 amp 0.730 sigma 58.5 bg 133.1 FP 10.15 (best FP ever); s1.4_g1.00 4/4 0.713/56.9/129.1/10.62; s2_g0.90 4/4 0.702/52.8/119.8/10.62 (the only cell passing all four gates); s1_g1.00 4/4 0.687/51.4/118.7/11.15; s1_g0.80 4/4 0.645/41.5/95.0/11.92 (the quiet end still at 4/4…
  - `key_results/METHOD_REGISTRY.md; figs/roi7_explorer/bandsplit_gain/gain_sweep_table.md; memory the-grain-vs-spike-frontier`

### ⛔ closed-negative (56)

- **A1 + w^gamma sharpening** — Raise the posterior gate weight to a power to sharpen it.
  - → Destructive as predicted: dip -> 0.256. The argument against gamma is now measured rather than asserted.
  - `key_results/METHODS_TRIED.md session 2026-08-05 row 4`
- **A1 post-hoc Bayesian posterior gating** — Post-hoc per-pixel posterior weight over a hard min/rank gate to blend the blind and spatial branches.
  - → CLOSED NEGATIVE. Halo genuinely fixed (halo_ratio 1.461 vs champion 73.67, or 2.7 vs 82.2 on the other scale) but dip 0.717/0.520 vs champion 0.942/0.860 and FP 30.85/silent cell (401 events) vs 10.62. bg σ 30.53 (00017) / 75.12 (00005). Lesson: a hard min/rank gate over time clips a PEAKED weight at its peak.
  - `/scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/posthoc_posterior/fp_gate_scores.json; /scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/posthoc_post…`
- **A2 posterior precision-temperature sweep** — Sweep the posterior prior-variance scale (0, 0.125, 0.25, 0.5, plus the already-computed calibrated 1.0), selecting ONLY on acquisition 00005 (both e…
  - → Scale 0.125 selected: 4/4 topology, amplitude 0.830, but ROI-7 sigma 99.6 and FP 23.85/cell. The pure prior (scale 0) lost 2/4 topology and still gave 22.77 FP/cell. Temperature tuning is therefore also closed -- keep the centre path but replace the spatial prior/objective.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/laine_a2_precision_sweep.sbatch (job 15451247); key_results/experiments/laine_a2/PRECISION_RESULTS.md`
- **A2 posterior precision-temperature sweep (pvs000 … pvs100)** — Sweep the posterior precision scale to trade prior smoothness against measurement fidelity; selected on 00005 then evaluated on held-out 00017.
  - → Monotone trade, no operating point clears. pvs000 (pure prior) 2/4 topo, amp 0.576, bg 84.7, FP 22.77; pvs0125 (selected) 4/4, amp 0.830, ROI-7 σ 99.6, bg 115.8, FP 23.85; pvs025 4/4, 0.881, 151.3, FP 24.77; pvs050 4/4, 0.916, 209.1, FP 23.31; pvs100 4/4, 0.935, 273.6, FP 21.92. FP never falls below 21.9 — worse than …
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/laine_a2/precision_sweep/*/fp_gate_scores.json`
- **A2 posterior precision-temperature sweep (pvs000/0125/025/050/100)** ⚠️**VERIFIER-FLAGGED** — Sweep the posterior precision scale, selecting only on acquisition 00005 before touching held-out 00017.
  - → Selected scale 0.0125 (not 0.125): 4/4, amp 0.830, ROI-7 sigma 99.6, bg 115.8, FP 23.85. All other rows as stated.
  - `key_results/METHOD_REGISTRY.md; key_results/experiments/laine_a2/PRECISION_RESULTS.md`
- **band-split crossover sigma sweep (0.7 / 1.0 / 1.4 / 2.0)** ⚠️**VERIFIER-FLAGGED** — Sweep the Gaussian crossover frequency between the blind low band and the block3 high band.
  - → On the canonical scorer s2 is BETTER than s1.4 on two of four gates: amp 0.730 vs 0.713 and FP 10.15 vs 10.62, at sigma 58.5 vs 56.9 and bg 133.1 vs 129.1. Four days after the C2 text was written, smooth_s2_v2ep44 was promoted as 'the best-scoring method the project ever produced' — which cannot be true if s2.0 were '…
  - `key_results/OPEN_DIRECTIONS.md section C2`
- **band-split crossover sigma sweep (s0.7 / s1 / s1.4 / s2)** ⚠️**VERIFIER-FLAGGED** — Sweep where the low/high hand-off sits in frequency.
  - → ROI-7 σ across the crossover is 51.4 (s1) – 58.5 (s2), not '56.8–58.5'. s0.7 has no scored σ at all. The 5.4-σ spread the range hides is about the same size as the gain knob's first step, so 'a single point in visual quality' is stronger than the data supports.
  - `the-grain-vs-spike-frontier.md, background-sigma-blindspot.md`
- **band-split gain sweep over the A3 Blind2Unblind arm (13 cells)** — Same gain sweep but with Blind2Unblind as the high-band arm.
  - → Every cell 4/4 topology but backgrounds are 1.5–3× worse: s1_g1.00 bg σ 385.8 / amp 0.714 / FP 11.62 down to s1_g0.40 bg σ 154.3 / amp 0.572 / FP 15.85. Strictly dominated by the block3 gain sweep.
  - `/scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/bandsplit_gain_a3/*/fp_gate_scores.json`
- **band-split gain x A3 sweep (13 variants over the Blind2Unblind low band)** — The same gain sweep run against the a3_blind2unblind arm instead of the blind TimeSformer low band.
  - → s1_g1.00 4/4 amp 0.714 sigma 98.3 bg 385.8 FP 11.62 down to s1_g0.40 4/4 amp 0.572 sigma 39.2 bg 154.3 FP 15.85. Every row is noisier at equal amplitude than the corresponding plain-gain row, so the A3 low band bought nothing.
  - `key_results/METHOD_REGISTRY.md`
- **band-split high-band GAIN sweep (18 cells: σ∈{1,1.4,2} × g∈{0.5…1.0})** — out = gauss_t(low,s) + g·(high − gauss_t(high,s)); explicit grain-vs-spike frontier over crossover width and high-band gain.
  - → THE FP GATE RUNS BACKWARDS: g0.50→1.00 gives FP 14.00→10.15, i.e. FP improves monotonically WITH grain. Quiet end at 4/4 topology is s1_g0.80 (ROI-7 σ 41.5, bg 95.0, amp 0.645, FP 11.92); anything below g0.80 drops to 3/4. Best FP is s2_g1.00 (FP 10.15, σ 58.5, amp 0.730). Do not re-propose — the sweep exists on disk.
  - `/scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/bandsplit_gain/*/fp_gate_scores.json; /scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/bandsplit_gai…`
- **D2 ablations (anchor 0.01 / 0.10 / 1.00, no-smoothing)** — 100-fold sweep of the footprint anchor plus a no-spatial-smoothing control.
  - → Nothing structural moves: ROI-7 sigma 56.89 / 56.96 / 55.78 / 56.68; all four keep 2909-2911 ([T,T] 0.598-0.611) and all four lose 1655 ([T,F] 0.231-0.235); FP 17.46 / 16.15 / 19.69 / 17.85, all worse than the annulus baseline.
  - `key_results/NMF_CLOSURE.md section 3.3`
- **de-banded (EOD-flatfielded) spike-keeping model, old FOV** — Train the spike-preserving model on the OLD 80-acq FOV using DE-BANDED (eod-flatfielded) adaptive_sharp recons so the denoiser has no static EOD stri…
  - → Ran with a de-band pass built first. Later closure: banding is the RECON, not the denoiser -- band/pixel ratio 0.049 raw vs 0.040 for FINAL_MODEL, i.e. unchanged; no denoiser tuning removes the horizontal lines, it needs a destripe at recon. (The flicker NEAR ROIs is the denoiser's: in-cell sigma 138.4 raw -> 113.4 bs…
  - `/scratch/vsp7230/Voltage_Denoising/jobs/sf_adash_spikekeep.sbatch, jobs/deband_oldfov_array.sbatch; memory banding-is-recon-not-denoiser`
- **event loss OFF (spike_w 0 and roi_amp_w 0, tb_lv_noevent)** — Turn the entire event-specific loss off to test whether it is what preserves the spike.
  - → NO EFFECT — amplitude is unchanged at 0.975 with 4/4 topology (bg 33.0, FP 34.4). The event loss is NOT what preserves the spike. Later explained: the architecture (center_mode spatial_blind) preserves it structurally.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/twobranch_v2/tb_lv_noevent/fp_gate_scores.json`
- **event loss OFF (tb_lv_noevent)** — spike_w 0 AND roi_amp_w 0 simultaneously -- the whole event-targeted loss removed, sampler untouched.
  - → bgsigma17 33.0, amp 0.975, 4/4, FP 34.4 -- no effect on amplitude. The event loss is NOT what preserves the spike in this architecture.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/twobranch_lever_fleet.sbatch; key_results/TWOBRANCH_CONFIG_LEDGER.md`
- **event-loss branch-scale sweep** — Sweep of the gated spatial branch's output scale under the event loss (11 settings).
  - → Built and recorded as an 11-row list; the family it belongs to (gated fusion) was closed on the HELDOUT_RESULTS numbers — best spike-keep 60.8% at FP 28.5/silent cell.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/gated_spatial/event_loss_branch_scale_sweep.json`
- **gated fusion — event loss (sf_run12_gate_b02_t1_s100_eventloss)** — Same gated architecture plus an explicit event-weighted loss term.
  - → ROI noise reduction 3.00×, jitter 200.68 (27.3× blind), spike kept 60.8%, detection 100%, spike SNR 9.53, FP 28.5/silent cell, doublets 2/4/0. Best spike-keep of the gated family; worst noise.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/gated_spatial/HELDOUT_RESULTS.md`
- **hybrid gain > 1 (k x gain sweep)** — Scale the gated spike-shaped residual by gain>1 since gain=1 add-back only half-fills the residual (r carries 86.7% of true spike amplitude).
  - → A METRIC LIFT THAT IS NOT REAL. k2.5/g2.0 = 13.28x noise AND 58.7% keep, strictly dominating the old champion on both axes — but gain is a pure amplitude multiplier that GAMES the median metric (k2.0/g2.5 scores 105.1% keep, above the reference = impossible). The shared-sigma fidelity MP4 shows k2.5/g2.0 OVERSHOOTS to…
  - `spike-preservation-push.md`
- **learned-fusion contrast-weight sweep (0.5 / 2.0 / 8.0)** — Sweep the weight on the same-frame contrast term that was supposed to protect fast transients.
  - → All three 0/4 topology. A 16-fold weight change moved validation metrics in the 4th decimal: frame MSE 0.0435995 / 0.0436024 / 0.0437566, contrast MSE 0.0652873 / 0.0652696 / 0.0653128. Measured same-frame spatial coefficient approximately 0.105 against an MSE optimum of 0.080 - the network sat ON the optimum.
  - `key_results/METHODS_TRIED.md Slide 6; archive_superseded/SPIKE_PRESERVATION_FINDINGS.md (job 14806150)`
- **non-negative (ordinary) NMF on the high-passed movie - NNLS control** — Explicit negative control forcing C >= 0 instead of signed traces.
  - → The constraint is ACTIVE in 100.0% of frames, the unconstrained coefficient is negative in 48.6-60.3% of frames, and FP explodes to 417.31 / 433.77 / 389.08 / 408.62 per silent cell against 13.69 / 19.15 / 12.31 / 21.15 for the identical unconstrained fits. Ordinary NMF on signed voltage data is closed permanently.
  - `key_results/NMF_CLOSURE.md section 2`
- **pen 0.15 + radius 7 combined (lg_bs7pen015)** — Combine the two live axes at one point.
  - → Works but bought nothing: bg 12.9, amp 0.972, 4/4, FP 25.2 — loses to pen 0.5 alone at radius 5 (11.5 at 6 epochs, 9.7 at 10). Only tested at one combination, so this is the weakest conclusion in the ledger.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/twobranch_v2/lg_bs7pen015_h3/fp_gate_scores.json`
- **post-hoc fusion alpha sweep out = (1−α)·blind + α·gated** — Linear blend between the blind TimeSformer and a spatially gated output, α = 0…1 in 0.1 steps.
  - → Monotone trade with no knee: α=0 noise_red 17.56×, keep 38.73%, SNR 15.22, FP 51.69, detect 0.667; α=0.5 4.86×, 47.50%, 12.02, FP 18.31, detect 0.833; α=1.0 2.53×, 57.14%, 8.08, FP 15.0, detect 0.917. Doublets never better than 2 resolved / 4 merged.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/jitter_analysis/fusion_alpha_sweep.csv`
- **r11_base_l2 (shipped L2 recipe on run11)** — run11 two-branch, 6 epochs, warm-start FINAL_MODEL, spatial_pen 0.5 L2 — the exact recipe that won on run12, transplanted unchanged to the new sessio…
  - → ep0 bg σ 39.043, in-cell σ 83.223, amp 0.7958; ep1-ep5 48.678 -> 53.732 bg, 96.679 -> 106.350 in-cell, amp 0.759-0.793. 2.9x noisier than L1@0.15 on the same data. Monotone degradation with training.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/r11_base_l2/ (model_0..5, DONE_TRAIN); key_results/experiments/run11_pen/scores_00017.json`
- **r11_base_l2 (the shipped L2 pen 0.5 recipe applied to run11)** — FINAL_MODEL's exact penalty configuration retrained on run11.
  - → ep0 bg sigma 39.0, in-cell 83.2, amp 0.796 - 2.9x noisier than the L1 0.15 run; ep1-5 degrade monotonically 48.7 -> 53.9 bg, 96.7 -> 106.5 in-cell, amp 0.76-0.78.
  - `key_results/TWOBRANCH_CONFIG_LEDGER.md run11 section`
- **r11_l1_p05 (L1 spatial penalty at 0.05, run11)** — The weaker L1 coefficient.
  - → Worse than doing nothing new: ep0 bg sigma 49.7, in-cell 118.5, amp 0.799; ep1-5 63.6 -> 72.1 bg and 136.9 -> 147.9 in-cell. So it is the COEFFICIENT not the norm: 0.05 -> 0.15 moves bg sigma by 3.6x.
  - `key_results/TWOBRANCH_CONFIG_LEDGER.md run11 section`
- **r11_l1_p05 (L1 spatial_pen 0.05, run11)** — Low-coefficient arm of the run11 L1-vs-L2 A/B: spatial_pen 0.05, norm l1, 6 epochs, warm-start FINAL_MODEL.
  - → ep0 bg σ 49.685, in-cell σ 118.452, amp 0.7989 — WORSE than doing nothing new (L2@0.5 = 39.0). ep1-5 63.6 -> 72.1 bg. Establishes it is the COEFFICIENT not the norm: 0.05 -> 0.15 moves bg σ by 3.6x.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/r11_l1_p05/ (model_0..5); key_results/experiments/run11_pen/scores_00017.json`
- **ROI-weighted MSE** — Weight the loss by the ROI mask so cell pixels count more.
  - → DEAD ON ARRIVAL — strictly COARSER than the already-dead saliency knob: the ROI mask is 8.08% of pixels on ALL frames vs spikes on ~0.1-0.25% of ROI-time, i.e. 10-100x less selective, so it cannot beat a lever that already failed.
  - `spike-preservation-push.md`
- **scaled event loss α=0.15 post-hoc blend** — Blend 15% of the event-loss gated output into the blind base.
  - → σ 11.65, spike amp 323.9, spike SNR 15.62, detect 1.0, FP 38.0/silent cell (494 total). Full-frame jitter 31.45 vs blind's 7.34. Detection recovered to 100% but FP tripled.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/results_dashboard/dashboard_data.json`
- **sf_krig_loss_w4 / w8 / w12 and sf_krig_spk / _w3 / _w6** _(unclear)_ — Six loss-weight arms on the kriging recon: three 'loss_w' weights (4/8/12) and three spike-weight arms (default/3/6).
  - → All six have model_best + one epoch checkpoint. Part of the systematic evidence that loss weighting alone is a proven dud on this problem. No canonical scoreboard rows.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_krig_{loss_w4,loss_w8,loss_w12,spk,spk_w3,spk_w6}/; jobs/sf_krig_spk.sbatch; memory spike-smo…`
- **sf_run12_guard02_timesformer_fusion_cw05 / cw2 / cw8 (contrast-weight sweep)** — The decisive loss-weight experiment: a 16-fold change (0.5 -> 2.0 -> 8.0) in the weight on the contrast term that is supposed to protect transients.
  - → All three 0/4. amp 0.471 / 0.464 / 0.432; bgσ17 16.88 / 15.42 / 15.75; FP 33.4 / 33.7 / 29.4. Validation metrics moved in the FOURTH DECIMAL PLACE: frame MSE 0.0435995 / 0.0436024 / 0.0437566, contrast MSE 0.0652873 / 0.0652696 / 0.0653128. Proof that loss weights cannot move a conditional mean.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_guard02_timesformer_fusion_cw{05,2,8}/fp_gate_scores.json; key_results/METHODS_TRIED.md…`
- **sf_run12_lg_bs7pen015 (radius 7 + pen 0.15 combined)** — The one test of combining the two live axes: spatial_pen 0.15 AND bs_radius 7, 10 epochs.
  - → ep3: bgσ17 12.91, amp 0.972, 4/4, FP 25.2. Works — but loses to pen 0.5 ALONE at radius 5 (11.5 at 6 epochs, 9.7 at 10). Combining the two axes bought nothing. Weakest conclusion in the ledger (one combination tested).
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_lg_bs7pen015/; key_results/experiments/twobranch_v2/lg_bs7pen015_h3/fp_gate_scores.json`
- **sf_run12_spikekeep / sf_adash_spikekeep** _(asserted)_ — Spike-weighted-loss arms (spike_w emphasis) on run12 adaptive_yfloor and on old-FOV adaptive_sharp respectively; each holds model_11 + model_best + a…
  - → Both are instances of the 'spike-weighted loss (spike_w) -> no effect' row. A globally MSE-trained estimator converges to the conditional mean; loss weights do not move a conditional mean, they only reweight which conditional mean you compute. Measured spatial coefficient of the event branch ~0.105.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_spikekeep/, sf_adash_spikekeep/; jobs/sf_run12_spikekeep.sbatch, jobs/sf_adash_spikekee…`
- **sf_run12_tb_fin_pen07 (spatial_pen 0.7)** — Cliff-bracket run: spatial_pen 0.7, bs_radius 5, 6 epochs.
  - → ep4: bgσ17 10.75, amp 0.935, 4/4, FP 25.2. Safe but strictly worse than pen 0.5 on both axes.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_tb_fin_pen07/; key_results/experiments/twobranch_v2/tb_fin_pen07/fp_gate_scores.json`
- **sf_run12_tb_fin_pen10 (spatial_pen 1.0)** — Cliff-bracket run: spatial_pen 1.0, bs_radius 5, 6 epochs.
  - → ep5: bgσ17 10.36, amp 0.892, topology 3/4 (LOSES AN EVENT), FP 23.8. This is where the topology cliff actually starts — not at 2.0 as previously believed.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_tb_fin_pen10/; key_results/experiments/twobranch_v2/tb_fin_pen10/fp_gate_scores.json`
- **sf_run12_tb_fin_pen14 (spatial_pen 1.4)** — Cliff-bracket run: spatial_pen 1.4, bs_radius 5, 6 epochs, otherwise the lever-fleet baseline.
  - → ep3: bgσ17 9.39 — the best background ever measured on the family — amp 0.915, 4/4, FP 25.0. Buys nothing: 0.3 bgσ for 11 points of amplitude vs pen 0.5. Its 4/4 is non-monotonic against pen 1.0's 3/4, so the whole region >=0.7 reads as unsafe.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_tb_fin_pen14/; key_results/experiments/twobranch_v2/tb_fin_pen14/fp_gate_scores.json`
- **sf_run12_tb_lv_noevent (event loss OFF)** — Lever-fleet arm: spike_w 0 AND roi_amp_w 0 — the whole event-supervision loss turned off, 6 epochs.
  - → ep4: bgσ17 32.98, amp 0.975, 4/4, FP 34.4. NO EFFECT on amplitude — the event loss is NOT what preserves the spike. (Later explained: the spatial_blind Laine branch preserves amplitude STRUCTURALLY; the ROI loss terms are ~1.2% of the gradient.)
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_tb_lv_noevent/; key_results/experiments/twobranch_v2/tb_lv_noevent/fp_gate_scores.json`
- **sf_run12_tb_lv_spen2 (spatial_pen 2.0)** — Top end of the penalty sweep: spatial_pen 2.0, 6 epochs, bs_radius 5.
  - → ep3: bgσ17 9.45, amp 0.890, topology 2/4 — loses HALF the reference events. FP 29.7. Rejected on topology, not on taste.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_tb_lv_spen2/; key_results/experiments/twobranch_v2/tb_lv_spen2/fp_gate_scores.json`
- **sf_run12_tb_lv_spikew (spike_w 4.0 -> 1.5)** — Lever-fleet arm: cut the spike loss weight from 4.0 to 1.5, 6 epochs.
  - → ep5: bgσ17 27.29, amp 0.998, 4/4, FP 35.8 — indistinguishable from the pen-0.0 baseline. NO EFFECT: the loss weight is not a live knob.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_tb_lv_spikew/; key_results/experiments/twobranch_v2/tb_lv_spikew/fp_gate_scores.json`
- **spatial-extent gate (local support fraction of w>theta in a K=15 box)** ⚠️**VERIFIER-FLAGGED** — Suppress weights whose spatial support is too small, smoothstepped.
  - → In the only measurement of it inside a real pipeline, turning the extent gate ON raises FP/silent cell from 30.85 to 47.92 — a 55% increase, and 4.5x the champion's 10.62. Calling it 'free' or 'the one piece of A1 worth keeping' is not supported by that table. What is defensible: spatial-extent gating is signal-NEUTRA…
  - `a1-posterior-closed-negative.md`
- **spatial_pen 0.15 combined with bs_radius 7** — The only test of combining the two live axes (penalty and blind-spot radius), 10-epoch budget.
  - → bgsigma17 12.9, amp 0.972, 4/4, FP 25.2 -- LOSES to pen 0.5 alone at radius 5 (11.5 at 6ep, 9.7 at 10ep). Combining the two axes bought nothing. Ledger flags this as its weakest conclusion (one combination only).
  - `/scratch/vsp7230/Voltage_Denoising/jobs/twobranch_lever_fleet.sbatch (lg_bs7pen015); key_results/TWOBRANCH_CONFIG_LEDGER.md`
- **spatial_pen 0.5 at bs_radius 4 (tb_fin_pen05bs4)** — Test whether the winning penalty transfers to the blind-spot radius the user actually approved by eye.
  - → IT DOES NOT. bg σ 32.5 at radius 4 versus 9.7 for the same penalty at radius 5 — 3.3× worse. amp 0.935, 4/4, FP 23.3. The radius the user liked and the penalty that works are not compatible; FINAL stays at bs5. Second and stronger of two observations that combining the two live axes loses.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/twobranch_lever_fleet.sbatch; key_results/TWOBRANCH_CONFIG_LEDGER.md point 7 · /scratch/vsp7230/Voltage_Denoising/key_r…`
- **spatial_pen cliff bracket (0.7 / 1.0 / 1.4 / 2.0)** — Bracket runs above pen 0.5 to find where the penalty starts destroying events.
  - → THE CLIFF STARTS IMMEDIATELY ABOVE 0.5. pen 0.7 ep4: bg 10.8, amp 0.935, 4/4, FP 25.2. pen 1.0 ep5: bg 10.4, amp 0.892, 3/4 ✗, FP 23.8. pen 1.4 ep3: bg 9.4 (best ever measured), amp 0.915, 4/4, FP 25.0. pen 2.0 ep3: bg 9.5, amp 0.890, 2/4 ✗, FP 29.7. bgσ barely moves across the whole bracket while amplitude falls off …
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/twobranch_v2/tb_fin_pen{07,10,14}/fp_gate_scores.json; .../tb_lv_spen2/fp_gate_scores.json`
- **spatial_pen cliff bracket 0.7 / 1.0 / 1.4** — Final bracket runs at the same 6-epoch budget, bs_radius 5, to locate where raising spatial_pen starts destroying events.
  - → bgsigma barely moves across the bracket (10.8 / 10.4 / 9.4 vs 9.7 at pen 0.5) while amplitude falls off a shelf (1.029 -> 0.935 -> 0.892 -> 0.915). pen 1.0 already loses an event (3/4 topology). pen 1.4 scoring 4/4 again is non-monotonic, so the whole region >=0.7 reads as unsafe. Conclusion: ~0.3 bgsigma costs ~10 po…
  - `/scratch/vsp7230/Voltage_Denoising/jobs/twobranch_lever_fleet.sbatch (tb_fin_pen07/pen10/pen14); key_results/TWOBRANCH_CONFIG_LEDGER.md`
- **spike-weighted loss (spike_w) on the blind model** — Upweight the loss at detected spike frames to stop the model smoothing them.
  - → No effect. Reason established: a globally MSE-trained estimator converges to the conditional mean, and loss weights only reweight which conditional mean you compute. Confirmed again in the 2026-08-14 two-branch sweep (spike_w 4.0 -> 1.5 changed nothing).
  - `key_results/METHODS_TRIED.md Slide 6; key_results/TWOBRANCH_CONFIG_LEDGER.md`
- **spike_w 4.0 -> 1.5 (tb_lv_spikew)** — Reduce the event-upweighting coefficient in the two-branch loss, everything else fixed.
  - → bgsigma17 27.3, amp 0.998, 4/4, FP 35.8 -- no effect. The loss weight is not a live knob.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/twobranch_lever_fleet.sbatch; key_results/TWOBRANCH_CONFIG_LEDGER.md`
- **spike_w loss weight 4.0 → 1.5 (tb_lv_spikew)** — Reduce the up-weighting of salient (spike) pixels in the reconstruction loss.
  - → NO EFFECT. bg 27.3, amp 0.998, 4/4, FP 35.8 — indistinguishable from baseline. Loss weight is not a live knob.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/twobranch_v2/tb_lv_spikew/fp_gate_scores.json`
- **spike_w loss weighting on the centre-blind model** — Up-weight the reconstruction loss at spike pixels/frames (clean ablation: spike_head OFF, l1_frac 0.7, w in {4,8,12}, 8 epochs).
  - → A DECISIVE DUD. spk_keep 6.6 / 6.7 / 6.9% against baseline 7.0% — 'moves nothing'. It only raises noise reduction 35x -> 56x. You cannot re-weight information that is not in the input. (This verdict does NOT transfer to the two-branch model, where same-frame evidence exists.)
  - `spike-preservation-push.md, spatial-blind-two-branch-result.md`
- **tb_fin_pen05bs4 (pen 0.5 at bs_radius 4)** — Test whether the winning penalty transfers to the radius the user actually approved.
  - → epoch 4: bgSigma17 32.5, amp 0.935, 4/4, FP 23.3 - 3.3x worse background than the same penalty at radius 5. The penalty is COUPLED to the radius, so the approved radius and the working penalty are not compatible and FINAL stays at bs5.
  - `key_results/TWOBRANCH_CONFIG_LEDGER.md`
- **tb_fin_pen07 (spatial_pen 0.7)** — Bracket run at penalty 0.7.
  - → epoch 4: bgSigma17 10.8, amp 0.935, 4/4, FP 25.2 - safe but strictly worse than pen 0.5 on both axes.
  - `key_results/TWOBRANCH_CONFIG_LEDGER.md`
- **tb_fin_pen10 (spatial_pen 1.0)** — Bracket run at penalty 1.0.
  - → epoch 5: bgSigma17 10.4, amp 0.892, topology 3/4 (LOSES an event), FP 23.8. The cliff starts here, not at 2.0.
  - `key_results/TWOBRANCH_CONFIG_LEDGER.md`
- **tb_fin_pen14 (spatial_pen 1.4)** — Bracket run above the winning penalty, 6-epoch budget, bs_radius 5.
  - → epoch 3: bgSigma17 9.4 - the best bg sigma ever measured - amp 0.915, 4/4, FP 25.0. It buys nothing: amplitude drops 11 points for 0.3 bg sigma. Its 4/4 is non-monotonic against pen 1.0's 3/4, so read the whole region >=0.7 as unsafe.
  - `key_results/TWOBRANCH_CONFIG_LEDGER.md`
- **tb_lv_noevent (spike_w 0 AND roi_amp_w 0, event loss OFF)** — Turn the entire event loss off to see what it was buying.
  - → epoch 4: bgSigma17 33.0, amp 0.975, 4/4, FP 34.4 - NO EFFECT. The event loss is not what preserves the spike; the spatial_blind architecture is.
  - `key_results/TWOBRANCH_CONFIG_LEDGER.md; key_results/POSITION_AND_MASK_AUDIT_20260819.md`
- **tb_lv_spen2 (spatial_pen 2.0)** — Lever-fleet run at penalty 2.0.
  - → epoch 3: bgSigma17 9.5, amp 0.890, topology 2/4 - loses two of four events, FP 29.7. Past the cliff; rejected on topology, not taste.
  - `key_results/TWOBRANCH_CONFIG_LEDGER.md`
- **tb_lv_spikew (spike_w 4.0 -> 1.5)** — Lower the spike loss weight in the two-branch model.
  - → epoch 5: bgSigma17 27.3, amp 0.998, 4/4, FP 35.8 - NO EFFECT. Loss weight is not a live knob (confirming the 2026-07 finding on a different architecture).
  - `key_results/TWOBRANCH_CONFIG_LEDGER.md`
- **temporal persistence gate w[t] <- min(w[t], max(w[t-1],w[t+1]))** — Sharpen the A1 posterior weight by requiring temporal persistence, justified from measured spike shape (FWHM 3.5 frames, 0% of events are one frame, …
  - → DESTRUCTIVE: dip 0.520 -> 0.241, FP 189.85. The justification smuggled in a false assumption — w is NOT flat across an event's >=3 frames, it tracks the prediction residual and is PEAKED, so min-against-neighbours pulls the centre frame (the spike) down. TRANSFERABLE LESSON: any hard min/rank operator over time clips …
  - `a1-posterior-closed-negative.md`
- **two-branch dead knobs: k4->8, spike_w 1.5, event-loss OFF, joint-ViT** — Four one-variable levers in the 10-lever 6-epoch fleet: temporal context k, spike weight, the ROI event loss, and swapping the factorized backbone fo…
  - → ALL DEAD. bg sigma17 28.8 / 27.3 / 33.0 / 33.4 against the pen-0.5 winner's 9.7, amp ~0.98 for all. Turning spike_w AND roi_amp_w to ZERO changes amplitude by 2% — whatever preserves the spike here, IT IS NOT THE LOSS WEIGHTING. Later explained: roi_trace + roi_amp together are 1.2% of the gradient.
  - `twobranch-lever-sweep-spatial-pen.md, loss-is-87pct-recon-term.md`
- **w^gamma weight sharpening** — Raise the posterior weight to a power to suppress weak responses.
  - → DESTRUCTIVE AS PREDICTED — dip -> 0.256. gamma suppresses weak real events as hard as blobs; now measured, not asserted.
  - `a1-posterior-closed-negative.md`

### 📦 superseded (13)

- **band-split crossover fc sweep (block3 / guard02 / restormer arms, fc10…fc120)** — Sweep of the temporal crossover frequency at which the blind low band is joined to a spatial high band; 51 composites scored.
  - → block3 arm peaks at fc40–fc45: retAbs 1.028/1.024, retFrc 1.376/1.384, sigBG 77.9/76.4, 4/4 topology. fc120 collapses to 2/4 with retAbs 0.077. guard02 arm never exceeds 3/4 at any fc. restormer arm caps at retAbs 0.450. Input reference: FP/cell 7.75, sigBG 481.9, sig7 1010.1.
  - `/scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/bandsplit_rescue/scoreboard_table.txt; .../per_event_table.txt`
- **gated + spike_w 3 on adaptive_sharp (old FOV)** _(asserted)_ — Factorized TimeSformer on the adaptive_sharp stage with center_mode gated, center_mask_prob 0.05, residual_scale 0.25, spike_w 3, l1_frac 0.65, 12 ep…
  - → Ran with the GT-anchored frontier eval every 2 epochs. Part of the adaptive_sharp training family that was later shown to be scored on the wrong geometry for run12 comparison (2200 x 150 x 382 vs run12's 4400 x 180 x 468).
  - `/scratch/vsp7230/Voltage_Denoising/jobs/sf_adaptive_sharp_gated_spkw_1gpu.sbatch, jobs/sf_adaptive_sharp_train_1gpu.sbatch, jobs/sf_adaptive_sharp_train_ddp.sb…`
- **r11_l1_p15 (L1 spatial penalty at 0.15, run11)** — Swap the L2 spatial penalty for an L1 sparsity prior at coefficient 0.15 on the run11 data.
  - → Dominates the shipped L2 recipe on run11 (score_reference_free ruler, held-out 00017): epoch 0 bg sigma 13.6, in-cell 68.9, amp 0.838 vs r11_base_l2's 39.0 / 83.2 / 0.796 - noise AND amplitude, not a trade. ep1 17.9/81.8/0.810; ep2-ep5 degrade 20.3 -> 23.3 bg and 87.0 -> 95.1 in-cell at ~0.79 amp.
  - `key_results/TWOBRANCH_CONFIG_LEDGER.md run11 section; memory run11-l1-spatial-pen-wins; experiments/run11_pen/scores_00017.json`
- **r11_l1_p15 (L1 spatial_pen 0.15, run11)** — run11 two-branch, 6 epochs, warm-start from key_results/FINAL_MODEL/model.pth, spatial_pen 0.15 with spatial_pen_norm=l1 (the sparsity prior instead …
  - → ep0 = bg σ 13.621, in-cell σ 68.909, amp 0.8382 — best of the run11_pen fleet on every axis. Degrades monotonically with training: ep1 17.898/81.785/0.810, ep2 20.295/87.033/0.794, ep3 21.580/90.655/0.789, ep4 23.275/95.141/0.798, ep5 23.150/94.482/0.793. Beat the shipped L2 recipe 39.0 -> 13.6 on bg σ, 83.2 -> 68.9 i…
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/r11_l1_p15/ (model_0..5); /scratch/vsp7230/Voltage_Denoising/key_results/experiments/run11_pen/s…`
- **sf_run12_tb_lv_spen005 (spatial_pen 0.05)** — Lever-fleet arm, low end of the penalty curve: spatial_pen 0.05, 6 epochs.
  - → ep1: bgσ17 22.82, amp 0.949, 4/4, FP 26.7.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_tb_lv_spen005/; key_results/experiments/twobranch_v2/tb_lv_spen005/fp_gate_scores.json`
- **sf_run12_tb_lv_spen015 (spatial_pen 0.15)** — Lever-fleet arm on the penalty curve: spatial_pen 0.15, 6 epochs.
  - → ep4: bgσ17 18.25, amp 0.985, 4/4, FP 23.2. On the curve; the walk 0.0 -> 0.05 -> 0.15 -> 0.5 gives bgσ 26 -> 22.8 -> 18.3 -> 11.5.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_tb_lv_spen015/; key_results/experiments/twobranch_v2/tb_lv_spen015/fp_gate_scores.json`
- **sf_run12_tb_lv_spen05 (spatial_pen 0.5, 6 epoch)** — Lever-fleet arm: spatial_pen 0.5 at the 6-epoch budget (the same lever that later won at 10 epochs).
  - → ep5: bgσ17 11.48, amp 0.951, 4/4, FP 23.9. Its ep1 scores even better on amplitude: bgσ17 11.39, amp 1.042, 4/4, FP 28.0. Works — same lever, shorter budget, slightly worse than the 10-epoch version.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_tb_lv_spen05/; key_results/experiments/twobranch_v2/tb_lv_spen05{,_ep1}/fp_gate_scores.…`
- **sf_v2_fix / sf_v2_pr62 / sf_v3_spk6 / sf_v3_spk12** _(unclear)_ — The v2-architecture generation on acq00050 splatted_aligned (arch v2 --pretrained, lr 2e-4, 12 epochs, laine_ch 48), plus two spike-weight arms at sp…
  - → Each holds 1-3 checkpoints and a denoised_00050.tif. This generation predates the FP gate and the exact-topology test; none has a canonical scoreboard row. sf_v3_spk6 also kept ep1 and ep3 previews.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_v2_{fix,pr62}/, sf_v3_spk{6,12}/; jobs/support_transformer_v{2,3}.sbatch`
- **sf_v3a_smooth / sf_v3a_spike** _(unclear)_ — Two early v3 arms on acq00050 splatted_aligned: a plain smooth-objective run and a spike_head + spike_w 8 / l1_frac 0.6 joint-backbone run.
  - → sf_v3a_smooth kept only model_0 and one ep0 movie; sf_v3a_spike has 5 checkpoints incl. GPU/CPU snapshot pairs. Both predate the FP gate and were never scored on it.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_v3a_{smooth,spike}/; jobs/sf_v3arch_00050.sbatch, jobs/sf_v3spike_00050.sbatch`
- **spike-preserving TimeSformer on the kriging recon** — Same architecture as the over-smoothing sf_v3a_fact (v3 factorized, patch16 dim768 depth12 heads12 k4) but trained on the KRIGING recon stage so it m…
  - → Ran and was inferred. This is the direct test of 'can loss weights alone rescue the spike'; the project's later controlled answer is no -- turning the whole event loss off changes nothing (amp 0.975 with spike_w 0 and roi_amp_w 0).
  - `/scratch/vsp7230/Voltage_Denoising/jobs/sf_krig_spk.sbatch, jobs/sf_krig_spk_infer.sbatch; key_results/TWOBRANCH_CONFIG_LEDGER.md row tb_lv_noevent`
- **tb_lv_spen005 (spatial_pen 0.05)** — The low end of the penalty curve.
  - → epoch 1: bgSigma17 22.8, amp 0.949, 4/4, FP 26.7.
  - `key_results/TWOBRANCH_CONFIG_LEDGER.md`
- **tb_lv_spen015 (spatial_pen 0.15)** — Lever-fleet run at penalty 0.15.
  - → epoch 4: bgSigma17 18.3, amp 0.985, 4/4, FP 23.2 - on the penalty curve.
  - `key_results/TWOBRANCH_CONFIG_LEDGER.md`
- **tb_lv_spen05 (spatial_pen 0.5, 6-epoch budget)** — The winning lever at the shorter 6-epoch budget.
  - → epoch 5: bgSigma17 11.5, amp 0.951, 4/4, FP 23.9 - works, slightly worse than the 10-epoch version.
  - `key_results/TWOBRANCH_CONFIG_LEDGER.md`

## Samplers & masking  (44)

### ✅ live-or-won (1)

- **A1 + spatial-extent gate (ext15)** — Gate the posterior weight on the spatial extent / footprint coherence of the residual.
  - → Signal-neutral exactly as designed: dip UNCHANGED at 0.717/0.520 while bg sigma halves 24.8 -> 12.4 (FP 47.92 on the canonical gate). This is the one reusable piece of A1.
  - `key_results/OPEN_DIRECTIONS.md section A1`

### ⚠️ confounded-inconclusive (5)

- **mask-free run12 training - pseudo-event sampler** — Mask-free but keeping event-balanced sampling, driven by a full-frame 5x5 coherent-deviation detector instead of ROI traces.
  - → bg sigma 11.41, in-cell 32.19, amplitude 0.462 - the best mask-free amplitude of the three, though still less than half of FINAL's. Its detector was later measured at AUC 0.482-0.561, a coin flip.
  - `memory maskfree-run12-flattens-spikes; key_results/POSITION_AND_MASK_AUDIT_20260819.md`
- **mask-free two-branch training (strict / pseudo-event / from-scratch)** — Three run12 trainings with NO roistack in the sampler or the loss; event frames ranked per acquisition from full-frame 5x5 coherent centre-vs-context…
  - → ALL THREE ARE FLATTENERS. bg sigma 6.98 (strict) is the LOWEST BACKGROUND EVER MEASURED in the project, and amplitude is 0.456 / 0.462 / 0.237, with scratch also breaking topology (3/4). Compare FINAL_ep2: in-cell/bg = 5.8x vs 1.2-1.8x here. THE MASK WAS HOLDING THE AMPLITUDE UP. *** REOPENED 2026-08-19: all three cha…
  - `maskfree-run12-flattens-spikes.md`
- **mask-free verdict re-opened (confounded 4-way change)** — Audit of whether 'mask-free training is CLOSED NEGATIVE' is supported.
  - → OVERSTATED — the three mask-free runs changed FOUR things at once versus the shipped recipe: l1_frac 0.5→0.85, spatial_pen 0.15 L1 → 0.5 L2, event_fraction 0.50 (ROI 5σ) → 0 or a near-chance detector, and flicker_w 1.0 → absent. strict and scratch removed event-balanced sampling entirely so the model almost never saw …
  - `/scratch/vsp7230/Voltage_Denoising/key_results/POSITION_AND_MASK_AUDIT_20260819.md section 4`
- **run12 mask-free PSEUDO-EVENT** — Mask-free variant that keeps event-balanced sampling but ranks event frames independently per acquisition from full-frame 5x5 coherent centre-vs-cont…
  - → bg sigma 11.41, in-cell 32.19, amp 0.462 -- the best mask-free amplitude of the three, still less than half the spike. The full-frame coherence detector it relies on was later measured at AUC 0.482-0.561 against the 5-sigma ROI detector, i.e. a coin flip.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/run12_maskfree_pseudoevent.sbatch; memory maskfree-run12-flattens-spikes`
- **run12 mask-free STRICT** — Two-branch trained with NO roistack in the sampler or the loss, warm-started from the last pre-ROI blind TimeSformer (sf_run12_yfloor_4400/model_11.p…
  - → The quietest background this project has ever measured -- bg sigma 6.98 -- and it is a flattener: in-cell sigma 12.34 (1.8x its own background, vs FINAL_ep2's 5.8x) and amp 0.456 against FINAL's 1.063. The mask was holding the amplitude up. REOPENED as confounded 2026-08-19: it changed four things at once vs the shipp…
  - `/scratch/vsp7230/Voltage_Denoising/jobs/run12_maskfree_strict.sbatch; memory maskfree-run12-flattens-spikes`

### 🆕 untried-proposed (6)

- **>=3 px dilated N2N sampler** _(asserted)_ — PROPOSED. The one clearly valid, untried member of the N2N family: correlation dies by 3 px (dx=3 -> r <= 0.016) so a >=3 px dilated sampler is valid…
  - → NOT RUN. The correlation measurement says it should work; nothing has tested it. (Caveat added 2026-08-18: the +0.463 that motivates it is a lag-1-only number and does not survive to bs_radius 5, so the win may already be captured.)
  - `memory n2n-spatial-correlation-fatal.md; key_results/METHODS_TRIED.md Slide 12 item 1; why-training-adds-invented-texture.md`
- **dilated N2N sampler at >=3 px separation** _(asserted)_ — The valid member of the N2N family: pair pixels far enough apart that the measured noise correlation has died.
  - → Never run. The measurement says it should work - correlation falls to <=0.016 by dx=3, while distance 2 is NOT enough (dy=2 = +0.122). Listed as 'the one clearly valid, untried member of the N2N family'.
  - `key_results/METHODS_TRIED.md Slides 7 and 12; key_results/OPEN_DIRECTIONS.md`
- **fix the saliency calibration (median → σ)** _(asserted)_ — Divide the frame-median-based threshold by 0.6745 so '3σ' actually means 3σ, and validate the detector against the 5σ ROI detector before trusting it.
  - → NOT YET DONE. Proposed as item 2 of the audit's ordered plan; a detector at AUC 0.48 cannot support any of the four things that currently depend on it.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/POSITION_AND_MASK_AUDIT_20260819.md section 5 item 2`
- **footprint-matched spatial averaging** _(asserted)_ — Average over the cell footprint, exploiting the fact that a spike brightens the whole footprint at once, instead of isotropic spatial smoothing.
  - → NOT YET RUN. Signal-preserving in a way isotropic smoothing is not, but bounded above by the 2.16× noise-correlation cap, so expect modest gains. The only untested angle left in the 'cell-interior σ' direction (C2), which is otherwise ~88% spatially exhausted.
  - `key_results/OPEN_DIRECTIONS.md section C2 · /scratch/vsp7230/Voltage_Denoising/key_results/OPEN_DIRECTIONS.md section C2`
- **MASH (masked and shuffled blind-spot denoising)** _(asserted)_ — Set mask geometry from the measured noise correlation and shuffle only within noise-equivalent groups.
  - → Ranked highest priority for mask DESIGN in the CVIU triage; never implemented. Requirement: geometry calibrated from this dataset's anisotropic correlation, not copied from sRGB.
  - `key_results/SELF_SUPERVISED_REVIEW_METHOD_TRIAGE_20260807.md`
- **structN2V anisotropic blind spot (bs_size [1,19])** — Extend the blind mask ALONG the correlated axis only — upstream SUPPORT ships a 1x19 horizontal blind LINE precisely because scanned data has row-cor…
  - → NEVER TRIED HERE. We have used only isotropic masks the whole project (infer_support_shoham defaults [5,5], the shoham sweep was '1 1'/'2 2'/'3 3', the two-branch uses a scalar bs_radius over 4 rotations) against a strongly ONE-SIDED correlation (+0.463 recon / +0.931 raw fast axis), and laine.py's docstring explicitl…
  - `anisotropic-blind-spot-never-tried.md`

### 👁️⛔ visually-rejected (5)

- **band-split ROI-MASKED d6f2.5 (the old champion)** — Same band split with a feathered ROI-union mask w: out = gauss_t(blind,1.4) + w*(high - gauss_t(high,1.4)), dilate 6, feather 2.5. Only pixels OUTSID…
  - → dip / roi7 sigma / FP come back IDENTICAL to the unmasked champion by construction (0.942/0.860, 56.9, 10.615) -- only bg sigma separates them: 2.38/2.10 masked vs 129.1 unmasked (masked bg is 4.35 under the other estimator in circulation). Visually rejected: the flattened background makes the untouched ROI discs read…
  - `/scratch/vsp7230/Voltage_Denoising/jobs/build_masked_bandsplit.sbatch, jobs/render_champion_panels.sbatch, jobs/render_masked_d3_panel.sbatch`
- **fixed-profile raw-guided add-back (blind + event_correction * fixed ROI profile)** — Add a raw-split-detected event correction onto the blind output using a fixed spatial ROI profile.
  - → REJECTED by the user as 'a mask pasted onto the movie' - correct, since a fixed spatial footprint can paste anatomy and create unphysical flashes. The mask-free cross-fit variant avoids the static footprint but its event maps are spatially incomplete and speckled; diagnostic only.
  - `archive_superseded/PROJECT_MEMORY.md; provenance-only`
- **masked band-split d6f2.5 (the old champion)** — Band-split inside a 6-px-dilated ROI mask; outside, gauss_t(blind, 1.4). The mask covers the whole FP-scoring annulus.
  - → STRICTLY DOMINATES the unmasked band-split: identical dip/topology/cell-sigma/roi7-sigma (masking-invariant by construction) with background frame-to-frame grain ~55x lower (bg sigma 2.42/2.10 under succ-diff MAD, or 4.91/4.35 under median_pixel_sigma) at FP 10.62. VISUALLY REJECTED: 'visibly segmented', ROI/bg textur…
  - `background-sigma-blindspot.md, the-grain-vs-spike-frontier.md, champion-metrics-are-masking-invariant.md`
- **masked_s1.4_v2ep44_d6f2.5 (the band-split champion)** — Band-split s1.4 with the high band applied only inside cell footprints plus a 6 px ring, decaying to the smoothed blind model outside. Dilation must …
  - → amp 0.713, 4/4, ROI-7 σ 52.5, FP 10.62; bg σ 4.91/4.35 under the fp_gate estimator or 2.42/2.10 under the succ-diff MAD estimator — ALWAYS name the estimator. Reproduces every acceptance metric bit-identically with ~30x less background grain than unmasked. It is a DISPLAY win, not a new denoiser: it cannot reveal a ce…
  - `/scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/bandsplit_masked/masked_s1.4_v2ep44_d6f2.5/fp_gate_scores.json; CLAUDE.md; memory background-sigma-blinds…`
- **ROI-masked band-split, dilate 6 px feather 2.5 (masked_s1.4_v2ep44_d6f2.5)** — Apply the high band only inside dilated ROI footprints, decaying to the smoothed blind model outside.
  - → Reproduces every ROI acceptance metric exactly (4/4, dip 0.942/0.860, ROI-7 sigma 56.9, FP 10.62) with bg sigma 4.35 on the fp_gate ruler (2.42/2.10 on background_sigma_scores) - approximately 30x less background grain. But ROI/background texture ratio 69.83x and the user rejected it as a pasted texture. Also mask-dep…
  - `key_results/METHOD_REGISTRY.md; key_results/NMF_CLOSURE.md section 4b; key_results/METHOD_ARCHITECTURE_LOSS_TABLE.md`

### ⛔ closed-negative (26)

- **A1 + temporal-persistence gate** — Require the posterior weight to persist across neighbouring frames: min(w[t], max(w[t+-1])).
  - → DESTROYS the spike: dip -> 0.241, FP 189.85 at cell sigma 13.7. The operator assumed w is flat across an event; w tracks a PEAKED residual, so a min-against-neighbours clips it exactly at the spike frame. General lesson: a hard min/rank gate over time clips a peaked weight at its peak.
  - `key_results/OPEN_DIRECTIONS.md section A1; key_results/METHODS_TRIED.md session 2026-08-05`
- **band-split gain sweep (18 variants, s1/s1.4/s2 x g0.50-1.00)** — Systematic sweep of the high-band gain g and crossover σ on the band-split. ALREADY EXISTS — do not re-propose it.
  - → Proves THE FP GATE RUNS BACKWARDS: FP improves monotonically WITH grain. s2: g0.50 FP 14.23 -> g1.00 FP 10.15 while ROI-7 σ goes 27.6 -> 51.6 and amp 0.586 -> 0.730. Quiet end still at 4/4 is s1_g0.80 (amp 0.645, ROI-7 σ 37.7, FP 11.92); everything at g<=0.70 drops to 3/4. Promoting on FP picked the noisiest variant t…
  - `/scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/bandsplit_gain/ (18 dirs with fp_gate_scores.json); memory the-grain-vs-spike-frontier.md`
- **CellMincer occlusion radius 2 (independence repair)** — Paired arm to the radius-0 control: identical preprocessing and architecture, but the 2% sparse Bernoulli target centres are expanded to 5x5 INPUT ho…
  - → Denoises hard and fabricates hard: roi7 sigma 31.9 on 00017 (best in this table) and bg 154.3, topology 4/4 -- but silent-cell false positives explode versus both the input and the radius-0 arm (e.g. ROI 12: 72 vs raw 14 and pool10's 13; ROI 4: 50 vs 15; ROI 9: 42 vs 9).
  - `/scratch/vsp7230/Voltage_Denoising/jobs/cellmincer_run12_pool10.sbatch with jobs/cm_train_pooled_radius2.yaml; key_results/experiments/cellmincer_run12/cellmin…`
- **mask-free full-frame event detector (maskfree_event._fullframe_event_flags)** — The full-frame coherence detector that replaced the ROI 5-sigma detector in the mask-free sampler.
  - → AUC 0.482-0.561 across five run11 acquisitions - a coin flip - and on the two quietest acquisitions it is WORSE than chance (00009 precision 0.78x chance, 00017 0.47x, AUC 0.482). With event_fraction 0.50 that means half of every training batch was mostly noise.
  - `key_results/POSITION_AND_MASK_AUDIT_20260819.md section 2; probe_detector_agreement.py`
- **mask-free full-frame event detector (sampler)** — maskfree_event._fullframe_event_flags, the detector that replaces the ROI-trace 5σ detector for the 50/50 event-balanced sampler.
  - → A COIN FLIP. Against the ROI detector on five run11 acquisitions: AUC 0.549 / 0.561 / 0.554 / 0.528 / 0.482; precision 0.205 / 0.213 / 0.204 / 0.059 / 0.027 = 1.89× / 2.15× / 1.77× / 0.78× / 0.47× chance; recall 0.258 / 0.283 / 0.244 / 0.106 / 0.063. On the two quietest acquisitions it is WORSE THAN CHANCE. --event_fr…
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/detector_agreement_run11.json`
- **mask-free run12 training - from scratch** — Same mask-free formulation with random init and a 10-epoch budget.
  - → Worst of the three: bg sigma 10.15, in-cell 12.46 (1.2x its bg), amplitude 0.237. On the canonical run12 scorer: topology 3/4, ampGain 0.424, bgSig17 9.0, roi7Sig17 13.0, FP 25.62 per silent cell.
  - `memory maskfree-run12-flattens-spikes`
- **mask-free run12 training - strict (no roistack in sampler or loss)** — Train with no ROI stack anywhere: event_fraction 0, l1_frac 0.85, spatial_pen L2 0.5, no flicker term, warm start 3 epochs.
  - → The quietest background ever measured in the project - bg sigma 6.98 - bought by halving the spike: in-cell sigma 12.34 (only 1.8x its own background) and amplitude 0.456 against FINAL_ep2's 1.063 at in-cell/bg 5.8x.
  - `memory maskfree-run12-flattens-spikes; jobs/run12_maskfree_strict.sbatch`
- **mask-free training — from scratch (random init, 10 epochs)** — Mask-free, event_fraction 0, random initialisation, 10 epochs.
  - → Worst amplitude of the family: topology 3/4 ✗, amp 0.42, ROI-7 quiet σ 13.57, bg σ 8.97 (00017) / 9.22 (00005), FP 25.62/silent cell.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/twobranch_v2/maskfree_scratch_pen05_race_s60p/fp_gate_scores.json`
- **mask-free training — pseudo-event sampler** — Mask-free but keeping 50/50 event-balanced sampling, driven by a full-frame mask-free event detector; q03, pen 0.5, event 0.02.
  - → Best of the three mask-free runs: 4/4 topology, ROI-7 quiet σ 52.69, bg σ 9.69 (00017) / 10.71 (00005), FP 23.77/silent cell, amp 0.82 measured on ROI-7 — but only 0.462 averaged over all 19 ROIs. The ROI-7-only amplitude is not representative.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/twobranch_v2/maskfree_pseudoevent_q03_pen05e002/fp_gate_scores.json; /scratch/vsp7230/Voltage_Denois…`
- **mask-free training — strict (no roistack anywhere)** — Two-branch trained with the ROI stack removed from both the sampler and the loss; event_fraction 0, l1_frac 0.85, spatial_pen 0.5 L2, warm start, 3 e…
  - → Quietest run12 background family ever measured and the spikes go with it: topology 2/4 ✗, amp 0.68, ROI-7 quiet σ 17.24, bg σ 5.17 (00017) / 6.64 (00005), FP 38.08/silent cell. in-cell/bg ratio ~1.2–1.8× (FINAL_MODEL is 5.8×) — the cheap tell for flattening.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/twobranch_v2/maskfree_strict_pen05/fp_gate_scores.json`
- **masked band-split d3f2.5** — Same band-split but outside a 3-px-dilated ROI mask the output is just gauss_t(blind, 1.4).
  - → REJECTED. FP 13.23 vs d6's 10.62 — +25% and ABOVE the raw input's own 12.69. Mechanism: FP is scored on a neuropil-subtracted trace with a 2-6 px annulus; a 3 px mask leaves the 3-6 px shell blind-smoothed while the ROI is band-split, so the subtraction stops cancelling. Verified by TIFF diff: d6 differs from unmasked…
  - `background-sigma-blindspot.md, champion-metrics-are-masking-invariant.md · /scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/bandsplit_masked/masked_s1.4_v…`
- **masked_s1.4_v2ep44_d3f2.5 (dilate 3 — the rejected variant)** — Same masked band-split with a 3 px dilation instead of 6.
  - → amp 0.713, 4/4, ROI-7 σ 52.5 — bit-identical to d6 on every ROI-trace metric — but FP rises 10.62 -> 13.23, WORSE than raw, because the feather lands on the scorer's 6 px neuropil annulus. bg σ 2.38/2.10 under the fp_gate estimator, which is the exact number that gets confused with d6's other-estimator 2.42/2.10. LAND…
  - `/scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/bandsplit_masked/masked_s1.4_v2ep44_d3f2.5/fp_gate_scores.json; memory champion-metrics-are-masking-invar…`
- **naive `& 1` parity sample split** — Split raw samples by index parity to get two independent arms.
  - → FAILS INDEPENDENCE in recon space: residual cross-correlation +0.468. The guard-band n%4 in {0} vs {2} split passes at +0.011. Must be re-validated per acquisition because the raw residual ACF is a cosine.
  - `motion-audit-2026-07-26.md, n2n-spatial-correlation-fatal.md`
- **Neighbor2Neighbor (adjacent-pixel pairing)** — The N2N/adjacent-pixel sampler family - the supervision construction underneath FAST, TeD, SRDTrans and the Mamba denoiser. Never cloned as a standal…
  - → REFUTED AT THE ASSUMPTION LEVEL, measured. N2N minimises E||f(G1) - G2||^2; if the two 'independent' samples have noise correlation r, the MSE-optimal output is s + r*n1, i.e. the network converges to deliberately copying fraction r of its own input noise. Measured r with FAST's sampler: +0.463 on our reconstruction, …
  - `/scratch/vsp7230/Voltage_Denoising/key_results/METHODS_TRIED.md (Slide 7, C1/C2); memory n2n-spatial-correlation-fatal.md`
- **pixel-event gate sweep** — Same idea at pixel rather than ROI granularity, thresholds 1–5σ.
  - → 25 cells. thr 1.0 gates 6.75% of pixels: noise_red 9.44×, keep 42.4%, FP 31.6; thr 5.0 gates 0.026%: noise_red 17.54×, keep 39.2%, FP 54.6, detect 0.667. Raising the blend base to 0.4 always cuts FP to ~19 at the cost of noise_red ~5.4–5.8×. No configuration reaches both FP < 12.69 and keep > 50%.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/jitter_analysis/pixel_event_gate_sweep.csv`
- **posterior gate sweep (plain / pow2 / pers / ext15 / pers_ext15 / pers_ext21 / p…** — Seven posterior-gate shapes varying persistence, spatial extension K, threshold θ, low/high clip and γ, scored on the two 00017 reference events at b…
  - → Built and scored against input reference (00017 1651/1655 dip depth 498.41, endpoint amplitude 1925.34; 2909/2911 dip 605.29, amplitude 1873.05; ROI-7 σ 138.66, topology 2/2). The family it feeds (A1 posterior) closed negative at FP 30.85.
  - `/scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/posterior_gated/posterior_gate_sweep.json`
- **ROI-event gate sweep (threshold × radius × base)** — Post-hoc gate that reinstates the input at detected ROI-event frames; swept over detection threshold 3–6σ, dilation radius 1–3, and blend base 0–0.3.
  - → 48 cells, none escapes the trade. Best spike SNR 31.64 at base 0, thr 4–5, but FP 51.7–53.0/silent cell and spike_keep only 52.7%; base 0.3 drops FP to 22.9 but noise_red to 7.40× and SNR to 19.4. Gate fraction never exceeds 1.9% of frames. Detection falls to 0.75–0.92 at thr 6.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/jitter_analysis/roi_event_gate_sweep.csv`
- **ROI-masked band-split, dilate 3 px (masked_s1.4_v2ep44_d3f2.5)** — The same mask at a 3 px dilation.
  - → Rejected: FP rises 10.62 -> 13.23, worse than raw, because the scorer's ROI trace is neuropil-subtracted with outer radius 6 so the feather lands on the reference annulus. bg sigma 2.1. The build script now hard-fails if dilate < BG_OUTER.
  - `key_results/METHOD_REGISTRY.md; archive_superseded/roi7_explorer_PROJECT_MEMORY.md`
- **run12 mask-free FROM SCRATCH (random init)** — Random-initialisation no-ROI control: no roistack, no ROI sampler or loss, no prior checkpoint and no prior normalisation. Both branches random, mean…
  - → Worst of the three: bg sigma 10.15, in-cell 12.46 (1.2x its own background), amp 0.237, and it BREAKS topology at 3/4. On the canonical run12 scorer: 3/4, ampGain 0.424, bgSig17 9.0, roi7Sig17 13.0, FP 25.62 (raw 12.69).
  - `/scratch/vsp7230/Voltage_Denoising/jobs/run12_maskfree_scratch.sbatch; memory maskfree-run12-flattens-spikes`
- **saliency / event detector inside the training loss** — train.py calls a pixel salient when its 5×5 coherent centre-vs-baseline deviation exceeds 3× the frame MEDIAN of that quantity.
  - → MIS-CALIBRATED AND NEAR CHANCE. For a half-normal, median = 0.6745σ, so the gate fires at 2.02σ not 3σ, with full weight at 4.04σ; noise alone clears 2.02σ 4–6% of the time. Measured on run11 00017: 6.05% of pixels salient per frame, 100.0% of frames contain 'a spike' (the acquisition has ~12 real events), 41.3% of sa…
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/saliency_budget_run11_00017.json`
- **sf_run12_adaptive_aperture** — Adaptive-aperture variant of the run12 pipeline (per-pixel aperture npz emitted alongside each denoised movie).
  - → adaptive_aperture_negative: amp 0.502, topology 0/4, bgσ17 78.92, FP 18.15. The aperture family died with the cross-arm gate family.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_adaptive_aperture/fp_gate_scores.json`
- **sf_run12_gate_sparse_t2_smooth_s075 / s125 / s200 and _t35_w075** _(unclear)_ — Four more sparse-gate arms (smooth-gate scale 0.75/1.25/2.00 at threshold 2, and threshold 3.5 weight 0.75). Each dir holds denoised_00017.tif plus a…
  - → Never promoted to the canonical fp_gate scoreboard — no fp_gate_scores.json exists for any of them. Part of the gate family the project closed as 'no effect'.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_gate_sparse_t2_smooth_s{075,125,200}/, sf_run12_gate_sparse_t35_w075/`
- **sf_run12_gate_sparse_t2_w050** — Sparse-gate run12 arm at threshold 2, weight 0.50.
  - → amp 0.618, topology 3/4, bgσ17 20.81, FP 76.1 — the highest FP of any scored two-branch-era method.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_gate_sparse_t2_w050/fp_gate_scores.json`
- **sf_run12_gate_sparse_t5_w100** — Sparse-gate run12 arm at threshold 5, weight 1.00.
  - → amp 0.518, topology 2/4, bgσ17 7.67, FP 64.2. Very quiet, breaks half the events, and manufactures detections.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_gate_sparse_t5_w100/fp_gate_scores.json`
- **sf_run12_spike_aware_partialmask_pilot** _(asserted)_ — Partial-mask retrain: event PIXELS masked more often but only pixelwise, so their same-frame spatial neighbours remain visible to reconstruct the fla…
  - → model_1 + model_best + denoised_00017.tif. Recorded in the family verdict as 'centre-mask / partial-mask retrains: no effect'.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_spike_aware_partialmask_pilot/; jobs/spike_aware_partialmask_pilot.sbatch; key_results/…`
- **sparse spike gate (gate_sparse t5_w100 / t2_w050)** — Sparsity-gated variants of the blind TimeSformer with thresholds 5σ/2σ and weights 1.00/0.50.
  - → Both fail hard: t5_w100 2/4 topology, amp 0.518, σ 19.4, bg 7.7, FP 64.23/silent cell (835); t2_w050 3/4, amp 0.618, σ 29.9, bg 20.8, FP 76.08/silent cell (989) — the two worst FP scores in the registry.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/METHOD_REGISTRY.md`

### 📦 superseded (1)

- **spike-aware partial-mask pilot** — Fine-tune from the PROVEN BLIND run12 checkpoint (not the failed gated one) with center_mode=gated, masking event pixels more often but only POINTWIS…
  - → Pilot only. The reason it warm-starts from blind is recorded: the gated run saturated its gate and still merged the ROI-7 doublet. Later corrected in the record -- center_mask_prob and center_event_mask_boost are corruption/reweighting hooks and are NOT a Blind2Unblind implementation; do not relabel any run using them…
  - `archive_superseded/PROJECT_MEMORY.md; provenance-only · /scratch/vsp7230/Voltage_Denoising/jobs/spike_aware_partialmask_pilot.sbatch; key_results/OPEN_DIRECTIO…`

## Training protocol  (56)

### ✅ live-or-won (12)

- **--ckpt_every_steps sub-epoch checkpointing** — Save checkpoints every N optimiser steps to find the optimum inside epoch 0.
  - → Proves the optimum is INSIDE epoch 0: on r11_sub15 bg σ falls 34.89 (ep0 boundary is step 8784) with sub-steps reaching 21.12 at s3000 and 22.13 at s7000. Reported elsewhere as step ~3000 beating end-of-epoch 14.34 → 9.83.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/run11_fruitful/r11_sub15_substep_peek.json`
- **--ckpt_every_steps sub-step checkpointing** — Checkpoint every N optimizer steps instead of only per epoch (8784 steps/epoch).
  - → PROVES THE OPTIMUM IS INSIDE EPOCH 0. r11_sub15 is best at STEP 3000 — a third of the way through the first epoch — at bg sigma 9.83 / in-cell 46.4, against 14.34 / 67.0 at the END of that same epoch. Every previous run in the project sampled the curve too coarsely to find its own minimum. Now the default way to sweep…
  - `run11-flicker-penalty-wins.md · memory run11-flicker-penalty-wins; jobs/run11_substep_score.sbatch`
- **Cross-account race lock in the fleet sbatch** — The standing rule is to duplicate every job across three SLURM accounts and cancel the losers; that is only safe if the losers cannot start, because …
  - → Works — visible in the maskfree scratch race where s60p won and s60a/s62p exited leaving only norm.npz. Also note --requeue restarts under the SAME job id so a job re-entering its own lock proceeds. Every sbatch now REQUIRES --account=torch_pr_* ('Invalid Slurm account: users'), and the account picks the GPU partition…
  - `/scratch/vsp7230/Voltage_Denoising/jobs/twobranch_lever_fleet.sbatch section 0; memory slurm-account-now-required.md, hpc-gpu-qos-cap.md`
- **cross-account race locking / duplicate-submission discipline** — Every long job in this repo carries either a flock or an atomic mkdir lock plus scancel of its own PENDING siblings, because the standing 'duplicate …
  - → Measured failure it prevents: on 2026-08-05 three concurrent copies of one job on one output directory produced 'Bus error (core dumped)' and voided every scorecard; two concurrent ALL19 builds delete each other's crop mp4s (confirmed cause of a bare ffmpeg failure in vd_promote_gain.15461680.out). Also standing: SLUR…
  - `/scratch/vsp7230/Voltage_Denoising/jobs/twobranch_lever_fleet.sbatch, jobs/watch_run12_scratch_race.sbatch, jobs/highband_arch_sweep.sbatch headers; memory slu…`
- **Cross-account scratch collision (fleet-killing hazard)** — Operational hazard affecting every GPU fleet launch.
  - → User sd5963 writes IBL data into /scratch/vsp7230/BrainSTORM/data/ibl_jepa_v2 (290 GB), spending vsp7230's quota. A 1,312-file burst at 20:58-20:59 on 2026-08-15 killed all 4 training jobs at 21:00-21:01. Check squeue -u sd5963 and that directory's mtime before launching a fleet. Related: `myquota` is STALE and must n…
  - `memory cross-account-scratch-collision.md, myquota-is-stale.md`
- **FINAL_MODEL automated selection + packaging** — Nightly job that measures every checkpoint of every overnight run, picks ONE by an explicit rule -- lowest background sigma among checkpoints with di…
  - → Selected sf_run12_lg_pen05 epoch 2 (spatial_pen 0.5, bs_radius 5, 10-epoch): bg sigma 9.7 on held-out 00017, amplitude 1.029x, 4/4 topology, FP 29.6, vs raw 486.7. Explicitly rejects three selectors: last epoch, model_best.pth (training loss corr -0.95 with grain), and H(220)/H(0) (scores the best checkpoint of the ni…
  - `/scratch/vsp7230/Voltage_Denoising/jobs/final_model.sbatch; key_results/FINAL_MODEL/README.md`
- **lever_peek / harvest_long_runs / morning_deliverable** — Three jobs that read a LIVE training directory without touching it (peek dir, never --link), harvest whatever the long runs have without waiting for …
  - → Ranking does not need six epochs: bg sigma separates by ep2-3 and is monotone from there (bs4 52.6/54.2/57.6/67.9, bs5 30.0/28.2/32.5/37.7 over ep0-3), while temporal share only becomes unambiguous at ep6 (bs4) / ep14 (bs5) and must not be used to rank early. Motivation measured: 26 auto-promotions x ~28 min each = >1…
  - `/scratch/vsp7230/Voltage_Denoising/jobs/lever_peek.sbatch, jobs/harvest_long_runs.sbatch, jobs/morning_deliverable.sbatch`
- **n2n evaluation protocol (data-role freeze)** — Pre-registered split freeze to prevent model/threshold/acquisition-role leakage.
  - → run12 00001–00016 for model fitting (00005 deliberately included, reported as in-sample); 00017 as the familiar out-of-sample flagship (explicitly NOT claimed as an untouched holdout); run14 for external development, frozen before run16; run16 as the final holdout, never used for training, architecture, split, calibra…
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/n2n_evaluation_protocol.json`
- **promotion gate (jobs/promote_method.sbatch)** — The standing rule: no champion claim without all three artifacts — an ROI-panel mp4, an ALL19_CROPS.html row, and an fp_gate_scores.json. jobs/promot…
  - → Exists because before 2026-08-05 the ONLY masked-band-split panel on disk was the d3 one — the REJECTED variant — so 'the champion movie' was a movie of a method that had been rejected. LANDMINE still live: the unsuffixed run12_*_ALL19_CROPS.html is a ROLLING page rewritten by every promotion (it currently carries lg_…
  - `promotion-gate-rule.md · memory promotion-gate-rule; key_results/OPEN_DIRECTIONS.md standing gate · /scratch/vsp7230/Voltage_Denoising/jobs/promote_method.sbat…`
- **promotion gate rule** _(asserted)_ — No champion claim without an ROI-panel mp4, an ALL19 crop-explorer HTML row, and an FP gate — all produced by jobs/promote_method.sbatch.
  - → Instituted after the only masked-band-split panel on disk turned out to be the REJECTED d3 variant, so 'the champion movie' was a movie of the wrong model.
  - `memory file promotion-gate-rule.md; /scratch/vsp7230/Voltage_Denoising/jobs/promote_method.sbatch`
- **r11_sub15 (sub-step checkpointing, no flicker)** — Control for r11_fl1: identical run11 config (L1 spatial_pen 0.15, 2 epochs cosine, warm-start FINAL_MODEL) with --ckpt_every_steps 1000 but flicker_w…
  - → Best checkpoint is step 3000 — one third of the way through epoch 0 — at bg σ 9.826, in-cell σ 46.37, amp 0.830, versus 14.34 / 67.03 / 0.815 at the END of that same epoch. s1000 11.16/48.6/0.852, s5000 10.76/55.0/0.850, s7000 10.97/51.8/0.837, s12000/s17000/model_1 ~14.35/65-66/0.81-0.83. Proves every prior per-epoch…
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/r11_sub15/ (model_0, model_1, model_s1000..s17000); /scratch/vsp7230/Voltage_Denoising/key_resul…`
- **sub-epoch checkpointing (--ckpt_every_steps)** — Checkpoint every N optimizer steps rather than per epoch, because the optimum was suspected to lie INSIDE epoch 0 (8784 steps on run11). Paired with …
  - → The optimum IS inside epoch 0. r11_sub15 is best at step 3000 (bg 9.83 / in-cell 46.4) against 14.34 / 67.0 at the END of that same epoch. Six per-epoch checkpoints cannot see this; every previous run in the project sampled the curve too coarsely to find its own minimum. Sub-step checkpointing is now the default way t…
  - `/scratch/vsp7230/Voltage_Denoising/jobs/run11_fruitful.sbatch, jobs/run11_probe_substeps.sbatch, jobs/run11_substep_score.sbatch, jobs/run11_keep_substep.sbatch`

### 🔨 built-not-judged (4)

- **FINAL_MODEL zero-shot on the OLD FOV** _(unclear)_ — Direct test of whether the ROI-mask recipe transfers to a different field of view. FINAL_MODEL was trained on run12 (content 180x468) at a fixed img_…
  - → Built 2026-08-19 in direct answer to the user's question 'im not sure if this method if we do as is with roi masks is working on the other data or not'. Prior related measurement: a 4 px shift already changes the ViT branch's output by 63%. No score recorded in the sources read.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/crossfov_oldfov_final.sbatch`
- **R2R (Recorrupted2Recorrupted) alpha knob** — train_spatial_n2n_r2r.py — re-corruption with an alpha knob, to fix the confound that each guard arm has only 37.5% of the photons so every model tra…
  - → r2r_a100_control scored ROI-7 sigma 60.1, amp 0.674 and FP 8.92 — THE LOWEST FP OF ANY SCORED METHOD, below the champion's 10.15. Never followed up; the FP gate was later shown to be backwards anyway.
  - `session-2026-07-27-bandsplit-winner.md, cellmincer-sigma-and-fp-are-one-property.md`
- **Unscored checkpoints (the paid-for-and-never-looked-at pile)** — Inventory of trained checkpoints that exist on disk but were never measured.
  - → sf_run12_lg_{bs7pen015,bs8,pen05} each hold model_0..8.pth and only epochs <=5 were ever scored; sf_run12_lg_bs7 holds model_0..9.pth. Roughly a dozen trained checkpoints, ~44 GPU-hours, with no measurement on them. Scoring costs ~1 min/epoch inline.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/TWOBRANCH_CONFIG_LEDGER.md section 'What was paid for and never looked at'; ls of support_transformer/results/sf…`
- **~12 trained checkpoints scored and never looked at** — Bookkeeping gap in the long two-branch runs.
  - → sf_run12_lg_{bs7pen015,bs8,pen05} each hold model_0..8.pth and only epochs ≤5 were ever scored; sf_run12_lg_bs7 holds model_0..9.pth. Roughly a dozen trained checkpoints, ~44 GPU-hours, with no measurement on them. Scoring is ~1 min/epoch inline.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/TWOBRANCH_CONFIG_LEDGER.md 'What was paid for and never looked at'`

### ⚠️ confounded-inconclusive (1)

- **mask-free verdict re-opened (four variables changed at once)** — Audit of what the three mask-free runs actually varied against the shipped recipe.
  - → They changed FOUR things simultaneously: l1_frac 0.5 -> 0.85, spatial_pen L1 0.15 -> L2 0.5, flicker_w present -> ABSENT (the biggest known lever), and event_fraction 0.50 -> 0 for two of them. So 'mask-free is CLOSED NEGATIVE' is overstated - what is closed is those four configs. Redo one variable at a time on the r1…
  - `key_results/POSITION_AND_MASK_AUDIT_20260819.md section 4`

### 🆕 untried-proposed (5)

- **Patch training + spatial augmentation (position-memorisation fix)** _(asserted)_ — PROPOSED. Replace whole-frame sampling with random 128x128 patches plus flips and 90-degree rotations, and remove the learned per-absolute-position q…
  - → NOT RUN. Acceptance test is already defined: relative RMS < 0.1 at a 4 px roll (currently 0.633 for the TimeSformer branch). Would also make checkpoints loadable across FOVs, which they currently are not (n_sp 240/384/360/492).
  - `memory timesformer-memorises-cell-positions.md; key_results/POSITION_AND_MASK_AUDIT_20260819.md; figs/mask_and_position_audit_20260819.png`
- **random-patch training + flip/rotation augmentation** — SUPPORT's own recipe — random 128x128 patches, random flips and 90-degree rotations, fully convolutional, plain (L1+L2)/2, no ROI masks, 500 epochs w…
  - → NEVER DONE HERE. Our dataset.py returns the WHOLE padded frame every sample (windows vary in TIME only), one identical layout 8,784 times per epoch. The proposed fix addresses the PI's 'jumble the tiles' point, the cross-FOV transfer failure and probably the training anomaly at once, and would make n_sp constant so on…
  - `vit-memorises-cell-positions.md, support-paper-public-datasets.md`
- **random-patch training + flip/rotation augmentation (SUPPORT's actual protocol)** _(asserted)_ — Train on random 128×128 patches with random flips and 90° rotations instead of the whole padded frame, as the SUPPORT paper does.
  - → NOT YET RUN. Proposed as the single change that would fix position memorisation, make n_sp constant so one model covers old-FOV/run11/run12/run14/run16, multiply the effective dataset, and probably explain 'more training makes it worse'. Acceptance test named: re-run probe_spatial_bias.py, target relRMS < 0.1 at 4 px.…
  - `/scratch/vsp7230/Voltage_Denoising/key_results/POSITION_AND_MASK_AUDIT_20260819.md section 5 item 1`
- **random-patch training + flip/rotation augmentation (SUPPORT's own protocol)** _(asserted)_ — Train on random 128x128 patches with flips and 90-degree rotations instead of the whole padded frame every sample.
  - → NOT DONE - dataset.py returns the whole frame every sample, so the model sees one identical layout 8,784 times per epoch. Proposed as the single change that would fix position memorisation, make n_sp constant so ONE model covers all five FOVs, multiply the effective dataset, and probably explain 'more training makes i…
  - `key_results/POSITION_AND_MASK_AUDIT_20260819.md section 5`
- **TTT-MIM per-session test-time adaptation** _(asserted)_ — ~5-minute per-session adaptation using only a masked-reconstruction loss (which IS our blind spot), instead of chasing zero-shot cross-FOV transfer.
  - → PROPOSED, NOT BUILT. Justified by the survey finding that SUPPORT, DeepVID v2, FAST and CellMincer ALL train per-recording and NOBODY has demonstrated zero-shot cross-FOV transfer of a voltage denoiser — so our amp 0.204 transfer failure is the field default. Two independent papers report convergence in 10-50 iteratio…
  - `no-post-support-sota-wave.md`

### ⛔ closed-negative (29)

- **arm inference (f(armA)+f(armB))/2** — Run the shipped checkpoint on its own training-distribution arms and average, instead of on the full recon — the cheap test of whether the train/appl…
  - → REFUTED. FP/silent cell 19.31 and topology 3/4, against the champion's 10.62 and the raw input's 12.69; single arms are worse still at 30.2. The confound is photon count, not distribution match — 37.5% of photons is 37.5% of photons. This closes the cheap shortcut to answering the bandwidth-mismatch question.
  - `b1-is-the-champion.md`
- **arm_A / arm_B / arm_avg inference (champion checkpoint on its own training arms)** — Run the trained block3 checkpoint on the individual 37.5%-photon arms and average, instead of on the full-photon recon.
  - → REFUTED. arm_A 4/4 amp 0.726 σ 113.0 bg 165.4 FP 30.23; arm_B 3/4 amp 0.774 σ 109.7 bg 165.5 FP 30.15; arm_avg 3/4 amp 0.750 σ 87.0 bg 138.5 FP 19.31 — against the shipped 10.62 at 4/4. Photon count dominates distribution match.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/sample_split_n2n/arm_inference/*/fp_gate_scores.json`
- **blind-spot-integrity selector (gate on centre tap < 1.0 / H(0) <= 1.0)** — Proposed fix to the epoch selector: reject checkpoints whose blind spot has started leaking.
  - → REFUTED WITHOUT SPENDING A RUN — applied to the recorded per-epoch JSON it returns THE SAME checkpoint (ep0), and worse, the LEAKING checkpoint is ~2x BETTER on false positives on both runs (ep9 14.46 vs ep0 27.92). Blind-spot integrity is ANTI-CORRELATED with the promotion metric.
  - `twobranch-selector-picks-epoch0.md`
- **champion checkpoint run on its own training arms ((f(A)+f(B))/2)** — Apply the block3 model to each arm and average, instead of applying it to the full reconstruction.
  - → REFUTED: FP 19.31 and topology 3/4 vs the shipped 10.62 / 4/4. arm_avg amp 0.750, sigma 87.0, bg 138.5; arm_A 4/4 amp 0.726 FP 30.23; arm_B 3/4 amp 0.774 FP 30.15. Photon count dominates distribution match.
  - `key_results/METHODS_TRIED.md session 2026-08-05 row 8; key_results/METHOD_REGISTRY.md`
- **FINAL_MODEL zero-shot transfer run12 -> run11** — Run the shipped run12 checkpoint on run11 data with no retraining (via infer_tiled.py for the width mismatch).
  - → CATASTROPHIC AND INSTRUCTIVE: bg sigma 18.4, in-cell sigma 21.5, amp 0.204. It looks like the second-quietest row on the page and is the worst result on it — in-cell sigma collapses BELOW its own background because it ERASED THE CELLS, keeping one fifth of every spike. A sigma gate alone would have promoted it. Struct…
  - `run11-l1-spatial-pen-wins.md, vit-memorises-cell-positions.md`
- **FINAL_MODEL zero-shot transfer to the old FOV** — Apply the run12 FINAL_MODEL to the old-FOV adaptive_sharp reconstructions with no retraining.
  - → TOTAL COLLAPSE. oldfov 00001: bg σ 1.743 (raw 72.426), cell σ 0.853 (raw 80.606 — the cells are quieter than the background), amplitude 0.0044 on the single detected event. oldfov 00005: bg 1.730, cell 0.846, 0 events. The model outputs essentially a still image.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/cross_fov_oldfov/oldfov_00001_scores.json; .../oldfov_00005_scores.json`
- **FP/silent-cell checkpoint selector** — The third and last selection criterion: pick the epoch with the fewest false positives per silent cell.
  - → ALSO REFUTED. It picks ep9 at FP 14.46, which still LOSES to the raw input's own 12.69. The FP win across the epoch axis is bought entirely by becoming more like the input (pass-through noise raises the 3-sigma threshold faster than it raises the hallucinated bumps).
  - `twobranch-selector-picks-epoch0.md`
- **gated fusion — context augmentation (sf_run12_gate_b03_t2_s100_ctxaug)** — Gated architecture with context-dropout augmentation.
  - → ROI noise reduction 3.44×, jitter 156.75 (21.3× blind), spike kept 55.0%, detection 100%, spike SNR 10.09, FP 22.0/silent cell, doublets 1/5/0.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/gated_spatial/HELDOUT_RESULTS.md`
- **lg_bs7 later-epoch check** — Score the same radius-7 run at a later epoch to test the training curve.
  - → LATER IS WORSE: ep2 bg 19.7 / amp 0.975 / FP 49.6; ep7 bg 22.8 / amp 0.956 / FP 27.5. The U's floor sits at ep2–4.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/twobranch_v2/lg_bs7/fp_gate_scores.json; /scratch/vsp7230/Voltage_Denoising/key_results/TWOBRANCH_CO…`
- **more training makes it worse (the two-branch U-curve)** — Diagnosis of why extra epochs degrade the two-branch output.
  - → NOT overfitting - a TRAINING acquisition degrades identically to held-out (sigma 11.5->19.0 vs 12.1->19.2). Not passed-through sensor noise (raw spatial correlation dies by 3 px, blind spot is 5). Not the temporal route (the kernel smooths MORE with training: centre tap 0.203->0.159, H220/H0 +0.048 -> -0.103). The mod…
  - `memory why-training-adds-invented-texture; key_results/TWOBRANCH_CONFIG_LEDGER.md point 5; job 15942083`
- **MSE / best.pt checkpoint selection** — Selecting the deliverable checkpoint on validation MSE against an independent arm.
  - → Provably wrong here. Epoch ladder over 62 checkpoints: dip 0.782 (ep2), 0.593 (ep4), 0.698 (ep8), 0.651 (ep15), 0.842 (ep30), 0.881 (ep44), 0.800 (ep60) while MSE keeps improving past ep44. Pixelwise MSE against an independent arm rewards temporal collapse - its optimum is a nearly flat 90%-shrunk boxcar. Replacement …
  - `key_results/METHODS_TRIED.md Slide 6; key_results/OPEN_DIRECTIONS.md section A`
- **MSE checkpoint selection is provably wrong** — Select the training checkpoint on validation MSE against an independent guard arm.
  - → PROVABLY REWARDS TEMPORAL COLLAPSE — its optimum is a near-flat 90%-shrunk boxcar; best.pt picks a WORSE model than the epoch ladder does. Any future trainer must select on an H(220 Hz)/H(0) floor instead (train_temporal_guard_n2n.py now does).
  - `session-2026-07-27-bandsplit-winner.md`
- **NEVER-let-the-selector-pick-the-epoch (selection-rule audit)** — select_epoch_transfer.py's policy is 'H(220)/H(0) >= min_ratio first, then LOWEST background sigma'. Audited across four runs.
  - → The 0.5 floor is cleared by every epoch, so it discriminates nothing and the tiebreak alone decides; bg sigma rises with training in this family, so the rule returns epoch 0 (bs4, bs3) or epoch 1 (bs5) BY CONSTRUCTION, every run, forever. Three separate 10-epoch trainings (~40 GPU-h) were reduced to their first epoch …
  - `/scratch/vsp7230/Voltage_Denoising/jobs/twobranch_long_run.sbatch and jobs/infer_latest_ckpt_promote.sbatch headers`
- **RAFT optical-flow register-then-denoise** ⚠️**VERIFIER-FLAGGED** — RAFT-based motion registration applied before denoising.
  - → memory/motion-correction-noop.md was amended 2026-08-10 with a ⚠️ SCOPE warning: the '_splatted_aligned is bit-identical to _splatted' result holds for the OLD-FOV delivered data only (acqs 00001/00011/00030/00050/00073). In the run12/14/16 raw_runs tree the two stages are NOT equal — _splatted.tif is int16 (742 MB), …
  - `memory file five-method-denoiser-push.md; memory file motion-correction-noop.md; /scratch/vsp7230/Voltage_Denoising/key_results/experiments/motion_diagnosis/ru…`
- **Recorrupted2Recorrupted (R2R) alpha sweep 1.00 / 0.50 / 0.25** — Build training pairs in = F + alpha*D, tgt = F - D/alpha from the guard arms, to fix the 1.63x train/test noise mismatch.
  - → Construction valid at every alpha (Cov(n_in,n_tgt)=0 verified < 0.003) but monotonically worse as alpha drops. alpha 1.00 (the plain A->B control): 4/4, retention 0.858/0.805, pixel sigma 147.8, amp 0.674, ROI-7 sigma 60.1, FP 8.92 - the LOWEST FP ever measured. alpha 0.50: 3/4, 0.754/0.932, pixel sigma 589.6, FP 11.1…
  - `key_results/METHODS_TRIED.md Slide 7 C3; archive_superseded/roi7_explorer_PROJECT_MEMORY.md; key_results/METHOD_REGISTRY.md`
- **run12 FINAL_MODEL zero-shot transfer to run11** — Apply the shipped run12 checkpoint to run11 without any run11 training (via infer_tiled.py, since the positional embedding is fixed at 192x480).
  - → CLOSED NEGATIVE and the cleanest demonstration of the flattening trap: bg sigma 18.4 looks like the second-best row on the page, but in-cell sigma collapses to 21.5 - BELOW its own background - and amplitude falls to 0.204, i.e. four fifths of every spike is removed. A sigma-only gate would have promoted it.
  - `key_results/TWOBRANCH_CONFIG_LEDGER.md run11 section; memory run11-l1-spatial-pen-wins`
- **select_epoch_transfer.py automatic epoch selection** — The script that picks which trained epoch ships.
  - → Returns epoch 0 by construction on the two-branch family - its floor never binds so the lowest-bg-sigma tiebreak decides alone, and bg sigma rises with training. Four runs shipped their FIRST epoch; ~40 GPU-hours of trained checkpoints were never looked at. Standing rule: name the checkpoint (VD_CKPT=model_N.pth) and …
  - `memory never-let-selector-pick-epoch; key_results/TWOBRANCH_CONFIG_LEDGER.md landmines`
- **select_epoch_transfer.py checkpoint selector** — Automatic epoch selection using an H(220 Hz)/H(0) floor first and lowest background σ as tiebreak.
  - → RETURNS EPOCH 0 BY CONSTRUCTION. Every epoch clears the floor so it discriminates nothing, leaving 'lowest bg sigma' — which is minimised by the least-trained model. FOUR RUNS SHIPPED THEIR FIRST EPOCH (bs3, bs4, joint-ViT -> ep0; bs5 -> ep1) and ~40 GPU-hours of trained checkpoints were never looked at. The approved …
  - `never-let-selector-pick-epoch.md, twobranch-selector-picks-epoch0.md · /scratch/vsp7230/Voltage_Denoising/key_results/experiments/run11_pen/peek/r11_*_peek.jso…`
- **sf_run12_b3v2b_ep{002,004,008,015,030,044,060} epoch ladder** — Seven checkpoints of the Block3 v2b run inferred and scored individually — the experiment that proved MSE checkpoint selection is provably wrong.
  - → dip by epoch: 2=0.782, 4=0.593, 8=0.698, 15=0.651, 30=0.842, 44=0.881, 60=0.800. Validation MSE keeps improving after epoch 44 while spike retention falls. Scored amps: ep002 0.746 (4/4, bgσ17 128.11, FP 13.6), ep004 0.556 (3/4), ep008 0.644, ep015 0.584, ep030 0.713, ep044 0.738 (FP 11.0), ep060 0.660 (FP 8.9). Pixel…
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_b3v2b_ep*/scores.json; sf_run12_block3_spatial_n2n_v2b/`
- **sf_run12_maskfree_pseudoevent_q03_pen05e002** — Mask-free with pseudo-events: event frames ranked per-acquisition from full-frame 5x5 coherent centre-vs-context deviations (--event_source fullframe…
  - → bg σ 11.41, in-cell σ 32.19, amp 0.462 (reference-free ruler). Canonical scorer: amp 0.823, 4/4, bgσ17 9.69, FP 23.8. Best mask-free amplitude of the three — but its detector was later measured at AUC 0.482-0.561 vs the 5σ ROI detector, i.e. a coin flip.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_maskfree_pseudoevent_q03_pen05e002/ (30 .pth); key_results/experiments/twobranch_v2/mas…`
- **sf_run12_maskfree_scratch_pen05_race_s60p** — Mask-free, RANDOM initialisation: no prior checkpoint, no prior norm, no roistack, event_fraction 0, spatial_pen 0.5 L2, 10 epochs, 54 checkpoints. T…
  - → bg σ 10.15, in-cell σ 12.46 (1.2x its own background), amp 0.237 by the reference-free ruler; canonical scorer amp 0.424, topology 3/4, bgσ17 8.97, FP 25.6. The worst of the three and the clearest flattener. FINAL_ep2 on the same ruler: 13.72 / 79.08 / 1.063 (in-cell/bg = 5.8x).
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_maskfree_scratch_pen05_race_s60p/; key_results/experiments/twobranch_v2/maskfree_scratc…`
- **sf_run12_maskfree_strict_pen05** — Mask-free lineage, strict: NO roistack path anywhere in sampler or loss, event_fraction 0, roi_trace_w/roi_amp_w/roi_event_boost all 0, l1_frac 0.85,…
  - → bg σ 6.98 — the LOWEST background this project has ever measured — with in-cell σ 12.34 (only 1.8x its own background) and amp 0.456. Canonical scorer: amp 0.679, topology 2/4, bgσ17 5.17, FP 38.1. A flattener.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_maskfree_strict_pen05/; key_results/experiments/twobranch_v2/maskfree_strict_pen05/fp_g…`
- **sf_run12_r2r_a100 / a050 / a025 (Recorrupted2Recorrupted alpha sweep)** — C3: fix the real confound that each guard arm holds only 37.5% of photons, so every model trains at ~1.63x its test-time noise. Construction verified…
  - → Monotonically worse as the dial goes down. alpha 1.00 (control): 4/4, retention 0.858/0.805, pixel σ 147.8, canonical amp 0.674, bgσ17 139.58, FP 8.92. alpha 0.50: 3/4, 0.754/0.932, σ 589.6, canonical amp 0.663, bgσ17 351.69. alpha 0.25: 2/4, 0.463/0.684, σ 805.1, canonical amp 0.599, bgσ17 471.08. Target variance sca…
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_r2r_a{100,050,025}/fp_gate_scores.json; key_results/METHODS_TRIED.md Slide 7 C3`
- **sf_run12_twobranch_long_bs4 (36-epoch)** — The original long two-branch run at bs_radius 4 — 36 epochs, model_0..35 all saved. Built to see whether long training helped.
  - → It does not: bg σ 52.6 (ep0) -> 115.5 (ep35), temporal share of H(0) 36.9% -> 12.8%, centre_tap 0.628 -> 1.298 (over unity). Training loss falls monotonically the whole way; corr(mean_loss, bg_sigma) = -0.95, so model_best.pth is BY CONSTRUCTION the worst checkpoint. ROI waveform: ep0 spike gain 0.932 / trace-noise 0.…
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_twobranch_long_bs4/ (37 .pth); key_results/experiments/twobranch_v2/twobranch_long_bs4/…`
- **sf_run12_twobranch_long_bs5 (28+ epoch)** — Long two-branch run at bs_radius 5, 32 checkpoints saved.
  - → Same collapse: temporal share 37.6% (ep0) -> 15.2% (ep28), corr(loss, bg σ) = -0.98. ep28 scored bgσ17 72.93, amp 0.928, 4/4, FP 21.9.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_twobranch_long_bs5/; key_results/experiments/twobranch_v2/twobranch_long_bs5_ep28/fp_ga…`
- **two-branch v2 epoch ladder ep1–ep8** — Every epoch of the v2 two-branch run scored, to test whether more training helps.
  - → Background gets monotonically WORSE with training while FP gets better: ep1 bg 111.5 / FP 25.85 / amp 0.99; ep2 131.6 / 20.62 / 1.00; ep3 134.8 / 17.46 / 0.96; ep4 148.4 / 16.23 / 0.98; ep5 148.5 / 17.15; ep6 154.8 / 15.38 / 1.00; ep7 154.0 / 14.85; ep8 153.9 / 14.62 / 0.98. All 4/4 topology. Confirms FP and grain mov…
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/twobranch_v2/twobranch_v2_ep{1..8}/fp_gate_scores.json`
- **twobranch 36-epoch long runs (bs4 / bs5)** — Same config as the 10-epoch v3 runs, 3.6x the epochs (36) on one cosine, deliberately ignoring select_epoch_transfer's choice and rendering the LAST …
  - → Training moved the DC-gain budget out of the temporal branch (the only path that can average independent noise) into the same-frame Laine branch. long_bs4 temporal share of H(0) 36.9% (ep0) -> 12.8% (ep35); centre_tap 0.628 -> 1.298 (over unity = copying its own input); bg sigma 52.6 -> 115.5. long_bs5 temporal share …
  - `/scratch/vsp7230/Voltage_Denoising/jobs/twobranch_long_run.sbatch; jobs/twobranch_lever_fleet.sbatch header`
- **validation-MSE checkpoint selection** — Selecting the denoiser checkpoint by lowest validation MSE against an independent guard arm.
  - → PROVABLY WRONG — pixelwise MSE rewards temporal collapse; its optimum is a near-flat 90%-shrunk boxcar. model_best.pth demonstrably picks a worse model (training loss correlates −0.95 with grain). The epoch ladder showed ep44 is the true peak (dip 0.881) while MSE preferred elsewhere. On the flicker runs, total traini…
  - `/scratch/vsp7230/Voltage_Denoising/key_results/FINAL_MODEL/README.md; /scratch/vsp7230/Voltage_Denoising/key_results/experiments/run11_fruitful/loss_terms/r11_…`
- **VideoMAE pretraining warm-start** — Warm-start the ViT/SUPPORTFormer encoder from VideoMAE natural-RGB-video weights (proper q/k/v -> in_proj mapping, 132 tensors across 12 blocks).
  - → 7.5% spike keep vs 6.8% from scratch — 'didn't help much'. Big domain gap grayscale voltage vs natural video; treated as an ablation, not the upgrade.
  - `denoising-results.md, supportformer.md`

### 📦 superseded (2)

- **sf_v3a_fact_k100 / sf_v3a_fact_e100 / sf_v3a_fact_a2s** _(unclear)_ — Budget and data-stage variants of the factorized run: k100 (extended kriging training), e100 (100 epochs), a2s (stage aligned_to_session, --patience …
  - → All completed with checkpoints and movies. a2s is the run that showed the lab's _splatted_aligned is a bit-identical no-op relative to _splatted — only _aligned_to_session actually registers.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_v3a_fact_{k100,e100,a2s}/; jobs/sf_v3fact_{k100,e100,a2s}.sbatch; memory motion-correction-no…`
- **twobranch long runs bs4 / bs5_ep28** — Extended-training two-branch runs at radius 4 and radius 5 (epoch 28).
  - → twobranch_long_bs4: 4/4, amp 0.92, quiet σ 104.89, bg σ 115.48 (00017) / 132.47 (00005), FP 20.92. twobranch_long_bs5_ep28: 4/4, amp 0.93, quiet σ 107.34, bg 72.93 / 87.50, FP 21.92. Both far noisier than the short penalised runs.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/twobranch_v2/twobranch_long_bs{4,5_ep28}/fp_gate_scores.json`

### ❓ unknown (3)

- **extend factorized TimeSformer to 100 epochs (fresh cosine)** _(unclear)_ — The 12-epoch cosine had already decayed LR to ~0, so rather than resuming a dead schedule this warm-starts the ep12 weights into a FRESH 100-epoch co…
  - → Ran; no epoch-100 number recorded in the sources read. The general finding across this project is that more training makes this family worse, with the winning epochs at 2-5 of 10.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/sf_v3fact_e100.sbatch`
- **maskfree_scratch race siblings (s60a, s62p, bare)** — Three duplicate cross-account submissions of the from-scratch mask-free run (sf_run12_maskfree_scratch_pen05, _race_s60a on an A100, _race_s62p on an…
  - → All three hold ONLY norm.npz — cancelled by SIGTERM at 2026-08-18T14:25:53 after ~1100 optimizer steps once s60p won the atomic race lock. No usable output; listed so nobody mistakes them for independent runs.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_maskfree_scratch_pen05{,_race_s60a,_race_s62p}/; jobs/logs/vd_r12_s60a1.15964826.out, v…`
- **sf_sa_pr60p / sf_sa_pr62 (cross-account duplicates)** — Two copies of the same adaptive_sharp run submitted under different SLURM accounts (pr60_tandon_priority, pr62_general) per the standing duplicate-an…
  - → pr60p kept model_3.pth; pr62 holds ONLY norm.npz (the cancelled loser). Listed so the pair is not mistaken for two experiments.
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_sa_pr{60p,62}/`

## Metrics & estimators  (43)

### ✅ live-or-won (33)

- **background sigma estimators (succ-diff MAD dilate-8 vs median_pixel_sigma quiet…** — Two background-noise estimators in simultaneous circulation, both reported as 'bg sigma'.
  - → THEY COLLIDE ON EXACTLY THE PAIR THAT MATTERS. For the champion d6: 2.42/2.10 under estimator A but 4.91/4.35 under estimator B; for the rejected d3: 2.10/1.88 vs 2.38/2.10. So a bare 'bg sigma 2.4/2.1' is ambiguous between (d6, A) and (d3, B) — and d3 is the rejected variant. Same collision explains '30x less grain' …
  - `champion-metrics-are-masking-invariant.md, background-sigma-blindspot.md`
- **background-sigma estimator ambiguity** — Two different bg-sigma estimators are in circulation and give different numbers for the same movie.
  - → The champion's '2.42/2.10' is d6 under background_sigma_scores.json (successive-difference MAD, bg_dilate_px 8); under median_pixel_sigma in fp_gate_scores.json d6 is 4.91/4.35 and d3 is 2.38/2.10 - and d3 is the REJECTED variant. Same collision explains '30x less grain' vs '~55-60x'. Also: score_reference_free.py rea…
  - `key_results/OPEN_DIRECTIONS.md amendment; key_results/TWOBRANCH_CONFIG_LEDGER.md run11 section; memory champion-metrics-are-masking-invariant`
- **background-sigma scoring (the blind spot in the scoreboard)** — Add bg_sigma / cell_sigma columns to the band-split scoreboard using the SAME successive-difference MAD estimator on DIFFERENT pixels, because the es…
  - → Exposed that masked_d3 / masked_d6 / unmasked all reported identical 0.860 / 56.8 / 137.4 despite the movies differing in 80-90% of their pixels -- a ~55x background-grain win was invisible. LANDMINE: four sigma definitions are now in circulation (bg median-px, ROI7 trace, ROI7 median-px, and the cell/bg pair), they r…
  - `/scratch/vsp7230/Voltage_Denoising/jobs/score_background_sigma.sbatch; memory background-sigma-blindspot, champion-metrics-are-masking-invariant`
- **champion metrics are masking-invariant** — Check whether dip and ROI-7 sigma separate the masked from the unmasked band-split.
  - → They do NOT: smooth_s1.4_v2ep44, d3f2.5 and d6f2.5 score IDENTICALLY on dip (0.9416/0.8602) and ROI-7 sigma (58.25/56.85), because masking edits only pixels OUTSIDE the ROIs while both metrics are ROI-7-trace metrics. Only bg sigma and FP separate the three. Quote them as the band-split's numbers, never as evidence fo…
  - `memory champion-metrics-are-masking-invariant; key_results/OPEN_DIRECTIONS.md amendment 1`
- **common-mode removal + 400 ms rolling-median high-pass on ROI panels** — roi_panel_scaled.py --common_mode (regress the across-ROI median out of every trace) and --hp_win 176.
  - → NECESSARY, because the 1.5-sigma step at t=6.4 s that looked like a denoiser artifact appears IDENTICALLY in raw (1.49), blind (1.55) and band-split (1.54) — it is an ACQUISITION artifact. Across-ROI common mode carries 56.8% / 94.0% / 88.1% of trace variance, and blind's 19 ROIs correlate at 0.935 (independent neuron…
  - `session-2026-07-27-bandsplit-winner.md`
- **corr(input, output) ~= 0.30 for every method (landmine)** — Correlation of a denoised movie with its noisy input.
  - → It is ~0.30 for EVERY method in this project because the input is shot-noise dominated - that is NOT evidence of hallucination or of an identity model. Use the temporal-mean image instead (corr 0.95-0.96).
  - `memory masknmf-closed-negative landmine section`
- **doublet probe (4-event topology + amplitude gate)** — Scan a directory of checkpoints and report, per checkpoint, dip_vs_input, amp_vs_input and topology_pass on the four manually confirmed peak-dip-peak…
  - → Established that every checkpoint in the two-branch family keeps 4/4 exact topology across penalty 0->2.0, radius 5->7 and 36 epochs, so spike SURVIVAL is not the discriminator -- the DIP FRACTION degrades first. Also established that H(220)/H(0) is NOT usable as a gate here: spen05 scores 0.023 while keeping the doub…
  - `/scratch/vsp7230/Voltage_Denoising/jobs/doublet_probe.sbatch, key_results/experiments/twobranch_v2/doublet_probe.py`
- **exact event topology gate (4 hand-marked peak-dip-peak events)** — 00005 1286/1288, 00005 3742/3744, 00017 1651/1655, 00017 2909/2911 must each be exact local maxima; pass/fail, and excluded from every training gradi…
  - → The gate that caught the provably-unbiased matte (0/4) that every amplitude-averaged metric would have passed. Known defects: the raw input (identity) passes it, so it cannot be the sole criterion; and for FWHM~4-frame kernels bimodality needs separation > ~3.4 frames while the contested 00017 pair sits at 4, so a sha…
  - `key_results/METHODS_TRIED.md Slide 3; key_results/OPEN_DIRECTIONS.md section F; key_results/NMF_CLOSURE.md 3.2`
- **Four hand-marked reference events (the topology gate)** — The pass/fail acceptance test: four hand-marked peak-dip-peak events (00005 1286/1288, 00005 3742/3744, 00017 1651/1655, 00017 2909/2911). Each numbe…
  - → The only metric that caught D2 (the provably unbiased cross-arm matte with beautiful movies) — any amplitude-averaged metric would have called it a success. Limitation on the record: two acquisitions and four events is a small evaluation set, and run11 has NO hand-labelled events at all, so topology and amplitude gate…
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/manual_reference_events.json, manual_reference_event_scores.json, score_manual_reference_events.py`
- **in-cell/background sigma ratio (the flattener tell)** — Compare in-cell sigma against the method's own background sigma; a real denoiser leaves cells noisier than background because cells carry signal.
  - → THE CHEAP TELL, AND IT IS CHEAP TO COMPUTE. FINAL_ep2 = 5.8x; the run11 flicker winner = 2.6x with amplitude UP; the mask-free flatteners = 1.2-1.8x; the FINAL_MODEL run11 transfer inverts entirely (in-cell 21.5 BELOW its own bg 18.4) at amp 0.204. A SIGMA GATE ALONE PROMOTES A FLATTENER EVERY SINGLE TIME — pair every…
  - `maskfree-run12-flattens-spikes.md, run11-l1-spatial-pen-wins.md, run11-flicker-penalty-wins.md`
- **in-cell/background sigma ratio as the flattening tell** — Cheap check that separates a genuine denoiser from a spike flattener.
  - → FINAL_ep2 sits at 5.8x (in-cell 79.08 / bg 13.72) and the flicker run at 2.6x with amplitude UP; every flattener sits at 1.2-1.8x (maskfree strict 1.8x, scratch 1.2x) or inverts (FINAL transfer on run11: in-cell 21.5 BELOW bg 18.4, amp 0.204). A sigma gate alone promotes a flattener every single time.
  - `memory maskfree-run12-flattens-spikes, run11-flicker-penalty-wins`
- **in-cell/bg ratio as the cheap flattening tell** — A one-number gate for detecting a method that got quiet by erasing the cells rather than by denoising.
  - → FINAL_ep2 = 5.8x (79.08 / 13.72). Every flattener falls near or below 2: maskfree_strict 1.8x, maskfree_scratch 1.2x, FINAL zero-shot on run11 1.17x (21.5 / 18.4, i.e. in-cell BELOW background). A real win looks like r11_fl1 at 2.6x with amplitude going UP. Cheap to compute and it has now caught three independent flat…
  - `memory maskfree-run12-flattens-spikes.md, run11-flicker-penalty-wins.md; key_results/score_reference_free.py`
- **lab canonical trace + spike pipeline** — The lab's own analysis chain from the private shohamlab/eo-accelerated-2p repo: correlation-refined pixel weights → ridge background regression → rol…
  - → run11 is one of their sessions. LANDMINE: fit the ROI weights ONCE on raw, or a smoothing denoiser gets a friendlier ROI for free. No 30 fps rendering code exists in that repo.
  - `memory file lab-trace-pipeline-event-extraction.md`
- **lab canonical trace + spike pipeline (shohamlab eo-accelerated-2p)** — Correlation-refined pixel weights -> ridge background regression -> rolling-quantile F0 -> dF/F -> 15 Hz spike band -> rolling-MAD z>4. Their publish…
  - → Recovered and documented; run11 is one of their sessions. Landmine: fit the ROI weights ONCE on raw, or a smoothing denoiser gets a friendlier ROI for free. GT spike times are computed POST-splat so they are recon-dependent, not a true reference.
  - `memory lab-trace-pipeline-event-extraction, gt-recon-dependence`
- **Lab canonical trace + spike-extraction pipeline** — Recovered from the PRIVATE shohamlab/eo-accelerated-2p repo: correlation-refined pixel weights -> ridge background regression -> rolling-quantile F0 …
  - → LANDMINE: fit the ROI weights ONCE on raw, or a smoothing denoiser gets a friendlier ROI for free and scores better for the wrong reason. No 30 fps rendering code exists in that repo. Separately: session_traces rows are PERMUTED relative to roistack and are NOT ground truth.
  - `memory lab-trace-pipeline-event-extraction.md, new-runs-roi-gt-assets.md`
- **masking-invariance of dip and ROI-7 sigma** — Check whether the champion's headline dip (0.942/0.860) and ROI-7 sigma (58.2/56.8) actually distinguish the masked variants.
  - → THEY DO NOT — smooth (unmasked), d3 and d6 score IDENTICAL TO FOUR DECIMALS on both, because masking edits only pixels OUTSIDE the ROIs while both metrics are computed on the ROI-7 trace, which is inside the mask. They are masking-invariant BY CONSTRUCTION. Only bg sigma and FP separate the three variants. Quote them …
  - `champion-metrics-are-masking-invariant.md`
- **method registry (81 scored variants, auto-generated)** — Generated index of every fp_gate_scores.json on disk, sorted by FP per silent cell within family.
  - → 81 scored method-variants across 17 families. Reference points: raw input FP 12.69, champion masked_d6 10.62, Block3 v1 disqualified at 21.00. Rebuild with key_results/build_method_registry.py; do not hand-edit.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/METHOD_REGISTRY.md`
- **never measure spike amplitude on noise-normalised traces** — Scoring landmine found while evaluating a 17x denoiser.
  - → In z units a 17x denoiser's tiny sigma makes micro-ripples on a merged hump count as resolved peaks - that bug produced a bogus '432% keep' and 5/6 RESOLVED. Use absolute units and judge doublets by VALLEY DEPTH between maxima (dip_frac >= 0.25), which is scale-free. Separately, a hand-picked coherence cut of corr>=0.…
  - `archive_superseded/PROJECT_MEMORY.md 2026-07-25; provenance-only`
- **one-definition rescoring passes** — Re-run the whole band-split scoreboard under a single sigma/FP definition (score_bandsplit_full.py), and put the FP-per-silent-cell gate on each new …
  - → Block3 v1 scored dip 0.920 -- looked like a champion -- while fabricating 21.00 FP per silent cell against raw's 12.69. FP/silent cell is still missing for most of the R2R and tgn2n family, which is the standing bookkeeping gap.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/rescore_all_onedefn.sbatch, jobs/score_overnight_arms.sbatch; key_results/OPEN_DIRECTIONS.md section F`
- **reference-free scorer for run11 (estimator A)** — Score every epoch of every run11 run with score_reference_free.py (bg sigma, cell sigma, raw-detected amplitude) so dashboard rows are CHOSEN rather …
  - → 18 candidates + the raw input + the run12 FINAL transfer scored on one ruler. Calibration warning attached: this estimator reads ~40% higher than the ledger's bgSig17 and the two columns must never be mixed. The epoch is always named explicitly, never selector-picked.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/score_run11_epochs.sbatch, key_results/score_reference_free.py`
- **score_reference_free.py** — Successive-difference MAD outside every ROI dilated 8 px, with amplitude measured at events detected ON RAW (5 sigma of the 51-frame high-pass, local…
  - → CALIBRATED AND MUST NEVER BE MIXED with the ledger's bgSigma17: on run12 held-out 00017 it reads 13.7 for FINAL_MODEL where the published number is 9.7, and 551.7 on raw where the published number is 486.7 — same ordering, ~40% higher. The project has already lost time to exactly this class of collision.
  - `run11-l1-spatial-pen-wins.md`
- **shohamlab vis-stim notebooks (external/shohamlab_visstim)** — Four notebooks plus extracted .code.txt pulled 2026-08-13 from the PRIVATE shohamlab/eo-accelerated-2p: vis-stim-preprocessing, vis-stim-event-extrac…
  - → ACQUIRED AND MINED (not a denoiser). Pipeline: correlation-refined pixel weights -> ridge background regression -> rolling-quantile F0 -> dF/F -> 15 Hz spike band -> rolling-MAD z>4. run11 is one of their sessions. LANDMINE recorded: fit the ROI weights ONCE on raw, otherwise a smoothing denoiser gets a friendlier ROI…
  - `/scratch/vsp7230/Voltage_Denoising/external/shohamlab_visstim/; memory lab-trace-pipeline-event-extraction.md`
- **texture ratio (in-cell σ / background σ)** — Ratio of ROI median pixel σ to background median pixel σ; the cheap tell for flattening vs shimmering.
  - → Champion band-split ~1.02 (uniform). A1 posterior 2.479 (00017). Laine A2 1.915. A5 FiLM 1.511. Poisson NLPCA VST 1.553, Gaussian 1.656. FINAL_MODEL 5.8×. Mask-free family 1.2–1.8× — the tell that the mask was holding the amplitude up. The two-branch family keeps ~100% of the noise concentrated 2.3–2.6× INSIDE cells, …
  - `/scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/posthoc_posterior/texture_seam_00017.json; /scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/bandspli…`
- **texture-seam ruler (ROI/background grain ratio)** — Median pixelwise MAD(diff_t)*1.4826/sqrt(2) on quiet frames 200-560, ROI union vs background >=12 px away.
  - → Now has an on-disk value for every method, so 'does this look segmented?' is a lookup: accepted unmasked split 1.02x; D1 mask 1.03x; A1 posterior 2.48; CellMincer pool10 1.67; A2 precision-selected 1.80; A5 FiLM 1.511; rejected masked band-split 69.83x; D2 semi-NMF 59.15x; D1 psf 2.6e13 (degenerate). Only three things…
  - `key_results/NMF_CLOSURE.md section 4b; key_results/experiments/score_texture_seam.py`
- **the four competing background-σ estimators** — Four σ definitions in circulation across the scoreboards.
  - → (A) succ-diff MAD ×1.4826/√2, bg = outside all ROIs dilated 8 px: raw 542.5 (00017) / 491.5 (00005), masked_d6 2.10 / 2.42. (B) median_pixel_sigma, quiet block frames 200–560, border-16: raw 486.7 / 540.1, masked_d6 4.35 / 4.91. (C) ROI-7 trace σ: raw 122.4 quiet / 138.4 full. (D) score_reference_free.py: reads ~40% h…
  - `/scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/bandsplit_rescue/full_movies/background_sigma_scores.json; /scratch/vsp7230/Voltage_Denoising/key_results…`
- **the four reference events / strict topology test** — Exact numbered frames that must be local maxima: 00005 1286/1288, 00005 3742/3744, 00017 1651/1655, 00017 2909/2911. Excluded from training gradients.
  - → THE PROJECT'S ACCEPTANCE ANCHOR (the '4/4 topology' column). Known defect: score_run12.py's doublet_report measures across the OUTERMOST maxima, so a real anchor ceasing to be a local max can PAY A BONUS — that is how alignment produced a fake '4/6 -> 5/6' improvement while valley depths were unchanged to <1%. Recomme…
  - `finishline-handoff-2026-07-26.md, motion-audit-2026-07-26.md`
- **the four reference peak-dip-peak events** — Hand-confirmed doublets used as the topology and amplitude gate for every method: 00005 1286/1288 and 3742/3744, 00017 1651/1655 and 2909/2911.
  - → Input values: 00005 1286/1288 signed dip fraction 0.596, absolute peak amplitude 2589.5, dip depth 1376.4; 00005 3742/3744 dip 0.468, amp 2397.5, depth 1059.7; 00017 1651/1655 dip 0.266, amp 1925.3, depth 498.4; 00017 2909/2911 dip ~0.32, amp 1873.1, depth 605.3. ROI-7 trace σ 137.4 (00005) / 138.4 (00017). Caveat log…
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/manual_reference_events.json; .../manual_reference_event_scores.json`
- **the lab's canonical trace + spike pipeline** — From the private shohamlab/eo-accelerated-2p: correlation-refined ROI pixel weights (refine_roi_weights, keep top 80%, re-weight by clipped correlati…
  - → AVAILABLE AND run11 IS ONE OF THEIR SESSIONS. *** THE TRAP: refine_roi_weights CHOOSES PIXELS BY CORRELATION, so running it per method gives each method a DIFFERENT pixel set, and any spatially smoothing denoiser raises inter-pixel correlation and gets a friendlier ROI for free. FIX: fit the weights ONCE on the raw mo…
  - `lab-trace-pipeline-event-extraction.md`
- **The metric caveat that undercuts every cross-method comparison above** — score_denoised.py / spike_snr_eval.py auto-align each trimmed output to raw by global-mean lag and anchor 48 GT spikes from processed.pkl, but the DE…
  - → MEASURED CONFOUND - read before ranking any two external methods against each other. The splat-domain default UNDER-reports kriging/adaptive-trained models: the same model flagged 7% (splat ref) vs ~79% (kriging ref). Score kriging/adaptive-domain denoisers with --ref <matching tif>, never the splat default. This is v…
  - `memory denoiser-menu-spike-axis.md (metric caveat); /scratch/vsp7230/Voltage_Denoising/jobs/logs/vd_sighted_score.14749397.out vs results/score_deepvid_00050.t…`
- **THE PROMOTION GATE** — One job that turns a method directory (denoised_00005.tif + denoised_00017.tif) into all four required artifacts or fails loudly: canonical scores (d…
  - → Written because the only masked-band-split panel on disk was the REJECTED d3 dilation, so anyone opening 'the champion movie' was watching a different method. Standing rule: no champion claim without mp4 + ALL19 row + FP gate. Known limitations: it rewrites the ONE canonical page with a fixed baseline + exactly ONE ne…
  - `/scratch/vsp7230/Voltage_Denoising/jobs/promote_method.sbatch; memory promotion-gate-rule`
- **the spike-vs-SNR frontier scorer (spike_snr_eval.py / score_denoised.py)** — noise_reduction (sigma_ref/sigma) x spike_retention, with GT spikes anchored by correlation-matching the movie's ROI traces to processed.pkl and auto…
  - → THE ORIGINAL SCOREBOARD, still used for old-FOV work. KNOWN CAVEATS: its default reference is the SPLAT domain, which UNDER-reports kriging-trained models (7% splat-ref vs ~79% kriging-ref for the SAME model); spike_keep%'s denominator is noise-inflated so keep>100% is possible and meaningless; absolute percentages ar…
  - `denoiser-menu-spike-axis.md, denoising-results.md`
- **Two competing bg-sigma estimators (the ruler collision)** — Three different background-σ estimators are in circulation and their numbers are NOT interchangeable.
  - → (A) succ-diff MAD with bg_dilate_px 8, in bandsplit_rescue/full_movies/background_sigma_scores.json — gives masked d6 = 2.42/2.10. (B) median_pixel_sigma over a quiet block with border 16, in each method's fp_gate_scores.json — gives d6 = 4.91/4.35 and d3 = 2.38/2.10. So a bare 'bg σ 2.4/2.1' is ambiguous between (d6,…
  - `memory champion-metrics-are-masking-invariant.md; key_results/TWOBRANCH_CONFIG_LEDGER.md run11 section; key_results/score_reference_free.py`
- **z-score convention bug in the split-half scorer** — Var(0.5(x[p1]+x[p2]) - x[v]) = 1.5 sigma^2, so z = c/(sigma*sqrt(1.5)), not c/sigma.
  - → Every published z was inflated 1.22x - validated on 4398 triplets (sd(c/sigma) 1.250/1.311 vs 1.225 predicted; sd(c/(sigma sqrt1.5)) 1.021/1.070 vs 1.000). '>3 sigma in both halves' becomes 2 of 4 events, not 3 of 4. Also: which guard pair you pick flips 3 of 4 event verdicts, so the arm must be retained as a column a…
  - `archive_superseded/SPIKE_PRESERVATION_FINDINGS.md section 6; provenance-only`

### 🔨 built-not-judged (2)

- **exact_frame_score / texture_seam / framerate_e1 / phase_stabilization** — Four supporting evaluation experiments: exact-frame scoring of run12 00017, a texture-seam score (score_texture_seam.py) built to quantify the mask s…
  - → E1 completed with BOTH frame-rate claims upheld. texture_seam_00005.json rows exist for the gate-sparse, temporal-radius, guard02-fusion and block3 pilots. Phase stabilization produced per-ROI h1/h2/h4 comparison figures and run12_00017_phase_stabilization.json.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/{exact_frame_score,framerate_e1,phase_stabilization}/; key_results/experiments/score_texture_seam.py`
- **sighted-baseline claim re-verification** — Re-derive the BM4D / DeepVID / blind-TimeSformer spike-keep and noise-reduction numbers with the CURRENT scoring tool against the 48 real GT spikes o…
  - → Both jobs written; acq00050 is the ONLY FOV with real ground-truth spikes. The verified numbers that survive in the on-disk tables are DeepVID 69.5%/1.40x and BM4D sigma 0.5 81%/1.33x.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/sighted_baselines_score.sbatch, jobs/sighted_baselines_visual.sbatch`

### ⛔ closed-negative (7)

- **corr(input, output) as a hallucination check** — Correlating the denoiser output against its input frame-by-frame to test for fabrication.
  - → LANDMINE: corr(in,out) ≈ 0.30 for EVERY method in this project because the input is shot-noise dominated. That is NOT evidence of hallucination and NOT evidence of an identity model. Use the TEMPORAL-MEAN image instead (corr 0.95–0.96).
  - `memory file masknmf-closed-negative.md`
- **FP/silent-cell gate (score_spatial_n2n_v2.py)** — Count 3-sigma events in cells with zero ground-truth activity, thresholded at 3 sigma of each ROI trace's OWN sigma, on a neuropil-subtracted trace.
  - → THE GATE IS BACKWARDS AND IT PICKED THE NOISIEST VARIANT THREE TIMES RUNNING. FP improves MONOTONICALLY WITH GRAIN (gain sweep g0.50 -> g1.00 gives FP 14.00 -> 10.15) because shrinking the grain lowers the threshold proportionally while the low band's filtered event copy stays put. It measures structure-relative-to-no…
  - `the-grain-vs-spike-frontier.md, twobranch-selector-picks-epoch0.md`
- **H(220 Hz)/H(0) transfer-ratio epoch gate** — Selection gate requiring the fitted temporal transfer function to pass Nyquist-band content, protecting 1-frame spikes.
  - → Never binds in practice — no epoch of any run clears the 0.5 floor. Measured ratios: r11_sub15 0.038 (ep0) to 0.088 (s1000), with one checkpoint at −0.0046 (spike inversion); r11_base_l2 0.150 (ep0) → 0.147; r11_l1_p05 0.380 (highest seen); r11_l1_p15 0.048 (ep0) → −0.0002 (ep1). Also rejected as a primary gate becaus…
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/run11_fruitful/r11_sub15_substep_peek.json; /scratch/vsp7230/Voltage_Denoising/key_results/experimen…`
- **in-loss saliency detector calibration (3x frame median = 2.02 sigma)** — train.py calls a pixel salient when its 5x5 coherent deviation exceeds 3x the frame MEDIAN of that quantity.
  - → For a half-normal, median = 0.6745 sigma, so the gate is at 2.02 sigma not 3 sigma and full weight lands at 4.04 sigma. Measured on run11 00017: 6.05% of pixels salient per frame, 100.0% of frames contain 'a spike' in an acquisition with ~12 real events, 41.3% of salient pixels inside an ROI against 20.7% ROI area = e…
  - `key_results/POSITION_AND_MASK_AUDIT_20260819.md section 2; probe_saliency_budget.py`
- **matched filter for spike detection** — A 12-tap ROI-5 spike template correlated against the recon band to raise detection.
  - → NEGATIVE. At 440 Hz a spike is a 1-2 frame impulse, so a 12-tap template integrates noise over frames with no signal: median GT spike height 3.8 sigma DROPS TO 2.3 sigma and >=3 sigma recall falls 75% -> 25%. Short 2-3 frame kernels are a wash. THE RAW BAND IS THE MATCHED FILTER.
  - `recon-method-comparison.md`
- **recon spike-SNR comparison (acq 00050)** — Spike-triggered-average peak vs background over 16 GT events, per reconstruction method.
  - → LAB idw peak 3.744 / bg 0.257 / retention 0.875 / med_amp 3.499; pipe-krig-notch peak 3.613 / bg 0.292 / retention 0.875 / med_amp 3.544; third method peak 3.546. All methods pinned ~3.5–3.7 — a statistical tie, i.e. the ROI population is photon-noise-limited.
  - `/scratch/vsp7230/Voltage_Denoising/figs/recon_snr_table_00050.json`
- **verdict_00017.json FP counter** — A third FP estimator that appeared in the posthoc_posterior outputs.
  - → INVALID. It derives the threshold from a successive-difference sigma of the candidate's own trace, which COLLAPSES on an over-smoothed trace — it scores the blind TimeSformer at 226.85 FP/cell and the raw input at 0.538 against the authoritative gate's 12.692. Its fields were renamed INVALID_* on 2026-08-05 because an…
  - `champion-metrics-are-masking-invariant.md`

### 📦 superseded (1)

- **FP-per-silent-cell gate** — Count of >3–5σ local maxima in the annulus-subtracted band-passed traces of the 13 silent ROIs of acq 00017, divided by 13.
  - → THE GATE IS BACKWARDS on grain: it improves monotonically WITH grain (gain sweep g0.50→1.00 gives 14.00→10.15) so promoting on it picked the noisiest variant three times. It is also inconsistent across conventions: raw scores 12.69 in fp_gate_scores.json, 12.0 in run12_gt, 9.46 (or 18.92 plain-mean) in ctl1, 7.75 in t…
  - `memory the-grain-vs-spike-frontier; key_results/TWOBRANCH_CONFIG_LEDGER.md landmines · /scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/bandsplit_gain/*/f…`

## Data & corpora  (29)

### ✅ live-or-won (7)

- **B1 sample-split N2N from raw scattered samples** — Deep-research rec #1: reconstruct two movies from disjoint EOD-position halves and train f(recon_A)→recon_B. No blind spot, full temporal resolution.
  - → ALREADY RUN — it is the champion's high band (block3_v2ep44). 94 GB corpus, 17 acqs × 8 chunks, arms guard4_0/guard4_2/block3p8_012/block3p8_456. Gates passed: max residual arm correlation 0.0085 (threshold 0.05), mean-image correlation 0.973. Do not re-propose as new work.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/raw_sample_oracle/guard_band_independence/; /scratch/vsp7230/Voltage_Denoising/key_results/OPEN_DIRE…`
- **guard-band corpus block3p8 (mod-8 residues, 37.5% photons/arm)** — 94 GB, 17 acqs x 8 chunks, arms block3p8_012 vs block3p8_456 split at raw sample-position level, each arm deduped and reconstructed independently, se…
  - → THE WORKING CORPUS. Both gates pass with 19x margin: max residual noise correlation 0.0026-0.0085 (threshold 0.05) and mean-image correlation 0.994-0.995. This is what block3_v2ep44 (and hence the champion's high band) was trained on.
  - `b1-is-the-champion.md, brick16-gate-failed.md`
- **guard-band raw-sample split corpus (guard4_0 vs guard4_2, block3p8)** — Split the raw photon samples at sample-position level into arms that share zero photons (n%4==0 vs n%4==2, and block3p8_012 vs block3p8_456), each de…
  - → 94 GB, 17 acquisitions x 8 chunks of (4, frames, 180, 468). Gate: max residual correlation 0.0085 against a 0.05 threshold, mean-image correlation 0.973; cross-arm noise correlation +0.011 vs +0.468 for a naive parity split. Two measured defects: kernel never frozen (arm median h 0.964 px vs full recon 0.594 px, 1.62x…
  - `key_results/OPEN_DIRECTIONS.md section B1; key_results/experiments/raw_sample_oracle/guard_band_independence/`
- **run11 dataset** — The lab's newer session: 17 acquisitions, 180×499, 42 ROIs, already reconstructed adaptive and session-aligned by the lab, roistack included, no reco…
  - → NOT drop-in for run12 tooling: different geometry (needs infer_tiled for a run12 checkpoint), its own norm.npz, its own roistack, and its own acq '00017' that must never inherit run12's reference events. It has NO hand-labelled events, so the canonical topology and amplitude gates cannot be computed on it at all. run1…
  - `/scratch/vsp7230/Voltage_Denoising/data_run11_adaptive_sessionaligned/; /scratch/vsp7230/Voltage_Denoising/key_results/TWOBRANCH_CONFIG_LEDGER.md run11 section`
- **run11 dataset (17 acqs, 180x499, 42 ROIs)** — data/raw_runs/run11/ — already reconstructed AND session-aligned by the lab (adaptive_aligned_to_session), roistack included, no recon pass needed.
  - → IN USE SINCE 2026-08-17, and NOT drop-in: 31 px wider than run12 and 42 ROIs not 19. The run12 checkpoint's positional embedding is fixed at 192x480 so infer.py dies on 499 (pad_to gets -19) -> infer_tiled.py runs two overlapping 480-wide strips with a cross-fade. --norm_from hard-errors across geometries, so run11 co…
  - `run11-new-data-ready.md, run11-l1-spatial-pen-wins.md`
- **run11 dataset (17 acquisitions, 180x499, 42 ROIs)** — The lab's newer session, already reconstructed adaptive and session-aligned, roistack included, no recon pass needed.
  - → NOT drop-in for run12 tooling: 180x499 vs 468 and 42 ROIs vs 19, so it needs infer_tiled for run12 checkpoints, its own norm.npz and roistack, and it has its own acquisition '00017' that must never inherit run12's reference events. run11 00017 is the quietest of the 17 (12 events at 5 sigma vs 53 in 00002) and it has …
  - `memory run11-new-data-ready; key_results/TWOBRANCH_CONFIG_LEDGER.md run11 section`
- **spike census (calibrated detector, acq 00017)** — Calibrated detector (5σ + footprint-coherence gate + surrogate-calibrated FP) counting real events in the flagship acquisition.
  - → 14 events across 6 firing cells in 4400 frames: ROI0 ×1, ROI5 ×2, ROI6 ×1, ROI7 ×7, ROI8 ×2, ROI15 ×1; every other ROI 0. SIX CELLS FIRE, NOT ONE — but 1–2 events each outside ROI 7, which is what defeats footprint learning. Event-scout at k=4.5 finds a compatible set (ROI4 ×5 at 4.6–5.1σ, ROI5 ×6 at 5.2–7.6σ, ROI0 ×1…
  - `/scratch/vsp7230/Voltage_Denoising/figs/run12_gt/run12_00017_spikes.npz; /scratch/vsp7230/Voltage_Denoising/figs/roi_panels/event_scout.json`

### 🔨 built-not-judged (1)

- **B1 split-rule probe: brick16 (50% photons) vs block3p8 (37.5%)** — Measure raw noise correlation range and test whether a cheaper 50%-per-arm split clears the same independence gate.
  - → Fast-axis noise correlation has range exactly one sample: ρ = 0.391 at lag 1, 0.019 at lag 2, then flat to lag 64; slow axis ~0 at every lag. brick16 at 50% photons/arm gives cross-arm ρ 0.0356 (all 44 blocks under the 0.05 gate, fraction_over_gate 0.0), σ_A/σ_full 0.943, rel bias 0.081. block3p8 at 37.5% gives ρ 0.00…
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/sample_split_n2n/b1_split_probe_00017.json; .../b1_brick16_scale_gate_00017.json`

### 🆕 untried-proposed (8)

- **acquire real ground truth (SUPPORT public data, NAOMi 1 ms condition)** _(asserted)_ — Use public datasets with simultaneous electrophysiology or simulated ground truth to score spike preservation against a known answer for the first ti…
  - → NOT YET DONE. Named sources: Zenodo 8176722 (QuasAr6a and Voltron2 mouse cortex L2/3 with simultaneous patch-clamp ephys; also SomArchon widefield hippocampus); DANDI 000168 (jGCaMP8f + ephys); the NAOMi simulator at 500 Hz with spike widths swept 1–9 ms with ground truth — the 1 ms condition is the direct analogue of…
  - `/scratch/vsp7230/Voltage_Denoising/key_results/POSITION_AND_MASK_AUDIT_20260819.md section 5 item 5`
- **B1' frozen-kernel block3p8 corpus (37.5% photons/arm)** — The alternative B1' rebuild: frozen reconstruction geometry with the existing 37.5%/arm block3p8 rule.
  - → Passes both acquisitions on residual correlation and conditional-mean fidelity, with much lower arm correlation/coherence than brick16 (extra blur 0.247 px, cross-half rho +0.0026). Recommended rebuild if disk budget permits; never built.
  - `key_results/METHOD_ARCHITECTURE_LOSS_TABLE.md B1' row`
- **B1-prime brick16 corpus + retrain** — Rebuild the 153-chunk (~50 GB) N2N corpus with a bandwidth field computed ONCE from the full sample cloud and reused by both arms (arm blur vs full 0…
  - → Never run. The corpus builder hard-refuses to start while the 4400-frame gate reads FAIL, and the retrain is marked PREPARED, NOT SUBMITTED with two hard prerequisites in order.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/b1prime_brick16_corpus.sbatch, jobs/b1prime_brick16_retrain.sbatch`
- **public paired/ground-truth voltage datasets** — Zenodo 8176722 (QuasAr6a + Voltron2 with SIMULTANEOUS PATCH CLAMP, SomArchon); the NAOMi simulator sweeping spike widths 1/3/5/7/9 ms at 500 Hz WITH …
  - → IDENTIFIED, NONE DOWNLOADED OR USED. This project has NEVER had a true reference — our GT spikes are computed post-splat and are recon-dependent. These would yield a real amplitude-preservation number and a real FP/FN rate, which is the protocol the photon-budget paper prescribes. NOTE: SUPPORT's own Zenodo bundle is …
  - `support-paper-public-datasets.md, deepvid-v2-closest-published-match.md`
- **Public voltage datasets with real ground truth (none downloaded)** _(asserted)_ — External corpora identified as the fix for this project's core measurement problem - our GT spikes are computed POST-splat and are therefore recon-de…
  - → IDENTIFIED, NONE DOWNLOADED OR USED. Zenodo 8176722 (SUPPORT's own bundle: QuasAr6a and Voltron2 WITH SIMULTANEOUS PATCH CLAMP, SomArchon widefield) - but it is entirely 1P / light-sheet / structured illumination, no 2P scanned data. NAOMi simulator: 5 videos, 15,000 frames, 500 Hz, spike widths swept 1/3/5/7/9 ms WIT…
  - `memory support-paper-public-datasets.md; memory gt-recon-dependence.md`
- **real ground truth: SUPPORT's public datasets + NAOMi simulator** _(asserted)_ — Zenodo 8176722 (QuasAr6a / Voltron2 with simultaneous patch-clamp ephys), DANDI 000168 (jGCaMP8f + ephys), and the NAOMi 500 Hz simulator whose spike…
  - → Never used. The 1 ms NAOMi condition is the direct analogue of our 1-frame spike and would, for the first time, score spike preservation against a known answer instead of a recon-dependent pseudo-GT. Recommended as item 5 of the 2026-08-19 audit.
  - `key_results/POSITION_AND_MASK_AUDIT_20260819.md section 5`
- **run14 / run16 datasets** _(asserted)_ — Two further lab sessions present but untouched. run16's geometry gives n_sp = 492.
  - → NEVER TRAINED ON. Only run12 (180x468, 19 ROIs) and run11 (180x499, 42 ROIs, already reconstructed adaptive + session-aligned by the lab) have models. Note run11 has an acq '00017' of its own that must never inherit run12's reference events.
  - `memory run11-new-data-ready.md, timesformer-memorises-cell-positions.md; /scratch/vsp7230/Voltage_Denoising/data/raw_runs/`
- **SUPPORT public datasets with patch-clamp ground truth** _(asserted)_ — PROPOSED CORPUS. Zenodo 8176722 holds QuasAr6a and Voltron2 mouse cortex L2/3 with SIMULTANEOUS PATCH CLAMP, plus SomArchon widefield; DANDI 000168 h…
  - → NEVER USED. The 1 ms NAOMi condition is our 1-frame spike with a known answer — the first true spike-preservation reference this project could have. Our current GT spikes are computed POST-splat and are therefore recon-dependent, not a true reference. Voltron1 mouse runs at 400 Hz, nearly our 440 Hz regime.
  - `memory support-paper-public-datasets.md; gt-recon-dependence.md`

### ⛔ closed-negative (10)

- **B1 sample-split rule probe** — Probe six raw-sample split rules (alt1, guard4_02, block3p8, brick8, brick16, brick32) plus an UNFROZEN block3p8 control on two acquisitions, 400 sta…
  - → brick16 (frozen bandwidth, 50% photons/arm) clears the 0.05 independence gate at rho +0.0361 -- but only 1.4x of margin where block3p8 has 19x. PSF defect confirmed: the shipped arms sit 0.60 px blurrier than the full recon the trained model is applied to (arm median h 0.964 px vs full 0.594 px). Fast-axis noise corre…
  - `/scratch/vsp7230/Voltage_Denoising/jobs/b1_split_probe.sbatch; key_results/experiments/sample_split_n2n/b1_split_probe.py`
- **B1' block3_frozen corpus built with --no-require-gate** — A corpus build that skipped the acceptance gate.
  - → All 153 chunks FAIL the conditional-mean check (median 0.887 vs the 0.90 bar; block3p8 gets 0.995). Noise independence passes, the arms just do not reconstruct the same image. Nothing was ever trained on it; 93 GB reclaimable. Lesson: grep build logs for FAIL / no-require-gate before trusting any corpus.
  - `memory b1prime-block3frozen-gate-failure`
- **B1' frozen-kernel corpus rebuild - brick16 (50% photons/arm)** — Rebuild the split corpus with reconstruction geometry frozen from the full sample cloud and a 50%-per-arm brick16 split, to fix the 1.62x wider arm P…
  - → Small-scale gate passed (photons/arm 50.0%, extra blur 0.073 px vs 0.412 unfrozen, cross-half rho +0.0361) but the FULL-SCALE held-out 00017 gate FAILED on conditional-mean fidelity (meanCorr 0.9256, gate false) even though 00005 passed. The ~50 GB corpus rebuild was stopped. Do not build it.
  - `key_results/METHOD_ARCHITECTURE_LOSS_TABLE.md B1' row; key_results/CAMPAIGN_STATUS_20260806.md`
- **B1-prime block3_frozen corpus** — The surviving half of B1-prime: keep the SHIPPED block3p8 split (which passes both gates on both acquisitions with 19x margin) and change only that t…
  - → Measured motivation: arm blur vs the full recon 0.412 px -> 0.247 px, removing ~40% of the train/apply PSF mismatch. But the built corpus is unusable: ALL 153 chunks FAIL the conditional-mean check (median 0.887 vs the 0.90 threshold; block3p8 gets 0.995). Noise independence passes; the arms just do not reconstruct th…
  - `memory b1prime-block3frozen-gate-failure.md; /scratch/vsp7230/Voltage_Denoising/jobs/b1prime_block3frozen_corpus.sbatch · /scratch/vsp7230/Voltage_Denoising/jo…`
- **B1-prime brick16 corpus + gate + retrain** — The 50/50 brick-16 photon split (instead of the 37.5%/arm guard band), since fast-axis noise correlation has range EXACTLY 1 sample (+0.40 at lag 1, …
  - → The full-scale brick16 gate did NOT clear on held-out 00017, so the ~50 GB corpus rebuild was stopped. The retrain never ran.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/b1prime_brick16_{corpus,gate,retrain}.sbatch; key_results/experiments/sample_split_n2n/b1_brick16_scale_gate_{00005,000…`
- **B1-prime brick16 scale gate** — Re-measure the brick16 split at FULL 4400 frames on BOTH 00017 and 00005 against the same multi-statistic gate the shipped corpus passed, with block3…
  - → brick16 FAILED on 00017: noise independence PASSES (rho 0.0368 < 0.05) but the conditional-mean check FAILS -- mean-image correlation 0.926 against block3p8's 0.995. 00005 PASSED (0.976). It is the SIGNAL half that fails: 16-sample blocks leave coverage gaps 16 samples wide at systematically different x, so training A…
  - `/scratch/vsp7230/Voltage_Denoising/jobs/b1prime_brick16_gate.sbatch; key_results/experiments/sample_split_n2n/b1_brick16_scale_gate_00017.json`
- **block3_frozen corpus (B1-prime frozen bandwidth)** — Keep the shipped block3p8 split but freeze the adaptive kernel bandwidth from the FULL sample cloud instead of re-fitting per arm, to cut the train/a…
  - → BOTH HALVES OF B1-PRIME NOW CLOSED. The job ran with --no-require-gate and EVERY ONE of its 153 chunks logs FAIL: noise independence passes (~0.037) but mean-image correlation is min 0.834 / median 0.887 / max 0.960 against a 0.90 threshold — only 54/153 chunks clear it, vs block3p8's 0.995. Nothing was ever trained o…
  - `b1prime-block3frozen-gate-failure.md`
- **brick16 split (50% photons/arm, staggered 16-sample blocks)** — Alternate 16-sample blocks with the block phase staggered per line, to buy 33% more photons per arm than block3p8 at the same independence.
  - → FAILS ITS OWN SCALE GATE. On a 100-frame probe it looked best (extra blur vs full recon 0.073 px vs the shipped 0.412; 50% photons). At 4400 frames it FAILS on 00017: noise independence passes (rho 0.037 < 0.05) but the CONDITIONAL MEAN fails — mean-image correlation 0.926 vs block3p8's 0.995. The arms do not reconstr…
  - `brick16-gate-failed.md, b1-is-the-champion.md`
- **ground truth is recon-dependent** — Status of the 'GT' spike times used throughout.
  - → GT spikes were computed POST-splat, so they are recon-dependent pseudo-GT, not a true reference. The 3–4σ detection floor is an acquisition/indicator problem: median GT spike is 3.8σ, a 3σ detector gives 75% FP, and ROIs 9/12/14 never fire.
  - `memory file gt-recon-dependence.md; memory file recon-method-comparison.md`
- **guard split-design sweep (parity, {0}v{2}, {0,1}v{2,3}, block3, block7)** — Sweep of candidate raw-sample split rules scored on cross-arm noise correlation and effective independent samples.
  - → even/odd parity r=0.46 (invalid); guard {0}v{2} 25.0% slots/arm, r=0.012, 1.000 effective samples; guard {1}v{3} same; {0,1}v{2,3} r=0.236 REJECT; block3+guard1 37.5%/arm r=0.007, 0.978 effective; block7+guard1 43.8%/arm r=0.004, 1.030. Block designs give NO effective photon gain - block3 measured 2.6-11.5% noisier pe…
  - `archive_superseded/SPIKE_PRESERVATION_FINDINGS.md; guard_band_independence/run12_split_design_sweep_summary.json; provenance-only`

### 📦 superseded (2)

- **lab _splatted_aligned motion stage** — Whether the lab's aligned splat stage is a real registration or a copy.
  - → CORRECTED 2026-08-10: the old 'bit-identical no-op' claim is FALSE for the run12 raw_runs tree - _splatted.tif is int16 (742 MB) and _splatted_aligned.tif is float32 (1.48 GB) with max|difference| 12517 / 14438 / 13776 / 28254 at frames 0 / 1000 / 2909 / 4399. So it is NOT a deletable 80 GB duplicate. The no-op claim …
  - `key_results/DOC_INDEX.md correction 2; memory motion-correction-noop`
- **sharp re-splat (gauss sigma 0.25) corpus** — Re-splat every acquisition full-movie with a SHARP kernel (gauss sigma 0.25 at FINAL-px) plus cKDTree imputation, producing a low-noise-correlation f…
  - → Built data_splat025/ as an alternative training corpus. Motivated by the adjacent-pixel correlation cap: +0.463 in the recon and +0.931 on the raw fast axis caps any pixel-pair-based noise reduction at 2.16x, so lowering the correlation raises the ceiling.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/resplat025.sbatch; memory n2n-spatial-correlation-fatal`

### ❓ unknown (1)

- **B1′ block3_frozen corpus** ⚠️**VERIFIER-FLAGGED** — Rebuild of the sample-split corpus with the reconstruction kernel frozen from the full-sample recon, to remove the arm-vs-full PSF mismatch (arm h 0.…
  - → I read all 153 gate reports in key_results/experiments/raw_sample_oracle/guard_band_brick16/. Each report scores TWO pairs. The 'brick16' pair has mean-image correlation min 0.834 / median 0.887 / max 0.960 and clears the conditional-mean check in only 29/153 chunks. The 'block3p8_frozen' pair — the actual B1' frozen …
  - `memory file b1prime-block3frozen-gate-failure.md`

## Diagnostics & measurements  (86)

### ✅ live-or-won (39)

- **6.4 s drift in the ROI panels** — A 1.5-sigma step visible in every movie at t = 6.4 s.
  - → An ACQUISITION artifact, not a denoiser artifact: it appears identically in raw (1.49), blind (1.55) and band-split (1.54). Across-ROI common mode is 56.8% / 94.0% / 88.1% of variance. Regressing out the common mode moves blind from 94.0% to 9.7% and ROI-ROI correlation 0.935 -> 0.029, but it also suppresses genuine s…
  - `key_results/METHODS_TRIED.md Slide 11 item 5; archive_superseded/roi7_explorer_PROJECT_MEMORY.md`
- **acq 00005 is INSIDE the block3 training corpus** — Check which acquisitions were actually held out (HELD_OUT_ACQUISITIONS = ('00017',); only the four scored ROI-7 event windows were excluded from grad…
  - → 00017 IS THE CLEAN COLUMN; every 00005 number in the band-split family is an in-sample number. Same class of error as the D3 audit finding that the motion gate's 6.0/2.0/3.0 operating point was selected IN-SAMPLE by sweeping 120 configs on 00017 against 00017's own anchors.
  - `champion-metrics-are-masking-invariant.md, motion-audit-2026-07-26.md`
- **adjacent-pixel noise correlation measurement** — Run FAST's own sampler() on the real noise field (isolated by temporal first difference, 500 frames, median over pixels), plus the same measurement i…
  - → THE FOUNDATIONAL NUMBER: corr(G1,G2) = +0.463 on the recon (9x over the |r|<0.05 tolerance), +0.292 on lab splatted, and +0.931 ALONG THE FAST-SAMPLE AXIS IN RAW SCAN SPACE (r=+0.012 across scan lines). ROOT CAUSE IS UPSTREAM OF RECONSTRUCTION — the analog detection chain is oversampled relative to its bandwidth, and …
  - `n2n-spatial-correlation-fatal.md`
- **all-ROI spike-SNR across recon methods is a statistical TIE** — Per-ROI paired Wilcoxon test of adaptive vs every other recon on spike-SNR.
  - → p >= 0.2 FOR ALL; adaptive even loses the head-to-head ROI count vs idw (wins 6/19); means 2.93-3.06 with SEM 0.05-0.08 all overlap. Recon is PHOTON-LIMITED on the temporal axis and cannot manufacture spike-SNR; only SPATIAL edge-SNR separates methods. Any 'method X wins spikes' derived from the all-ROI MEAN is an ave…
  - `recon-method-comparison.md`
- **banding is the reconstruction, not the denoiser** — Attribute the horizontal lines and the near-ROI flicker to their source.
  - → Band/pixel ratio 0.049 raw vs 0.040 FINAL, i.e. unchanged - no denoiser tuning removes the horizontal lines, it needs a destripe at recon. The flicker near ROIs IS the denoiser's: in-cell sigma 138.4 raw -> 113.4 bs4 -> 90.9 FINAL, and spatial_pen was the only lever that touched it (until the flicker penalty).
  - `memory banding-is-recon-not-denoiser`
- **banding origin diagnostic (recon vs denoiser)** — 400 frames of acq 00017, temporal mean removed, high-passed across the spatial axis, comparing horizontal-band sigma to pixel sigma.
  - → THE HORIZONTAL BANDS BELONG TO THE RECONSTRUCTION. band/pixel ratio: raw 0.049, bs4 0.038, FINAL 0.040, lg_bs8_h3 0.052 — the RATIO BARELY MOVES, so denoising scales the bands down with everything else and neither creates nor removes them. No lever tuning fixes it; it needs a destripe at the recon stage. Vertical stri…
  - `banding-is-recon-not-denoiser.md`
- **blind TimeSformer kernel fit (it IS a boxcar)** — Fit blind[t] = sum_L w_L input[t+L] over L in {-4..-1,+1..+4} on the ROI-7 trace.
  - → An almost FLAT 8-tap kernel w=[0.050,0.053,0.060,0.074,0.079,0.067,0.059,0.056], sum 0.497, R^2 0.552 = a 0.5x-gain 18 ms boxcar with the centre tap removed, first null 49 Hz, H(220 Hz) = -0.017 (NEGATIVE). Explains keep~50%, doublet merging, and the 1.5-6.8x broadening tax in one number. Quote the stable numbers (in-…
  - `blind-model-is-a-boxcar.md`
- **Context cannot predict spikes (the binding constraint)** — Direct measurement of how much of a spike is predictable from context, run before any blind-spot / masked-prediction denoiser.
  - → Spatial context predicts 0-2% of a spike; temporal neighbours 25-45%; EVERY centre-blind predictor inverts the doublet 16/16. The noise is temporally white, and the blind TimeSformer already sits AT the linear optimum (fitted flat 8-tap gain 0.497 vs LS-optimal hole-boxcar 0.612). The hypothesis 'the remaining headroo…
  - `memory context-cannot-predict-spikes.md`
- **corr(input, output) as a hallucination/identity check** — Correlate a method's output against its input on raw pixels.
  - → A LANDMINE. It is ~0.30 with slope ~0.12 for EVERY method in this project including the accepted band-split, because the input is shot-noise dominated (in_std 829). That is NOT evidence of hallucination or an identity model. USE THE TEMPORAL-MEAN IMAGE INSTEAD: corr(mean_in, mean_out) is 0.95-0.96 for all of them. (Th…
  - `twobranch-selector-picks-epoch0.md, deep-plain-cnn-does-not-train.md`
- **Event detectors are near chance (detector agreement audit)** — Score the mask-free full-frame coherence event detector against the 5σ ROI detector across five run11 acquisitions, and separately audit train.py's o…
  - → AUC 0.549 / 0.561 / 0.554 / 0.528 / 0.482 — WORSE THAN CHANCE on the quietest acq. Precision-over-chance 1.89 / 2.15 / 1.77 / 0.78 / 0.47. And the saliency gate is 3x MEDIAN = 2.02σ, not 3σ: it flags 6.05% of pixels in 100% of frames at enrichment only 1.54x vs chance, precision-inside-ROI 0.413. The spike upweight co…
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/detector_agreement_run11.json, saliency_budget_run11_00017.json; memory event-detectors-are-near-cha…`
- **Flattening IS the L2 optimum (synthesis)** — Literature synthesis connecting the measured context ceiling to the mask-free amplitude collapse for the first time.
  - → An L2-trained centre-blind denoiser converges to E[x|context]; this project MEASURED that spatial context predicts 0-2% of a spike and temporal neighbours 25-45%; therefore E[x|context] IS the baseline and amp 0.42 is the CORRECT answer to the question the objective actually asked. THE MASK NEVER SUPPLIED INFORMATION …
  - `memory flattening-is-the-l2-optimum.md; context-cannot-predict-spikes.md; maskfree-run12-flattens-spikes.md`
- **flattening IS the L2 optimum (the closing argument)** _(asserted)_ — Connect the measured context ceiling to the mask-free amplitude collapse: an L2-trained centre-blind denoiser converges to E[x|context]; we measured …
  - → amp 0.42 WAS NOT A BUG, IT WAS THE CORRECT ANSWER TO THE QUESTION THE OBJECTIVE ASKED. The mask never supplied information — it re-weighted the loss so the conditional-mean solution got penalised where it mattered. COROLLARY TO ACT ON: a better sampler alone CANNOT fix this, because importance sampling changes where y…
  - `flattening-is-the-l2-optimum.md`
- **frame-rate ladder (would a slower microscope help?)** — Average d consecutive frames == a d-times-longer dwell at the same photon count, so decimation faithfully simulates a slower microscope.
  - → MEASURED sigma tracks the photon-limited 1/sqrt(d) prediction to 3 decimals. Spike amplitude SNR PEAKS AT 73-110 Hz — 4-6x slower than we run (peak SNR 13.9 at d=4 on 00005, 14.2 at d=6 on 00017, vs 11.8/8.4 at 440 Hz). BUT the confirmed doublets survive ONLY at 440 Hz (2/2 at d=1, 0/2 at every decimation) because the…
  - `context-cannot-predict-spikes.md`
- **GT spikes are recon-dependent (redetect_vs_kernel)** — Re-run the lab's VolPy-style detector (hp 1/3 Hz -> robust z -> 3.5 sigma -> 20 ms refractory) INDEPENDENTLY on each of 10 recon kernels and compare …
  - → THERE IS NO RECON-INDEPENDENT GROUND TRUTH HERE. 198 union events across 10 kernels but only NINE are recon-stable (>=80% of kernels) against 83 single-kernel detections. Jaccard vs the lab set: gauss1.0 0.84 (most like lab), gauss1.5 0.59, kaiser 0.52, linear 0.34, nearest 0.12 (46 spurious from holes), cubic/lanczos…
  - `gt-recon-dependence.md`
- **Loss-term decomposition (87% recon)** — eval_loss_terms.py decomposes the training objective per checkpoint over 192 fixed held-out windows with augmentations OFF, for r11_fl1 and r11_sub15…
  - → recon = 86.7% of the loss with flicker on and 98.2% without; roi_trace + roi_amp + spatial_pen = 1.8% COMBINED (e.g. r11_fl1 s3000: recon 0.9573, roi_trace 0.00505, roi_amp 0.00565, spatial_pen 0.0313, flicker 0.1381, total 1.1158). recon moves ~1% across all of training while bg σ moves 30-70%, i.e. it is a shot-nois…
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/run11_fruitful/loss_terms/r11_{fl1,sub15}_terms.json; jobs/eval_loss_terms.sbatch; memory loss-is-87…`
- **loss-term decomposition (eval_loss_terms.py)** — Push a FIXED deterministic set of 192 held-out windows through EVERY checkpoint of a run with the stochastic augmentations OFF, reporting each of the…
  - → THE RECON TERM IS 86.7% OF THE LOSS with flicker_w on and 98.2% without it; flicker 11.7%, roi_trace 0.8%, roi_amp 0.4%, spatial_pen 0.4%. The recon term is a FLOOR, not a target — it moves 1% across ALL of training (0.9559 -> 0.9464) while bg sigma moves 30-70%. NEVER SELECT A CHECKPOINT ON TRAINING LOSS HERE. Conseq…
  - `loss-is-87pct-recon-term.md`
- **missed-cell screens (three event-based, all failed) + the anatomical screen** — Does the 19-ROI stack hold every real cell? Screens tried: pooled peak-z, a hand-built 2-frame doublet matched filter, split-half event-triggered-ave…
  - → ALL THREE EVENT-BASED SCREENS FAILED — DO NOT REUSE ANY. Pooled peak-z was noise-dominated (background p99 8.83 > cell interiors 8.06); the doublet matched filter scored 0.00 ON ROI 7, which has the known reference doublets (wrong template for a peak-dip-peak event); split-half ETA had 13x13 patches sitting entirely i…
  - `background-sigma-blindspot.md`
- **N2N noise-reduction ceiling from correlated noise** — With corr(n1,n2)=r the MSE-optimal N2N output is s + r*n1, so the net converges to deliberately copying fraction r of its input noise.
  - → MAX ACHIEVABLE NOISE REDUCTION = 1/r = 2.16x ON THE RECON regardless of architecture, capacity or training length — and MORE CAPACITY MAKES IT WORSE (a stronger net predicts n2 from n1 better). 21.5% of input noise variance is retained at the optimum. THE FIX: correlation dies by 3 px, so a >=3px dilated sampler passe…
  - `n2n-spatial-correlation-fatal.md`
- **per-ROI transfer gain g_roi as a spike-survival predictor** — g_roi = std(denoised detrended trace) / std(input detrended trace) over the whole 4400-frame trace, correlated against whether each event survives.
  - → THE #1 PREDICTOR, by a distance: Spearman rho +0.799 (p 1.5e-17, n=74) and AUC 0.882 for 'kept > 70%', threshold g_roi ~0.18. Ranking of predictors: g_roi +0.799 >> neighbour support +0.459 > FWHM +0.421 >> peak sigma +0.256 (AUC 0.451, WORSE than chance) > raw amplitude +0.094 (p=0.43, NOT significant) > isolation -0…
  - `preserved-event-roi-gain.md`
- **photon-transfer-curve / noise-model measurement** — PTC fits on raw and reconstructed data to establish gain, offset and whether the noise is Poisson.
  - → Binned affine fit α = 264.87 ADU/photon, β = −1077.2, r² = 0.9983, zero-crossing μ = 4.067; through-origin fit r² 0.9955 with SSR ratio 2.66. Fano drift across μ bins only 1.02× (Poisson-consistent) but read_noise_sign_ok = FALSE (β negative) at every fit. CellMincer-style W40 estimator is much worse: r² 0.960, Fano d…
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/poisson_nlpca/ptc_measurement.json; .../refutation_numbers.json; .../rectification_check_00017.json`
- **Preserved-event survival is ROI gain, not spike shape** — Analysis of which events survive a denoiser and why.
  - → Survival is set by per-ROI TRANSFER GAIN (rho +0.80, AUC 0.88), not by the spike's own amplitude (refuted) and not by its isolation (negative). Also: the blind model's apparently 'preserved' doublet is a one-frame ghost — 0 genuinely preserved out of 25 peak-dip-peak events scanned across all 19 ROIs x 2 acqs, 8 ghost…
  - `memory preserved-event-roi-gain.md, session-2026-07-27-bandsplit-winner.md`
- **raw_sample_oracle / guard-band independence audit** — The measurement suite behind the guard-band split: candidate split-pair noise comparison, split-mean calibration, guard-band recon independence, bric…
  - → Produced the numbers the whole N2N family rests on: guard-band cross-arm correlation +0.011 vs +0.468 for a naive parity split; fast-axis noise correlation range EXACTLY 1 sample (+0.40 at lag 1, +0.026 at lag 2). Also produced the crossfit raw motion audit.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/raw_sample_oracle/; key_results/experiments/sample_split_n2n/b1_split_probe_00017.json, b1_brick16_s…`
- **ROI population is at the noise floor** — Statistical analysis of why all-ROI spike-SNR is a tie across every reconstruction method.
  - → The ROI population is photon-limited: median GT spike is 3.8σ, so a 3σ detection threshold gives 75% false positives, and ROIs 9/12/14 NEVER FIRE in the record. Only spatial edge-SNR separates the recon methods. Reframed 2026-08-19 by the photon law Gamma = f.(SNR/beta)^2: ROIs 9/12/14 are the BUDGET, not the detector.
  - `memory recon-method-comparison.md, flattening-is-the-l2-optimum.md`
- **ROI population is at the noise floor (GT-scored)** — Score the reconstruction band against 48 GT spikes from the lab's processed.pkl on the old FOV.
  - → The median GT spike is only 3.8 sigma tall (p25 3.0); only ROI 5 is comfortably clear (4.2-8.6 sigma). Detection: 3.0 sigma -> 25% precision / 94% recall (three of four 'spikes' are noise), 4.0 sigma -> 74%/42%, 4.5 sigma -> 94%/31%. ROIs 9/12/14 never fire. This is WHY all-ROI spike-SNR is a statistical tie across re…
  - `memory recon-method-comparison part 3`
- **run12 calibrated spike census (D0)** — Amplitude (>=5 sigma over rolling-median) AND spatial footprint coherence AND refractory merge, with the coherence threshold calibrated per ROI again…
  - → acq 00017: 14 spikes over 19 ROIs, 13 SILENT cells, 6 doublet pairs <=6 frames apart, measured null false-positive rate 0.00% at every threshold from 3.5 to 7 sigma. Per-ROI: ROI7 has 7 events, ROIs 0/5/6/8/15 have 1-2, thirteen have none. That per-cell count, not the total, is what defeats footprint LEARNING.
  - `key_results/OPEN_DIRECTIONS.md D0; figs/run12_gt/run12_00017_spikes.npz`
- **saliency-gate calibration audit** — Check what train.py's 'spike' flag actually selects: a pixel is salient when its 5x5 coherent centre-vs-baseline deviation exceeds 3x the frame MEDIA…
  - → MIS-CALIBRATED BY 1.5x. For a half-normal, median = 0.6745 sigma, so the gate sits at 2.02 SIGMA, NOT 3 SIGMA (full weight at 4.04 sigma). Measured on run11 00017 (~12 real events in 4400 frames): 6.05% of pixels salient per frame, 100.0% of frames contain 'a spike', enrichment over chance only 1.54x. The median run12…
  - `event-detectors-are-near-chance.md`
- **scalar-shrinkage control out = T + α(A−T)** — Null hypothesis that every method lies on one shrinkage curve between the blind TSF (α=0) and the input (α=1).
  - → The curve is measured for α = 0…1: ROI-7 median-pixel σ 29.8 → 1012.2, mean dip retention −0.428 → 1.000, topology 0/4 until α=0.14, 4/4 only from α=0.50. Background median-pixel σ 5.5 (α=0) → 26.2 (α=0.05) → 50.3 (α=0.10). Any method must beat this curve to have added anything.
  - `/scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/lowband_hybrid/prototype3_decisive_analysis.json`
- **select_epoch_transfer.py returns epoch 0 by construction** ⚠️**VERIFIER-FLAGGED** — Audit of the automatic epoch selector used by the whole two-branch fleet.
  - → The selector is untrustworthy, but not because it 'returns epoch 0 by construction'. Of 20 recorded selections it returned ep0 nine times, and ep1/2/3/7 the other eleven; its floor binds in 12 of 20 runs. Two distinct failure paths: (a) floor cleared -> lowest-bg-sigma tiebreak, and bg sigma is lowest at the least-tra…
  - `/scratch/vsp7230/Voltage_Denoising/support_transformer/results/sf_run12_tb_fin_pen05bs4/epoch_selection.json (and every sibling); memory never-let-selector-pic…`
- **spatial context ceiling (roi_inpaint.py)** — Ridge regression fit on SILENT frames only (+-20 of any 3.5-sigma excursion withheld), predicting a cell's frame-t value from a 2-6 px neuropil annul…
  - → SPATIAL CONTEXT CARRIES ESSENTIALLY NOTHING ABOUT A SPIKE: annulus R^2 -0.001 with spike peak recovery +0.020; field R^2 -0.002 with +0.000; self_pm +0.016 / +0.249; all combined +0.017 / +0.251. CONTROL PROVING IT IS REAL: the same annulus predicts the RAW (non-high-passed) trace at R^2 0.32-0.48 — all its power is s…
  - `context-cannot-predict-spikes.md`
- **temporal interpolation ceiling (interp_ceiling.py)** — Predict every frame from its neighbours only — exactly what a temporal blind spot forces — using lin2, cubic4, boxcar8 and the LS-optimal wiener8, on…
  - → A MEASURED CEILING NO ARCHITECTURE CAN MOVE. Peak recovery 0.305-0.446, best spike SNR 1.26x, and 16/16 INVERTED (every predictor, every event) — a doublet is peak-valley-peak, so an interpolator at the valley sees two peaks. Blind TSF's 0/25 kept is a THEOREM about centre-blind prediction, not a training failure. The…
  - `context-cannot-predict-spikes.md`
- **The grain-vs-spike frontier / clean-gets-empty wall** — Synthesis across five independently-arrived-at architectures with different objectives.
  - → blind TimeSformer ROI-7 σ 21.9 dip -0.61; block3 matte 17x17x3 σ 20.5 dip -0.52; resid3 σ 22.4 dip -0.05; tgn2n_tcnn σ 22.8 dip 0.02; cross-arm Wiener σ 31.5 dip -0.35..-0.52; band-split σ 56.8 dip 0.860. NOTHING has ever reached σ ~22 while keeping the spikes. At 440 Hz a 2-frame spike is a 110 Hz feature; every oper…
  - `/scratch/vsp7230/Voltage_Denoising/key_results/METHODS_TRIED.md Slide 10; memory the-grain-vs-spike-frontier.md`
- **the lowpass wall (temporal Gaussian σ 0…20)** — Pure temporal low-pass baseline showing the noise-reduction vs spike-keep frontier any linear smoother must sit on.
  - → σ1 → noise_red 1.93×, spike_keep 45.0%; σ2 → 2.97×, 26.2%; σ3 → 3.97×, 18.3%; σ4 → 5.07×, 13.5%; σ6 → 8.23×, 8.3%; σ8 → 13.62×, 5.5%; σ12 → 39.73×, 2.4%; σ20 → 34365×, 0.7%. This is the wall the blind TimeSformer sits on (17.6× / 38.7%).
  - `/scratch/vsp7230/Voltage_Denoising/results/the_wall_lowpass_00050.txt`
- **the ROI population is at the noise floor** — Score the recon band against the 48 GT spikes over 19 ROIs (processed.pkl, matched slice, corr 0.845).
  - → THE MECHANISM BEHIND EVERY 'STATISTICAL TIE'. The MEDIAN GT SPIKE IS ONLY 3.8 SIGMA TALL (p25 3.0); only ROI 5 is comfortably clear (4.2-8.6 sigma); ROIs 9/12/14 NEVER FIRE AT ALL and 6 of 19 have zero spikes in the scored window. Detection precision/recall: 3.0 sigma -> 25%/94% (THREE OF FOUR 'SPIKES' ARE NOISE), 4.0…
  - `recon-method-comparison.md, flattening-is-the-l2-optimum.md`
- **TimeSformer position memorisation (branch equivariance probe)** — Roll the input s px, denoise, roll back; an equivariant operator gives an identical picture for every s. Probed r11_fl1/model_0 on run11 held-out 000…
  - → A 4 px shift — less than physiological drift — changes the TimeSformer branch by 63.3% relative RMS (8 px 80.9%, 16 px 90.0%) while the Laine spatial conv changes 1.3% / 2.2% / 2.9%. Patch-ALIGNED shifts (16, 32) are WORSE than unaligned (4, 8), so it is position memorisation, not patch-grid aliasing. Cause: dataset.p…
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/spatial_bias/r11_fl1_model_0_{bias,branch}.json; jobs/probe_spatial_bias.sbatch, jobs/probe_branch_e…`
- **visual-gap texture decomposition (why block3 looks grainy and blind looks clean)** — Decompose the 5.3× per-pixel σ ratio between block3 and blind into signal gain, noise-to-signal, and spatial texture correlation length.
  - → σ ratio block3/blind = 5.32×, of which signal gain accounts for 1.51× and genuine NSR for 3.52×. Texture: input frac temporal power >50 Hz 0.777, spatial corr length 2.3 px, frame-to-frame RMS 1759; blind 0.028, 120.0 px, RMS 46.4; block3 0.710, 16.9 px, RMS 225.3; restormer 0.713, 6.8 px, RMS 217.2. Gain-corrected vi…
  - `/scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/lowband_hybrid/final_decomposition.txt`
- **ViT branch position-memorisation probe** — Roll the input s px, denoise, roll back; an equivariant model gives an identical picture for every s. Interior only, 40 px margin.
  - → A 4 px SHIFT — less than physiological drift — CHANGES THE ViT BRANCH'S OUTPUT BY 63% RMS (8 px 0.809, 16 px 0.900); the Laine conv branch is equivariant to 1.3%. THE DISCRIMINATOR: patch-ALIGNED shifts (16, 32 px) are WORSE, not better, than unaligned (4, 8 px), which rules out patch-grid aliasing and leaves position…
  - `vit-memorises-cell-positions.md`
- **what actually preserves the spike: the spatial_blind architecture, not the loss** — Gradient accounting across the two-branch loss terms.
  - → roi_trace + roi_amp = 1.2% of the gradient and both are gated by a 1.54x-enriched map; the spike_w upweight is 6.8% of the recon term (~5.9% of total) over that same near-chance map. UNDER 1% of the gradient is reliably pointed at real spikes. Amplitude survives because center_mode spatial_blind passes same-frame cohe…
  - `key_results/POSITION_AND_MASK_AUDIT_20260819.md section 3`
- **why more training makes it worse (invented spatial texture)** — Three candidate mechanisms tested for the bg-sigma-rises-with-training effect: passed-through sensor noise, the temporal route, and invented spatial …
  - → THE MODEL INVENTS COHERENT FRAME-TO-FRAME TEXTURE OUT TO 16-24 px THAT RAW DOES NOT HAVE AT ALL, growing 5-16x over six epochs. Spatial ACF of the frame-to-frame fluctuation at lag 12: raw -0.004, ep0 +0.009, ep2 +0.031, ep5 +0.048. NOT passed-through noise (raw corr dead by 3 px, blind spot is 5; regression beta ~0.0…
  - `why-training-adds-invented-texture.md`
- **Why training adds invented texture (three-mechanism test)** — Full diagnostic of why bg σ rises with training in the two-branch family, run on run11 (job 15942083) with a TRAINING acq (00002, 53 events) alongsid…
  - → NOT overfitting — training acq 00002 degrades identically to held-out (σ 11.50 -> 19.00 vs 12.10 -> 19.21; lag12 0.011 -> 0.045 vs 0.009 -> 0.048). NOT passed-through sensor noise — raw spatial noise corr lag1 +0.427, lag2 +0.044, lag3 -0.002, dead by 3 px while the blind spot is radius 5; regression beta ~0.03. NOT t…
  - `/scratch/vsp7230/Voltage_Denoising/jobs/run11_why_training_hurts.sbatch; jobs/logs/vd_r11why.15942083.out; key_results/experiments/run11_pen/r11_l1_p15/denoise…`

### 🔨 built-not-judged (5)

- **loss-term decomposition (flicker vs control)** _(unclear)_ — Evaluate every objective term per checkpoint for r11_fl1 (flicker_w 1.0) and r11_sub15 (flicker_w 0), using the SAME weights on both so the columns a…
  - → Built 2026-08-19; job exists with the exact weight set (l1_frac 0.5, spike_w 4.0, roi_trace_w 2.0, roi_amp_w 1.0, roi_event_boost 12.0, spatial_pen L1 0.15, flicker_w 1.0, blur 17, dilate 8, 192 windows). No result recorded in the sources read.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/eval_loss_terms.sbatch`
- **raw-sample ROI oracle (weighted raw-sample regression)** — Fit offset + global anatomy scale + per-ROI profile amplitudes directly to the raw scattered samples for ROIs 0, 5, 7 — a ceiling test, not a deploya…
  - → Median sample count 7519 per frame, weighted fit RMS median 53.0, 11 events resolved. Downstream raw-guided variant: silent trigger total 0, active triggers 13, calibrated anchor coverage 12/14 (85.7%), event-complex coverage 8/8 (100%). Explicitly labelled 'ROI-aware ceiling test; not a deployable whole-field method'.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/raw_sample_oracle/run12_00017_raw_roi_oracle.json; .../run12_00017_raw_validated_report.json`
- **raw-sample ROI oracle audit (all 19 ROIs)** _(unclear)_ — Run the run12 raw-sample oracle independently on every one of the 19 ROIs, to establish what the raw scattered samples themselves say about each ROI'…
  - → Job exists and runs per-acquisition; feeds the raw_sample_oracle experiment directory that also holds the guard-band split corpora. No headline number recorded in the sources read.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/raw_roi_all19_audit.sbatch`
- **ROI inpainting from annulus / field / self features** — Ridge regression predicting the ROI trace from its neighbourhood, fit on silent frames only, evaluated on held-out silent frames and on confirmed eve…
  - → Built and scored for all 19 ROIs (per-ROI σ 95.3–156.8, 3684–4302 silent frames, 2–23 peaks each). Used to establish the spatial-context prediction ceiling.
  - `/scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/roi_inpaint.json`
- **spatial-bias / branch-equivariance probes** _(unclear)_ — Two GPU probes on the flicker winner (r11_fl1 model_0, model_s1000) and its control (r11_sub15 model_0): probe_spatial_bias.py measures position depe…
  - → Built 2026-08-19 in response to the position/mask audit; the audit records that a 4 px shift already changes the ViT branch's output by 63%. No probe result recorded in the sources read.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/probe_spatial_bias.sbatch, jobs/probe_branch_equiv.sbatch; key_results/POSITION_AND_MASK_AUDIT_20260819.md`

### ⚠️ confounded-inconclusive (2)

- **mask-free line REOPENED (four-variable confound)** _(asserted)_ — Post-hoc audit of why all three mask-free runs flattened.
  - → All three changed FOUR things at once vs the shipped recipe: l1_frac 0.5 -> 0.85, spatial_pen L1 0.15 -> L2 0.5, flicker_w ABSENT (the biggest known lever), and (strict/scratch) event_fraction 0.50 -> 0, i.e. event-balanced sampling removed entirely so the model almost never saw a spike frame. What is closed is those …
  - `memory file maskfree-run12-flattens-spikes.md; /scratch/vsp7230/Voltage_Denoising/jobs/run12_maskfree_{strict,pseudoevent,scratch}.sbatch`
- **spike shape statistics (run12 vs old FOV) — an unreconciled conflict** — Measure event FWHM and inter-spike intervals directly rather than assuming.
  - → TWO CONFLICTING MEASUREMENTS ON RECORD, both cited in later reasoning. (a) 2026-07-24 on run12: median FWHM ~4 frames (~9 ms), 0% of events are 1-frame, 81% span >=3, and old-FOV GT has median ISI 657 ms with 0% tight doublets — used to argue the temporal blind spot is NOT the killer. (b) The standing project framing:…
  - `run12-roi7-explorer.md, project-arc-and-priorities.md, motion-audit-2026-07-26.md`

### 🆕 untried-proposed (4)

- **C3 the low band's slow background wander** — What the mask does and does not remove.
  - → Masking drops frame-to-frame grain ~60x (bg 129 -> 2.4) but the 400 ms high-passed background sigma only goes 120.9 -> 45.2, matching blind. The mask removes grain, not the slow wander, and the low band is still blind's. Whether the residual wander is worth attacking has never been assessed.
  - `key_results/OPEN_DIRECTIONS.md section C3`
- **ROIs 9/10/11 read reflect-padded fabricated data (open risk)** — Mask-to-border distances vs the applied alignment shifts.
  - → Distances are 4 / 1 / 3 px against shifts up to 11.08 px, so reflect-padding fills the outer band with mirrored content and these ROIs read fabricated pixels - and they are among the silent cells the false-positive rate is calibrated on. The previous QC scored [8:-8, 8:-8], cropping exactly past the damaged band. Prop…
  - `archive_superseded/SPIKE_PRESERVATION_FINDINGS.md section 7; provenance-only`
- **Self-supervised review triage (Zhang et al., CVIU 2026)** _(asserted)_ — A 2026 comprehensive review of self-supervised image denoising (DOI 10.1016/j.cviu.2026.104786, PDF on disk at figs/roi7_explorer/1-s2.0-S10773142260…
  - → TRIAGE COMPLETE, NOTHING IMPLEMENTED FROM IT. Executive decision: do not make whole-frame leave-one-out prediction the final estimator; retain the centre frame through a same-frame measurement path and remove identity leakage at the pixel/raw-sample level. Per-method verdicts worth not re-deriving: Noise2Noise = alrea…
  - `/scratch/vsp7230/Voltage_Denoising/key_results/SELF_SUPERVISED_REVIEW_METHOD_TRIAGE_20260807.md; figs/roi7_explorer/1-s2.0-S1077314226001530-main.pdf`
- **transimpedance-amplifier bandwidth measurement (G(dX) vs G(dY) on raw)** _(asserted)_ — Compute the noise autocorrelation separately along the fast (x) and slow (y) raw axes and fit a Gaussian to the first ~4 points, following Machan et …
  - → NOT DONE — flagged as 'do this first, it is an afternoon'. If G(dY) drops abruptly at 1 px while G(dX) has a wide shoulder, the +0.931 is a DETERMINISTIC LINEAR BLUR from the amplifier, not AR noise — in principle invertible, partly fixable at acquisition, and it would restore the pixel-independence assumption that SU…
  - `anisotropic-blind-spot-never-tried.md`

### ⛔ closed-negative (36)

- **'more training makes it worse' — the U and its mechanism** — Investigation of why background σ rises with training epochs in the two-branch family.
  - → Training is a U, not monotonic: lg_pen05 improves bg σ 14.17 → 11.42 → 9.73 (ep0→2) then turns back up (11.71 / 11.44 / 10.94); lg_bs7 floors at ep2–4 (19.7) with ep7 at 22.8. Winning epochs are 2–5 of 10. Mechanism (job 15942083): NOT overfitting — a TRAINING acq degrades identically to held-out (σ 11.5→19.0 vs 12.1→…
  - `memory file why-training-adds-invented-texture.md; /scratch/vsp7230/Voltage_Denoising/key_results/TWOBRANCH_CONFIG_LEDGER.md point 5`
- **blind-model centre-blind timing diagnosis** — Check whether peaks visible in the blind TimeSformer output land on the calibrated event frames.
  - → THEY DO NOT. The deployed v3 blind model predicts t from t±1..±4 and never observes t; near 6.61 s the leave-centre context makes the output alternate, producing visually plausible peaks AFTER the real anchors. 'A peak in the blind output is not spike recovery unless it remains on the calibrated frame.' Related: blind…
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/motion_diagnosis/run12_00017_roi7_center_blind_diagnosis.json`
- **blind-model effective kernel = flat 8-tap boxcar** ⚠️**VERIFIER-FLAGGED** — Direct fit of the blind TimeSformer's effective temporal operator.
  - → THREE different values for the first zero are in circulation and this entry picks the one the memory later corrected: METHODS_TRIED Slide 5 says 55.5 Hz, memory/blind-model-is-a-boxcar.md says 440/9 = 49 Hz, and its 2026-07-26 sharpening says 52.5 Hz. Separately the '110 Hz doublet' framing was explicitly SUPERSEDED: …
  - `key_results/METHODS_TRIED.md Slide 5; figs/roi7_explorer/blind_kernel_transfer.png; memory blind-model-is-a-boxcar`
- **blind-model fitted transfer function (it is a boxcar)** — Ridge FIR fit of the blind TimeSformer's input→output transfer over radius 8.
  - → Blind TSF: H(0) = 0.226, H(nyquist) = 0.00046, fit r² 0.182; on the spike-free segment the fitted 15-tap h sums to 0.702 with peak 0.0656, rms width 3.96, f_-3dB 14.3 Hz, f_-10dB 24.2 Hz, gain at 55 Hz −21.8 dB. Summarised as a flat 8-tap boxcar of gain 0.497 with a null at 49 Hz — which explains keep≈50%, doublet mer…
  - `/scratch/vsp7230/Voltage_Denoising/figs/doublet_diag/tf_report.json; memory file blind-model-is-a-boxcar.md`
- **block3 matte noise-and-witness controls (cross_k1…k8, biased_k1/k4)** — Controls separating true cross-arm signal from single-arm bias in the matte weight, at k gains 1/2/4/8 and windows 9×9×1 and 33×33×5.
  - → On acq 00005 quiet noise: cross_k1 σ_bg 14.96 / σ_roi7 45.8 / w_mean_bg 0.0986; cross_k8 σ_bg 60.98 / σ_roi7 114.79 / w_mean 0.378. The BIASED (single-arm) variants show w_mean on silent ROI pixels 0.349 vs 0.177 on background at k1 — i.e. the single-arm estimator manufactures weight inside cells where there is no eve…
  - `/scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/block3_matte/ctl2_noise_and_witness.json`
- **C1 the mask halo / compositing seam** — A ~60x grain gradient over ~14 px at the mask boundary.
  - → NOT fixable inside the compositing framework: any w*A + (1-w)*B composite of two movies with different noise floors shows the boundary somewhere, and feathering converts a step into a ramp but cannot remove it because the eye segments on TEXTURE, not edges. One model must produce a spatially uniform noise floor - this…
  - `key_results/OPEN_DIRECTIONS.md section C1`
- **cell-scale pooling ceiling (~8.4x) and the noise-is-not-shot-noise finding** — Measure how much noise reduction is available from pooling the photons that land in one cell.
  - → Pooling the ~475 raw photon samples in one cell reduces fast noise only ~7x, not the sqrt(475)=22x of independent noise; the reconstruction imprints noise that is spatially coherent at cell scale and cell-private (cross-cell correlation 0.03, so it cannot be regressed out as a common mode). Measured ceiling ~8.4x, and…
  - `key_results/METHODS_TRIED.md Slides 2 and 10; key_results/OPEN_DIRECTIONS.md C2`
- **CellMincer + DeepVIDv2 source trees are DELETED** — Both repositories were cloned to /scratch/vsp7230/{CellMincer,DeepVIDv2} and both directories are gone (presumably in one of the disk reclaims). The …
  - → VERIFIED 2026-08-20: `ls /scratch/vsp7230/CellMincer` and `/scratch/vsp7230/DeepVIDv2` both return 'No such file or directory'; a filesystem search to depth 5 finds no copy and there is no /archive/vsp7230. The env still carries __editable__.cellmincer-0.1.0.pth and the console script bin/cellmincer, but `python -c 'i…
  - `shell: ls -d /scratch/vsp7230/{CellMincer,DeepVIDv2}; /scratch/vsp7230/miniconda3/envs/torch121/lib/python3.11/site-packages/__editable___cellmincer_0_1_0_find…`
- **centre-excluding interpolation ceiling (lin2 / cubic4 / boxcar8 / wiener8)** — Four centre-excluding temporal predictors evaluated on peak recovery and noise reduction over the raw reconstruction.
  - → lin2 peak recovery median 0.217 (IQR 0.157–0.325), noise_red 1.414×, spike SNR gain 0.307; cubic4 0.282 (0.189–0.375), noise_red 1.029×, gain 0.290; boxcar8 0.120 (0.050–0.275), noise_red ~1.06×. None recovers more than ~28% of a peak while reducing noise less than 1.5×.
  - `/scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/interp_ceiling.json`
- **context-cannot-predict-spikes ceiling** — Direct measurement of how much of a spike any centre-excluding predictor can recover from context.
  - → Spatial context predicts 0–2% of a spike; temporal neighbours 25–45%. Every centre-blind predictor inverts the doublet 16/16. Noise is temporally white. The blind TSF already sits AT the linear optimum ⇒ 'the headroom is temporal' is REFUTED. Read before ANY blind-spot / masked-prediction denoiser.
  - `memory file context-cannot-predict-spikes.md; /scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/interp_ceiling.json`
- **context-cannot-predict-spikes ceiling measurement** — How much of a spike can any centre-blind predictor recover from context?
  - → Spatial context predicts 0-2% of a spike, temporal neighbours 25-45%, and every centre-blind predictor inverts the doublet 16/16. The blind TimeSformer already sits AT the linear optimum (fitted flat 8-tap gain 0.497 vs LS-optimal hole-boxcar 0.612), so 'the headroom is temporal' is REFUTED. Read before ANY blind-spot…
  - `memory context-cannot-predict-spikes; key_results/OPEN_DIRECTIONS.md section A`
- **doublet inversion by centre-excluding predictors** — Check whether centre-excluding interpolators preserve the peak-dip-peak topology of the four reference doublets.
  - → 16/16 INVERTED. e.g. 00005 1286/1288 true dip +1193.2 → boxcar8 −269.6, wiener8 −208.5; 00017 1651/1655 true dip +492.4 → boxcar8 −70.2, wiener8 −173.6; 00017 2909/2911 true dip +819.4. lin2 and cubic4 inverted at every event too.
  - `/scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/fig_doublet_inversion.json`
- **E1 frame-rate invariance closure** — Would a higher acquisition frame rate help? Full 4400-frame, two-acquisition run with 500 phase-randomised surrogates, 300 injection trials and 200 s…
  - → MEASURED NO. At 440 Hz the sampling boxcar accounts for 4.9% of observed event variance; doubling to 880 Hz predicts only 1.8% narrower FWHM and 1.9% better separation/FWHM while photon-limited noise rises 41%. The narrow-event mixture MLE is 0% (95% upper bound 21% of detected events). Supporting facts: spike FWHM is…
  - `/scratch/vsp7230/Voltage_Denoising/jobs/framerate_e1_invariance.sbatch; figs/framerate_e1/e1_invariance.json`
- **E1 higher acquisition frame rate (880 Hz)** — Would acquiring faster help resolve the doublets?
  - → MEASURED NO, both predeclared tests upheld. Photons are conserved (decimation ladder tracked the 1/sqrt(d) law to three decimals: 0.703 vs 0.707, 0.516 vs 0.500, 0.405 vs 0.408); the separation/FWHM ratio is invariant to frame rate; spike amplitude SNR peaks at 73-110 Hz, 4-6x slower than we run. At 440 Hz the samplin…
  - `key_results/OPEN_DIRECTIONS.md section E; figs/framerate_e1/e1_invariance.json`
- **E: would a HIGHER acquisition frame rate help?** — Decimation ladder plus surrogate/injection analysis to test whether faster acquisition would resolve spikes better.
  - → MEASURED NO. σ tracks the photon-limited 1/√d law to three decimals (d=2: 0.7026 measured vs 0.7071 predicted; also 0.516 vs 0.500, 0.405 vs 0.408). Spike FWHM is 3.5 frames (8 ms) at 440 Hz; 0% of events are one frame, 81% span ≥3 frames — separation/FWHM is invariant to frame rate. Spike amplitude SNR peaks at 73–11…
  - `/scratch/vsp7230/Voltage_Denoising/figs/framerate_e1/e1_invariance.json; /scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/frame_rate_ladder.json`
- **FINAL_MODEL zero-shot transfer to old FOV** — Same cross-FOV test against the old-FOV EOD-clean recon (data_oldfov_eodclean/recon_00001_adaptive_sharp.tif), scored with score_reference_free.py.
  - → bg σ 72.426 -> 1.743 and in-cell σ 80.606 -> 0.853 with amp 0.0044. The model annihilates the movie entirely on an unseen FOV. Consistent with the position-memorisation finding: self.query is a learned per-absolute-position parameter and n_sp differs per FOV.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/cross_fov_oldfov/oldfov_00001_scores.json; jobs/crossfov_oldfov_final.sbatch; jobs/logs/vd_xfov.1606…`
- **FINAL_MODEL zero-shot transfer to run11** — Run the run12-trained FINAL_MODEL (sf_run12_lg_pen05 ep2) on run11 unchanged. run11 is 180x499 vs the checkpoint's fixed 192x480 positional embedding…
  - → IT FLATTENS THE CELLS. bg σ 18.4 — which would rank second-best on the page — but in-cell σ collapses to 21.5 (BELOW its own background) and amplitude falls to 0.204: four fifths of every spike removed. A σ-only gate would have promoted it. Clean demonstration that every σ gate needs an amplitude gate.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/run11_pen/scores_00017.json (row run12_FINAL_transfer); key_results/TWOBRANCH_CONFIG_LEDGER.md run11…`
- **five FOVs, five structurally incompatible checkpoints** — Consequence of the learned per-position query: n_sp differs per dataset geometry.
  - → old FOV 150×382 → padded 160×384 → 10×24 patches → n_sp 240, 19 ROIs; run11 180×499 → 192×512 → 12×32 → n_sp 384, 42 ROIs; run12/run14 180×468 → 192×480 → 12×30 → n_sp 360, 19/18 ROIs; run16 180×648 → 192×656 → 12×41 → n_sp 492, 38 ROIs. A run11 checkpoint CANNOT EVEN BE LOADED on run12/run16/old-FOV. infer_tiled.py e…
  - `/scratch/vsp7230/Voltage_Denoising/key_results/POSITION_AND_MASK_AUDIT_20260819.md section 1`
- **horizontal banding attribution** — Test of whether the horizontal lines in the movies come from the denoiser or the reconstruction.
  - → band/pixel σ ratio 0.049 on raw vs 0.040 on FINAL_MODEL — essentially unchanged, so no denoiser tuning removes it; it must be destriped at reconstruction. The separate flicker near ROIs IS the denoiser's: in-cell σ 138.4 raw → 113.4 bs4 → 90.9 FINAL.
  - `memory file banding-is-recon-not-denoiser.md`
- **loss-term budget decomposition** — Evaluate every weighted loss term on 192 held-out windows per checkpoint to see where the gradient actually goes.
  - → THE ROI TERMS ARE ~1.2% OF THE GRADIENT. r11_fl1 at model_0: recon 0.9560, roi_trace 0.0096, roi_amp 0.0051, spatial_pen 0.0039, flicker 0.1329, total 1.1074. r11_sub15 (no flicker) at model_0: recon 0.9480, roi_trace 0.0064, roi_amp 0.0036, spatial_pen 0.0074, flicker 0.3267 (measured, unweighted in that run), total …
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/run11_fruitful/loss_terms/r11_fl1_terms.json; .../r11_sub15_terms.json; /scratch/vsp7230/Voltage_Den…`
- **mask seam / halo at the composite boundary** — Measurement of the grain gradient across the ROI mask boundary in the masked band-split.
  - → halo_ratio 73.67 for champion_masked_d6 vs 1.56 for the input and 2.67 for blind; a ~60× grain step over ~14 px. Concluded not fixable by any w·A+(1−w)·B compositing or better feathering — the eye segments on texture, not edges.
  - `/scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/posthoc_posterior/verdict_00017.json; /scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/mask_seam/sea…`
- **mask-free full-frame event detector validation** — Score maskfree_event._fullframe_event_flags against the 5-sigma ROI detector it replaced, on five run11 acqs.
  - → A COIN FLIP. AUC 0.549 / 0.561 / 0.554 / 0.528 / 0.482, and precision is BELOW chance on the two quietest acqs (0.78x and 0.47x). With --event_fraction 0.50, HALF OF EVERY TRAINING BATCH came from this. Standing rule: score any detector against the 5-sigma ROI detector before trusting it, and fix the median->sigma con…
  - `event-detectors-are-near-chance.md, maskfree-run12-flattens-spikes.md`
- **missed-cell screen (split-half footprint reproducibility)** — Close or fail honestly on the load-bearing caveat of the masked band split: a cell missing from the 19-ROI stack gets blind treatment, which INVERTS …
  - → Three event-triggered screens had already failed because at 4 sigma ROI 7 fires only 3 times in 4400 frames -- there are never enough events to build a footprint. The caveat was largely closed anatomically instead. Spike census on 00017 (calibrated 5-sigma + footprint-coherence + surrogate-calibrated FP): six cells fi…
  - `/scratch/vsp7230/Voltage_Denoising/jobs/screen_missed_cells.sbatch; key_results/OPEN_DIRECTIONS.md section D0`
- **missed-cell screen (unlabelled-cell detection)** — Screen the whole field for cell-shaped patches with event-like temporal statistics, to test whether the ROI stack misses cells.
  - → DOES NOT SEPARATE. validity_gate: n_pos 3, n_neg 42, positive median score 0.0851, NEGATIVE median 0.4615, negative p95 0.7297, separates = FALSE — random background patches score HIGHER than known ROIs. 252 candidates found, all uninterpretable. The missed-cell caveat was instead closed anatomically.
  - `/scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/missed_cell_screen_00017.json`
- **MSE-shrinkage mechanism (the skip connection, not rarity)** — Why every clean model kills spikes and every spike-preserving model is noisy.
  - → Per pixel, the same-frame temporal contrast in one guard arm is ~1% signal shared with the other arm and ~99% arm-specific noise; 17x17 pooling raises it to 3.6%, whole-ROI to 7.0%. Any MSE/L1 estimator must therefore shrink by that ratio (measured correction gain 0.098 against an MSE optimum of 0.080), while an ident…
  - `archive_superseded/SPIKE_PRESERVATION_FINDINGS.md sections 0-1; provenance-only`
- **noise spatial correlation (the N2N cap)** — Adjacent-pixel noise correlation on the raw fast axis and on the reconstruction.
  - → Raw fast axis ρ = 0.324 (or 0.391 at lag 1 in the split probe), slow axis 9.6e-5; reconstruction fast axis 0.258, slow axis 0.221. Adjacent-pixel noise correlation +0.463 (recon) / +0.931 (raw fast axis) caps any pixel-pair-based noise reduction at 2.16×. Fix = a ≥3 px dilated sampler. READ BEFORE ANY Neighbor2Neighbo…
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/poisson_nlpca/refutation_numbers.json; memory file n2n-spatial-correlation-fatal.md`
- **Poisson likelihood on post-splat pixels (model-level refutation)** — Audit of whether the Poisson count model can apply to the reconstructed movie at all.
  - → Impossibility theorem: using the PTC's own (alpha,c) makes 17.4-26.9% of samples negative photon counts where the log-likelihood is -inf; choosing c at the data minimum contradicts the measured PTC slope by 8.3-11.9x (counts 8-12x under-dispersed). Separately the noise is correlated (+0.386 fast axis raw, +0.379/+0.55…
  - `key_results/POISSON_NLPCA_CLOSURE.md sections 3-4; refutation_numbers.json; rectification_check_00017.json`
- **position memorisation in the TimeSformer branch (translation-equivariance probe)** — Roll the input by s px, denoise, roll back; an equivariant denoiser returns the same picture. Measured on r11_fl1/model_0, interior only, 40 px margi…
  - → THE TRANSFORMER MEMORISED THE LAYOUT. A 4 px shift changes the TimeSformer branch's output by 63.3% (full output 56.9%); 8 px 80.9% / 73.1%; 16 px 90.0% / 79.6%; (8,8) 90.0% / 80.4%. The Laine conv branch is equivariant to 1.3–5.5%, as it must be. Patch-aligned shifts (16, 32 px) are WORSE than unaligned (4, 8 px), wh…
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/spatial_bias/r11_fl1_model_0_bias.json; .../r11_fl1_model_0_branch.json; .../r11_sub15_model_0_bias.…`
- **Post-SUPPORT literature sweep - there is no wave** _(asserted)_ — 2026-08-19 survey of ~380 records across OpenAlex (74 works citing SUPPORT), Semantic Scholar, Europe PMC, arXiv and the forward citations of CellMin…
  - → NO NEW EXTERNAL METHOD FOUND. Of the records read in depth only 4-5 are self-supervised voltage denoisers - SUPPORT, CellMincer, DeepVID v2, FAST - all four of which are already on this list as run-and-scored. (The stronger form of that claim, that these are the ONLY four in the whole citation set, is the agent's asse…
  - `memory no-post-support-sota-wave.md`
- **preserved-event predictor analysis** — Which events survive the blind denoiser, and why — features of 14 detected events at k=4.5.
  - → Survival is set by per-ROI TRANSFER GAIN (Spearman ρ +0.80, AUC 0.88), not by event amplitude (refuted) or isolation (negative). Example rows: ROI0 t1290 amp_in 906.2, blind_tsf_kept 40.1%, spatial_blind kept 102.6%; ROI5 t44 amp_in 844.8, fwhm 1.50 frames. Blind FWHM inflates to 12.66 frames vs input 4.50.
  - `/scratch/vsp7230/Voltage_Denoising/figs/doublet_diag/preserved_event_features.json; memory file preserved-event-roi-gain.md`
- **run the champion high band on its OWN arms** — block3_v2ep44 was trained same-frame-N2N on the block3p8 arms (37.5% of photons each, adaptive bandwidth 0.964 px) and is shipped applied to the FULL…
  - → REFUTED -- running the checkpoint on its own arms scores FP 19.31 per silent cell, far worse than the shipped f(full) at 10.62. The train/apply distribution mismatch is not the problem it looked like. 00017 is the honest column (00005 is in the block3 corpus).
  - `/scratch/vsp7230/Voltage_Denoising/jobs/arm_inference_test.sbatch; memory b1-is-the-champion`
- **sample_split_n2n arm inference (arm_A / arm_B / arm_avg)** — Run the champion's high-band checkpoint on its own training arms rather than the full recon, and average: (f(A)+f(B))/2.
  - → REFUTED. arm_A: amp 0.726, 4/4, bg σ 166.89/165.39, FP 30.23. arm_B: amp 0.774, 3/4, FP 30.15. arm_avg: amp 0.750, 3/4, bg σ 139.05/138.53, FP 19.31 vs the shipped 10.62 on the full recon. PHOTON COUNT DOMINATES DISTRIBUTION MATCH — each arm holds 37.5% of the photons and the model is off-distribution at test time.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/sample_split_n2n/arm_inference/arm_{A,B,avg}/fp_gate_scores.json; jobs/arm_inference_test.sbatch`
- **spatial low-pass ceiling / noise correlation area** — Direct measurement of how much noise pure spatial averaging can remove on the reconstruction, per kernel.
  - → Effective noise correlation area A_corr ≈ 5.54 px² (00017) / 5.46 px² (00005); white noise would be 1.00. box3 1.54×, box9 3.77×, box15 6.17×, box29 12.84×, roi7_mask_mean (411 px) 8.03×. To reach σ 30 needs 5958 px = 77×77 px = 14.5 cell footprints. Blind TSF's flat 8-tap boxcar (gain 0.497) gives noise ×0.176 = 173;…
  - `/scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/lowband_hybrid/final_decomposition.txt`
- **The '<6 ms spikes get WORSE than raw' published claim** _(unclear)_ — FAST's paper (Nat Commun 2025, DOI 10.1038/s41467-025-64681-8) reports that below 6 ms spike width, five other self-supervised denoisers (SUPPORT, De…
  - → THE CLAIM IS QUALITATIVE ONLY - DO NOT CITE A NUMBER. Corrected 2026-08-19: FAST has no Source Data file and the 2/4/6 ms violin values appear nowhere in the paper. Two further corrections to how FAST is cited: its 2P VOLTAGE validation is ENTIRELY SIMULATED (NAOMi + i.i.d. per-pixel Poisson-Gaussian) and its real vol…
  - `memory no-post-support-sota-wave.md (correction section); memory fast-method-audit.md`
- **ViT branch position memorisation (shift-equivariance probe)** — Roll the input by s px, denoise, roll back; an equivariant denoiser returns the same picture for every s.
  - → A 4-pixel shift changes the ViT branch's output by 63% (relRMS 0.633; 8 px 0.809, 16 px 0.900, (8,8) 0.900), while the Laine convolutional branch is equivariant to 1.3-5.5%. Degradation tracks shift MAGNITUDE not patch alignment, which rules out patch-grid aliasing and leaves position memorisation via the learned per-…
  - `key_results/POSITION_AND_MASK_AUDIT_20260819.md; probe_spatial_bias.py, probe_branch_equivariance.py; jobs 16060702/16060799`
- **why training raises bg sigma (run11 mechanism probe)** — Two measurements: (1) per-epoch temporal transfer on the SAME ruler as the run12 peek jsons, with probe centres taken from run11's OWN detected event…
  - → Not overfitting: a TRAINING acq degrades identically to held-out (sigma 11.5->19.0 vs 12.1->19.2). Not passed-through sensor noise (raw spatial correlation dies by 3 px, blind spot is 5). Not the temporal route (kernel smooths MORE with training: centre tap 0.203->0.159, H220/H0 +0.048->-0.103, i.e. it starts INVERTIN…
  - `/scratch/vsp7230/Voltage_Denoising/jobs/run11_why_training_hurts.sbatch (job 15942083); memory why-training-adds-invented-texture`

## Visualisation / deliverables  (18)

### ✅ live-or-won (11)

- **ALL19 crop explorer HTML** — Self-contained interactive page, one row per method, crop movie left and waveform right, for all 19 ROIs.
  - → figs/roi7_explorer/run12_{00017,00005}_ALL19_CROPS.html. Waveform-only pages are NOT the format. The unsuffixed file is a ROLLING page rewritten by every promotion (currently carrying lg_pen05_h2) — use the _<method>.html snapshots (~145 MB each) for anything durable.
  - `/scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/; /scratch/vsp7230/Voltage_Denoising/key_results/TWOBRANCH_CONFIG_LEDGER.md deliverables table`
- **ALL19 crop+waveform explorer (THE deliverable format)** — The self-contained HTML the user actually judges: one row per method, crop movie left, interactive drag-zoom waveform right, a crop for ALL 19 ROIs (…
  - → This is the standing deliverable format. Two hard constraints recorded: the viewer is Jupyter, whose opaque origin makes any sibling media/*.mp4 fetch 302 to /login (so everything must be inlined), and build_all19_crop_explorer.py writes a FIXED UNLOCKED scratch dir, so two concurrent builds delete each other's crop m…
  - `/scratch/vsp7230/Voltage_Denoising/jobs/build_all19_crops.sbatch, build_combined_all19.sbatch, build_all19_crops_tb_v3.sbatch, all19_twobranch_pages.sbatch, bu…`
- **ALL19 crop+waveform HTML explorer** — Self-contained page, one row per method, crop movie left and waveform right, for all 19 ROIs, with reference-event bins and a frame-jump box.
  - → The standing per-method deliverable format: figs/roi7_explorer/run12_{00017,00005}_ALL19_CROPS.html plus frozen _<method>.html snapshots (~145 MB each). Landmine: the unsuffixed page is a ROLLING page rewritten by every promotion. Waveform-only pages are NOT the format.
  - `memory viewable-deliverable-roi-waveforms; key_results/TWOBRANCH_CONFIG_LEDGER.md deliverables table`
- **ALL19_CROPS explorer HTML** — One row per method: crop movie left, waveform right, shared time axis, all 19 ROIs, play/scrub/frame-jump, neuropil-subtraction toggle; ONE contrast …
  - → THE ESTABLISHED PER-ROI DELIVERABLE. Numerically verified without a browser (verify_all19_explorer.py PASSES: 19/19 crops per method, every crop decodes to 4400 frames, ROI-7 crop-vs-movie corr 0.989-0.9899). ~126 MB per acquisition at crf 20. Waveform-only pages are a DOWNGRADE, never the deliverable.
  - `viewable-deliverable-roi-waveforms.md, promotion-gate-rule.md`
- **Jupyter viewer constraint (subresources blocked, JS allowed)** — How the user actually views deliverables, and what breaks.
  - → CORRECTED 2026-08-17: the old 'JavaScript is blocked' claim was FALSE. CSP is sandbox allow-scripts (verified in jupyter_server/files/handlers.py:39) — JS runs. What breaks is the OPAQUE ORIGIN: no auth cookie, so every media/*.mp4 302s to /login and players go black. Inline base64 everything; use JS freely (it also d…
  - `memory viewer-is-jupyter-no-javascript · memory file viewer-is-jupyter-no-javascript.md`
- **kriging GUI (PyQt6 desktop tuner)** — Interactive recon parameter tuner on branch kriging-desktop-app: live splat/RBF/OK/IDW/adaptive panels, sliders, preprocessing tab, spikes-and-SNR ta…
  - → SHIPPED AND DEBUGGED THROUGH SEVERAL WRONG DIAGNOSES. The real cause of 'blocky' was the DEFAULT KERNEL: thin_plate_spline is scale-free and interpolates exactly through every sample (single-cloud lapStd 13.0/47.7) vs gaussian eps1.78 (4.3/15.8) — a one-line fix, after a whole arc of per-frame-averaging and post-blur …
  - `kriging-gui.md, gui-halfpixel-grid-finding.md, recon-reference-deliverable.md`
- **ROI-panel mp4 renders (19 ROIs + detections)** — roi_panel_scaled.py / the lab make_roi_panel_gif.py recipe rendered as mp4 for each landed method on held-out data: the champion, the d3 variant, the…
  - → Standing rule enforced: every analysis ships a figure or movie, and every post-denoising analysis gets a 19-ROI waveform mp4. Two operational facts recorded: EVERY row must be rendered from a SESSION-ALIGNED source (mixing aligned and unaligned made an earlier comparison look like 'a filter was applied to some areas' …
  - `/scratch/vsp7230/Voltage_Denoising/jobs/paint_panels.sbatch, render_champion_panels.sbatch, render_masked_d3_panel.sbatch, render_gain_panels.sbatch, render_cl…`
- **the dashboard (build_dashboard.py --selfcontained)** — The user's OWN sketched layout: raw FOV | denoised FOV with a method dropdown, then raw crop | denoised crop for a selected ROI, then waveforms with …
  - → THE FORMAT. Must ship the SINGLEFILE (every mp4 inlined as base64) — not the folder, whose media/*.mp4 subresources 302 to the login page under Jupyter's opaque origin. A JS page also dodges the ~75 WebMediaPlayer cap by assigning video.src on demand. The default row set he asks for: raw, blind TimeSformer, gain_s1_g0…
  - `the-dashboard-is-the-format.md, viewer-is-jupyter-no-javascript.md`
- **the dashboard (raw FOV | denoised FOV + method dropdown, crops, waveform lane)** — The user's own sketched layout, built by figs/dashboard/build_dashboard.py --selfcontained.
  - → THIS is the format. A scrolling per-ROI page is not a substitute - that swap got 'absolute dogshit' on 2026-08-17. Ship the SINGLEFILE build. Built pages include run12_00017_allconfigs (20 configs + raw), run12_00017_final (raw / bs4 ep0 / FINAL), run11_00017_r11cmp_SINGLEFILE (12 of 42 ROIs), and run12_00017_MASKFREE…
  - `memory the-dashboard-is-the-format; memory maskfree-run12-flattens-spikes`
- **The dashboard deliverable format** — The mandated shape of every deliverable, from the user's own sketch: raw FOV | denoised FOV with a method dropdown, then raw crop | denoised crop for…
  - → A scrolling per-ROI page is NOT a substitute — swapping to one got the verdict 'absolute dogshit' (2026-08-17). Viewer constraint: the user views in Jupyter, whose CSP is sandbox allow-scripts, so JavaScript RUNS (the old 'JS is blocked' claim was false) but the opaque origin means every media/*.mp4 subresource 302s t…
  - `memory the-dashboard-is-the-format.md, viewer-is-jupyter-no-javascript.md; /scratch/vsp7230/Voltage_Denoising/figs/dashboard/build_dashboard.py`
- **the dashboard format (raw FOV | denoised FOV + dropdown, crops, waveform lane b…** ⚠️**VERIFIER-FLAGGED** — The user's own sketched layout, built by figs/dashboard/build_dashboard.py --selfcontained.
  - → figs/dashboard/ contains run11_00017_r11cmp, run12_00005_dashboard, run12_00017_COMPARE, run12_00017_dashboard, run12_00017_final, run12_00017_morning, run12_00017_verdict — there is NO run12_00017_allconfigs (or run12_00005_allconfigs) anywhere under figs/dashboard, and no file matching *allconfigs* except a peek/all…
  - `memory file the-dashboard-is-the-format.md; /scratch/vsp7230/Voltage_Denoising/figs/dashboard/build_dashboard.py`

### 🔨 built-not-judged (5)

- **bs4 training-axis page (ep0 / ep1 / ep3 / ep6 / ep9)** — One 11-row ALL19 page carrying the WHOLE bs4 training axis in adjacent rows, so 'are we undertrained?' becomes a thing you look at rather than argue …
  - → Built. Necessary because promote_method rebuilds the single canonical page with exactly one new method, so N separate promotions do not accumulate -- comparing several methods against EACH OTHER requires one build that names them all.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/build_all19_bs4_epoch_axis.sbatch`
- **Dashboards awaiting a visual verdict** — Built pages that have measurements but no eye on them yet.
  - → (a) figs/dashboard/run11_00017_r11cmp_SINGLEFILE.html — run11 comparison, 12 of 42 ROIs chosen as every ROI with a 5σ event plus every ROI with >=2 events at 4σ (--rois 25,10,3,23,2,13,20,1,22,31,40,26), because 42 ROIs x 5 methods is ~500 MB of base64. (b) the mask-free dashboard built 2026-08-19 01:25. (c) NO dashbo…
  - `/scratch/vsp7230/Voltage_Denoising/figs/dashboard/; jobs/logs/dashboard_maskfree_00017.log, run11_dashboard_build.log; key_results/FINAL_MODEL/README.md`
- **failed-method visual archive (18 two-acquisition rows)** — Standardised MP4 + ALL19 HTML for every earlier failure so a negative result stays viewable.
  - → Job 15450967 built rows for blind TimeSformer, A1 posterior, Block3 v1, R2R alpha 1/0.5/0.25, learned fusion and contrast weights 0.5/2/8, temporal guard N2N CNN and ViT, learned residual and same-branch residual, adaptive aperture, temporal radius 1, and two sparse-gate variants, into run12_{00017,00005}_ALL19_CROPS_…
  - `key_results/ARCHITECTURE_METHOD_TRANSFER_AND_ARTIFACT_STATUS_20260806.md section 7`
- **re-render the LATEST epoch instead of epoch 0** — Take a finished two-branch experiment, name the checkpoint explicitly (VD_CKPT=model_9.pth), infer both acquisitions and run the promotion gate under…
  - → Built and submitted for both the TSF and joint-ViT bs3 runs. It does not claim ep9 is better -- it exists so the user can judge the training axis visually. Cost measured: inference 124 s + 122 s (TSF, H100) / 134 s + 133 s (ViT, H200) for both acquisitions end to end.
  - `/scratch/vsp7230/Voltage_Denoising/jobs/infer_latest_ckpt_promote.sbatch`
- **spatial ΔF review (frame minus 176-frame temporal mean)** — Shared-scale ΔF image comparison across input / blind / restormer / spatial / bandsplit at all four reference events.
  - → Built for all four events with image scaling shared across methods within each event — the visual companion to the numeric doublet tables.
  - `/scratch/vsp7230/Voltage_Denoising/figs/roi7_explorer/spatial_deltaf_review/scores.json`

### 👁️⛔ visually-rejected (2)

- **script-free paginated per-ROI pages (ROI_COMPARE_00017)** — Paginated, JavaScript-free per-ROI comparison pages, built on the belief that Jupyter's CSP blocks scripts.
  - → REJECTED: 'wtf have u built man, absolute dogshit'. AND THE PREMISE WAS FALSE — the CSP is `sandbox allow-scripts` (verified from jupyter_server/files/handlers.py:39), so JavaScript RUNS. What is actually blocked is SUBRESOURCES, because the sandbox gives the document an opaque origin so the auth cookie is not sent. A…
  - `the-dashboard-is-the-format.md, viewer-is-jupyter-no-javascript.md`
- **the dashboard format (raw FOV | denoised FOV | crops | waveforms)** — The user's own sketched layout -- raw FOV next to denoised FOV with a method dropdown, then raw crop next to denoised crop for a chosen ROI, then wav…
  - → REJECTED on 2026-08-15 in its media/-folder form: 'the waveform zoom in zoom out not as interactive as earlier and mp4 still not playing'. Both complaints are structural, not bugs -- its <video> srcs are set from JS and fetch from a sibling folder, and its waveform is a static plot. Conversely, swapping the dashboard …
  - `/scratch/vsp7230/Voltage_Denoising/jobs/allconfigs_dashboard.sbatch, jobs/all19_twobranch_pages.sbatch header; memory the-dashboard-is-the-format`

## ⚠️ The 20 verdicts the verifiers overturned or corrected

These propagated between documents without evidence, or carry a wrong number. Do not quote
them without re-checking.

- **SUPPORT_shoham (Tom's fork: learnable splat + FiLM phase-conditioning)** — was `confounded-inconclusive`
  - The FACTS are on disk but the 'confounded' framing is contradicted by the project's own record. Confirmed: jobs/support_shoham_adaptive_sharp_tomcfg.sbatch line 21 is EPOCHS=${1:-3}; only model_2.pth exists (3 epochs); spike-smoothing-mechanism.md records loss 0.8836->0.8801 in 24 s; supportformer.md:10 gives jit_global 0.56 vs 0.9-1.1 for every patch-ViT. Confirmed too: the 2026-07-25 relaunch produced NO result — denoise/results_support_run12_yfloor_bs3/ holds only model_0.pth and model_0_batch_0.pth, no denoised tif. BUT denoiser-setup.md:38 records the repo's actual author (Tom Warnet) stating the loss plateaus within ONE epoch, that he never kept trained weights, and 'Do NOT relaunch S…
- **ViT temporal blind-spot (MAE-ST, vit_splatted_aligned_100)** — was `closed-negative`
  - The 27-42x, 3-8% and 12-16% figures check out verbatim. The per-pixel flicker 92.8 -> 5.25 claim I could not locate a table for (it is prose in the ViT/hybrid memory). The '~1.2' spike-SNR is the window measurement the file itself says was replaced.
- **smooth_s2 (= s2_g1.00)** — was `visually-rejected`
  - Verified on disk: figs/roi7_explorer/bandsplit_gain/s2_g1.00/fp_gate_scores.json gives topo 4/4, amp 0.7305, roi7 full_trace 58.49 (quiet 51.65), bg 133.11, FP 10.154 total 132. key_results/experiments/exact_frame_score/run12_00017_scores.json gives input fp_total = 165. The '132 vs 138 raw events' error originates in memory/smooth-s2-promoted.md, whose own table one line above correctly lists raw at 12.69 (165) - the file contradicts itself. The bit-identity with s2_g1.00 (max|a-b| = 0) and the 'sweep ranked it 8th and deleted its tif' story are recorded in that same file.
- **band-split crossover sigma sweep (s0.7 / s1 / s1.4 / s2)** — was `closed-negative`
  - The conclusion (crossover repositions grain, does not attenuate it; stop sweeping s) is sound and the bg-σ ladder is exact — bandsplit_rescue/full_movies/background_sigma_scores.json 00017: s0.7 90.948, s1 117.885, s1.4 128.287. But the σ range is wrong and only 2 of the 4 s-variants were ever gate-scored: figs/roi7_explorer/bandsplit_smooth/ holds tifs for s0.7 and s1 with NO fp_gate_scores.json, and the gain sweep's g=1.00 rows (which are the same fusion) give s1 ROI-7 σ 51.4, not 56.8.
- **spatial-extent gate (local support fraction of w>theta in a K=15 box)** — was `live-or-won`
  - The two numbers quoted are exactly right — OPEN_DIRECTIONS.md section A1 gate-sweep table: 'A1, no gate' dip 0.717/0.520, bg 24.8, and 'A1 + extent gate' dip 0.717/0.520 (identical), bg 12.4. So signal-neutrality is genuinely measured. But the entry omits the third column of that same row.
- **blind-model effective kernel = flat 8-tap boxcar** — was `closed-negative`
  - The substance (flat kernel, ~0.5 gain, negative above the null, doublet inverted by construction not by training failure) is well-evidenced. It is the specific frequency and the specific H(0) range that do not hold up. Use the version in entry 'blind TimeSformer kernel fit', which is correctly caveated.
- **band-split crossover sigma sweep (0.7 / 1.0 / 1.4 / 2.0)** — was `closed-negative`
  - The bg-sigma ladder is exactly right — background_sigma_scores.json 00017: smooth_s0.7 90.95, smooth_s1 117.9, smooth_s1.4 128.3, smooth_s2 132.4 — so bg sigma does rise with crossover width. But the summary clause is contradicted by this project's own later measurements.
- **A2 posterior precision-temperature sweep (pvs000/0125/025/050/100)** — was `closed-negative`
  - All five scored rows are exact in METHOD_REGISTRY: pvs100 4/4 0.935/117.4/273.6/21.92; pvs050 4/4 0.916/112.2/209.1/23.31; pvs025 4/4 0.881/106.3/151.3/24.77; pvs0125 4/4 0.830/99.6/115.8/23.85; pvs000 2/4 0.576/87.5/84.7/22.77. But the selected scale is misstated by a factor of ten: the registry's parameter column reads precision-scale = 0.0125 for pvs0125 (and 0.100 for pvs100, 0.050 for pvs050, 0.025 for pvs025). '0.125' would be a scale that was never run.
- **sf_run12_lg_pen05 (= FINAL_MODEL, epoch 2)** — was `live-or-won`
  - Everything else verified, and verified hard. fp_gate_scores.json for lg_pen05_h2: 4/4, amp 1.029, bg 9.736, FP 29.62. The full U-curve is on disk in key_results/experiments/twobranch_v2/peek/sf_run12_lg_pen05_peek.json: 14.167, 11.418, 9.733, 11.706, 11.445, 10.940 - all six values including the ep5 = 10.94 the ledger quotes. model_0..8.pth exist; only ep0-5 were scored. CHECKPOINT PROVENANCE CONFIRMED BY md5: FINAL_MODEL/model.pth = a7869d3845f3eaf51029b3ea56559c9b = model_2.pth exactly, NOT model_0 - this run did not fall to the epoch-0 trap. 'Never judged by eye' is stated in FINAL_MODEL/README.md itself. One thing worth adding: its H220/H0 is -0.0181, i.e. the shipped model fails the pr…
- **sf_run12_tb_lv_k8 (temporal window k 4 -> 8)** — was `closed-negative`
  - The measurements are exact — tb_lv_k8/fp_gate_scores.json gives 4/4, amp 0.99531, bg 28.817, FP 53.846 — and 'more temporal context does nothing' is well supported. But 'the worst FP measured' is false: METHOD_REGISTRY holds gate_sparse_t2_w050 at 76.08 and gate_sparse_t5_w100 at 64.23, both worse. It is also contradicted inside this same inventory by the lg_bs7 entry, which claims 49.6 is the worst.
- **sf_run12_lg_bs7 (radius 7, 10-epoch long run)** — was `closed-negative`
  - Numbers exact: lg_bs7_h2/fp_gate_scores.json ep2 = bg 19.666, amp 0.97538, 4/4, FP 49.615; lg_bs7/fp_gate_scores.json ep7 = bg 22.815, amp 0.95619, FP 27.538. model_0..9 all present on disk, confirming only epochs <=5 and 7 were scored. But 'the WORST FP in the project' is false — four registry rows exceed it (76.08, 64.23, 54.00, 53.54), and the k8 entry in this same inventory claims a different number is the worst.
- **sf_ada50_{blind_control,center_resid,center_gated,ctx_dropout,adapt_window}** — was `closed-negative`
  - The artifacts exist — all five dirs hold model_11 + model_best + denoised_00050_adaptive.tif, jobs/sf_center_variants.sbatch exists, and the ROI panels exist at figs/timesformer_center_variants/sf_ada50_*_allroi.mp4. What does NOT exist is any measurement: no scores.json, no fp_gate_scores.json in any of the five, zero mentions of 'ada50' in any memory file, and nothing in key_results/*.md.
- **UDVD (udvd_adaptive_sharp_pool20_ft5k)** — was `closed-negative`
  - The run completed — denoise/results_udvd/udvd_adaptive_sharp_pool20_ft5k/ holds udvd_adash_final.pt plus step001000–005000, jobs/udvd_adaptive_sharp_00050.sbatch and denoise/run_udvd_adash.py exist, and there is a denoised tif (figs/deliverables_3-30-26/.../denoised_udvd_adaptive_sharp_pool20_ft5k_acq00050.tif) and an mp4. But UDVD appears in NO scoreboard: it is absent from results/frontier_denoisers_00050.txt, from METHOD_REGISTRY, and from every memory file (grep for 'udvd' across memory returns nothing).
- **select_epoch_transfer.py returns epoch 0 by construction** — was `live-or-won`
  - THE STANDING RULE SURVIVES; THE STATED MECHANISM AND THE UNIVERSAL DO NOT. I read all 20 epoch_selection.json on disk. floor_cleared is TRUE in 12 of 20 and FALSE in 8 — so 'the floor NEVER binds' is wrong, and so is the memory file's opposite claim that 'every epoch clears the floor'. Selected epochs are 0 (nine times), 1 (four), 2 (two), 3 (one) and 7 (one) — sf_run12_lg_bs7 selected ep7 — so 'returns epoch 0 by construction, on every run' is false. When the floor is NOT cleared the fallback is the HIGHEST H(220)/H(0) ratio, not lowest bg sigma: r11_sub15_substep_peek.json selected s1000 (ratio 0.0875, bg 30.20) over s3000 (bg 21.12), which is a direct counterexample to the bg-sigma-tiebr…
- **spike_preserve_run12 (training-free add-back)** — was `closed-negative`
  - The artifacts are all real: jobs/spike_preserve_run12.sbatch, spike_preserve_run12.py, and figs/roi7_explorer/preserve_00017_report.json, which contains a genuine measurement — 104 active frames, per-ROI kept_frac 0.99–1.18 against blind_frac 0.026–0.504 across 9 ROIs. What is NOT there is any false-positive number for this run.
- **recon x denoiser matrix (kriging / idw / nearest)** — was `closed-negative`
  - The substantive conclusions all hold and are well-evidenced: all-ROI spike-SNR across recons is a statistical tie (Wilcoxon p >= 0.2 for all), only spatial edge-SNR separates them, the headline recon is adaptive, median GT spike 3.8 sigma, ROIs 9/12/14 never fire (memory/recon-method-comparison.md). All five sbatch files exist. It is only the off-distribution std/mean line that needs re-measuring before it is quoted again.
- **guard02 spatial N2N** — was `closed-negative`
  - RULER SPLICE — the bg sigma pair mixes two estimators. background_sigma_scores.json (estimator A) gives guard02 bg 92.567 (00005) / 98.615 (00017) and cell 131.955 / 134.857. The quoted cell pair 132.0/134.9 is that JSON. But the quoted bg 91.7 is NOT the JSON's 00005 value (92.57) — it is the sigBG column of bandsplit_rescue/scoreboard_table.txt, a THIRD ruler whose raw-input row reads 481.9 where the JSON reads 542.5/491.5. So '91.7 (00005) / 98.6 (00017)' pairs a scoreboard number with a JSON number. The rest holds: scoreboard_table gives topo 3/4, sig7 170.8, retAbs 0.765.
- **B1′ block3_frozen corpus** — was `closed-negative`
  - This is the one verdict in the set I would not act on. On the evidence actually on disk, the frozen-bandwidth half of B1' clears its own gate in 88% of chunks and was never trained on for the wrong reason. Everything else in the entry is accurate: jobs/logs/vd_b1p_b3frozen.15604955.out line 13 does record '--no-require-gate: building WITHOUT the full-scale independence gate', 153 chunks / 99.4 GB were written, and no checkpoint trained on it exists. The 93 GB has since been reclaimed — that directory is now 1.8 MB of JSON, the tif stacks are gone.
- **RAFT optical-flow register-then-denoise** — was `closed-negative`
  - The RAFT half is fine (memory/five-method-denoiser-push.md, flicker 92.8->70.8 at sharpness 749->144). The residual-motion figure is exact — key_results/experiments/motion_diagnosis/run12_00017_motion.json, methods/reconstruction: rms_px 0.0885297, median 0.0707107, p95 0.1581139, max 0.25. The 0.16 sigma spikelet bound is memory/motion-audit-2026-07-26.md (0.161 sigma).
- **the dashboard format (raw FOV | denoised FOV + dropdown, crops, waveform lane b…** — was `live-or-won`
  - Separate landmine I hit while checking: the 13 morning rows are at SELECTOR-PICKED epochs, and they are different epochs with different bg sigma from the ledger table — e.g. tb_lv_noevent ep0 bg 26.13 on the dashboard vs ep4 bg 33.0 in the ledger; tb_lv_vit ep1 bg 29.73 vs ep3 33.4; tb_lv_spikew ep1 24.75 vs ep5 27.3. So the movies available to look at are not the checkpoints the ledger quotes. The 'absolute dogshit' verdict on the scrolling per-ROI substitute and the 'ship the SINGLEFILE' rule are both in memory/the-dashboard-is-the-format.md.


## September10 baseline adequacy audit and closure (pending training, not winners)

- SUPPORT Shoham-fork frozen-BN recalibration: completed diagnostic17352559.
  Training-only acquisitions1/5/10/16; eval17 native/aligned; changes BN buffers
  only. Error reduced but unresolved, batch-size numerical discrepancies remain;
  no promotion. Stock NICALab has noBN; existing fork is not stock baseline.
  Evidence: meeting_20260911/baseline_adequacy_20260910/{support.json,REPORT.md}.
- Stock NICALab SUPPORT bs3/bs5, commonaligned corpus1..16, fresh500epochs:
  submitted array17353386 after source/structural checks. Original architecture
  plus preserved FP32/gradient-clipping safety patch; periodic development17 checks.
  Evidence/source: experiments/baseline_closure_20260910/support_stock.
- DeepVIDv2 adequacy: TIFF evaluation fixed17351999. Fixed masked development17
  epoch1→2 loss .169359→.164967. Checkpoint+optimizer continuation17353385 submitted
  for up to3 additional passes with fixed validation and stopping rule.
- CellMincer adequacy: fixed masked development17 early2787→80k loss
  .248335→.173068; no latecheckpointpair, finalLR0. Bounded LR1e-5 continuation
  from80k with Adam state17353387 submitted, checks every1k, up to10kupdates.
  Both continuation source/provenance: experiments/baseline_closure_20260910.
  No untouched-test/cleanGT/unseenFOV or convergence claim yet. Recheck live jobs.


## September11 closure and spatial-attention candidate — pending, not evaluated
- DeepVID six-pass endpoint still improving; further original-worker continuation17362105, maximum12 additional passes, fixed-development plateau criterion. Missing old CSV tail recovered from TensorBoard (float32-qualified), exact source/optimizer preserved.
- Fresh matched16 CellMincer17362097: original80k schedule, batch16 ensures all16 acquisitions sampled; random initialization; original objective and read-only dev checks. Existing CM10 continuation preserved.
- Context-conditioned CURRENT-frame spatial averaging17362098_[0-1]: unit-sum nonnegative learned48-offset kernel, temporal attention only controls weights; central9x9 excluded. No ROI/event input. Two seeds plus fixed-Gaussian control. Structural tests pass; no trained results/GPU startup yet. Distinct from failed temporal adaptive aperture, but spatial averaging ceiling/footprint mixing remain risks; backing lowband_hybrid/final_decomposition.txt inspected. Not a novelty claim.
- Evidence: experiments/closure_20260911/{jobs.json,REPORT.md,comparison.json}; jobs/closure_20260911/contracts.json and frozen per-run source/config hashes. All GPU jobs pending QOSGrpGRES at02:31; no scientific promotion.


## September11 spatial attention evaluated — does not beat epoch2
Two seeds stopped at40k development plateau. ROI7 noise74.775/73.102 vs epoch2 78.452; both later exact doublets kept, but minimum valley ratios .803/.787 and quiet crossings2 vs1 fail agreed screen. Minimum peak ratios .916/.906. Fixed same-offset Gaussian control peak/valley ratios .534/.557; learned improves this control but not a certified epoch2 win. Evidence: meeting_20260911/{spatial_attention_s0,spatial_attention_s1,spatial_fixed_control}/metrics.json and experiments/closure_20260911/comparison.json. CM10 extension finished82k with no fixed-development loss improvement; matched16 retry still outstanding.


## September18 recording-context G — submitted, not judged

- Q + cross-fitted raw-recording statistical maps; zero-initialized bounded multiplicative conditioning, no ROI input. Eight maps, target-quarter+32frame exclusion, original full-FOV two-branch training and uniform ROI losses. New arm17939789; existing Q is matched control.
- Backing code: jobs/ep2_context_20260918; local contracts: key_results/experiments/ep2_context_20260918/LOCAL_CONTRACTS.json; submission jobs.json/source hashes. Full GPU startup/training/inference still pending. No scientific success claimed.
- Distinct from A5 footprint FiLM (mask dependent) and from mixing CellMincer output bands; both historical failure artifacts were checked. Target-block exclusion does not establish independence of long-range noise.


## September18 user visual assessment of R/Q/G

- User: R looks sharp/good; Q and G have clear blocks/patches in combined training/heldout HTML. Q/G are not acceptable visual replacements despite lower selected-ROI noise. R remains a candidate, not validated zero-shot winner.
- All three retain original ROI-assisted loss/event sampling and need no masks at inference. R/Q comparison does not ablate ROI use. Evidence: figs/dashboard/run12_000{05,17}_ep2_RQG_20260918_ROI7_13/index.html; key_results/experiments/ep2_context_20260918/HELDOUT_PROGRESS_SCREEN.json; jobs/ep2_general_20260918/objective.py.


## September18 frozen R on Run11 — confirmed memorized anatomy

- Direct64-frame Run11acq17 frozenR test, native180x468centercrop/noresize/frozenRun12norm/noROIinput/noadaptation. OutputcopiesRun12celllayout; spatiallyflatinputalsooutputsRun12cells. Visuallyverified anatomy.png.
- High-passspatialcorr outputvsRun12=.81557,vsactualRun11=.01795; flatinputcontrolvsRun12=.85243. Shapes/provenance/qualifications in key_results/experiments/run11_R_transfer_20260918/RESULTS.json; arrays andstandaloneHTMLsaved.
- R is same-recordingreferenceONLY; notacceptablefrozenunseen-FOVdenoiser. This does not isolate ROI-loss causality. Futurecandidatesneedno-cell-paintingandno-patch-artifactgatespluswaveformtests.


## 2026-09-19 — dense two-branch matched ROI experiment (SUPERSEDED by the 2026-09-22 result entry at end of file)
- D0/Droi: jobs/dense_20260919, jobs18031077/18031078. Scratch shared stride1 temporalconv + Laine48/radius5 +pointwisefusion; uniformall66000frames twice; onlyROItrace/amp losses differ. EarlyD0step1000 doesnotdrawcells onflatinput but missesbothknownRun12doublets; do not promote. Fulloutcomespending.
- ExistingB best44010 selectedframeaudit completed job18031076: key_results/experiments/dense_20260919/existing_B/probes/044010. Run14transfer (Run11wastraining). Blurredwithstripe/grid artifacts, flatinteriorSD~11.7ADU, bothRun12doubletsmissed. DoesnotrescueA/Cfamily on thisscreen.
- Oldv3c inspected checkpoint/source: denseupsamplinghead retainsabsolute encoder/decoder positions/perpositionqueries; old_v3c_inspection.json. NotfullysharedtemporalCNN. No newoldv3cqualitymetric.
- Own voltage_v2_20260917 simulation12datasets nowgenerated/completed, metriccontracts passed; newPSNR/SSIMevaluationrunning. See memory/sessions/2026-09-19_dense_execution.md for exactprovenance/limitations.


## 2026-09-22 — dense D0/Droi RESULT: ROI-free arm is WORSE  [PARTLY CORRECTED 2026-09-23, see next entry]

- Jobs ended 2026-09-19 COMPLETED exit0 (D018031077, Droi18031078, audit18031076). Both arms reached the FULL 16500/16500 steps and 66000/66000 uniqueframes in ~22min; TRAINING_DONE convergence_established FALSE. Read-only analysis 2026-09-22, no job submitted/cancelled and no inference rerun.
- Simulation means over 12 datasets, PSNR_all/SSIM/median spike amplituderatio/doubletsresolved: noisyINPUT 9.08/.0278/1.005/49.9%; reference ep2 14.21/.3137/.034/17.8%; D0 19.38/.7280/.163/3.9%; Droi 19.28/.6908/.278/26.0%. n=4608spikes/1536doublets per arm, clean_resolved 99.5%. Event F1 0.000 for every denoised arm (TP0/FN5568) vs 127TP for the noisy input.
- FLATTENING RECURS ON A THIRD ARCHITECTURE. Big image-metric gains over epoch2 (+5.2dB, SSIM .73vs.31) bought with waveform destruction; the RAW INPUT preserves amplitude and doublets better than any trained arm. Not a recoverable global gain: doublet resolvability is gain-invariant and 22.6% of D0 amplituderatios are NEGATIVE. Event F1 0 is threshold-mediated — a consequence of attenuation, not an independent finding (cf memory/fp-gate-measures-the-threshold.md).
- CONTROLLED ANSWER OPPOSITE TO HYPOTHESIS: removing ROI trace/amplitude losses made waveforms worse (amp .163vs.278, doublets 3.9%vs26.0%). Real heldout Run12acq17 agrees more starkly — Droi resolves BOTH annotated ROI7 doublets (exact_peaks1.0/1.0, valleys +515.69/+305.47ADU), D0 resolves NEITHER (valleys -3.91/-60.39). Do not cite "ROI-free training" as a generalization win on this evidence.
- CAVEAT THAT MUST TRAVEL WITH THE CLAIM: Droi denoises far less (acq17 quiet MAD 63.5 vs 17.8 ADU, ~3.6x residual noise, lower SSIM). Smoothness-matched comparison NOT run; ROI-loss causality NOT isolated.
- Dense stride1 shared convs DID fix R's anatomy painting (flat input stays flat, follows Run11 anatomy) while still losing spikes. Anatomy fidelity and waveform fidelity are separable problems; do not treat the anatomy fix as progress on waveforms.
- Untested/available: transfer/run11 arrays computed but unscored; global-gain-refit falsification test; smoothness-matched rerun. Full numbers and qualifications: memory/sessions/2026-09-22_dense_20260919_results_read.md; raw artifacts key_results/experiments/dense_20260919/.


## 2026-09-23 — REAL-data check corrects the above: epoch2 is the BEST doublet preserver; sim rankings unusable

- Triggered by the user asking whether D0/Droi results were on simulated data. Training WAS real (Run12 acq1-15, 66000 frames); the PSNR/SSIM/amplitude/doublet table in the 2026-09-22 entry is SIMULATION-ONLY. Read-only analysis, no job run.
- REAL Run12 acq17 (optimizer-heldout, same FOV), ROI7 two annotated doublets, comparable schema across ep2_context_20260918/HELDOUT_PROGRESS_SCREEN.json and dense_20260919/dashboard_outputs/00017. quietMAD | d1valley | d2valley | exact: ep2 58.99|633.79|462.00|2/2,2/2 (peaks 2068.1/2123.3 and 1574.5/2192.4); G 52.63|544.45|573.48; Q 53.71|546.44|547.47; R 55.44|511.81|451.99; Droi 63.48|515.69|305.47; D0 17.78|-3.91|-60.39|1/2,1/2 (peaks 1133.8/1313.2 and 861.8/1027.3). NO clean truth exists on real data, so there is NO real amplitude ratio.
- WITHDRAWN from the 2026-09-22 entry: "epoch2 flattens waveforms (doublets 17.8%, amp .034)" — that is a simulation artifact; on REAL data epoch2 has the HIGHEST valleys and peak amplitudes of any arm and Droi does NOT beat it. Also WITHDRAWN as a general claim: "no trained arm beats doing nothing" — simulation-only.
- WHY THE SIM MISLEADS: arms are spatially out-of-distribution on the simulated cells. D0's ROI trace sits 239 ADU BELOW clean (648.6 vs 887.7); ROI MSE 60264 ~ 245^2, so essentially ALL ROI error is a constant DC offset rather than waveform error. Global scale is NOT the cause (sim pixel mean 590.3 vs training norm mean 598.39, normalized mean -0.009/std .61). Treat voltage_v2_20260917 as a spatial-OOD stress test, NOT a ranking instrument, until simulated cell appearance is calibrated to real Run12. Its PSNR/SSIM rankings are unusable; its LOCAL-baseline metrics remain valid.
- WHAT SURVIVES AND IS NOW REAL-DATA BACKED: amplitude_ratio and valley_ADU subtract a LOCAL baseline (evaluate.py:45, median of frames -30..-8 and +9..+31 around each event) so they are offset-invariant; and the controlled D0-vs-Droi ordering replicates on REAL data. D0 is the ONLY arm that destroys the real doublets while being ~3x smoother than every other arm — the flattening trade, observed on the real recording, caused by removing ROI trace/amplitude supervision. Smoothness-matched control still NOT run, so ROI-loss causality is still not separated from a plain smoothing knob.
- Spatial goals are REAL-data verified at the FINAL checkpoint 16500: no cell painting (flat-input interior SD D0 6.1e-05 ADU Run12 / 0.0 Run11; Droi 3.1e-05/9.2e-05; vs R painting Run12 cells onto flat input at corr .852); output follows ACTUAL input anatomy .545 Run12/.422 Run11; Run11 at NATIVE 180x499 with no crop (R needed 180x468); shift relRMS D0 .0028/.0065/.0113 vs R .399/.780; D0 quiet MAD stable 18.33 train/17.78 heldout/18.06 cross-FOV.
- STILL OPEN: cross-FOV WAVEFORM quality is unanswerable today — transfer/run11/00017 has events:[] because Run11 carries no annotated doublets. Getting annotated events on a cross-FOV recording is now a prerequisite for any zero-shot claim.


## 2026-09-23 — fresh per-FOV R baselines and frozen transfer
September23 execution update (2026-09-23T21:07:40.366168+00:00) — supersedes older no-jobs/pending-plan notes. User explicitly wants BOTH frozen cross-FOV R inference AND fresh per-FOV R retraining, plus CVPR data/literature/model/evaluation plan. Mac drive inventory arrived at key_results/cvpr_20260923/drive_inventory.json. Run11/12/16 each17raw+17aligned; totals67.62/61.98/60.26GB (189.85GB combined), scanned nonmetadata files839.29GB. Only inventory uploaded. Run11 raw missing on cluster; all17Run11 aligned names+sizes match cluster. Run12/16 raw names+sizes match but aligned sizes differ: do not overwrite or declare duplicates. Requested one Mac scp command for three acq5 sample files (Run11raw,Run12aligned,Run16aligned), total5.1155GB, into prepared data/drive_import_20260923/. See requested_drive_samples.json and drive_sizes.json; sample arrival not yet verified.

Frozen R jobs18371833/18371835/18371838 all completed, Run11acq5/17 andoldFOV50. CPUshort render18372840 completed all3 HTML/ZIPs,18decodedmedia each, originalUI ROI7/13 native440Hz/separate30Hz. Paths figs/dashboard/run11_00005_R_frozen_20260923_ROI7_13.zip (531151409bytes), run11_00017 counterpart (532638995), oldfov_00050 counterpart (147295455). Provenance key_results/cvpr_20260923/R_transfer/*/DONE.json andHTML_DONE.json. No quality promotion: frozenR cell painting already confirmed.

Fresh recording-specific R architecture jobs SUBMITTED: run11 18372971 (60priority,RUNNING gh006,GPUpreflightpassed,step200/15101 at last artifact); run16 18372972 (60advanced,PENDING Priority); oldfov18372973 (62priority,RUNNING gl015,GPUpreflightpassed,step100/25893). Eachgeneric1GPU,6CPU48GB,5h,noFeatures/nodeconstraints/partitionfilters/dependencies/arrays. Sources jobs/R_per_fov_20260923; registryjobs.json andsubmission_sources.json; outputs key_results/experiments/R_per_fov_20260923. SAME R121M architecture/objective coefficients/ROI losses+event repeats, FRESH RANDOM initialization, per-recording train-only normalization, fullnativeFOV padded192x512/192x656/160x384. NOT exactRoriginalpilot warm-start reproduction. Train1..15/dev16/eval17 for11/16; oldtrain1..48/dev49/eval50. Run16no longer untouched for this branch. Everytrainingframe covered once plus balanced repeats, initialscreen NOT convergence. Run11/16each66000frames; old105536actualframes: someoldmovies2179..2200,variablelengthloaderfixed/tested; do notclaimuniform2200orinventmissingframes. Localtests objectiveexactparitywithoriginalR at Run12geometry,allinputheaders/masks,variablelengthboundaryindexing,syntaxpassed. No new Q+dense/DINO job submitted.

Aftereachtraining: bestFP32fullmovie inference train5/evaluation17or50, allROIraw/outputtraces, localROI7/13 input-gradient frame sensitivity and brancharrays,flat-inputprobe; Run16addsfrozenRun12Rprediction too. ActualINFERENCE_DONE triggers locked/deduplicated standalone CPUshort90min HTMLjob; noSlurmdependency chain. Upcomingoutputs are new, no completedtrainedRqualityyet. ExistingSUPPORTcancelledcontinuation andunrelatedOOD18296151 untouched.

CVPRplan in key_results/cvpr_20260923/RESEARCH_PLAN.md and given in chat. FiveCVF/ECCV PDFs/fulltexts downloaded underpapers/cvpr_20260923: UMVD2024CVPRW,STS-UVD2025CVPRW,TAP2024ECCVmain,Blind2Sound2025ICCVmain,NSP2026CVPRmain. DeepVIDNatureMethods2023;v2Neurophotonics2024. Publicdatafirsttranche job18371982cpu_short90min COMPLETE andchecksumverified; data/public_voltage_20260923/DOWNLOAD_DONE.json. SUPPORTpaQuasAr6a,FASTsinglecell,oneOptosynthpairedraw/clean; notfullbenchmark. DeepVID34GiBarchive andFAST17.66GBsimulationcatalogued,notdownloadedyet.

Proposed nextmethod (NOTsubmitted): matchedQcontentquery transformer vsQwithshared denseimage decoder, sameframeLaine+pointwisefusion,ROIauxretainedinitially; then singlevs pooledFOV,thenROIablation. Absolute spatialcodes pluslearnedperpositionqueries implicated inpainting; temporaloffsetcodesuseful. Q/Galreadyremovedpositionsbutblocked; denseD0lostdoublets/Droishallower. Do notpresentanyonefixasproven. DINOv2 mayfitoptional frozenstructuralprior, not directdenoiser; officialCell-DINOfluorescentmicroscopyfamilyalsoexists,notvoltagevalidation. UseraskedaboutDINO; sources/spec appendedplan,notimplemented.

Simulationinterpretation correction: spatialOOD/DCbias doesNOTmathematicallyinvalidatePSNR; existing12suite scoresmeasuredeclaredfrozentransfer,notgeneralreal-dataquality. Keepours,addmatchednoise-onlysyntheticfit andexternalpairedEP/Optosynth; cleanGT evaluationonly; freshsealedtestseeds neededafterhistoricalinspection. FullrivalPSNR/SSIMcomparisonstillunfinished. Metricsmustinclude amplitude,timing,doubletgap/valley,spikelets/quietfalseevents alongsidePSNR/SSIM,matchednoise-fidelitytradeoffs. NoSOTAclaim.


## September23 Q/H/F submitted — no trained conclusions yet
September23 NEW MODEL SUBMISSION (2026-09-23T21:19:55.881044+00:00) — supersedes earlier "Q/H/F not submitted". User explicitly requested newjobs and duplicatecheck. Queue checked twice+submissionflock; exactlyone each: Q18375075(60priority,RUNNINGgl044 at lastcheck), H18375076(60advanced,PENDING), F18375077(62priority,PENDING). Existing RfitRun1118372971 andold18372973 running,Run1618372972pending,unmodified. No duplicate active experiments found. ThreeRfits are distinctFOVbaselines; Q/H/F are a separate controlled architecture comparison. NoSUPPORT/unrelatedOODmodified.

Sources jobs/qdense_20260923, outputs key_results/experiments/qdense_20260923. jobs.json/submission_sources.json/submission_queue_audit.json andEXPERIMENT.md pin jobs/spec. Q/H/F all R/Q121M-family, NOTD0smallCNN. Q matchedcontentquery/patch-headcontrol; Hshared dense temporal decoder384->64conv3+fourbilinear2xconv3stages+conv3image, noabsolute spatialcodes in denoiser; FsameH plus frozenDINOv2-S/14 target-quarter-excluded mean-imagefeatures,guard32,zero-initboundedmultiplicativeadapter. DINOusesabsolute positions internally: notclaimedpainting-free. Allretain original ROI trace2/amp1/eventrepeat training, no inferenceROImasks. Samepilot torso/fusion, resetreadouts allarms, originalnorm, trainRun12acq1..15all66000frames+eventrepeats127690/15962updates,seed20260923,effective8/micro2,AdamW1e-4wd.05cosine. Acq16devhistoricallyexposed;acq17repeatedlyinspectedretrospectiveeval. Initialcoveragepass,notconvergence.

EachtrainjobonegenericGPU6CPU48GB5h,nohardwareconstraints/partitionfilters/deps/arrays. ActualTRAINING_DONE dispatches arm-specific3h genericGPUevaluation on sameaccount; lockedregistries preventduplicates. EvalFP32fullmovies Run12train5/eval17,Run14+Run11acq17; nativeevents/noise/seams; flatALLinputs(includingDINO), native-contentroll/recomputedDINOshift, localROI7/13gradient+branchmaps. Then12ownsimulationfrozentransferPSNR/SSIM+spike/doubletmetrics; NOTsimulatednoise-onlytraining. Afterall3realINFERENCE_DONE oneCPUshort90minoriginalUIraw+ep2+Q+H+F HTMLtrain5/eval17,fullmediadecode/ZIP. No downstream jobsubmitteduntilactualDONE.

CPUcontracts PASSED: sharedQ/H/Fpilotweights exact,H/Fcommoninit+initialpredictions exact,prioradaptergradientnonzero,targetblock+guardmeanperturbationexclusion,allframecoverage,smallspatialshape,AST/imports/shellsyntax. ActualfullFOVGPUpreflights occurinsidejobs; notyetclaimpassed. OfficialDINOrepo clonedexternal/dinov2_20260923 at7764ea0f912e53c92e82eb78a2a1631e92725fc8,88MBweights strictloadedandSHA256b938bf1bc15cd2ec0feacfe3a1bb553fe8ea9ca46a7e1d8d00217f29aef60cd9; external/dinov2_weights/provenance.json. Cell-DINO discussed butnotdownloaded/trained.

Mac THREEsampletransfers COMPLETE, all sizes matchinventory(5.115512272GB). headerssavedkey_results/cvpr_20260923/drive_samples_headers.json: Run11raw8800pages32x3611int16(twochannel4400physicalframes); MacRun12aligned4400x180x499 (cluster canonical180x468); MacRun16aligned4400x150x560 (clustercanonical180x648). Samplesquarantineddata/drive_import_20260923; nooverwrite/retrainingonuncertifiedgeometry. Useraskedwhyonly3: theseareversionchecks,nottrainingcorpus. Next sampleimage/mask/registrationaudit beforebulkcopy; remainingRun11rawmissinglocally.


## September23 QHF completed — decoder boundary improvement, no general solution
September23 completion/results check (2026-09-24T02:02:32.177294+00:00): ALLsix training jobs completedexit0: Rfits18372971/72/73 andQHF18375075/76/77. QHFfullreal inference/explanations andall12ownsimulation evaluations completedexit0 via18380738/18384126/18380770. AllRfits completed train5/eval17or50inference; sixRtrainedHTMLZIPs verifiedHTML_DONE,CPUrender18378534/18381524/18385620completed. NoGPUjobs active atstatuscheck,onlyOOD18296151. No duplicate/resubmittedtraining.

New RESULTS_SCREEN.json inkey_results/experiments/qdense_20260923: realRun12acq17 repositoryROI7(index7), quietdifferenceMADADU ep278.453,Q70.549,H73.642,F73.455; ROI13 ep263.794,Q36.882,H40.971,F42.137. Both annotatedROI7doublets keep exacttwopeaks forQ/H/F. ValleysADU ep2633.785/461.997,Q554.055/553.755,H532.482/553.855,F523.205/604.250. No realcleanGT; lower/higherdepthnotaloneawinner. Seamphase max/median x/y Q2.755/3.280,H1.151/1.672,F1.159/1.700: denseheadreducesboundarymetric,notvisualcertificationorallblocksremoved. Native4pxshiftrelativeRMS Q.368,H.359,F.352;8x8 Q.400,H.434,F.448: arbitrarypixelpositiondependenceNOTsolved. Flatallinputs interiorSD Q57.46,H6.39,F6.40ADUonRun12; doesnotcertifynopainting.

Simulationall12descriptivemeansPSNR/SSIM Q18.7946/.48405,H15.8837/.58057,F15.9557/.59489. Meanperdatasetmedianspikeamplituderatios .2413/.2110/.2163; meanresolvedfractionamongclean-resolveddoublets .2297/.1898/.2042. Thesearefrozenreal-to-synthetictransfer,no matchedsimtraining. Bothdensemodels havehigherSSIMbutlowerPSNRthanQ; nooverallwin/DINOclearbenefit established; waveformattenuationremains. Do notturnreal2doubletsintosyntheticqualityclaim.

QHFHTMLjob18385407FAILEDexit1 afterrenderingtrain5: KeyErrorroi_weighted becauseenhance()hadbeenomittedbeforepayloadvalidation. RestoredCPU-onlyfrozenweighted-traceenhancement inrender.py; Pythoncompilepassed. StandaloneCPUshort90min repair18391407submittedafterduplicatecheck,partitionverifiedcpu_short; registryrender_repair_job.jsonpreservesfailedoriginal. Reusescachedinference/media,noGPU/trainingrerun. Atthisnote repairnotyetDONE; do notdeliverQHFZIPasready.

Additionalauditissue: new inspect_model.py andRperFOVevaluate.py attributiontargets usedmasks[roi-1], so plotslabelledROI7/13actuallytargetrepositorymaskindices6/12(one-basednames). Mainmetrics/dashboard correctlyusezero-based7/13; attributionmapsmustnotbepresentedasthoseexactdashboardcellsuntiltargetmappingrepaired. Follow-upselectedgradientrecomputeorrelabelneeded; no silentreinterpretation.


## September24 scratch initialization and frozenQ spatial phases
September24 EXECUTION — user explicitly permits Codex coding again. Scratch R18399696 RUNNING L40S, genuine constructor initialization/no pretrained weights/all121.35M trainable, GPUpreflightpassed, >=100/15962updates; sameall66000Run12frames+eventrepeats andROI losses aswarmR. FrozenQ spatial-offset diagnostic18399978 RUNNING H200, no retraining, GPUtests passed. Qphase still visibly blocky/blurry; selectedRun11 anatomy correlation.597 vsRun12template.021 (originalQ.497/.024), so specificR-like templatepainting reduced inthischeck, NOT generalhallucination-freedom. Both queue originalUI comparisons after actualinferenceDONE. Simulation noisy/GT12movie HTMLZIP READY(1.382GB), CPU18399226complete. Inputaudit18399313complete exposesunresolveddrive/reconstructiongeometry; no newmultifovretraining yet. Playbackretry18400060RUNNINGcpu_short, privateDBusfix, firstpagechecks passed; repairedZIPnotready. Details and remaining work: memory/sessions/2026-09-24_scratch_Q_phase_execution.md. This supersedes older no-coding/no-jobs instructions; preserve older results as history.

Sources jobs/run12_scratch_20260924 and jobs/q_phase_20260924; backing Q anatomy_Q/RESULTS.json and anatomy_phase/RESULTS.json in key_results/experiments/q_phase_20260924. Fullmovie/doublet outcome pending.


## September24 targeted native-pixel blockiness tests
September24 Q BLOCKINESS EXECUTION: user explicitly asked to inspect output, propose targeted fixes and RUN them. Interruption occurred before submission, correctly disclosed. Three tests now SUBMITTED after local contracts/duplicate checks: Q_long18401706(60priority), Q_refine18401707(60advanced; runningH200gh126 at firstcheck), R_content18401709(62priority). Sources jobs/Q_blocks_20260924, immutable submission_sources.json/jobs.json, outputs key_results/experiments/Q_blocks_20260924. Eachgeneric1GPU6CPU48G5h,nohardwareorpartitionfilters, noarrays/dependencies. Six additional fresh allframecoverage passes each,766140examples/95772updates, originalROI/eventobjectiveandsamplingretained; ReduceLROnPlateauLR3e-5,min1e-6. Worker saves resumable checkpoint around3h15, infers actualstage, dispatchesCPUshort2hHTML and thennextindependentchunk onlyaftercompletion. No convergence claim; maxsixpasses/guard8chunks.

Q_long continues finishedqdenseQ unchanged, controlsundertraining. Q_refine loadsidenticalQweights/preservedhead, addszero-output-initialized temporal-only nativepixelresidualCNN (3x3dilations1,2,4,1,16channels,RF17,noresizing), thenoriginalsameframespatialbranch; intendedcrosspatchcorrectionwithblur-risk, notpromoted. R_content startsFINISHEDRbest (notpilot), preservesallweightsincludingpatchheadexceptquerymean, disablesactivespatialcodesanduseslocalinputderivedqueries. SameROItrainingbutnoROIinferenceinput. Local testsPASSEDsyntax,weightidentity/headpreservation,sixpasscoverage/quietcounts,freshschedules,seamcoordinateandmicrobatch/passboundary/resumebookkeeping. GPUinitialfunctionparity/blindspot/backwardchecksruninsidejobs; verifylogs,donotassumepassed.

NativefloatTIFFvisualinspectionCONFIRMSQblocks BEFOREvideoencoding. EightfixedRun12eval17frames: boundary/otherpixeljumpx/y raw.980/1.004,R1.133/1.124,originalQ2.855/3.141,laterQ2.735/2.954,Qoffset1.766/1.805. OriginalQhadpreservedpilothead,yetblocks,so laterheadresetcannotbesoleexplanation. Panelnative_pixels.png andnative_pixel_audit.json innewexperimentroot. Four-offsettest18399978COMPLETED0,fullmoviesRun12train5/eval17/Run11eval17; bothannotatedRun12doubletsretainexactpeaks,valleys532.061/553.863ADU. Visiblestillblocks/blurs; noqualitypromotion. CPUrender18401276COMPLETED0,both figs/dashboard/run12_00005_Q_phase_20260924_ROI7_13.zip and00017counterpartREADY,42fullydecodedmediaeach.

Newtrainingdiagnostics atinitialization,1000,4000,everycoveragepass: separate temporal/spatial/combinedseams,quietnoise,ROI7/13doublets,selectedRun11anatomyandflatinputs. HistoricalR/QbranchbaselineauditinQ_longworker. FullRun12train5/eval17HTMLaftereachchunk: raw+epoch2+R+Q+candidate,chosencheckpointstepvscurrenttrainingstepdeclared. Candidateweights/headnotreset. No claimthatrefinementremovespaintingorblocks.

ScratchR18399696continuesunaltered,lastverified5900/15962steps (~37%),devloss1.980initial->.798197at5000,notconverged. Playbackrepair18400060COMPLETED0,10repairedbrowserpageszeroerrors/exactseekchecks; figs/dashboard/voltage_review_20260923_playback_v2.zip READY9446539192bytes. No model/movievalueschangedbyplaybackrepair. Simulationnoisy/GTZIPremainsready. OldSUPPORT/unrelatedOODuntouched.



## September24 scratchR anatomy painting persists
September24 SCRATCH ANATOMY RESULT: ScratchR18399696completedtraining+evaluationexit0in1h51m53. Selected64frameRun11nativecropandflat-inputauditCONFIRMSmemorizedRun12templateevenwithgenuinerandominitialization. HPsigma6correlationoutputwithactualRun11=-.000324,withRun12training=.882984,partialgivenRun11=.883038; flatoutputvsRun12=.865349. anatomy_run11/anatomy.pngvisuallyinspected: copiedRun12celllayoutonRun11andflatinputs. Thus pretrainedancestryisNOTrequiredforthisfailure underthisarchitecture/training; doesnotisolatearchitecturefromobjective/data. Bothbranchestrained: temporal121250908/121250944elements changed(relativeL2.11546),spatial102337/102337changed(.64080). SavedR/WEIGHT_CHANGES.json. No zero-shotqualityclaim.
CPUshortHTML18404698queued(2h)forRun12train5/eval17raw+epoch2+warmR+scratchR;noZIPreadyatlastcheck. UserexplicitlyaskedtoletknowwhenSCPre ready; activeassistantwaitingfordelivery,donotclaimreadyuntilDONEandZIPmediareferencesverified. Intendedfigs/dashboard/run12_00005_scratch_vs_warm_20260924_ROI7_13.zip and00017counterpart. TheseRun12moviepagesdoNOTcontainRun11fullmovie; separateanatomy_run11/index.htmlistheselfcontainedselected-framepaintingdiagnostic.


## 2026-09-24 — simulation supervision / teacher-target research and missing R scoring

September24 research/metrics follow-up: user considers pseudo-targets vs simulation training. Recommendation: clean-target supervised simulation oracle first, then same-model noise-only objective/distillation controls, plus spatial event morphology/newFOV tests; no new training launched. Earlier paper is UNSURE(ICLR2025); TAP(ECCV2024) supports pseudo-target approach but teacher errors are not clean truth. Recomputed12-suite frozenepoch2PSNR14.2097/SSIM.31365;noisy9.08146/.0278469;poor synthetic spike amplitude(.0351mean-datasetmedian) anddoublets(.17805),notmatchedsimtraining/notnegationofrealRun12quality. Rsimresults previouslymissing; NOW frozen scoring warmR18409435(60advanced),scratchR18409436(62priority),generic1GPU3h/nohardwareconstraints,prioritypending. Sourcesjobs/R_simulation_20260924; outputkey_results/experiments/R_simulation_20260924. Detailedresearch/protocol/gatesandprimarysources memory/sessions/2026-09-24_simulation_teacher_research.md. Newmodeltraining,calibratedsimtrain/newsealedtest,externalmetrics andfullrivalcomparisonremainpending.


## September24 priority1/2 plan — NOT trained yet

UNSURE(ICLR2025) verified and stored in papers/UNSURE_ICLR2025.pdf. Proposed matched nativepixel current-frame+context oracle/SURE/UNSURE tests remain unimplemented; do not report as executed or automatically novel. Dense/Blind2Unblind/R2R prior failures remain evidence. Userpriorities1painting2doublets+denoising3ROIlossremoval4frozenzero-shot. Two existingRfrozen-simevaluations resumed18459176/18459177; seven datasets each remain. Detailsmemory/sessions/2026-09-24_priority12_UNSURE_plan.md.

2026-09-24 L2R/FrozenCLIP literature review only: learned-noise minmax extension is NOT executed; priorfixedR2Rexists. CLIP unrolling+GR2R+EI not executed. See memory/sessions/2026-09-24_L2R_FrozenCLIP_review.md forarchitecture/loss/noiseassumptions/provenance.

2026-09-24 EXECUTED oraclevisible/SURE/UNSURE/blindcleanGTsimfourpasses;sevenprincipleablationssubmitted. Initialoraclevisible/UNSURE imagequalitygoodbutdoublets26/125and15/125,notwinners. See memory/sessions/2026-09-24_principles_execution.md; backingkey_results/experiments/measurement_20260924/*/simulation/test_*/scores.json.


## September24 actual two-branch simulation training
September24 actual SIMULATION TRAINING submitted after user clarification: epoch2_sim18464128(60priority),R_sim18464130(60advanced),scratch_sim18464133(62priority), all pendingQOSGrpGRES atcheck. Actual identical121.35Mtwo-branch architecture; warmepoch2/R andrandomscratchinitializations, clean-GT MSE/noROIlosses,8train2val2test512framecontrolledmovies,4fullpasses8192updates. Not historicalfrozentransfer/notself-supervised. Generic1GPU5h48Gnofilters; automaticeval+CPU_short2hliteHTML. GPUpreflightpending; localstrictloads/indexchecks passed. NewL2R_joint direct71/125doublets,31.08dB/.787amp.366 vsSURE37/125,33.99/.935amp.296: event/noise tradeoff,nooverallwinner;MC5 73/125but30.87dB. Structureoracle25/125 andSUREcontext+structure27/125donotsolvedoublets. Sources/remainingwork memory/sessions/2026-09-24_twobranch_simtrain.md; principles_20260924/INTERIM_VERDICTS.json.


## September24 actual Run12 L2R training
September24 user clarified ACTUAL Run12 training of learned-noise/L2R, not frozen synthetic transfer. Submitted18464397,60priority,generic1GPU5h48Gnofilters;pendingQOSMaxGRESPerUser atcheck. Randomdenoiser+noisemodel, all66000Run12acq1..15frames/fourpasses132000updates, noROIloss/sampling/mask/noGT, acq16reserved/acq17excludedfromtraining. Same l2r_joint as71/125simulationresult; model is smallnativepixelCNN, NOT R/two-branchtransformer. Sourcesjobs/l2r_run12_20260924; automaticreal5/17direct+MC5eval+CPU_short2hliteHTMLwithhistoricalep2/Rrefs. Data/CPUcontractsPASS,GPUchecksinsidequeuedjob. Simreviewpack18464426CPU_short30min8Greuses6completedSURE/L2Rpages; notreadyuntilfigs/dashboard/l2r_simulation_review_20260924_lite/READY.json. Threeactualtwo-branchsimtrainjobs18464128/30/33nowRUNNING. See memory/sessions/2026-09-24_l2r_run12_training.md.


## September24 matched simulation training and real L2R results
September24 COMPLETED RESULTS: actualtwo-branchsimtraining18464128/30/33allCOMPLETEDexit0, each8192updates4passes4096frames. Matched2testmovies: epoch2init21.8875dB/.61458,pooledmedianall-eventamp.05611,35/125strictdoublets; Rinit21.8921/.62763,amp.07404,38/125; randomscratch26.4526/.73120,amp.60051,82/125. Thusscratchoutperformswarmstartsatthisbudget; notconvergenceorarchitectureimpossibility. ScratchstillflatinteriorSD23.91ADU,shift119.2ADU,test00erasureRMSE58.99; fixedqueriesremain,noinpaintingfreedom. AllthreebrowserverifiedliteZIPsREADY(~105/105/122MB), results key_results/experiments/twobranch_simtrain_20260924/RESULTS_SUMMARY.json.
Run12L2R18464397COMPLETED132000updates4passesall66000framesin1h46m; eval18471928COMPLETED. Run12acq17bothannotateddoubletsexactpeaks; ROI7quietnoise107.275ADUdirect/100.649MC5 versusep278.453,R81.851. Directvalleys421.543/498.749versusep2633.785/461.997,notcleanGTqualityproof. NoROIlosses. Localflat0ADU,shiftmax.00410ADU; doesnotcertifygeneralhallucinationfreedom. HTML18473403FAILEDModuleNotFoundErrorcorebeforeencoding. Fixedisolatedrendererimporttofrommodel; CLIloadPASS. CPU_short2hrepair18474160submittedafterqueuecheck,reusescompletedinference,noretraining/GPUsubmission. Sourcehashtrainingincludespreviousrendererhash; finishedweightsremainunchanged. AtfirstqueuechecknoGPUjobsremained,onlyOOD; onlynewCPUrepairnowexpected.


## September24 all11 paper-inspired batch completed
September24 FULL PAPER-PRINCIPLE BATCH AUDIT: ALL11arms train/eval/HTMLDONE andZIPsizesbrowserpassverified; STATUS.json refreshedfromartifacts(previoussnapshotstale). Two-testscenePSNR/SSIM/pooledall-eventamp/strictdoublets: blindoracle34.0846/.9420/.1666/1of125;visibleoracle34.4862/.9414/.2897/26;SURE33.9868/.9350/.2964/37;UNSURE33.5054/.9242/.2796/15;jointSURE33.9533/.9340/.2999/38;oracle_structure34.4511/.9433/.3016/25;SURE_structure34.0795/.9374/.3090/27;SURE_context33.9420/.9341/.2968/38;SURE_context_structure34.0811/.9375/.3075/27;L2R_joint31.0846/.7872/.3663/71;L2R_structure32.2323/.8623/.2670/19. L2RstructureMC5=32.1818/.8598/.2694/14vsplainMC5=30.8749/.7823/.3665/73. Chosenchange-errorlossimprovesimageaveragesbutdegradesdoublets; shortcontextguideno meaningfulgain;current-framevisiblehelpsvsblind; noisefamilyflexibilityyieldsnoisiermoreevents,notwinner. Fourpassone-seedscreen,notpaperclosure. MatchedjointSUREcontrol38usedforstructure/contextcomparison. Fullmetrics/ZIPpaths key_results/experiments/principles_20260924/COMPLETE_RESULTS.json.
Executedadaptations: SUREknowncovariance;scalarUNSUREknowncovshape;L2Rlearnedmonotone+3x3noise;NN2I-inspiredweightedimagegriddifference-errorrisk;DeepVID/CellMincer-inspiredSHORT8neighborlocalmean/varianceguide;flat/shift/cellerasure/gradientsdiagnostics. NOTexecutedinthesebatches: actualscan-forwardoperatorconsistency(FrozenCLIP/NN2I/SSD-LFM/OJAMI), equivarianceTRAININGloss(testsonly), wholemovieCellMincercorrelationguide, signal-dependent/temporalnoisefamilyextension, proposedTAP-stylefullteacher-distillationcontrol, matchedrivaltrainingonnewsimulations. OnlyL2RhasnowtrainedonrealRun12; othernewbatchRun12outputsarefrozenSIMtransfer. Theseconceptsarenotallimplementedjustbecausepapersreviewed.
AtlivequeuecheckonlyRun12CPUHTMLrepair18474160RUNNING2m43plusOOD; noGPUtraining/evalqueued/running.


## September24 centered conditional measurement filter
September24 NEXT BATCH submitted: CPUguide18475415->filter_oracle18475448(60priority,RUNNING,GPUcontractsPASS),filter_sure18475449(60advanced,PENDING),oracle_long18475453(62priority,PENDING). Actualcurrent-measurementconvexfilterincludescenter/nearbycorrelatedpixels; other-quarterguide; exactconditionalSUREvsGT, matched4passes; unchangedsmalloracleextended4->16passes. NoROIloss/sampling; allframes; oneGPU5hnofilters. Notrepeatofoldexcludedcenter48offsetattention/G,notnoveltyclaim. Nativeimageauditshows scratchRbetterspikemetricsbutdistortedcellshape. Sourcesjobs/current_filter_20260924; detailsmemory/sessions/2026-09-24_current_filter_execution.md. Run12-trainedL2RliteZIPNOWREADY1518618954bytes,browserPASS,figs/dashboard/l2r_run12_20260924_l2r_joint_lite.zip. Onlynewbatchsimulationtrainingnow; realRun12follow-updependsverifiedresults.


## September24 L2R rejected visually and current-filter/longer-oracle results
September24 USER VISUAL VERDICT: L2R HTML on "run1" looks essentially notdenoised. ContextsuggestsjustdeliveredRun12-trainedL2RZIP,exactpage/modeunconfirmed. RecordcandidateREJECTEDforinsufficientvisualdenoising; preserving2ROI7doublets/flatchecks isnotapracticalwin. Do notpromote basedonROImeanquietnoisealone.
NEW3testsALLtrain/eval/HTMLDONE,livequeueonlyOOD,noGPUjobs. Two-heldoutsimaverages: filter_oracle26.63847dB/.566304,medianall-eventamp.926057,87/125strictdoublets;filter_sure26.63759/.566271,.925973,87/125. Nearmatchingclean/SUREsupportsconditionalriskimplementationatthisbudget,notuniversalequivalence. Bothstillgrainy/weakimagequality: selectednativeROI7frames79/80/81 NATIVE_REVIEW.png visuallyinspected,filterworsegrainthanL2R; doNOTpromotetoRun12unchangedbasedon93%amp. Noise-onlyoutputSD~81.6ADU anderasedregionRMSE108.2;flat~.000077,correctjointshift~.000267,butwrongfixedguide-shift564ADUunderscoresinput/guidealignmentneed.
Longsmallcleanoracle16totalpasses36.22328dB/.972046,amp.232589,38/125,versus4pass34.486/.941376,.289727,26/125. Longertrainingcleaner/sharperstaticanatomybutstillseverelyattenuatesevents; notsimplyinsufficientupdatesfixfordoubletsunderthistestedobjective. Strictcountimproveswithoutamplituderecovery,thusdoNOTpromoteontwopeaksalone. Selectedframe80truebrighttransientisvisiblydampened. Nooverallnewreplacementforep2/R. Fullresultsand3readyZIPpaths key_results/experiments/current_filter_20260924/RESULTS_SUMMARY.json; sizes~146MB/146MB/106MB,allbrowserpassed.


## September24 epoch2 spatial-training controlled ablation — RUNNING / no verdict
September24 EPOCH2 SPATIAL-TRAINING BATCH SUBMITTED: control18482430(60priority,RUNNING,H100), augment18482439(60advanced,RUNNING,H200), equivariant18482444(62priority,PENDINGQOSGrpGRES). Originalepoch2strictinitialization/bothbranches/decoder/head/fixedqueries retained, sameLR1e-5/twocoveragepasses31924updates/all66000Run12acq1..15frames+eventrepeats. Control originalobjective; augment native+jointtranslated/flippedviews; equivariant additionally0.1pairedoutputconsistency. OriginalROI/eventlosses retained; inference needsnomask. Generic1GPU5h/nohardwareconstraints,3accounts, automaticcheckpointresume/eval3h/CPU_short2hliteHTML. CPUcontracts+control/augmentGPUpreflightPASS; equivariantGPUcheckpending. ShortCPUHTMLfixture18482477browser/mediaPASS(notresults). FullRun12acq5/17 andfrozenRun11acq17(nativex15:483crop)evalincludesdoublets/noise,seams,flat/moved/erasedcellsandlocalinputgradients; originalep2counterfactualreference. Noresult/paintingfixclaimyet. Supersedes previousnotimplemented/planning-only note. See memory/sessions/2026-09-24_epoch2_equivariance_execution.md andjobs/epoch2_equivariance_20260924/EXPERIMENT.md.



## September25 automatic ROI masks and flip stress test
September25 latest user: NO checkpoint initialization for new automatic-mask training. Interpret as genuinely random denoiser initialization (saving/resuming the same run remains necessary). New isolated executable pipeline jobs/auto_roi_train_20260925: scratch R architecture121353281parameters, auto_mean26 / auto_bg18 / manual19 control. Same seeded random state verifiedbyfulltensorhashfor3arms; no externalcheckpointload in trainingcode(ASTcontract), alltrainable. OnlyROIlossweightsdiffer. Sharedsampler derived fromautomatic26rawmeanROIs, no historicalmanualeventflags; all66000Run12acq1..15frames includedonceplusautomatic eventrepeats50/50. Onecoveragepass initialscreen AdamW1e-4cosine/effective8micro1; historicalscalarnormretainedincludesacq16exposurebutnoweights. Acq16dev; fixedfinalbudgettrain5/eval17withmanualROI7/13onlyforeval. NormalRfixedqueriesremain; notaninpaintingfixclaim. GPU5hgeneric1GPU3accounts, CPU_short2h. CPUcontractsand18sourcehashauditPASS. CPUprep18512512RUNNING, first2acqsprocessed atcheck; actualDONEdispatchesthreeGPUtrainingjobs, thenevaluation/liteHTML. Registryjobs/auto_roi_train_20260925 andoutputsamebasename. NoQrepairjobsorscratchaugmentation/multiFOVjobslaunched.
Augmentationaudit: jobs/epoch2_equivariance_20260924/audit.pyPASS17sources; original CPUcontracts verifyactualinput/target/mask/ROIphysicalpixelmapping,validregionandtoycommutation. All3completed31924steps/twocoveragepasses, startingexistingepoch2,LR1e-5. Native+translated/flippedviews; fixedspatialqueriesretained; equivariant adds.1consistency. Noalignmentbugfoundinreview; notproofthatoptimizationbudget/weightisadequate. Notafromscratchaugmentationtest; donotclaimaugmentationprinciplefaileduniversally. Independent16pxpatchflipswouldcutcellboundaries; Q16x16headcontributestogrid,butRsharespatchsize,so sizealoneisnotsufficientcause. Qcontentqueryalreadyreducesfixedlayoutcopyingbutseamsremain; localtokenmix/overlapproposalunsubmittedprototype.
FLIP18511746COMPLETED: figs/dashboard/run12_00017_flip_test_20260925_lite.zip1854060bytesZIPPASS,anatomy.pngvisuallyinspected. 416nativeframes. Restoredhorizontal/verticalinputanatomyHPcorr: ep2 original.852 ->-.014/-.025; R .861 ->-.023/-.017; Q .742 ->.548/.527; equivariant .833 ->.130/.114. PairedoutputrelativeRMS H/V: ep21.133/1.001,R1.035/.909,Q.343/.361,equiv.417/.433. E2/Rclearlydrawwronglayout,Qpartiallyfollowsinputbutblocked,equivblurredblocked. BothannotatedROI7doubletsremainexacttwopeaksforALLflipsandmodels,so eventpeakmetricsalonemisleadingwhenanatomywrong. ComparisonispairedstressnotindependentFOVgeneralization. Noactualinpaintingeliminationestablished.


## September25 native-pixel readout execution
September25 pixel-readout batch IMPLEMENTED/SUBMITTED (09:57 EDT). User approved scratch inpainting-focused comparison. Sources jobs/pixel_readout_20260925; outputs key_results/experiments/pixel_readout_20260925. Q_aug scratch Q patch-head control; pixel_run12 shared per-pixel readout on Run12; pixel_pool same new model on Run12+Run14. All no external denoiser checkpoint, input-derived queries/no absolute spatial codes, whole-FOV flips/translations from first update. Pixel arms retain 16px transformer encoder but replace generated16x16 output patches: interpolate64 contextual feature channels, concatenate32 native temporal features from8neighborframes, shared pointwise output plus same-frame Laine32 correction. No spatial mixing after current-frame blind features. Automatic training-mean masks only for training losses/events, no inference masks; not ROI-free training. All264000examples/33000updates/batch8micro1, AdamW1e-4 cosine. All66000frames/session covered: single-FOVminimum2passes, pooledminimum1/session, equal event/quiet sampling; Run12only repeated more to match budget. Acq1..15 train,16dev,17eval; Run16 excluded from optimizer, fullnative180x648 transfer. Per-acquisition scalar normalization (not historical frozen Run12 norm), same deterministic rule at inference. CPU small-model leakage/common-init/flat/ROI geometry PASS; fullGPUpreflight NOT YET run. Prep18513779 FAILED after Run12 assets because old shared-manifest role marks allRun14 as transfer. Fixed experiment-local split, retained original role as provenance; old source revision archived. Corrected CPU_short2h prep18514012 RUNNING; only successful prep+coverage check dispatches3genericGPU5h jobs on3accounts. No actual new GPU IDs at09:57; do not claim newmodeltraining already started. Existing automatic-mask R18512579/586/587 RUNNING unchanged (~26/31/13% at09:55). These retain fixed queries and test mask replacement, not inpainting architecture. Lite HTML queued only after final training/inference, no new quality verdict. Claude handles cleanup; no deletions or unrelated-job changes. See memory/sessions/2026-09-25_pixel_readout_execution.md. This supersedes earlier no-scratch-augmentation/multiFOV-submission notes.

September25 10:00 EDT UPDATE — pixel-readout preparation18514012 COMPLETED successfully; data contracts verify264000examples/33000updates in allarms, all66000Run12frames twice in single-FOV arms and all66000frames of eachRun12/14 at least once in pooled arm. Run14automatic22masks from training mean, overlay visually inspected: many recognizable cell outlines, some dim/unannotated regions; no segmentation ground-truth certification. Run12automatic26. ACTUAL GPUjobs Q_aug18514157(60priority),pixel_run1218514158(60advanced),pixel_pool18514159(62priority), allPENDING QOSGrpGRES at lastcheck. FullGPUpreflight notyet executed; no newmodelqualityresults. Scratch automatic-maskR18512579/586/587 remainRUNNING, latest4800/5800/2600of15865 (~30/37/16%). No duplicate jobs/no unrelated changes. Corrected CPU preparation is DONE, superseding startup failure/pending notes below.

September25 10:01 EDT LIVE UPDATE: Q_aug18514157 and pixel_run1218514158 now RUNNING on L40S; both fullGPUpreflights PASSED (target/9x9ring exclusion with active same-frame head, nonzero temporal/current input sensitivity, finite fullFOVloss backward, nativeRun16width656). Fullmodel flatinteriorSD Q_aug1.22076normalized versus pixel0.0 at initialization; this is structural, not trained-result evidence. pixel_pool18514159 stillPENDINGQOSGrpGRES. All generic1GPU5h/no hardware constraints verified from scontrol, recorded submission_queue_audit.json. No architecture quality verdict yet. Supersedes earlier allthreepending snapshot.

- **PI intuition: explicit T + blind-spot(raw - T), Run12 00017 (2026-10-23)** — Frozen stage-A blind TimeSformer background T, residual r = raw - T, Laine blind-spot CNN (bs_radius 5, 9x9 blind square) trained on r alone (0.85 L1 + 0.15 L2; S2 adds 0.5 mean s^2; S0 = box5(r)), output T + s.
  - → NEGATIVE as built. Learned s keeps no spikes (one-ruler amp 0.113 / 0.073 vs shipped 0.960; T alone 0.034), learns a -110 ADU offset (L1 median of skewed r) plus scan-line stripes; FP@raw 3 sigma 0 but s is as large on silent cells as at real events (worst silent / own spike 8.8). box5(r) keeps spikes (0.951, 2/2, gate FP 13.5) but is a blur (d' 4.1 vs shipped 86.5). Shipped two-branch dominates.
  - `/scratch/vsp7230/Voltage_Denoising/key_results/experiments/intuition_20261023/RESULTS.md; jobs/intuition_20261023/`

- **Overlapping NMF footprints as cell-term targets, Run12 acq 17 (2026-11-01)** — mask-free footprint runs (fp_w_big, maskfree_tiny, mft_*, mft_dend_rep4) where several footprints cover one cell (ROI 7: 3-4, ROI 15: 2).
  - → NEGATIVE (artefact). Blotchy, blocky, frame-specific texture inside those cells on quiet frames; in-cell texture ROI 7 up to 290 vs hand-mask ctrl 78. One-ruler does not see it. FIX: merge footprints overlapping >20% (14 -> 9): dend_merged_rep4 ROI 7 texture 80, ROI 15 52; one-ruler .878 / bg 12.2 / d' 50 vs .956 / 10.4 / 66.5 unmerged, per-ROI spike-to-noise gain equal or better. Single seed.
  - `key_results/experiments/ablate_20261101/visual/{zoom_roi7_quiet.png, zoom_roi7_quiet_merged.png, perroi_speckle*.json}; jobs/ablate_20261101/merge_footprints.py`
- **ROI-count ablation, tiny ep2 recipe, ROI 7 held out (2026-11-01)** — hand ROIs 0/1/2/4/8/12/18/19 (two nested orders, ROI 15 first), mask-free stage A shared.
  - → MIXED. Held-out ROI 7 amp ~.6 (k1-4) -> ~.85 (k8) -> .88 (k18), .96 trained; d' plateaus by k 4-8. But a trained cell's own quiet ROI-trace noise rises ~2.5-3x (ROI 15 23 -> 66), so its spike-to-noise gain over raw falls (ROI 7 held out 1.5-2.3, trained 1.29). Untrained cells lose spikes (.27-.56 vs .62 no masks). Cell terms buy amplitude by passing frame-t noise (as the 2026-10-29 loss math predicted). No seed repeats.
  - `key_results/experiments/roicount_20261101/{roicount_summary.json, roicount_curves.png, perroi_noise.json}; jobs/roicount_20261101/`
- **Causal (past-only, t-8..t) window, tiny model (2026-11-01)** — --causal flag (dataset/train/infer), own causal stage A.
  - → MIXED, one seed each. Hand masks: bg 13.8 -> 18.7, d' 47 -> 30. Dendrite footprints: tie (.939 / 9.5 / 70.6 vs .956 / 10.4 / 66.5). Compute identical to symmetric; saves only the 9 ms future-frame wait at 440 Hz. Temporal branch alone: past-only keeps half the spike (amp .275 vs .526) at equal noise.
  - `key_results/experiments/ablate_20261101/runs/causal_*; realtime/bench_*.json`
- **Transformer patch 8 (vs 16) to keep dendrites, tiny model (2026-11-01)** — own patch-8 stage A; p8_hand, p8_dend_rep4.
  - → NEGATIVE. One-ruler ties; dendrite spike retention .505 vs .500 (hand), .380 vs .537 (dendrite footprints); 8-px seam lines 1.5-1.6 vs 1.26-1.29 (grid moves to 8 px); ~2x slower inference, ~3x slower training.
  - `key_results/experiments/ablate_20261101/dend_eval_p8.json; runs/p8_*`

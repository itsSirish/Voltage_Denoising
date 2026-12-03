# Off-the-shelf cell finding (CaImAn VolPy + CNMF-E) on Run12, and raw vs denoised — 2026-11-13 (Claude)

Professor's questions: (1) cell footprints from a standard tool instead of our spike-band NMF; (2) does cell finding on the
DENOISED movie find more cells than on the raw movie? Everything ran as cpu_short Slurm jobs (scripts in
`jobs/caiman_20261113/`, logs in `jobs/caiman_20261113/logs/`). Hand ROIs (`data/raw_runs/run12/roistack.tif`, 19 cells) were used
only for scoring, never to build or select footprints.

## Short answer

1. **Off-the-shelf tools do not give usable footprints for Run12.** VolPy (CaImAn's voltage pipeline, Mask R-CNN on mean + correlation
   images, demo settings) finds **1 cell** (hand ROI 7, IoU .90) on the 16 training recordings, 3 cells (ROIs 7, 12, 16) at a relaxed confidence .5 —
   precise outlines, no false positives, but 16-18 of 19 hand cells missed. CNMF-E (gSig 5, p 0, on the 31-frame high-passed movie, one fit per
   recording pooled with CaImAn's `register_multisession`) returns 251 components (126 seen in >= 2 recordings, 17 in >= 4), all compact ~70-px
   neuropil spots with point-like spike-band flashes; it covers **0-1 hand ROIs** (a fragment of ROI 7). No component of either tool spans two
   hand cells. Our spike-band NMF (9 footprints, 11 of 19 hand cells covered, 8 at IoU >= .3, median best IoU .25) is far better on this data.
   Footprint files in our format are written anyway (`train_footprints/`), not recommended for training.
2. **Raw vs denoised (acq 17)**: with our own NMF pipeline, yes — the denoised movies give more hand cells: after the border step
   5 -> 8 (hand19_rep4) / 8 (rc_k0, a model trained without any masks) hand ROIs, spiking cells 5 -> 7 / 6 of 8; after the full 9-footprint
   recipe 3 -> 9 / 11 covered (8 / 5 at IoU >= .3; rc_k0's count includes two multi-cell blobs). The extra components on the denoised movies
   are 1-2 non-soma regions with real raw events (one is also found on raw), not new cells. With the off-the-shelf tools the answer is no
   or barely: VolPy's default output is ROI 7 on all three movies (1 -> 1 / 1; at confidence .5: 2 -> 4 / 3), and CNMF-E finds no hand cell on
   raw and 0 / 3 partial ones on denoised, while producing more texture fragments on the denoised movies (24 -> 74 / 55).

## Setup

- Environment: new conda env `/scratch/vsp7230/miniconda3/envs/caiman` (conda-forge `caiman 1.13.2`, Python 3.11, numpy 2.4, torch 2.12 CPU),
  install job 23049135 (package cache on `$TMPDIR`). CaImAn 1.13 has no TensorFlow: VolPy's Mask R-CNN is now torchvision
  `maskrcnn_resnet50_fpn_v2` with CaImAn's weights `mrcnn_epoch_100.pt` (downloaded inside job 23051493 by `caiman.utils.utils.download_model`
  to `data/caiman_data/model/mask_rcnn`, 184 MB; torchvision's COCO backbone to `data/caiman_data/torch_home/`, 177 MB).
- Demo bug: `demos/general/demo_pipeline_voltage_imaging.py` calls `utils.mrcnn_inference(img=..., size_range=...)`, which in 1.13.2 resolves to
  the low-level model function (different signature). The intended wrapper `utils.mrcnn_inference_pytorch` was called instead; a replica that also
  keeps scores / unfiltered masks reproduces its count exactly (asserted).
- Data: Run12 session-aligned movies (180 x 468, 440 Hz, 4400 frames): training acq 1-16, held-out acq 17; denoised acq 17 from
  `ablate_20261101/runs/hand19_rep4` (hand masks of all 19 cells in training: circular for this question) and `ablate_20261101/runs/rc_k0`
  (no cell terms, no masks).

### Method A — VolPy segmentation (CaImAn's voltage pipeline), demo recipe unchanged
`volpy_summ.py`: mean image (`mean_image`, window 1000) + correlation image (`local_correlations_movie_offline`, 4-s windows, 1-s baseline removal,
max over windows), both z-scored, stacked [mean, mean, corr] -> Mask R-CNN, confidence >= 0.7, sqrt(area) 5-22 px (demo `size_range=[5,22]`).
Variant "conf05": confidence >= 0.5 and sqrt(area) 5-30 px (our cells are 15-25 px across, so up to ~500 px area; the demo cap of 22 px drops ROI 16).
Training: mean image = mean of the 16 per-acquisition means, corr = max over all 48 windows of the 16 movies. VolPy's spike extraction
(SpikePursuit) was not run: it takes ROIs as input and does not find cells.

### Method B — CNMF-E (CaImAn) on the high-passed movie
`cnmfe_fit.py`: hp = x - 31-frame running mean (the same spike band our NMF uses), C-order CaImAn memmap on `$TMPDIR`.
`method_init corr_pnr`, `center_psf True`, **gSig 5, gSiz 21** (CaImAn's default gSig 5; CNMF-E's gSiz = 4 gSig + 1 = 21 px ~ one cell diameter,
cells 15-25 px), `ring_size_factor 1.4`, `ssub_B 2`, `nb 0` (ring background), `merge_thr .7`, `rf None` (whole 180 x 468 field: small, no patch
seams), **p 0** (no calcium AR dynamics: spikes last 1-2 frames), `decay_time 0.004` (2-sample exceptionality window), `evaluate_components`
with the CNMF-E demo thresholds (min_SNR 3, rval_thr .85, no CNN). Support = CaImAn's 0.9-energy contour (`norm_nrg <= 0.9`, as `get_contours`),
weights = A on the support, sum 1; our border rule (drop if >= 15% of the support is within 8 px of the edge) applied as in `nmf_footprints_any.py`.
Primary set = "accepted_border" (passes evaluate_components and the border rule).

Thresholds: CaImAn's demo values (min_corr .8, min_pnr 10) are for calcium. On raw acq 17 the seed images give PNR max 10.0 and Cn 99th
percentile .77 (interior pixels), so the demo values admit essentially no seed pixel. Rule used (computed per movie, no masks; `seed_stats.json`, `cnmfe.json`):
**min_corr = median of the movie's own Cn image, min_pnr = 99th percentile of its own PNR image** ("B"). Sensitivity: "A" = min_pnr from a
sign-flip null (max PNR of -hp; Run12 spikes point up) and gSig 8 (CaImAn 1.13's docstring calls gSig the cell radius).
Training: one CNMF-E fit per acquisition (4400 frames each, the same setting as acq 17), pooled with CaImAn's
`register_multisession` (IoU + Hungarian, thresh_cost .7, max_dist 10, align_flag False since the movies are session-aligned); each
pooled map = mean of its matched per-acquisition maps; sets by reproducibility "repN" = found in >= N of 16 acquisitions. A single
70,400-frame fit was not run: the whole-field init holds ~4 copies of the movie (~95 GB), above the per-user cpu_short cap (120 GB / 32 CPUs
across all running jobs); per-session fits + `register_multisession` is CaImAn's own multi-session route and adds a reproducibility test.

### Method C — our spike-band NMF, unchanged scripts, on one movie
`nmf_acq17.sbatch`: `jobs/footprints_20261030/nmf_footprints_any.py` (K 30, thr .25, sigma 2.5, z 3, area + border filter; it refuses the test acq
unless it is the only recording, which it is here) -> `cell_filter.py` (ring contrast >= 1.2 on the movie's own mean image) -> `jobs/alldata_20261111/fp_any.py`
(dendrite z4 + merge). No copy of the script was needed: DATADIR/FILEPAT already take any movie. Reported after border ("border") and after
merge ("merged" = the recipe of the 9 training footprints).

### Scoring (`eval_fp.py`)
covered = some component covers >= 20% of the hand ROI's pixels; hand-pixel cover = |union of components and union of hand ROIs| / |union of hand ROIs|;
median best IoU over the 19 ROIs; "ROIs IoU >= .3" = cell-level match (a blob over several cells covers them but matches none);
"spans 2+" = one component covers >= 20% of two or more ROIs; extra = covers no ROI >= 20%. Cell evidence for every component, on RAW acq 17
(Task 2) or raw acq 1/6/11/16 (Task 1): mean-image ring contrast (= `cell_filter.py`) and spike-band events (support-average of the 31-frame
high-passed raw movie, robust z > 4.5); crops show the mean image and the raw event-triggered average (ETA) per component.
Spiking-in-acq-17 hand cells: ROIs 0, 4, 5, 6, 7, 8, 15, 17.

## Task 1 — training footprints (acq 1-16, no hand masks)

| footprint set | K | hand ROIs covered (>= 20%) | ROIs IoU >= .3 | hand-pixel cover | median best IoU | spans 2 hand cells | extra |
|---|---|---|---|---|---|---|---|
| our NMF merged 9 (reference, `ablate_20261101/footprints_dend_merged`) | 9 | 11 [0,1,2,3,5,7,8,12,14,15,16] | 8 | .61 | .25 | 2: #3 = ROIs 14+15, #5 = ROIs 1+2 | 0 |
| VolPy Mask R-CNN, demo (conf .7, size 5-22) | 1 | 1 [7] (IoU .90) | 1 | .05 | 0 | none | 0 |
| VolPy Mask R-CNN, conf .5, size 5-30 | 3 | 3 [7, 12, 16] (IoU .90/.86/.93) | 3 | .17 | 0 | none | 0 |
| CNMF-E per acq + register_multisession, found in >= 1 acq | 251 | 1 [7] (IoU .29) | 0 | .11 | .02 | none | 250 |
| same, found in >= 2 of 16 acqs | 126 | 1 [7] | 0 | .06 | 0 | none | 125 |
| same, found in >= 3 | 47 | 1 [7] | 0 | .04 | 0 | none | 46 |
| same, found in >= 4 | 17 | 0 | 0 | .01 | 0 | none | 17 |

(CNMF-E per acquisition: 64-100 components, 15-39 accepted+border, 3-5 min each; union histogram of reproducibility: 125 found in 1 acq,
79 in 2, 30 in 3, 11 in 4, 6 in 5, none in more. The "all components + border" union, rep >= 2: 190 components, still only ROI 7.)

- **VolPy (the voltage tool)**: on the 16-recording summary it accepts 1 cell (ROI 7) at its default confidence, 3 (ROIs 7, 12, 16) at .5; masks
  are clean single-cell outlines (IoU .86-.93), no extras, but 16-18 of 19 hand cells are missed. Only 2 of its 11 raw detections score >= .7
  (best .91); the network (trained on 1P voltage summary images) does not respond to most of our 2P ring-shaped somata, and the
  correlation channel of raw Run12 is dominated by horizontal scan-line stripes (`volpy/train/summary.png`).
- **CNMF-E**: hundreds of compact ~60-80 px spots, concentrated in the dim neuropil between the somata (left-centre and below ROIs 12-15); invisible
  in the mean image (ring contrast ~.9-1.0); their raw ETAs are point-like (3-8 px) flashes at fixed places, some recurring in 4-5 of 16 recordings.
  The only hand cell it touches is ROI 7, as a fragment (rep4 #13: the lower part of ROI 7; its ETA lights up the whole of ROI 7, 19 events, z 12).
  These may be neurite cross-sections or reconstruction artifacts, but they are not the somata; as training footprints they would put the
  cell terms on neuropil specks.
- **No component spans two hand cells** in either tool (our NMF has two such footprints).
- Formats written (uint8 roistack K x 180 x 468, float32 weights summing to 1 per footprint; `train_footprints/shapes.txt` checks them as
  `tifffile.imread` returns them): `train_footprints/volpy_demo` (1), `volpy_conf05_s5_30` (3), `cnmfe_union_rep2` (126), `cnmfe_union_rep4` (17).
  None is a sensible replacement for the 9 NMF footprints (1-3 cells, or specks). Not used for training.
- Figures: `eval_task1/overlay.png` (all sets on the 16-recording mean image, hand ROIs dashed yellow), `eval_task1/crops_<set>.png`,
  `volpy/train/summary.png` (VolPy mean/corr images, CNMF-E PNR/Cn and sign-flip nulls).

## Task 2 — acq 17: raw vs denoised (same pipelines)

Headline (covered = >= 20% of the ROI; "IoU>=.3" = cell-level match; spiking cells = 0,4,5,6,7,8,15,17; hand19_rep4 saw all 19 hand masks in
training, rc_k0 saw none):

| pipeline (on one 4400-frame movie) | raw acq 17 | denoised hand19_rep4 | denoised rc_k0 (no masks) |
|---|---|---|---|
| VolPy Mask R-CNN, demo (conf .7, size 5-22) | 1 comp: ROI 7 (IoU .90) | 1: ROI 7 (.91) | 1: ROI 7 (.90) |
| VolPy Mask R-CNN, conf .5, size 5-30 | 2: ROIs 7, 16 | 4: ROIs 7, 12, 14, 16 | 3: ROIs 7, 12, 16 |
| CNMF-E gSig 5, rule B, accepted+border | 24 comps, 0 ROIs | 74 comps, 0 ROIs | 55 comps, 3 ROIs (1, 3, 7; IoU < .3) |
| our NMF after border (13/16/9 maps) | 13 comps, 5 ROIs (0,6,7,8,15), 5 IoU>=.3 | 16, 8 ROIs (0,4,5,6,7,8,15,16), 8 IoU>=.3 | 9, 8 ROIs (0,5,6,7,8,14,15,16), 7 IoU>=.3 |
| our NMF merged (the 9-footprint recipe) | 6 comps, 3 ROIs (7, 8, 15) | 12, 9 ROIs, 8 IoU>=.3 | 9, 11 ROIs, but 5 IoU>=.3 (blobs over 0+1+2+4 and 7+13) |
| spiking-17 cells found, VolPy demo / NMF border / NMF merged | 1 / 5 / 3 of 8 | 1 / 7 / 7 of 8 | 1 / 6 / 7 of 8 |

What the extra components are (crops in `eval_*/crops_<set>.png`, top = mean image, bottom = raw spike-band ETA):
- VolPy: no extras in any movie; every detection is a hand cell with IoU .83-.92 (precise but very low recall).
- CNMF-E raw: 24 accepted (59 in all) ~45-px spots, none on a hand cell, none visible in the mean image (ring contrast .90-1.14);
  their raw ETAs are 3-6 px point flashes (1-10 events z > 4.5, peak z 5.7-11.5): point-like transients (small neurites or reconstruction artifacts; not somata).
  The PNR image of raw acq 17 is speckled with exactly these dots; the hand cells' spikes are not the PNR maxima.
- CNMF-E denoised: 74 / 55 irregular ~40-px texture fragments, mostly in dim regions (left edge, lower right) — the denoisers' spike-band
  texture; 3-5 of them sit on bright structure (ring contrast >= 1.2) but none is a whole cell. rc_k0's 3 "covered" ROIs are partial (IoU .23-.29).
- Our NMF: the extras are (i) raw merged #3/#5 = two ~100-px fragments of ROI 7 (each covers 11-12% of it, 46-52% of their pixels lie in it);
  (ii) one ~800-1200-px region in the dark area left of ROI 5/6 (hand19_rep4 #1, rc_k0 #5, and also raw border #2 before the cell filter dropped it):
  invisible in the mean image (ring contrast 1.03-1.13) but with 10-12 raw events (z up to 9) and a filled blob in the raw ETA -> a real
  spiking source without a visible soma (out-of-focus cell or neuropil patch), present in raw too, so not created by denoising;
  (iii) 1-2 dim ~200-500 px regions with 3-4 raw events. None of the denoised-only extras is a hand-cell-like ring soma.

Sensitivity of CNMF-E (accepted+border):

| CNMF-E variant | raw acq 17 | hand19_rep4 | rc_k0 |
|---|---|---|---|
| gSig 5, rule B (primary: min_corr = Cn median, min_pnr = PNR p99) | 24 comps, 0 ROIs | 74, 0 | 55, 3 [1,3,7] (none IoU >= .3) |
| gSig 5, rule A (min_pnr = max PNR of the sign-flipped movie) | 12, 0 | 0 (threshold 108.9 > every pixel) | 0 (69.9) |
| gSig 8, rule B | 4, 1 [7] (IoU >= .3) | 66, 1 [16] | 52, 3 [0,1,7] (1 IoU >= .3) |

Per-movie thresholds (rule B): raw min_corr .714 / min_pnr 6.07; hand19_rep4 .875 / 57.9; rc_k0 .853 / 46.4 (`cnmfe/acq17/*/cnmfe.json`).
No variant finds more than 1 hand cell on raw or more than 1 at IoU >= .3 on either denoised movie.

Reading:
- **Our NMF finds more hand cells on the denoised movies**: after the border step 5 -> 8 -> 8 hand ROIs (raw -> hand19_rep4 -> rc_k0; cell-level
  IoU >= .3: 5 -> 8 -> 7), spiking cells 5 -> 7 -> 6 of 8. rc_k0 never saw a mask, so this is not only circularity. After the full recipe the
  gap is larger (3 -> 9 -> 11 covered) partly because the cell filter uses each movie's own mean image: on raw it drops 6 of 13 maps (contrast
  < 1.2), on the denoised movies 1 of 16 / 0 of 9. rc_k0's merged count (11) is inflated by two multi-cell blobs (0+1+2+4, 7+13).
- **VolPy is unchanged by denoising at its default threshold** (ROI 7 only); at confidence .5 it gains ROIs 12 and 14 on the denoised
  movies (2 -> 4 / 3). Its correlation image on raw Run12 is dominated by horizontal line stripes (`volpy/raw17/summary.png`), and the
  network then sees essentially the mean image; on the denoised movies the stripes fade and cells appear in the corr image, but Mask R-CNN
  still accepts almost nothing.
- **CNMF-E does not find these cells on raw or denoised movies** with standard settings: on raw its seeds are point flashes, on denoised its
  noise model breaks (FFT noise estimate tiny, PNR 20-100 everywhere, both signs: the sign-flip rule A gives 0 components on both denoised movies).
  More CNMF-E components on denoised movies (74 / 55 vs 24) are texture fragments, not cells.

## Files
- Scripts: `jobs/caiman_20261113/` — `install.sbatch` (env), `volpy_summ.py` + `summ.sbatch` (VolPy + seed images), `cnmfe_fit.py` +
  `cnmfe.sbatch` / `cnmfe_rest.sbatch` + `cnmfe_tasks.txt` (CNMF-E fits), `union_train.py` + `union.sbatch` (multisession pooling),
  `nmf_acq17.sbatch` (our NMF on acq 17), `eval_fp.py` + `eval.sbatch` (scoring + figures), `summarize.py` + `summarize.sbatch` (tables).
- Jobs: install 23049135; NMF 23049390; VolPy 23051493; CNMF-E 23052158 (task 1), 23052740 (2-8), 23056030 (9-20), 23061396 (21-25);
  union 23061420; evals 23050006 (NMF acq 17), 23053606 (VolPy acq 17), 23055217 (CNMF-E acq 17), 23062364 (CNMF-E sensitivity), 23061421 (task 1); tables 23062366.
- Outputs here: `tables.md` (all score tables incl. ring-contrast / raw-event columns for extras), `eval_task1/`, `eval_task2_volpy/`,
  `eval_task2_cnmfe/`, `eval_task2_cnmfe_sens/`, `eval_nmf_acq17/` (each: `overlay.png`, `crops_<set>.png`, `eval.json`),
  `volpy/<set>/` (summary images, `summary.png`, `mrcnn_all.npz` with all detections and scores, roistacks), `cnmfe/acq17/*`, `cnmfe/train/*`,
  `cnmfe/train_union_{accepted,all}_border/`, `nmf_acq17/{raw,hand19_rep4,rc_k0}/` (nmf_K30 -> cell1.2 -> fp/dend_z4_merged),
  `train_footprints/` (roistack + weights per set, `shapes.txt`).
- Not done / limits: VolPy SpikePursuit (needs ROIs; irrelevant to cell finding); a single 70,400-frame CNMF-E fit (memory cap, see Method B);
  any parameter search against hand ROIs (deliberately not done). `eval_test_raw17_cnmfe/` is an early duplicate of `eval_task2_cnmfe` (raw).

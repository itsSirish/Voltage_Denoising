# hand vs nmf vs no masks

**Question.** Which cell masks should training use: hand-drawn, automatic NMF (co-firing) footprints, or none?

**Result.** run12, held-out acquisition 17 (33 spikes). Background noise σ / spike height kept / d′: no masks 33.9 / 0.62 / 12.8 · hand 10.4 / 0.90 / 59.7 · NMF co-firing 9.1 / 0.95 / 76.8 (raw 552 / 1.00 / 1.27).

**How.** models: models/run12/{hand_masks,nmf_masks,no_masks}/. Re-run: sbatch code/pipelines/train_run12_ablation.sbatch with VD_NAME/VD_MASK/VD_ER (see code/pipelines/submit_run12_ablations_20261101.sh)

## Files
- `denoised_run12_acq17_hand_masks.tif`
- `denoised_run12_acq17_nmf_cofiring_masks.tif`
- `denoised_run12_acq17_no_masks.tif`
- `scores_run12_acq17_hand_masks.json`
- `scores_run12_acq17_nmf_cofiring_masks.json`
- `scores_run12_acq17_no_masks.json`
- `spike_shape_run12_acq17_hand_masks.json`
- `spike_shape_run12_acq17_nmf_cofiring_masks.json`
- `spike_shape_run12_acq17_no_masks.json`

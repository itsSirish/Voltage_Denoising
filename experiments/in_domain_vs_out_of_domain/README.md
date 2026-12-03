# in domain vs out of domain

**Question.** Do masks on some cells help cells that have no mask (out of domain) as much as the cell's own mask (in domain)?

**Result.** Masks on other cells: spike shape 0.73 → 0.93 and peak at the right frame 0.38 → 0.85 (p < 0.001); spike height 0.76 → 0.79 (n.s.); own mask 0.92. 46 runs + 13 ROI-count runs (scores_per_run/).

**How.** mask_stats.* = statistics; roi_count_* = how many masked cells; the example movie has masks on all cells except ROI 7. Re-run: sbatch code/pipelines/train_run12_ablation.sbatch with VD_NAME/VD_MASK/VD_ER (see code/pipelines/submit_run12_ablations_20261101.sh)

## Files
- `denoised_run12_acq17_masks_on_other_cells_example.tif`
- `mask_stats.json`
- `mask_stats.png`
- `mask_stats.svg`
- `mask_stats_units.json`
- `roi_count_curves.png`
- `roi_count_plan.json`
- `roi_count_summary.json`
- `roi_event_counts.json`
- `scores_per_run`
- `scores_run12_acq17_masks_on_other_cells_example.json`
- `spike_shape_run12_acq17_masks_on_other_cells_example.json`

# kernel 3x3 vs 5x5

**Question.** Is a 3 × 3 first-layer filter enough in the spatial branch?

**Result.** Layer-1 5 × 5 (hand masks): σ 12.4, height 0.91, d′ 49.9 vs 3 × 3: 10.4 / 0.90 / 59.7 → no gain (single run; the 3 × 3 control rerun was cancelled).

**How.** models: models/run12/variants/kernel_5x5/. Re-run: code/pipelines/submit_kernel_5x5.sh; code/experiments/kernel_3x3_vs_5x5/check_blindspot_5x5.py proves the blind spot holds.

## Files
- `__pycache__`
- `check_blindspot_5x5.py`
- `denoised_run12_acq17_layer1_5x5_hand_masks.tif`
- `scores_run12_acq17_layer1_5x5_hand_masks.json`
- `spike_shape_run12_acq17_layer1_5x5_hand_masks.json`

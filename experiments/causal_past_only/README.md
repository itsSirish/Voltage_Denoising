# causal past only

**Question.** Can DenCell run in real time, predicting frame t from past frames only (t−8 … t−1)?

**Result.** Past-only with NMF masks: σ 9.7, height 1.04, d′ 77.5 (as good as the symmetric model); with hand masks: 18.7 / 0.82 / 29.7. repeat_scores/ = seed repeats.

**How.** models: models/run12/variants/past_only/. Re-run: sbatch code/pipelines/train_run12_ablation.sbatch with VD_NAME/VD_MASK/VD_ER (see code/pipelines/submit_run12_ablations_20261101.sh) with VD_CAUSAL=1

## Files
- `denoised_run12_acq17_past_only_hand_masks.tif`
- `denoised_run12_acq17_past_only_nmf_masks.tif`
- `repeat_scores`
- `scores_run12_acq17_past_only_hand_masks.json`
- `scores_run12_acq17_past_only_nmf_masks.json`
- `spike_shape_run12_acq17_past_only_hand_masks.json`
- `spike_shape_run12_acq17_past_only_nmf_masks.json`

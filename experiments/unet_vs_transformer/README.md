# unet vs transformer

**Question.** Is the transformer temporal branch better than a SUPPORT-style U-Net?

**Result.** U-Net (hand / NMF): σ 31.4 / 30.7 vs transformer 10.4 / 9.1 → about 3× noisier background at similar spike height.

**How.** models: models/run12/variants/unet_temporal/

## Files
- `denoised_run12_acq17_unet_hand_masks.tif`
- `denoised_run12_acq17_unet_nmf_masks.tif`
- `scores_by_stage.json`
- `scores_run12_acq17_unet_hand_masks.json`
- `scores_run12_acq17_unet_nmf_masks.json`
- `spike_shape_run12_acq17_unet_hand_masks.json`
- `spike_shape_run12_acq17_unet_nmf_masks.json`
- `transformer_vs_unet.png`
- `transformer_vs_unet.svg`

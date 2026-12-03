# cellpose masks

**Question.** Does the earlier big model trained with automatic Cellpose masks work?

**Result.** Denoised movies of the September big model trained with Cellpose masks (run11, run12, run16). Not yet scored on the run12 ruler.

**How.** masks: `code/masks/cellpose_masks.py`; training: `code/pipelines/submit_cellpose_big_model.sbatch` → `train_cellpose_big_model.sbatch`; models: models/{run11,run12,run16}/cellpose_masks/; masks: data/run12/masks/cellpose_masks.tif

## Files
- `denoised_run11_acq17_cellpose_masks_big_model.tif`
- `denoised_run12_acq17_cellpose_masks_big_model.tif`
- `denoised_run16_acq17_cellpose_masks_big_model.tif`

# final model all recordings

**Question.** DenCell with NMF co-firing masks on every recording.

**Result.** Two recipes: 11 Nov (per-recording movies + scores) and 23 Nov all-data (scores by epoch). Neither is settled as final: 23 Nov is noisier on run11/12/14 and is unscored on V1 330/440 Hz and not run on run16 / V1 880 Hz.

**How.** Re-run: code/pipelines/train_all_recordings.sbatch (DS=<recording>, settings in code/pipelines/recordings.sh)

## Files
- `denoised_run11_acq17_nmf_recipe_20261111.tif`
- `denoised_run14_acq17_nmf_recipe_20261111.tif`
- `denoised_run16_acq17_nmf_recipe_20261111.tif`
- `denoised_v1_330_acq06_nmf_recipe_20261111.tif`
- `denoised_v1_440_acq01_hand_masks.tif`
- `denoised_v1_440_acq01_nmf_recipe_20261111.tif`
- `denoised_v1_608_acq02_nmf_recipe_20261111.tif`
- `denoised_v1_880hz_acq03_nmf_dendrite_masks.tif`
- `scores_run11_alldata_recipe_epoch2.json`
- `scores_run11_alldata_recipe_epoch5.json`
- `scores_run11_alldata_recipe_epoch9.json`
- `scores_run11_nmf_recipe_20261111.json`
- `scores_run12_alldata_recipe_epoch2.json`
- `scores_run12_alldata_recipe_epoch5.json`
- `scores_run12_alldata_recipe_epoch9.json`
- `scores_run14_alldata_recipe_epoch2.json`
- `scores_run14_alldata_recipe_epoch5.json`
- `scores_run14_alldata_recipe_epoch9.json`
- `scores_run14_nmf_recipe_20261111.json`
- `scores_run16_nmf_recipe_20261111.json`
- `scores_v1_330_nmf_recipe_20261111.json`
- `scores_v1_440_hand_masks.json`
- `scores_v1_440_nmf_recipe_20261111.json`
- `scores_v1_608_alldata_recipe_epoch3.json`
- `scores_v1_608_alldata_recipe_epoch5.json`
- `scores_v1_608_alldata_recipe_epoch9.json`
- `scores_v1_608_nmf_recipe_20261111.json`
- `scores_v1_880hz_nmf_dendrite_masks.json`
- `summary_nmf_recipe_20261111.json`
- `summary_nmf_recipe_20261111.md`

# dataset table for the mask-free pipeline: DATA dir, file pattern, stage name, training acqs, test acq, evaluation roistack, existing baseline(s)
R=/scratch/vsp7230/Voltage_Denoising;  A16=00001,00002,00003,00004,00005,00006,00007,00008,00009,00010,00011,00012,00013,00014,00015,00016
case ${DS:?} in
  v1_880) DATA=$R/data/v1_rates/recon; PAT='recon_{acq}_adaptive.tif'; STAGE=adaptive; ACQS=00003; TEST=00003; ROIS=$R/data/v1_rates/masks/hand_masks_880Hz_00003.tif
          BASE="stageA=$R/archive/experiments/1_final_model/2026-10-28_v1_frame_rates/outputs/880Hz_00003_stageA_denoised.tif stageB_masks=$R/archive/experiments/1_final_model/2026-10-28_v1_frame_rates/outputs/880Hz_00003_stageB_denoised.tif fs_masks=$R/archive/experiments/1_final_model/2026-10-28_v1_frame_rates/outputs/fix3_20261029/880Hz_00003_fs_stageB_denoised.tif"
          INITA=$R/models/v1_880hz/stage_A/big_A_20261028; MODE=perrec;;
  v1_608) DATA=$R/data/v1_rates/recon; PAT='recon_{acq}_adaptive.tif'; STAGE=adaptive; ACQS=00002; TEST=00002; ROIS=$R/data/v1_rates/masks/hand_masks_608Hz_00002.tif
          BASE="stageA=$R/archive/experiments/1_final_model/2026-10-28_v1_frame_rates/outputs/608Hz_00002_stageA_denoised.tif stageB_masks=$R/archive/experiments/1_final_model/2026-10-28_v1_frame_rates/outputs/608Hz_00002_stageB_denoised.tif"
          INITA=$R/models/v1_608hz/stage_A/big_A_20261028; MODE=perrec;;
  run11)  DATA=$R/data/run11/recon; PAT='recon_{acq}_adaptive.tif'; STAGE=adaptive; ACQS=$A16; TEST=00017; ROIS=$R/data/run11/masks/hand_masks.tif
          BASE="perrec_cellpose=$R/experiments/cellpose_masks/denoised_run11_acq17_cellpose_masks_big_model.tif"; MODE=tiny16;;
  run14)  DATA=$R/data/run14/recon; PAT='recon_{acq}_adaptive_yfloor.tif'; STAGE=adaptive_yfloor; ACQS=$A16; TEST=00017; ROIS=$R/data/run14/masks/hand_masks.tif; BASE=""; MODE=tiny16;;
  run16)  DATA=$R/data/run16/recon; PAT='recon_{acq}_adaptive_yfloor.tif'; STAGE=adaptive_yfloor; ACQS=$A16; TEST=00017; ROIS=$R/data/run16/masks/hand_masks.tif
          BASE="perrec_cellpose=$R/experiments/cellpose_masks/denoised_run16_acq17_cellpose_masks_big_model.tif"; MODE=tiny16;;
  *) echo "bad DS"; exit 1;;
esac
FD=$R/experiments/new_runs/footprints_nmf/${DS}_K30_s2.5_cellonly   # cell-contrast filtered (cell_filter.py, >= 1.2x the surrounding ring in the training mean image)

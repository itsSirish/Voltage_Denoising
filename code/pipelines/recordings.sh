# 2026-11-23 best model on all lab data: dataset table (sourced). Extends experiments/1_final_model/2026-11-11_nmf_recipe_all_data/scripts/ds.sh with run12 and v1_880.
R=/scratch/vsp7230/Voltage_Denoising; TI=$R/archive/data/training_inputs; V1=$TI/data_v1_rates_20261028; RR=$R/archive/data/raw_runs; FA=$R/archive/experiments/1_final_model/2026-11-11_nmf_recipe_all_data/outputs/fp
A16=00001,00002,00003,00004,00005,00006,00007,00008,00009,00010,00011,00012,00013,00014,00015,00016
BSZ=8; EA=""; INITA=""
case ${DS:?} in
  run12)  DATA=$R/data/run12/recon; PAT='recon_{acq}_adaptive_yfloor.tif'; STAGE=adaptive_yfloor; ACQS=$A16; TEST=00017; ROIS=$R/data/run12/masks/hand_masks.tif
          MODE=tiny16; EA=run12/stage_A/tiny_A_20261030; DENDZ=$R/archive/experiments/4_cell_masks/2026-10-30_nmf_footprints/outputs/run12_dend_z4;;
  run11)  DATA=$R/data/run11/recon; PAT='recon_{acq}_adaptive.tif'; STAGE=adaptive; ACQS=$A16; TEST=00017; ROIS=$R/data/run11/masks/hand_masks.tif
          MODE=tiny16; EA=run11/stage_A/tiny_A_20261030; DENDZ=$FA/run11/dend_z4;;
  run14)  DATA=$R/data/run14/recon; PAT='recon_{acq}_adaptive_yfloor.tif'; STAGE=adaptive_yfloor; ACQS=$A16; TEST=00017; ROIS=$R/data/run14/masks/hand_masks.tif
          MODE=tiny16; EA=run14/stage_A/tiny_A_20261030; DENDZ=$FA/run14/dend_z4;;
  run16)  DATA=$R/data/run16/recon; PAT='recon_{acq}_adaptive_yfloor.tif'; STAGE=adaptive_yfloor; ACQS=$A16; TEST=00017; ROIS=$R/data/run16/masks/hand_masks.tif
          MODE=tiny16; EA=run16/stage_A/tiny_A_20261030; DENDZ=$FA/run16/dend_z4;;
  v1_330) DATA=$R/data/v1_rates/recon; PAT='recon_{acq}_adaptive.tif'; STAGE=adaptive; ACQS=00006; TEST=00006; ROIS=$R/data/v1_rates/masks/hand_masks_330Hz_00006.tif
          MODE=perrec; INITA=$R/models/v1_330hz/stage_A/big_A_20261028; BSZ=4; DENDZ=$FA/v1_330/dend_z4;;
  v1_440) DATA=$R/data/v1_rates/recon; PAT='recon_{acq}_adaptive.tif'; STAGE=adaptive; ACQS=00001; TEST=00001; ROIS=$R/data/v1_rates/masks/hand_masks_440Hz_00001.tif
          MODE=perrec; INITA=$R/models/v1_440hz/stage_A/big_A_20261028; DENDZ=$FA/v1_440/dend_z4;;
  v1_608) DATA=$R/data/v1_rates/recon; PAT='recon_{acq}_adaptive.tif'; STAGE=adaptive; ACQS=00002; TEST=00002; ROIS=$R/data/v1_rates/masks/hand_masks_608Hz_00002.tif
          MODE=perrec; INITA=$R/models/v1_608hz/stage_A/big_A_20261028; DENDZ=$FA/v1_608/dend_z4;;
  v1_880) DATA=$R/data/v1_rates/recon; PAT='recon_{acq}_adaptive.tif'; STAGE=adaptive; ACQS=00003; TEST=00003; ROIS=$R/data/v1_rates/masks/hand_masks_880Hz_00003.tif
          MODE=perrec; INITA=$R/models/v1_880hz/stage_A/big_A_20261028; DENDZ=$R/archive/experiments/1_final_model/2026-11-02_880hz_dendrites/outputs/v1_880_dend_z4;;
  *) echo "bad DS=$DS"; exit 1;;
esac
O=$R/experiments/new_runs/all_recordings; FPC=$R/data/${DS%%_*}; case $DS in run*) FPC=$R/data/$DS/masks;; v1_*) FPC=$R/data/v1_rates/masks;; esac   # [2026-12-03] co-firing footprints live with the data
true

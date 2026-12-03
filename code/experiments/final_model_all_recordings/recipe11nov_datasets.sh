# 2026-11-11 "current recipe on all data": dataset table (sourced). Current recipe = the Run12 / 880 winners of 11-01..11-03:
#   spike-band NMF K30 (thr .25, blur 2.5, z 3) -> border rule (in nmf_footprints_any) -> cell filter 1.2 -> dendrite z>4 (unblurred maps,
#   all training recordings) -> merge >20% overlap -> two-branch denoiser A (blind) -> A2 (bs 2, pixel loss) -> B (bs 5, cell terms on the
#   merged footprints, event_repeat 4) -> infer test recording -> one-ruler score with hand ROIs (evaluation only).
# Already done with exactly this recipe (not re-run): Run12 (ablate_20261101/runs/dend_merged_rep4), v1_880 (dend880_20261102/runs/dend_merged_rep4).
R=/scratch/vsp7230/Voltage_Denoising;  V1=$R/data/v1_rates/recon
FPX=$R/experiments/new_runs/footprints_nmf; VR=$R/archive/experiments/1_final_model/2026-10-28_v1_frame_rates/outputs; EP=$R/experiments/new_runs/cellpose_big_model
A16=00001,00002,00003,00004,00005,00006,00007,00008,00009,00010,00011,00012,00013,00014,00015,00016
BSZ=8; BASE=""; EA=""; INITA=""
MERGED_OVR=""; A2CUR=""; CELLD_OVR=""
case ${DS:?} in
  run12)  DATA=$R/data/run12/recon; PAT='recon_{acq}_adaptive_yfloor.tif'; STAGE=adaptive_yfloor; ACQS=$A16; TEST=00017; ROIS=$R/data/run12/masks/hand_masks.tif
          MODE=tiny16; EA=run12/stage_A/tiny_A_20261030
          MERGED_OVR=$R/archive/experiments/3_ablations/2026-11-01_tiny_pipeline_ablations/outputs/footprints_dend_merged; A2CUR=run12/nmf_masks/tiny_A2_20261101
          CELLD_OVR=$FPX/run12_K30_s2.5_cellonly;;
  run11)  DATA=$R/data/run11/recon; PAT='recon_{acq}_adaptive.tif'; STAGE=adaptive; ACQS=$A16; TEST=00017; ROIS=$R/data/run11/masks/hand_masks.tif
          MODE=tiny16; EA=run11/stage_A/tiny_A_20261030; BASE="perrec_cellpose=$EP/pr_run11_00017_denoised.tif";;
  run14)  DATA=$R/data/run14/recon; PAT='recon_{acq}_adaptive_yfloor.tif'; STAGE=adaptive_yfloor; ACQS=$A16; TEST=00017; ROIS=$R/data/run14/masks/hand_masks.tif
          MODE=tiny16; EA=run14/stage_A/tiny_A_20261030;;
  run16)  DATA=$R/data/run16/recon; PAT='recon_{acq}_adaptive_yfloor.tif'; STAGE=adaptive_yfloor; ACQS=$A16; TEST=00017; ROIS=$R/data/run16/masks/hand_masks.tif
          MODE=tiny16; EA=run16/stage_A/tiny_A_20261030; BASE="perrec_cellpose=$EP/pr_run16_00017_denoised.tif";;
  v1_330) DATA=$V1; PAT='recon_{acq}_adaptive.tif'; STAGE=adaptive; ACQS=00006; TEST=00006; ROIS=$R/data/v1_rates/masks/hand_masks_330Hz_00006.tif
          MODE=perrec; INITA=$R/models/v1_330hz/stage_A/big_A_20261028; BSZ=4
          BASE="stageA=$VR/330Hz_00006_stageA_denoised.tif stageB_masks=$VR/330Hz_00006_stageB_denoised.tif";;
  v1_440) DATA=$V1; PAT='recon_{acq}_adaptive.tif'; STAGE=adaptive; ACQS=00001; TEST=00001; ROIS=$R/data/v1_rates/masks/hand_masks_440Hz_00001.tif
          MODE=perrec; INITA=$R/models/v1_440hz/stage_A/big_A_20261028
          BASE="stageA=$VR/440Hz_00001_stageA_denoised.tif stageB_masks=$VR/440Hz_00001_stageB_denoised.tif";;
  v1_608) DATA=$V1; PAT='recon_{acq}_adaptive.tif'; STAGE=adaptive; ACQS=00002; TEST=00002; ROIS=$R/data/v1_rates/masks/hand_masks_608Hz_00002.tif
          MODE=perrec; INITA=$R/models/v1_608hz/stage_A/big_A_20261028
          BASE="stageA=$VR/608Hz_00002_stageA_denoised.tif stageB_masks=$VR/608Hz_00002_stageB_denoised.tif";;
  *) echo "bad DS=$DS"; exit 1;;
esac
O=$R/experiments/new_runs/recipe11nov; FPD=$O/fp/$DS; MERGED=$FPD/dend_z4_merged
NMFD=$FPX/${DS}_K30_s2.5; CELLD=$FPX/${DS}_K30_s2.5_cellonly          # existing 10-30 sets are reused where they exist
[ -f $NMFD/footprints_roistack.tif ] || { NMFD=$FPD/nmf_K30; CELLD=$FPD/cell12; }   # v1_330 / v1_440: built here
OLDMF=$FPX/runs/maskfree_${DS}_cell/denoised_${TEST}.tif
[ -n "$MERGED_OVR" ] && MERGED=$MERGED_OVR
[ -n "$CELLD_OVR" ] && CELLD=$CELLD_OVR
CURD=$O/runs/cur_${DS}/denoised_${TEST}.tif; [ $DS = run12 ] && CURD=$R/archive/experiments/3_ablations/2026-11-01_tiny_pipeline_ablations/outputs/runs/dend_merged_rep4/denoised_00017_ep2.tif                 # 10-30 mask-free run (K30 cell-filtered blobs, no dendrites/merge, ER 0)
true   # ds.sh is sourced under set -e: always end on success (2026-11-12: a trailing false test made `source` fail silently)

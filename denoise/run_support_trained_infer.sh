#!/bin/bash
set -e
PY=/scratch/vsp7230/miniconda3/envs/torch121/bin/python
D=/scratch/vsp7230/Voltage_Denoising/denoise
$PY $D/infer_support.py \
  --data_file $D/data/aligned_to_session/acq_00011.tif \
  --model_file $D/results_support/saved_models/vd_a2s/model_19.pth \
  --output_file $D/results/support_trained_00011.tif \
  --bs_size 3 --batch_size 16 --mid_channels 64 128 256 512 1024

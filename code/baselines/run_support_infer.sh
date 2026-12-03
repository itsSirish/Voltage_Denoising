#!/bin/bash
set -e
PY=/scratch/vsp7230/miniconda3/envs/torch121/bin/python
D=/scratch/vsp7230/Voltage_Denoising/archive/code/baselines_other/wrappers_and_rest
$PY $D/infer_support.py \
  --data_file $D/data/aligned_to_session/acq_00011.tif \
  --model_file $D/SUPPORT/src/GUI/trained_models/zebrafish_voltage.pth \
  --output_file $D/results/support_pretrained_00011.tif \
  --bs_size 1 --batch_size 16

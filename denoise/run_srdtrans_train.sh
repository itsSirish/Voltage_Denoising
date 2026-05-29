#!/bin/bash
set -e
PY=/scratch/vsp7230/miniconda3/envs/torch121/bin/python
D=/scratch/vsp7230/Voltage_Denoising/denoise
cd $D/SRDTrans
export PYTHONPATH=$D/SRDTrans:$D/SRDTrans/SRDTrans:$PYTHONPATH
$PY train.py \
  --datasets_path $D/SRDTrans/datasets \
  --datasets_folder vd \
  --n_epochs 20 --GPU 0 \
  --patch_x 128 --patch_t 128 \
  --pth_path $D/results_srdtrans/pth \
  --output_path $D/results_srdtrans/results
echo "SRDTrans training done"

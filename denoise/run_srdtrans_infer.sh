#!/bin/bash
set -e
PY=/scratch/vsp7230/miniconda3/envs/torch121/bin/python
D=/scratch/vsp7230/Voltage_Denoising/denoise
cd $D/SRDTrans
export PYTHONPATH=$D/SRDTrans:$D/SRDTrans/SRDTrans:$PYTHONPATH
# isolate the latest checkpoint (E_04) into its own folder so test.py runs just that one
CKDIR=$(ls -td $D/SRDTrans/pth/vd_* | head -1)
mkdir -p $D/SRDTrans/pth/vd_e04
LATEST=$(ls -t $CKDIR/E_*.pth | head -1)
cp -f "$LATEST" $D/SRDTrans/pth/vd_e04/
echo "using checkpoint: $LATEST"
$PY test.py \
  --denoise_model vd_e04 \
  --datasets_path $D/SRDTrans/datasets --datasets_folder vd \
  --pth_path $D/SRDTrans/pth \
  --output_path $D/results_srdtrans/test \
  --patch_x 128 --patch_t 128 --GPU 0 --test_datasize 100000
echo "SRDTrans inference done -> results_srdtrans/test"

#!/bin/bash
set -e
PY=/scratch/vsp7230/miniconda3/envs/torch121/bin/python
D=/scratch/vsp7230/Voltage_Denoising/archive/code/baselines_other/wrappers_and_rest
cd $D/SUPPORT
export PYTHONPATH=$D/SUPPORT:$D/SUPPORT/src:$PYTHONPATH
$PY src/train.py \
  --exp_name vd_a2s \
  --noisy_data $D/data/aligned_to_session --is_folder \
  --results_dir $D/results_support \
  --n_epochs 20 --patch_size 61 128 128 --patch_interval 1 64 64 \
  --bs_size 3 3 --batch_size 4 --use_amp
# after training, denoise acq_00011 with the trained model
LAST=$(ls -t $D/results_support/saved_models/vd_a2s/model_*.pth 2>/dev/null | head -1)
echo "trained model: $LAST"
[ -n "$LAST" ] && $PY $D/infer_support.py \
  --data_file $D/data/aligned_to_session/acq_00011.tif \
  --model_file "$LAST" \
  --output_file $D/results/support_trained_00011.tif --bs_size 3 --batch_size 16

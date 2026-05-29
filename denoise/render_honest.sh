#!/bin/bash
set -e
cd /scratch/vsp7230/Voltage_Denoising
PY=/scratch/vsp7230/miniconda3/envs/torch121/bin/python
echo "=== honest per-frame denoising movie ==="; $PY make_honest_movies.py
echo "=== waveform validation (GT vs denoised) ==="; $PY make_validation.py
echo "DONE"

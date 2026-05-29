#!/bin/bash
set -e
PY=/scratch/vsp7230/miniconda3/envs/torch121/bin/python
cd /scratch/vsp7230/Voltage_Denoising
echo "=== rendering structure_firing (image18-style) ==="
$PY make_structure_firing.py
echo "=== rendering denoising-methods comparison ==="
$PY make_denoise_compare_movie.py
echo "ALL MOVIES RENDERED"

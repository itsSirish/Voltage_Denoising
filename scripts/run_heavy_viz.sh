#!/bin/bash
set -e
cd /scratch/sd5963/voltage_denoising_2026
C=/scratch/sd5963/containers/w2v2_cuda_cu128_np2.sif
echo "=== node: $(hostname) mem: $(free -g | awk '/Mem/{print $2}')G ==="
echo "### viz_multi_and_movies.py ###"
singularity exec $C python3 viz_multi_and_movies.py 2>&1 | grep -iv "userwarning\|warnings.warn\|deprecat" | tail -6
echo "### make_data_vs_roi.py ###"
singularity exec $C python3 make_data_vs_roi.py 2>&1 | grep -iv "userwarning\|warnings.warn\|deprecat" | tail -6
echo "ALL HEAVY VIZ DONE"

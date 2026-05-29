#!/bin/bash
set -e
cd /scratch/vsp7230/Voltage_Denoising
/scratch/vsp7230/miniconda3/envs/torch121/bin/python make_bm4d_movie.py 00016

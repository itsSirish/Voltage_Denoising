#!/bin/bash
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --time=05:30:00
#SBATCH --cpus-per-task=16
#SBATCH --mem=120GB
#SBATCH --no-requeue
# 2026-12-03: ONE run12 dashboard (held-out acq 17) with every method/ablation side by side.
set -uo pipefail
R=/scratch/vsp7230/Voltage_Denoising; cd $R; PY=/scratch/vsp7230/miniconda3/envs/torch121/bin/python; export MPLCONFIGDIR=$R/.mplconfig_lb PYTHONUNBUFFERED=1
J=$R/code/dashboard/run12_all_methods.json
IDS=$($PY -c "import json,sys; print(','.join(m[0] for m in json.load(open(sys.argv[1]))))" $J)
$PY -u code/dashboard/build_dashboard.py --run run12 --acq 00017 --methods $IDS --extra-methods $J --rois 0,4,5,6,7,8,15,17 --tag all_methods --fov-crf ${FOVCRF:-26} --crop-crf ${CROPCRF:-23} --selfcontained --skip-missing 2>&1 | grep -E "wrote|Error|Traceback|SINGLE|skip|missing" 
mv -f $R/presentation/dashboard/run12_00017_all_methods_lite_SINGLEFILE.html $R/presentation/dashboard/run12_acq17_all_methods.html && rm -rf $R/presentation/dashboard/run12_00017_all_methods_lite
echo BUILD_DONE

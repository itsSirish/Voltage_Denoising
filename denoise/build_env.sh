#!/bin/bash
# One-shot: clone repos + build a torch/CUDA conda env for SUPPORT & SRDTrans.
# Run from denoise/. Logs everything. Safe to re-run.
set -e
cd /scratch/vsp7230/Voltage_Denoising/denoise
echo "[build] host=$(hostname) $(date -Is)"

# --- repos ---
[ -d SUPPORT ]  || git clone --depth 1 https://github.com/NICALab/SUPPORT.git
[ -d SRDTrans ] || git clone --depth 1 https://github.com/cabooster/SRDTrans.git
echo "[build] repos:"; ls -d SUPPORT SRDTrans

# --- conda env on /scratch (home quota is small) ---
source /share/apps/anaconda3/2025.06/etc/profile.d/conda.sh
ENV=/scratch/vsp7230/conda_envs/voltage_denoise
if [ ! -d "$ENV" ]; then
  conda create -y -p "$ENV" python=3.10
fi
conda activate "$ENV"
python -V

# --- torch (cu124 supports H200/Hopper) ---
pip install --no-input torch torchvision --index-url https://download.pytorch.org/whl/cu124
# --- common deps for both nets ---
pip install --no-input numpy scipy scikit-image tifffile imageio matplotlib tqdm pyyaml einops tensorboard opencv-python-headless

echo "[build] versions:"
python - <<'PY'
import torch, numpy, skimage, tifffile
print("torch", torch.__version__, "| cuda build", torch.version.cuda)
print("numpy", numpy.__version__, "| skimage", skimage.__version__)
print("cuda available HERE (cpu node, expect False):", torch.cuda.is_available())
PY
echo "[build] DONE $(date -Is). Activate with: conda activate $ENV"

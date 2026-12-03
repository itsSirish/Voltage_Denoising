#!/bin/bash
#SBATCH --job-name=vd_caiman_install
#SBATCH --partition=cpu_short
#SBATCH --account=torch_pr_60_tandon_advanced
#SBATCH --time=02:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=32GB
#SBATCH --no-requeue
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
# 2026-11-13: new conda env with conda-forge CaImAn (CNMF / CNMF-E / VolPy) + VolPy Mask R-CNN weights.
# Package cache on node-local $TMPDIR (scratch is near quota). Model files go to a new, separate data dir (CAIMAN_DATA).
set -euo pipefail
export CONDA_PKGS_DIRS=$TMPDIR/conda_pkgs
mkdir -p $CONDA_PKGS_DIRS
ENV=/scratch/vsp7230/miniconda3/envs/caiman
export CAIMAN_DATA=/scratch/vsp7230/Voltage_Denoising/data/caiman_models
if [ ! -x $ENV/bin/python ]; then
  /scratch/vsp7230/miniconda3/bin/mamba create -y -p $ENV --override-channels -c conda-forge python=3.11 caiman tifffile matplotlib
fi
$ENV/bin/python -I -c "import caiman, sys; print('caiman', caiman.__version__, sys.version)"
$ENV/bin/python -I -c "import tensorflow as tf; print('tensorflow', tf.__version__)" || echo "NO_TENSORFLOW"
$ENV/bin/python -I -c "import keras; print('keras', keras.__version__)" || echo "NO_KERAS"
$ENV/bin/conda list -p $ENV 2>/dev/null | grep -i -E "^(caiman|tensorflow|keras|numpy|scipy|scikit-learn|opencv|tifffile|python) " || true
# caiman data dir (demos/params) + VolPy Mask R-CNN weights
if [ ! -d $CAIMAN_DATA/model ]; then
  mkdir -p $CAIMAN_DATA
  cd $TMPDIR && $ENV/bin/caimanmanager install || echo "CAIMANMANAGER_FAILED"
fi
cd $TMPDIR && $ENV/bin/python -I -u -c "
import os; os.environ.setdefault('CAIMAN_DATA', '$CAIMAN_DATA')
from caiman.paths import caiman_datadir; print('datadir', caiman_datadir())
from caiman.utils.utils import download_model
p = download_model('mask_rcnn'); print('mask_rcnn weights', p, os.path.getsize(p))
" || echo "MODEL_DOWNLOAD_FAILED"
ls -la $CAIMAN_DATA $CAIMAN_DATA/model 2>/dev/null || true
# where the VolPy / CNMF-E entry points live in this version
$ENV/bin/python -I -c "
import caiman, os, glob
d = os.path.dirname(caiman.__file__); print(d)
for f in sorted(glob.glob(d + '/source_extraction/volpy/*.py')): print(f)
"
echo ALL_DONE $(date -Is)

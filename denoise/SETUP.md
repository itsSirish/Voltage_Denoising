# Deep denoising setup (SUPPORT + SRDTrans)

## Facts (verified 2026-05-29 on cs723)
- This node HAS outbound internet: git clone + pip download torch both work.
- It has **no GPU** -> training runs on a GPU node via SLURM.
- GPU partitions: h200_courant / h200_cds / h200_tandon / h200_bpeher (8x H200),
  plus a100_*, v100, rtx8000.
- Accounts: pr_60_advanced, pr_60_general, pr_62_advanced, pr_62_general.
- Repos already cloned: denoise/SUPPORT, denoise/SRDTrans.

## One-time env setup (internet works from here)
```bash
cd /scratch/vsp7230/Voltage_Denoising/denoise
git clone https://github.com/NICALab/SUPPORT.git
git clone https://github.com/cabooster/SRDTrans.git

module load anaconda3/2025.06
conda create -y -n voltage_denoise python=3.10
conda activate voltage_denoise
# install torch matching the cluster CUDA (check `nvidia-smi` on a gpu node first)
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121
pip install -r SUPPORT/requirements.txt
pip install tifffile scikit-image imageio
```

## Data prep (no internet; runs anywhere)
```bash
python prepare_data.py 11 16 21         # symlinks both stages into data/<stage>/
```

## Train
```bash
sbatch train_support.sbatch aligned_to_session
sbatch train_support.sbatch splatted        # compare-both decision
# SRDTrans: analogous sbatch once repo configs are set (datasets_folder -> data/<stage>)
```
TODO: confirm GPU partition/QOS name (`sinfo -s`; the archive template used
`partition=short`, CPU-only). Then fix `--partition`/`--gres` in the sbatch.

## Why both stages
`_splatted` keeps splat noise closer to per-pixel independent (better fit to
SUPPORT's blind-spot assumption) but frames jitter. `_splatted_aligned_to_session`
is registered (what the pkl traces use) but splatting+warp correlate noise
spatially, partially violating independence. Comparing tells us which matters more.

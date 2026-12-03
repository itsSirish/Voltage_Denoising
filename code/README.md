# code/

| folder | what |
|---|---|
| `dencell/` | the model: `model_v3.py` (DenCell class), `laine.py` (spatial blind-spot CNN), `train.py`, `infer.py`, `dataset.py` (+ `model.py`, `convhole.py`, `constrained_event.py`, `maskfree_event.py`, which they import) |
| `recon/` | raw scan → movie: `vrecon/` (reconstruction methods; `adaptive_yfloor` is the one used), `reconstruct_acquisition.py`, `align_to_session.py` |
| `masks/` | automatic cell masks: `nmf_footprints.py` → `cofire.py` / `cofire_any_recording.py` (NMF); `cellpose_masks.py` (Cellpose cyto3 on the background-corrected mean image; Cellpose is installed in `.cache/cellpose3_20260925/`) |
| `pipelines/` | Slurm jobs that reproduce everything: `train_run12_ablation.sbatch` (stages A → A2 → B + scoring on run12), `submit_run12_ablations_20261101.sh`, `submit_kernel_5x5.sh`, `train_all_recordings.sbatch` + `recordings.sh`, `train_cellpose_big_model.sbatch` + `submit_cellpose_big_model.sbatch` (earlier big model with Cellpose masks) |
| `eval/` | `score_one_ruler.py` (the ruler), `rim2.py` (spike shape) |
| `dashboard/` | `build_dashboard.py` (raw vs denoised HTML players), `run12_all_methods.json` + `build_run12_all_methods.sbatch` |
| `baselines/` | `SUPPORT/`, `CellMincer/`, `DeepVID/` (upstream code) + our run scripts |
| `analysis/` | scripts behind the PI-question figures |

# code/

| folder | what |
|---|---|
| `dencell/` | the model: `model_v3.py` (DenCell class), `laine.py` (spatial blind-spot CNN), `train.py`, `infer.py`, `dataset.py` (+ `model.py`, `convhole.py`, `constrained_event.py`, `maskfree_event.py`, which they import) |
| `recon/` | raw scan → model input movie. `vrecon/` + `reconstruct_raw_run_file.py` (adaptive_yfloor reconstruction) → `eod_gain_correction.py` (EOD flat-field gain, sx 15/10, sy 4) → run12 only: `align_run12_to_session_reflectpad16.py` (lab splat motion + session shift, 16-px reflect pad) via `prepare_run12_sessionaligned_reflectpad16.*`. Jobs: `recon_yfloor_eod_run12.sbatch`, `recon_yfloor_eod_run14_run16.sbatch`. run14/run16 stop after the gain step. run11 and V1 inputs are lab-made (`adaptive_aligned`), no code here. `reconstruct_acquisition.py` = EOD-off adaptive recon; `align_multifov_run14_run16_unused.py` = audit variant, not in the production chain |
| `masks/` | automatic cell masks (full chain: `nmf_footprints_any.py` → `cell_filter.py` → `unblurred_maps16.py` → `dend_footprints.py` / `fp_any.py` / `dend880_footprints.py` → `merge_footprints.py` → `cofire*.py`): `nmf_footprints.py` → `cofire.py` / `cofire_any_recording.py` (NMF); `cellpose_masks.py` (Cellpose cyto3 on the background-corrected mean image; Cellpose is installed in `.cache/cellpose3_20260925/`) |
| `pipelines/` | Slurm jobs that reproduce everything: `train_run12_ablation.sbatch` (stages A → A2 → B + scoring on run12), `submit_run12_ablations_20261101.sh`, `submit_kernel_5x5.sh`, `train_all_recordings.sbatch` + `recordings.sh`, `train_cellpose_big_model.sbatch` + `submit_cellpose_big_model.sbatch` (earlier big model with Cellpose masks), `footprints_all_recordings.sbatch`, big-model lineage `train_run12_big_A_blind.sbatch` → `train_run12_big_A2_spatial_blind_pilot.sbatch` → `train_run12_big_B_lever_fleet.sbatch` (+ `select_run12_big_final_model.sbatch`) |
| `eval/` | `score_one_ruler.py` (the ruler), `rim2.py` (spike shape), `flash_any.py` (spread outside the cell) |
| `dashboard/` | `build_dashboard.py` (raw vs denoised HTML players), `run12_all_methods.json` + `build_run12_all_methods.sbatch` |
| `baselines/` | `SUPPORT/`, `CellMincer/`, `DeepVID/` (upstream code) + our run scripts |
| `analysis/` | scripts behind the PI-question figures |
| `experiments/` | experiment-specific scripts, one folder per `experiments/<name>/`; see `experiments/README.md` |

# One approval list (from the 4 leaf-level audits, 2026-12-03)

Details and exact paths: `AUDIT_data.md`, `AUDIT_code.md`, `AUDIT_experiments.md`, `AUDIT_docs_presentation_archive.md` (this folder).
Nothing below has been applied. Tick what you approve.

## A. Safe moves (nothing deleted; can be undone from the move log)

- [ ] **A1 code/** Move what isn't our code out of `code/`.
  - The lab repos `recon/lab/` (1.4 GB) go to `archive/code/lab_repos/`.
  - The recon repo's dead `.venv` (553 MB) and `figures/` (782 MB) go to `archive/`.
  - Old model variants (`model_v2`, `model_v3_convdec`, `train_dff`, `train_patchtrace`, `eval_frontier`) and the `.bak` files go to `archive/code/`.
  - `code/` would be about 245 MB, all ours.
  - Keep `model.py` and `convhole.py`: train/infer import them.
- [ ] **A2 code/** Turn `baselines/third_party/` into `code/third_party/`.
- [ ] **A3 experiments/** Regroup by the story:
  - `final_model/`
  - `mask_types/` (hand vs NMF vs none, NMF footprints, Cellpose, subset-of-cells)
  - `architecture_variants/` (past-only, U-Net, 5×5)
  - `baselines/`
  - `pi_questions/`
  - `explainers/`

  Copy the 67 MB of footprints the final recipe reads into `final_model/`.
- [ ] **A4 data/** Make the movies the model reads real folders, not links into a folder called "validation": `data/<recording>/{raw, recon, masks}`. That means rewriting about 130 path references.
- [ ] **A5 docs/** A set of small moves and merges:
  - Merge `README.md` and `PROJECT_MAP.md`.
  - Move `PATHS.md` into `docs/` as a one-step lookup.
  - `TRIED_LEDGER.json` (stale copy) goes to the archive.
  - The catalogs become one living `docs/MODELS.md`.
  - The senior's diagram goes to the archive.
- [ ] **A6 presentation/** Keep one main dashboard (`run12_00017_cmp20261117_baselines_unet`, the most complete) and move the other 11 to `archive/`.
- [ ] **A7 logs/** Pack logs from before November into one compressed file (a cluster job).

## B. Deletions (irreversible, frees space)

- [ ] **B1** Denoised movies in `experiments/`: 238 files, **276 GB**. Each can be regenerated from its saved model; the main ones are in the dashboards.
  - Exception: score the run12 Cellpose movie first (no score exists).
- [ ] **B2** Data duplicates: **about 60 GB**.
  - Zips that are already unpacked (FAST 16 GB, SUPPORT 3 GB, DeepVID 34 GB).
  - A duplicate run16 file.
  - Validation copies.
- [ ] **B3** Superseded intermediate reconstructions in `data/`: **about 262 GB**.
  - Old recon stages, the adaptive_sharp recons, the unaligned V1 movies, `training_inputs/data_run12`.
- [ ] **B4** Denoiser outputs stored inside `data/public/CellMincer/Optosynth`: **about 50 GB**.
- [ ] **B5** `archive/models/deepvid_public`: **194 GB** (62 checkpoints on public DeepVID data).
- [ ] **B6** Junk: `.lock` files, `__pycache__`, empty folders, duplicate paper PDFs (already in `archive/papers_duplicates`).

## C. Findings that need a decision, not a move

- **C1** The 23 Nov all-data recipe is **not clearly the final one**.
  - It was scored on 4 of 8 recordings.
  - On run11, run12 and run14 it is noisier than the 11 Nov recipe (run11: 31 vs 22 ADU).
  - Keep both recipes and their scores. Don't call either "final" until all 8 are scored.
- **C2** The code that makes the model's input movies (`prepare_aligned.py`, in an explainer folder) has a broken path, and `vrecon/methods.py` has uncommitted changes. It should move into `code/recon/` and be fixed.
- **C3** CellMincer no longer imports (its install points at a deleted folder). SUPPORT_shoham's git link is broken.
- **C4** Several baseline wrappers and the recon helpers `krig_backend.py` / `recon_kernels.py` point at folders that no longer exist. Fix them or archive them.

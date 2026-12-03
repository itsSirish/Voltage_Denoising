# Audit summary — inventory, restructuring plan, omissions (2026-12-03)

Leaf-level details: `AUDIT_data.md`, `AUDIT_code.md`, `AUDIT_experiments.md`, `AUDIT_docs_presentation_archive.md`.
Decisions to tick: `APPROVAL_LIST.md`.

## 1. Inventory (what is where, now)

| folder | size | what it holds | state |
|---|---|---|---|
| `data/` | 846 GB | raw recordings, reconstructions, model inputs, public datasets, reference events | ~370 GB removable; the model's inputs are links into a folder named `reconstructions_yfloor065_validation` |
| `code/` | 3.2 GB | DenCell, scorers, recon, baseline wrappers, third-party, lab repos | only ~245 MB is ours (lab repos 1.4 GB, dead `.venv` 553 MB, recon figures 782 MB) |
| `experiments/` | 299 GB | 36 experiments (scripts + outputs + README) | 276 GB is 238 denoised movies, all reproducible from saved models |
| `models/` | 56 GB | 54 checkpoints by recording and mask type | clean; `models/README.md` lists each |
| `archive/models/` | ~227 GB | 161 checkpoints (subset-of-cells, DeepVID public 194 GB, repeats, superseded) | out of the way |
| `presentation/` | ~3.3 GB | film sources, film modules, deck, figure, 12 dashboards | 1 main dashboard + 11 to archive |
| `papers/` | 536 MB | literature | duplicates already moved |
| `docs/` | small | TRIED_LEDGER, EXPERIMENTS_ARCHIVE, catalogs, audits, meeting notes | TRIED_LEDGER.json is a stale copy |
| `notes/` | 1.8 MB | shared Claude/Codex memory | STATE.md (266 KB) and PLAN.md (189 KB) are stale |
| `logs/` | 674 MB | 2,874 Slurm logs | pre-November logs can be packed |
| `archive/` | rest | legacy code, old docs, decks, results, cleanup records | nothing current depends on it |

## 2. Restructuring plan

**Done** (2 Dec):
- New top-level layout.
- `pipelines/` + `results/` merged into `experiments/`.
- `models/` grouped by recording and mask type.
- READMEs, `PROJECT_MAP.md`, `PATHS.md`, `.gitignore` (lab and third-party code excluded).
- 46 broken links fixed.
- All scripts compile.

**Proposed** (needs your tick in `APPROVAL_LIST.md`):
- **A1–A7:** safe moves.
  - Non-ours code to the archive.
  - `code/third_party/` at top of `code/`.
  - `experiments/` regrouped by the story: final model, mask types, architecture variants, baselines, PI questions, explainers.
  - Real per-recording data folders.
  - Docs merges.
  - One main dashboard.
  - Packed logs.
- **B1–B6:** deletions, about 850 GB in total.
  - Reproducible denoised movies: 276 GB.
  - Data duplicates: about 60 GB.
  - Superseded reconstructions: about 262 GB.
  - Denoiser outputs inside `data/`: about 50 GB.
  - DeepVID public checkpoints: 194 GB.
  - Junk.

## 3. Omissions (missing, unfinished or broken)

**Results**
1. **No settled final recipe.**
   - The 23 Nov all-data recipe was scored on only 4 of 8 recordings, and is noisier than the 11 Nov recipe on run11, run12 and run14.
   - V1 330 Hz: stage B never finished. V1 440 Hz: never scored. run16 and V1 880 Hz: never run with it.
2. **Run-to-run spread is unmeasured.** There is one training run per variant, and the 3 × 3 control for the 5 × 5 kernel test was cancelled.
3. **No plateau example yet** for the PI's three cases. The automatic pick was not a real plateau.
4. **No run12 score for the Cellpose-mask model.**

**Code and data**

5. **The script that makes the model's input movies is not in `code/`.** It is `prepare_aligned.py`, in an explainer folder, and has a broken path. The recon method file `vrecon/methods.py` has uncommitted changes.
6. **Inputs are inconsistent.** run14/run16 inputs are not session-aligned (run12's are), and two run12 input-link folders are dead.
7. **Broken baselines and helpers.**
   - CellMincer's install is broken, and SUPPORT_shoham's git link is broken.
   - Several baseline wrappers and the recon helpers `krig_backend.py` / `recon_kernels.py` point at missing folders.
8. **The CaImAn comparison's `RESULTS.md` is an empty stub.** Its content is only in `compare.html`.

**Deliverables**

9. **GitHub:** not committed or pushed; the repo and branch are not chosen.
10. **Shared folder for Shy:** Dropbox/Drive not set up. Google sign-in via `/mcp` never done.
11. **Deck** rejected and parked. **Film** accepted with edits pending. **Journal figure** in progress.
12. **Notes:** `STATE.md` and `PLAN.md` are stale and too large to be useful at startup.

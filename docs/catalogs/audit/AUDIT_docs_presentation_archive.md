# Audit: docs/, papers/, presentation/, notes/, logs/, top-level files, archive/ (2026-12-02, read-only)

Read-only audit made with ls, du, find, stat, grep, head, cat and wc. No files were moved. Sizes come from `du -sh`
(GiB) or file bytes (MB = 10^6). "Referenced" means a grep hit in notes/memory, docs or README.

Verdicts: **KEEP** (stays where it is) · **MERGE** (fold into another file) · **FLATTEN** (remove a needless
subfolder) · **MOVE** (put somewhere else) · **ARCHIVE** (move to archive/) · **JUNK** (delete).

## Re-audit of the CURRENT state (2026-12-03 ~00:40, after the evening rewrite)

This section overrides anything below that disagrees with it. Rows below that are still correct were left unchanged.

| Item | Current state | Verdict |
|---|---|---|
| `README.md` (2.9 KB, rewritten) | Correct: the layout table matches the real top level; entry points are right | **KEEP**. Its folder table repeats PROJECT_MAP.md, so **MERGE** PROJECT_MAP into the README (one file to read) |
| `PROJECT_MAP.md` (3.2 KB, new) | Good one-line-per-folder tree. Omits `presentation/figure/`; still shows `notes/memory/` at the top | **MERGE** into README.md |
| `PATHS.md` (53 KB, 604 lines) | Now has both maps (morning, plus an evening section from line 241), but still in two hops (e.g. `memory`→`notes/memory`, `figs/dashboard/…`→`results/dashboards/…`→`presentation/dashboard`) | **MOVE** to `docs/PATHS.md` and compose to one hop. It is reference material, not a front-door file |
| `.gitignore` (375 B, rewritten) | Now ignores `data/ models/ logs/ archive/ papers/ notes/ experiments/*/*/outputs/ presentation/dashboard/ presentation/artifact/sources/ .cache/ .mplconfig_lb/ .memory .claude/` and the big binary types. Verified with `git check-ignore`: dashboards, the manuscript docx, `archive/`, `.cache`, logs (including `experiments/*/scripts/logs/`) and outputs are ignored. No code folder collides with the unanchored `data/` and `models/` rules | **KEEP, plus 4 fixes** (see "Corrected .gitignore" below). **Still trackable:** `code/recon/lab/lab_repo_main/` (40 MB) and `code/recon/lab/shohamlab_visstim/` (45 MB). These have **no `.git`**, so the **lab's code would be pushed as plain files**. `code/recon/voltage-imaging-recon/` (1.5 GB), `code/recon/lab/eo-accelerated-2p_20261029/` (1.4 GB) and 5 `code/baselines/third_party/*` clones (290 MB) have their own `.git` and would be added as embedded-repo gitlinks (messy). The `*.pdf`, `*.pptx`, `*.zip`, `*.gif`, `*.docx` and `*.tar.gz` rules were dropped |
| `presentation/artifact/dencell_step_by_step/` (22 module files, 132 KB) | **The merged explainer exists**: "DenCell, Step by Step", https://claude.ai/artifact/2S2rPNQx7agw1scwE5a7ZB | **KEEP**. Once the user accepts the film, **ARCHIVE** `artifact/sources/` (the 4 old films, ~17.7 MB) to `archive/presentations/` |
| `presentation/deck/project/` (24 KB) | New deck "DenCell: Results and Experiments", 17 slides, created 2026-12-03. 7 slides use `/_blob/<id>` images that are **not stored locally**, so this source cannot rebuild the deck offline. No live link is in any README | **KEEP**. Add the live link and a PPTX/PDF export to `presentation/README.md`. The 2026-11-20 deck (`archive/…/2026-11-20_dencell-main-deck`) correctly stays archived |
| `presentation/figure/` | `system_overview_v2.{png,svg}` (the main system figure) + `reference_diagram_from_senior.png` (an input someone else drew, not a deliverable) | **KEEP** the system_overview files. **MOVE** the reference diagram to `archive/presentations/diagrams/` (or rename it `_reference.png`). `presentation/README.md` does not mention `figure/`: add it |
| `presentation/dashboard/` | Still all 12 files (3.2 GiB) | Unchanged: keep only `run12_00017_cmp20261117_baselines_unet…` (table in section 3); ARCHIVE 9, JUNK 2 |
| `archive/models/` (228 GiB, 9 groups, 161 checkpoints) | `deepvid_public` **194 GiB / 62 runs** (DenCell on the public DeepVID data; marked "user may prune later"), `subset_of_cells` 13 GiB/68, `recipe_20261111_superseded` 8.7 GiB, `superseded` 6.0 GiB, `sampler_test` 3.7 GiB, `past_only_repeats` 1.9 GiB, `unet_k30` 1.3 GiB, `kernel_test_cancelled` 399 MB, `model_size_test` 244 MB | **KEEP** as a record. Biggest single saving in the project: `deepvid_public` (194 GiB), needs a user decision. `kernel_test_cancelled` is **JUNK** (cancelled runs) |
| `docs/`, `papers/`, `notes/`, `logs/`, the rest of `archive/` | Unchanged since this audit was written (`docs/README.md` and `archive/README.md` added, both accurate) | Verdicts below stand |

## Headline findings (first pass; items 1–3 are superseded by the re-audit above)

1. *(Superseded: .gitignore rewritten.)* **The old .gitignore did not match the new layout.** A `git add -A` would have
   committed about 6 GB. The repo currently tracks only 67 old files (`denoise/`, `scripts/`, `kriging_app/`), and all of
   them are deleted or moved in the working tree. `.git` holds 437 MiB of unpacked objects. A separate release repo also
   exists at `/scratch/vsp7230/DenCell_release` (commit 2acee08, not pushed). Decide which of the two is "the GitHub repo".
2. *(Superseded: README rewritten; PATHS still two-hop.)*
3. *(Superseded: deck/, figure/ and artifact/ are now in presentation/.)*
4. **Two of the 12 dashboards are redundant (741 MB).** `cmp20261117_baselines` is a subset of `cmp20261117_baselines_unet`,
   and `cmp20261113_causalmerged` shows the same four runs as `cmp20261113_handvsnmf`.
5. **`archive/results/twobranch_v2` is not junk.** Its one file (`twobranch_v3_bs4/model_selected.pth`, 487 MB) is one of the
   only two copies of the weights for the user-approved bs4 render (EXPERIMENTS_ARCHIVE.md). Only its 61 empty folders are junk.
6. **The shared memory is too big to be "read before resuming".** MEMORY.md is 96 KB, STATE.md 266 KB and PLAN.md 189 KB.
   STATE stops at 2026-11-17 and PLAN at 2026-11-04, while their headers still say "updated 2026-09-23" and "Current priority
   — September 17".

---

## 1. docs/ (2.0 MB)

| Path | What it is | Used / needed? | Verdict | Reason |
|---|---|---|---|---|
| `docs/TRIED_LEDGER.md` (482 KB, 2,809 lines) | Machine-built list of everything tried (765 entries, 2026-08-20), plus hand-appended sections for Sep 10–25 and Nov 1–4 | Yes. AGENTS.md and CLAUDE.md require a search of it before proposing a method | **KEEP** | It is the one "already tried" ledger. Gap: nothing after 2026-11-04 (co-firing NMF, best_20261123, U-Net, gen2 mask test, PI answers, kernel ablation). Its header still points to `key_results/TRIED_LEDGER.json` |
| `docs/TRIED_LEDGER.json` (1.07 MB) | The same 765 entries as structured JSON, frozen at 2026-08-20 | No. The .md has the same entries and evidence pointers, plus later additions | **ARCHIVE** | A stale duplicate of the .md's generated part, never updated since |
| `docs/EXPERIMENTS_ARCHIVE.md` (135 KB, 85 entries) | Record of every experiment whose data was deleted on 2026-12-02: question, numbers, verdict, how to rerun. Also has a "Corrections" section | Yes, but as a record, not a working doc. Uses old paths (`_archive/`, `legacy/`, `support_transformer/`) | **MOVE** to `archive/cleanup_records/cleanup_20261202/` | It describes deleted things, so it belongs next to `experiments_text_2026-12-02.tar.gz`. Copy its 4 "Corrections" bullets into TRIED_LEDGER.md first |
| `docs/catalogs/MODELS_CATALOG_20261202.md` + `.tsv` (79 KB + 94 KB) | What each of the 210 `models/` folders is (recipe, recording, stage, results) | Yes. It is the only map of `models/` | **MOVE** to `docs/MODELS.md` (keep the .tsv beside it), drop the date, update `pipelines/`→`experiments/` paths | Should be one living file, not a dated snapshot |
| `docs/catalogs/PROJECT_CATALOG_20261202.md` + `.tsv` (113 KB + 90 KB) | Folder inventory taken between the two restructures | No. Its paths are stale (`docs/papers`, `results/`, `pipelines/`) | **ARCHIVE** to `archive/cleanup_records/restructure_20261202b/` | A dated snapshot. The rewritten README replaces it |
| `docs/catalogs/RESTRUCTURE_PLAN_20261202.md` (11 KB) | The restructure proposal, now carried out | No | **ARCHIVE** (same place) | Already done; it belongs with MOVES/REWRITES |
| `docs/catalogs/audit/` | This audit and the sibling audits | Only until the cleanup is done | **ARCHIVE** after the cleanup | Transient |
| `docs/meeting_notes/2026-11_meeting_notes_and_action_items.md` (3 KB) | Notes rebuilt from Shy's 27 Nov email: 4 PI questions, requests, status | Yes | **FLATTEN** to `docs/MEETINGS.md` (newest meeting first) | One file does not need a folder |

**Answers.** TRIED_LEDGER.json duplicates the .md; the .md is a superset. The catalogs are dated snapshots. Turn the models
catalog into one living `docs/MODELS.md` and archive the rest.

## 2. papers/ (424 MB, 66 files)

Titles below come from the existing page-text dumps (`reviews/text/*.txt`), `READING_REVIEW_20260917.md`, the download
manifests, and grep hits in notes. Two PDFs are not named in any note; they are marked "unconfirmed".

### Top-level PDFs and other files

| File | Paper (title / venue) | Needed? | Verdict | New name |
|---|---|---|---|---|
| `045007_1 (2).pdf` 7.2 MB | DeepVID v2: self-supervised denoising with decoupled spatiotemporal enhancement for low-photon voltage imaging (Liu…Tian, SPIE journal art. 045007) | Yes, a core rival | KEEP, rename | `DeepVIDv2_2025.pdf` |
| `056009_1.pdf` 19.9 MB | SSD-LFM: self-supervised denoising strategies for multimodality light-field microscopy (Zeng, Chen…) | Low relevance | KEEP, rename | `SSD-LFM_2025.pdf` |
| `1-s2.0-S1077314226001530-main.pdf` 5.6 MB | Zhang et al., review of self-supervised image denoising, CVIU 2026 (doi 10.1016/j.cviu.2026.104786). Triaged, nothing implemented | Reference | KEEP, rename | `SSL_denoising_review_CVIU2026.pdf` |
| `2603.25869v1.pdf` 18.8 MB | Learning to Recorrupt (L2R), arXiv 2603.25869. Tried 2026-09-24 and visually rejected | Reference | KEEP, rename | `L2R_arXiv2026.pdf` |
| `978-3-032-37255-0.pdf` **168 MB** | The whole 702-page ECCV proceedings volume. Only "Frozen CLIP Priors for Robust Self-Supervised Poisson Inverse Problems" (PDF pp. 610–626) was read | No. 40% of the folder for one chapter | **ARCHIVE** (or JUNK; keep the citation in README) | – |
| `UNSURE_ICLR2025.pdf` 7.4 MB | UNSURE (ICLR 2025) | Reference | KEEP | `UNSURE_ICLR2025.pdf` |
| `UNSURE_ICLR2025.txt` 61 KB | Text dump of the above | No | **MOVE** → `papers/text/` | – |
| `biosensors-16-00031.pdf` 1.1 MB | Noise Sources and Strategies for Signal Quality Improvement in Biological Imaging (review, Biosensors 2026) | Reference | KEEP, rename | `NoiseSources_review_Biosensors2026.pdf` |
| `eod-accelerated-2p-nat-meth-brief-comm (1).docx` 18 MB | **The lab's own unpublished manuscript** (Tucker…Shoham, "Electro optically accelerated two-photon microscopy", the OJAMI acquisition paper) | Yes, but it is not a paper and must never go to GitHub | **MOVE** → `papers/lab_manuscript/` | `OJAMI_manuscript_draft.docx` |
| `kriging_explained.pdf` 251 KB | Our own explainer PDF from the July kriging-GUI work (`make_kriging_explainer_pdf.py`), not a paper | No | **ARCHIVE** | – |
| `nihpp-2023.09.14.557777v1.pdf` 12 MB | maskNMF (Pasarkar…Paninski, bioRxiv 2023.09.14.557777). Closed negative in memory | Reference | KEEP, rename | `maskNMF_bioRxiv2023.pdf` |
| `oe-34-13-24787.pdf` 4.1 MB | Optics Express 34(13) 24787. **Not named in any note.** Possibly the published Noise2Ghost (unconfirmed) | ? | KEEP; open once and name it | – |
| `oe-34-15-27892.pdf` 8.4 MB | Neighbor2Mean (Optics Express 2026) | Low | KEEP, rename | `Neighbor2Mean_OE2026.pdf` |
| `prj-13-8-2418.pdf` 8.8 MB | Self-supervised denoising for volumetric reconstruction in two-photon microscopy (Photonics Research 2025; the "SelfMirror" row of the review) | Low | KEEP, rename | `SelfMirror_PRJ2025.pdf` |
| `s41467-025-64681-8.pdf` 10.3 MB | FAST: real-time self-supervised denoising for high-speed neural imaging (Nat Commun 2025) | Yes, a rival | KEEP, rename | `FAST_NatCommun2025.pdf` |
| `s41592-023-01820-3.pdf` 19.2 MB | DeepVID v1 (Platisa et al., Nat Methods 2023: high-speed low-light in vivo 2P voltage imaging) | Yes, a rival | KEEP, rename | `DeepVID_NatMethods2023.pdf` |
| `s41592-023-02005-8.pdf` 11 MB | SUPPORT (Eom et al., Nat Methods 2023) | Yes, the main rival | KEEP, rename | `SUPPORT_NatMethods2023.pdf` |
| `s41592-024-02400-9.pdf` 47.7 MB | SN2N, self-inspired learning for live-cell super-resolution (Nat Methods 2024) | Low | KEEP, rename | `SN2N_NatMethods2024.pdf` |
| `s41592-025-02871-4.pdf` 2.9 MB | **Not named in any note.** Probably the Nature Methods AI super-resolution microscopy review cited in STATE (2026-09-17) | ? | KEEP; open once and name it | – |
| `s41592-026-03158-y.pdf` 9.3 MB | FlatMux (Guo…Vaziri, Nat Methods 2026), 2P population voltage imaging across depths | Yes (data similar to ours) | KEEP, rename | `FlatMux_NatMethods2026.pdf` |
| `s44303-024-00055-x.pdf` 8.1 MB | CellMincer (npj Imaging 2024) | Yes, a rival | KEEP, rename | `CellMincer_npjImaging2024.pdf` |
| `sciadv.ady9194.pdf` 12.2 MB | VALID: self-supervised orthogonal learning for volumetric imaging (Sci Adv) | Low | KEEP, rename | `VALID_SciAdv2026.pdf` |
| `README.md` | Library README (user preference of 2026-09-17: use this folder as the paper source) | Yes, but stale: says "eight PDFs" | **MERGE** into a new README with one row per paper (from this table) | – |

### Subfolders

| Path | Contents | Verdict | Reason |
|---|---|---|---|
| `cvpr_20260923/` (24 MB, 15 files) | 5 PDFs (Blind2Sound ICCV25, NSP CVPR26, STS-UVD CVPRW25, TAP ECCV24, UMVD CVPRW24) + 5 `.txt` dumps + `FAST_data_record.json`, `SUPPORT_data_record.json` (Zenodo API records), `cellmincer_bucket.xml`, `optosynth_files.xml` (bucket listings), `download_manifest.json` | **FLATTEN**: PDFs → `papers/`, txt → `papers/text/`. **MOVE** the 4 dataset records + manifest → `data/public/records/` | A date-named subset folder is confusing. The 4 records describe datasets, not papers |
| `research_20260925/` (17 MB, 7 files) | AT-BSN CVPR24, INS CVPR25, TM-BSN CVPR26 PDFs + 3 txt + `sources.json` (URLs, hashes) | **FLATTEN** the same way; merge `sources.json` into the README table | Same reason |
| `reviews/READING_REVIEW_20260917.md` (36 KB) | The only written literature review (8 PDFs + the manuscript; datasets, rates, metrics) | **MOVE** → `papers/REVIEW_20260917.md` | One file does not need a folder |
| `reviews/inventory.json` | Hashes of the 9 reviewed sources | **MERGE** into the README table | Stale: it names `s41592-023-02005-8 (3).pdf` and `s41592-024-02400-9 (1).pdf`, which are now in `archive/papers_duplicates/` |
| `reviews/text/` (13 txt + 1 provenance JSON, 1.2 MB) | Page-marked text dumps of the reviewed papers, including DeepVID v1 (BioC) and the manuscript | **MOVE** → `papers/text/` (all txt dumps in one place) | One text folder |
| `reviews/access_failures/OpenBU_login_response_20260924.pdf` | A saved login page from a failed download, not a paper | **JUNK** | Nothing in it |

**Duplicates.** The 4 numbered copies (`s41592-023-02005-8 (2)/(3)`, `s41592-024-02400-9 (1)/(2)`) were already moved to
`archive/papers_duplicates/` (113 MB; same size as the kept copies, bytes not compared). The old text extract of the
manuscript, `notes/memory/sessions/2026-09-10-paper-extracted.txt`, duplicates an earlier draft of
`reviews/text/eod-accelerated…txt`.

## 3. presentation/ (3.2 GiB)

### artifact/sources: the 4 Motion films (473 files, about 17.7 MB)

Each folder is a claude.ai **Motion-type database export**, not a playable page. It holds `db/film/{meta,script}.json`,
`db/modules/*.json` (scene JS/CSS/data stored as JSON), `db/assets/*.json` (asset pointers), `assets/<hash>.webp|png|mp4`
and `_index.tsv`/`_assets.tsv`. There is no offline player, so merging has to be done as a new claude.ai Motion artifact.

| Folder | Title (meta.json) | Files / size | Live link | Note for the merge |
|---|---|---|---|---|
| `2026-10-11_two-branch-denoiser-step-by-step` | Two-Branch Denoiser, Step by Step (18 scenes, ~5 min) | 170 files, 11 MB (66 webp + 1 mp4 of 3.9 MB, 103 db JSON) | claude.ai/artifact/R4Uz1dBQ9Xm7UUxjvJmpdC | Oldest. Uses the epoch-2 "two-branch" naming; check facts against the final DenCell |
| `2026-10-28_the-loss-pixel-by-pixel` | The Loss, Pixel by Pixel (199 s) | 79 files, 312 KB | claude.ai/artifact/4x3CHCo9sykvCCAjFjopF5 | Already shared with people outside the organisation |
| `2026-10-29_how-training-uses-the-loss` | How Training Uses the Loss (196 s) | 46 files, 161 KB | claude.ai/artifact/ENyRYhe9oSeVwhPxebRW1t | – |
| `2026-11-20_how-dencell-works` | How DenCell Works (22 scenes, ~5 min) | 178 files, 6.2 MB (73 png, 104 db JSON) | claude.ai/artifact/3qKVYTsqoYAKXxLgWdzRz2 | **Contains a known error**: says "32 different 3x3 filters". Verified: 48 layer-1 filters, 1x1 mix to 32 features |

Verdict: **KEEP** until the merged explainer exists, then **ARCHIVE** the 4 sources. **FLATTEN** `artifact/sources/` to
`presentation/explainer/sources/`; the word "artifact" in the path says nothing.

### dashboard/: 12 single-file HTML movie dashboards (3.39 GB)

All 12 are built by `build_dashboard.py --selfcontained` and play the held-out acquisition with ROI traces and spike toggles.

| # | File | Size | What it compares | Verdict |
|---|---|---|---|---|
| 1 | `run12_00017_cmp20261117_baselines_unet_lite_SINGLEFILE.html` | 594 MB | Run12 acq 17, ROIs 0,4,5,6,7,8,15,17: raw, **SUPPORT** (retrained, bs 3), **DeepVID**, **CellMincer**, **DenCell hand-19 masks**, **DenCell NMF co-fire (no hand masks)**, DenCell with U-Net (9 frames), DenCell U-Net (61 frames). Methods: `code/eval/dashboards/dash_20261117/methods_baselines.json` | **KEEP: the MAIN dashboard.** It is the most complete (all baselines, both mask variants, the architecture ablation) |
| 2 | `run12_00017_cmp20261117_baselines_lite_SINGLEFILE.html` | 547 MB | Rows 1–6 of #1 (same job, before the U-Net rows were added) | **JUNK** (a subset of #1) |
| 3 | `run12_00017_cmp20261113_handvsnmf_lite_SINGLEFILE.html` | 194 MB | Run12: hand all 19, hand past-only (causal), NMF merged, NMF merged past-only | **ARCHIVE** |
| 4 | `run12_00017_cmp20261113_causalmerged_lite_SINGLEFILE.html` | 194 MB | The same 4 runs as #3 (tiny hand, hand causal, NMF merged, NMF merged causal); sizes differ by 0.1% | **JUNK** (a near-duplicate of #3; check once that the rows match) |
| 5 | `run12_00017_cmp20261113_roicount_lite_SINGLEFILE.html` | 244 MB | Run12: DenCell trained with k = 0, 1, 4, 8, 18, 19 hand ROIs + NMF merged (in/out-of-domain mask ablation) | **ARCHIVE** |
| 6 | `run11_00017_alldata20261111_lite_SINGLEFILE.html` | 199 MB | Run11: current NMF recipe vs earlier mask-free run (Oct 30) vs Cellpose masks | **ARCHIVE** |
| 7 | `run14_00017_alldata20261111_lite_SINGLEFILE.html` | 154 MB | Run14: current NMF recipe vs earlier mask-free | **ARCHIVE** |
| 8 | `run16_00017_alldata20261111_lite_SINGLEFILE.html` | 226 MB | Run16: current vs earlier mask-free vs Cellpose | **ARCHIVE** |
| 9 | `v1_330_00006_alldata20261113_f1485-4785_lite_SINGLEFILE.html` | 327 MB | V1 330 Hz, densest 10 s: current NMF recipe vs hand masks (stage B) | **ARCHIVE** |
| 10 | `v1_440_00001_alldata20261113_f2200-6600_lite_SINGLEFILE.html` | 234 MB | V1 440 Hz: current vs hand masks | **ARCHIVE** |
| 11 | `v1_608_00002_alldata20261113_f10944-17024_lite_SINGLEFILE.html` | 214 MB | V1 608 Hz: current vs hand vs earlier mask-free | **ARCHIVE** |
| 12 | `v1_880_00003_dend880_20261113_10s_f13156-21956_lite_SINGLEFILE.html` | 265 MB | V1 880 Hz: hand / blob footprints / dendrite-merged footprints | **ARCHIVE** |

Caveat: no dashboard shows the final `best_20261123` model (co-firing NMF trained on all 8 datasets). The "DenCell NMF
co-fire" row of #1 is the Run12 tiny-pipeline ablation (`ablate_20261101/runs/nmf_cofire_rep4`). If the main dashboard must
show the shipped model, rebuild #1 with that row swapped (one Slurm job with the existing `build.sbatch`).

### Missing from presentation/ (MOVE in)

| Deliverable | Best current source | Verdict |
|---|---|---|
| ONE slide deck | `archive/presentations/claude_artifacts_export/2026-11-20_dencell-main-deck/` (34 slides; live claude.ai/artifact/TZeRCDcDz7EFDwuZA9FqwL; download the PPTX/PDF from claude.ai). A python-pptx builder also exists but was never run: `experiments/2_pi_questions/2026-12-02_branches_filters_prediction_error/scripts/build_deck.py` | **MOVE** → `presentation/deck/` |
| ONE system figure | `experiments/2_pi_questions/2026-12-02_branches_filters_prediction_error/outputs/system_overview_v2.{png,svg}` (redrawn for the PI with fusion outside the spatial branch; the footer overlap still needs fixing). Older drafts: `archive/presentations/diagrams/dencell_architecture_notation.*` and 8 `approach_*` variants | **MOVE** (copy) → `presentation/figure/` |

## 4. notes/ (1.8 MB): shared Claude/Codex memory. Nothing here should be deleted.

| Path | What it is | State | Verdict |
|---|---|---|---|
| `notes/` | A wrapper holding only `memory/` | Needless level | **FLATTEN / MOVE** (below) |
| `notes/memory/MEMORY.md` (96 KB, 305 lines) | Meant to be the resume index | Now a run-on log of dated paragraphs, some with spaces stripped ("projectcontext"). Newest entry 2026-12-02 | **KEEP**; slim to a ≤60-line index and move the history into `sessions/` |
| `notes/memory/STATE.md` (266 KB, 1,256 lines) | Current facts | Header says "updated 2026-09-23"; newest entry 2026-11-17; nothing on Nov 20 – Dec 2 | **KEEP**; rewrite as current facts only and move the old body to `archive/STATE_to_20261117.md` |
| `notes/memory/PLAN.md` (189 KB, 873 lines) | Proposals | Header says "Current priority — September 17"; newest entry 2026-11-04 | **KEEP**; same treatment (`archive/PLAN_to_20261104.md`) |
| 125 topic notes (`*.md`, May–Sep; 55 from August) | One finding or rule per file, frontmatter style | 13 marked superseded. Overlaps: **8 Slurm/HPC rule notes** (`hpc-cpu-partition-rule`, `hpc-cpu-qos-caps`, `hpc-gpu-qos-cap`, `hpc-slurm-setup`, `slurm-account-now-required`, `slurm-submission-rule`, `slurm-walltime-rule`, `feedback-submit-all-accounts`); **7 user-preference notes** (`user-profile`, `collaboration-style`, `deck-light-theme-rule`, `visuals-and-params-rule`, `visual-judgment-rule`, `full-frames-rule`, `report-full-paths-rule`); **7 session handoffs at top level** (`session-state`, `session-2026-07-07-recon-spike`, `session-2026-07-27-bandsplit-winner`, `session-handoff-20260903-rivals`, `session-research-2026-06-25`, `finishline-handoff-2026-07-26`, `deep-research-brief-2026-07-25`); **layout/disk notes made stale by the restructure** (`context-and-disk-map`, `data-layout`, `vendor-repos-inside-project-and-flock-fails`, `ladder-disk-bloat-and-lock-trap`, `myquota-is-stale`, `cross-account-scratch-collision`) | **KEEP**, but move them into `topics/`; merge the 8 Slurm notes into `topics/slurm-rules.md` and the 7 preference notes into `topics/user-rules.md`; move the 7 handoffs into `sessions/` |
| `notes/memory/CLAUDE_HOME_POINTER.md` | Old copy of the home pointer (points to `/…/memory/`, latest handoff 2026-09-09) | Stale; the real pointer is the home MEMORY.md | **ARCHIVE** |
| `notes/memory/sessions/` (79 files, 525 KB) | 77 dated handoffs (2026-09-09 → 2026-12-02) + 2 non-handoffs: `2026-09-10-paper-extracted.txt` (manuscript text) and `2026-09-25_checkpoint_cleanup.json` (deletion record) | Fine. 9 tiny 2026-09-18 status fragments (0.5–4 KB) could be merged into one file | **KEEP**; move the 2 non-handoffs out (the txt to `papers/text/` or archive; the json to `archive/cleanup_records/`) |
| `notes/memory/archive/` (86 KB) | `CLAUDE-before`/`CLAUDE-retired`, `MEMORY-before`/`MEMORY-retired`, `Recall-before`/`Recall-retired` (each pair has the same size, so they are likely identical) + the `dot-memory-home-link` symlink to the home memory dir | The home pointer cites `MEMORY-before-20260909.md` | **KEEP** the `*-before-*` copies; the `*-retired-*` copies are **JUNK** after a `cmp` check |

**Top level or hidden?** Hide it. Make `.memory/` the real folder; it replaces the existing `.memory → notes/memory` symlink,
which is already git-ignored. Remove `notes/`. In the same step, update the three pointers: `CLAUDE.md`, `AGENTS.md` and
`/home/vsp7230/.claude/projects/-scratch-vsp7230-Voltage-Denoising/memory/MEMORY.md`. grep shows that nothing in `code/` or
`experiments/` references `notes/memory`. Old notes that say `memory/…` or `notes/memory/…` need one added line in PATHS.md.
If you would rather not touch the pointers, the fallback is to keep `notes/memory/` as it is. In both cases, add a line to the
home pointer about the `vd_sweep` copy, which already lives at `sessions/2026-11-13_claude_public_sweep.md`.

## 5. logs/ (674 MB, 2,878 files, flat)

| Item | Finding |
|---|---|
| Contents | 2,574 `.out`, 248 `.err`, 56 `.log`; median file 2 KB; largest 48 MB (`vd60p_support_r2.17364401_{0,1}.out`, SUPPORT training stdout), then `vd_support_run12.16828008_*`, `vd_support_pi1.10270058.out` |
| Dates | 2026-06-02 → 2026-12-02 (Jun 436, Jul 861, Aug 314, Sep 510, Oct 421, Nov 328, Dec 8) |
| Live? | **Yes.** Current sbatch files write `--output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out` (e.g. the kernel jobs 25475844–46 and 25488093 today) |
| Referenced | 31 log filenames are cited by path in notes/docs; 557 files have an 8-digit job ID that appears in notes/docs |
| Git | Already ignored by `*.out/*.err/*.log` |
| Prefix groups | Recon era dominates (`vd_raw3recon` 164, `vd_adash_mc` 160, `vd_ada_all` 81, `vd_recon_train` 80, `vd_adash_mcm5` 80, `vd_adash_all` 80, `vd_resplat025` 54, …) |

**Verdict: KEEP `logs/` at the top level** (it is the live Slurm output folder). Pack everything before 2026-11-01 (2,542
files) into `archive/logs_2026-06_to_10.tar.gz` with a cpu_short Slurm job (user rule: no interactive computation), then
delete the originals. The ~336 Nov–Dec logs stay.

## 6. Top-level files and hidden folders

| Path | What it is | Verdict | Reason / action |
|---|---|---|---|
| `README.md` (4.2 KB, edited 22:25) | Project overview | **KEEP, REWRITE** | The layout table and the results table use dead paths (`dencell/`, `recon/`, `eval/`, `baselines/`, `pipelines/`, `figures/`, `sim/`, `results/`, `legacy/`, `_archive/`). The real top level is `code/ data/ docs/ experiments/ logs/ models/ papers/ presentation/ archive/`. Add the 4 deliverables with links |
| `PATHS.md` (18 KB, 238 rows) | Old→new path map for the **first** restructure only; its targets moved again in the second (e.g. `results/dashboards` → `presentation/dashboard`, `docs/reports` → `archive/docs/reports`, `dencell/` → `code/dencell`) | **MERGE + MOVE** → `docs/PATHS.md` | Combine it with `MOVES_20261202b.tsv` into one-hop old→current rows; add `notes/memory` → `.memory` |
| `AGENTS.md` (1 KB) | Codex pointer to the shared memory + working rules | **KEEP** (git-ignored) | Update if memory moves; it is fine otherwise |
| `CLAUDE.md` (0.7 KB) | Claude pointer, same content | **KEEP** (git-ignored) | Same |
| `LICENSE` | MIT, 2026 Sirish Visweswar | **KEEP** | – |
| `.gitignore` (632 B) | – | **REPLACE** (below) | Ignores dead paths (`results/`, `_archive/`, `pipelines/logs/`, `baselines/…`, `recon/…`, `docs/papers/`). It does **not** ignore `archive/`, `papers/` (docx/txt), `presentation/dashboard/`, `experiments/*/*/outputs/`, `.cache/`, `.mplconfig_lb/`, `code/baselines/third_party/`, `code/recon/{lab,voltage-imaging-recon}/`, `*.tar.gz`, `*.docx`, `*.bak_*` |
| `.cache/` (1.2 GiB) | `cellpose3_20260925` (303 MB, pinned Cellpose 3.1.1.1 pip target), `cellpose3_weights_20260925` (26 MB, cyto3 weights): used by `experiments/4_cell_masks/2026-09-25_cellpose_auto_masks` scripts. `dashboard_browser` (139 MB, Playwright), `dashboard_browser_libs` (35 MB), `dashboard_browsers` (657 MB, Chromium): headless screenshot checks of dashboards (Sep–Oct render scripts) | **KEEP** cellpose (hidden, needed to reproduce masks); **JUNK** the 3 `dashboard_browser*` folders (831 MB, rebuild with `pip install playwright && playwright install chromium`) | – |
| `.claude/settings.local.json` (7.8 KB) | Claude Code permission allowlist | **KEEP** (git-ignored) | – |
| `.memory` → `notes/memory` | Convenience symlink | **KEEP**, becoming the real folder (section 4) | – |
| `.mplconfig_lb/fontlist-v390.json` (27 KB) | Matplotlib font cache written by a job at 16:02 today; nothing references it | **JUNK** + ignore | Regenerates by itself |
| `.git/` (437 MiB) | 67 tracked files, all old layout; branch `kriging-desktop-app`; remote `github.com:itsSirish/Voltage_Denoising`; 314 loose objects, mostly old kriging `.npz` bundles | Out of scope to fix. Flag: fix `.gitignore` **before** any `git add`; run `git gc` as a Slurm job; choose between this repo and `/scratch/vsp7230/DenCell_release` | – |

## 7. archive/ (1.7 GiB): top 2 levels

| Path | Size / files | What it is | Verdict |
|---|---|---|---|
| `cleanup_records/cleanup_20261202/` | 12 MB / 3 | `experiments_text_2026-12-02.tar.gz` (3,538 text files from deleted runs), `DELETED_CLONES.md`, `gitignore_before_20261202` | **KEEP** (record) |
| `cleanup_records/restructure_20261202b/` | 293 KB / 15 | `MOVES`, `REWRITES`, symlink JSONs, `restructure.py`, `TEMP_LINKS_remove_after_kernel_jobs.txt` | **KEEP** (record). Remove the temp links once the kernel jobs finish |
| `code/legacy/` | 472 MB / 3,609 | Code no longer used: `jobs/` 294 MB (large for code; probably has outputs inside), `kriging_app/` 93 MB (incl. 22 MB `.npz` bundles), `key_results/` 49 MB, `archive/` 35 MB, `experiment_code/`, `scripts/`, `support_transformer/`, `figs/`, `MOVED.tsv` | **KEEP** (record). Later: look for non-code bytes in `jobs/` |
| `code/figures_old/`, `code/vit_early_own_model/` | 35 KB, 70 KB | Old figure makers; first own ViT model code | **KEEP** |
| `code/flash_20261123_never_completed/` | 3.5 KB / 2 | Scripts of a job killed by the quota | **KEEP** (tiny) |
| `docs/*.md` (9 files) | – | Superseded ledgers: ACTIVE_METHOD_COMPARISON, DOC_INDEX, METHODS_TRIED, METHOD_ARCHITECTURE_LOSS_TABLE, METHOD_REGISTRY, NMF_CLOSURE, OPEN_DIRECTIONS, POISSON_NLPCA_CLOSURE, TWOBRANCH_CONFIG_LEDGER | **KEEP** (TRIED_LEDGER evidence pointers cite them) |
| `docs/reports/` | 258 MB / 557 | 40 dated audits and reports from Aug–Oct (architecture 48 MB, audit_optosynth 106 MB, cvpr_20260923 60 MB, timesformer 40 MB, FINAL_MODEL README of the Aug-14 shipped model) | **KEEP** (record) |
| `papers_duplicates/` | 113 MB / 4 | Numbered browser-download copies of SUPPORT and SN2N | **JUNK** (after `cmp` against `papers/`) |
| `presentations/claude_artifacts_export/` | 249 MB / 656 | Offline copies of 19 claude.ai artifacts + `INDEX.md` with every live link (the best index of past artifacts) | **KEEP**; **MOVE** `2026-11-20_dencell-main-deck/` → `presentation/deck/` |
| `presentations/decks/` | 39 MB / 28 | Jul–Aug pptx/html decks (DECK, METHODS_DECK, Run12 story v1–v3, methods v1/v2/`v2-Copy1`) + `2026-11-13_meeting/` (DenCell_20261113.pptx, figs, npz, json) | **KEEP** (record) |
| `presentations/diagrams/` | 63 MB / 67 | System-figure drafts: 8 `approach_*` variants × svg/png/pdf, BioRender drafts, `dencell_architecture_notation.*` (Nov 13), editable schematic pptx, 7 macOS screenshots, `work/` | **KEEP** (source of the system figure) |
| `presentations/share_20261202_empty/` | 0 files | Empty | **JUNK** |
| `results/twobranch_v2/` | 465 MB | **1 file**: `twobranch_v3_bs4/model_selected.pth` (487 MB), one of two copies of the user-approved bs4 render weights, + 61 empty run folders | **MOVE** the `.pth` → `models/sf_run12_twobranch_v3_bs4/` (next to `model_0.pth`); **JUNK** the empty folders |
| `results/empty_figures/`, `empty_flash_20261123/`, `empty_rim_20261025/`, `noroi_20261023_leftovers/` | 0 files each | Empty folders | **JUNK** |
| `results/nmf_d1/`, `nmf_d2/`, `motion_diagnosis/`, `run1416_qualify/`, `one_ruler/`, `one_ruler_scoring.log`, `loose_json/` | 22 MB, 55 MB, 2.1 MB, 9.5 MB, 7 KB, –, 9 KB | Small old result sets | **KEEP** (record) |
| `screenshots/Screenshot 2026-12-02 at 7.39.10 PM.png` | 205 KB | Loose macOS screenshot from the project root; no note mentions it | Ask the user; otherwise **JUNK** |

---

## Proposed clean tree (these areas only, max 3 levels)

```
Voltage_Denoising/
├── README.md              rewritten: what the project is, one line per folder, the 4 deliverables + links
├── LICENSE
├── AGENTS.md  CLAUDE.md   agent pointers (-> .memory/)
├── .gitignore             corrected (below)
├── docs/
│   ├── TRIED_LEDGER.md    the one "what was tried" ledger (append Nov 5 – Dec 2)
│   ├── MODELS.md (+ .tsv) what every models/ folder is (from MODELS_CATALOG, paths updated)
│   ├── PATHS.md           ONE old->current path map (PATHS.md + MOVES_20261202b combined)
│   └── MEETINGS.md        meeting notes, newest first
├── papers/
│   ├── README.md          one row per paper: file, title, venue, why it matters, reviewed?
│   ├── <Short_Venue_Year>.pdf   ~28 PDFs, flattened from cvpr_/research_ subsets
│   ├── REVIEW_20260917.md
│   ├── text/              all .txt page dumps
│   └── lab_manuscript/    OJAMI .docx (unpublished: never commit, never share)
├── presentation/
│   ├── README.md          the 4 final deliverables with live claude.ai links
│   ├── explainer/         merged film; sources/ = the 4 Motion exports until merged
│   ├── deck/              DenCell main deck (+ PPTX/PDF download)
│   ├── figure/            system_overview (svg, png, pdf)
│   └── dashboard/         ONE file: run12_00017_cmp20261117_baselines_unet_lite_SINGLEFILE.html
├── logs/                  live Slurm output (Nov onward); older logs packed in archive/
├── archive/
│   ├── cleanup_records/   + EXPERIMENTS_ARCHIVE.md, PROJECT_CATALOG, RESTRUCTURE_PLAN, audits
│   ├── code/  docs/  results/  presentations/   (as now, minus junk)
│   ├── dashboards/        the 9 archived dashboards
│   ├── papers/            ECCV volume, kriging_explained.pdf, TRIED_LEDGER.json
│   └── logs_2026-06_to_10.tar.gz
└── .memory/               shared Claude/Codex memory (was notes/memory)
    ├── MEMORY.md  STATE.md  PLAN.md   (slimmed)
    ├── topics/  sessions/  archive/
```

## Corrected .gitignore proposal

**Against the CURRENT (2026-12-03) .gitignore, only these lines need adding:**

```gitignore
# vendored / lab repos: never push (lab_repo_main and shohamlab_visstim have no .git and would go in as plain files)
code/baselines/third_party/
code/recon/lab/
code/recon/voltage-imaging-recon/
# binary types dropped in the rewrite
*.pdf
*.pptx
*.zip
*.gif
*.docx
*.tar.gz
*.mat
*.pt
*.out
*.err
*.log
```

The full first-pass proposal follows for reference:

```gitignore
# Voltage_Denoising (layout of 2026-12-02b). Git holds code, docs and small presentation files.
# Data, checkpoints, outputs, logs, papers and agent memory stay on /scratch.

# top-level folders never committed
/data/
/models/
/logs/
/archive/
/notes/
/.memory
/.cache/
/.mplconfig_lb/
/.claude/
/CLAUDE.md
/AGENTS.md

# papers: copyrighted PDFs and the unpublished lab manuscript stay local; only the index is tracked
/papers/*
!/papers/README.md

# experiments: scripts + README tracked, outputs never
/experiments/*/*/outputs/

# presentation: README, figure and deck text tracked; dashboards and film exports not
/presentation/dashboard/
/presentation/*/sources/
*_SINGLEFILE.html

# vendored upstream repos (pinned commits are listed in docs)
/code/baselines/third_party/
/code/recon/voltage-imaging-recon/
/code/recon/lab/

# large / binary files anywhere
*.tif
*.tiff
*.npy
*.npz
*.pkl
*.pth
*.pt
*.ckpt
*.h5
*.mat
*.mp4
*.gif
*.zip
*.tar.gz
*.pdf
*.pptx
*.docx
*.log
*.out
*.err
*.bak_*
__pycache__/
*.pyc
.ipynb_checkpoints/
.DS_Store
```

Before the first `git add`, run `git status --ignored` and check that the staged total is small. Also commit the deletions of
the 67 old tracked paths in the same commit.

## Junk list (exact paths; delete only after the user approves)

| Path | Size | Why |
|---|---|---|
| `/scratch/vsp7230/Voltage_Denoising/presentation/dashboard/run12_00017_cmp20261117_baselines_lite_SINGLEFILE.html` | 547 MB | Subset of the `_baselines_unet` dashboard |
| `/scratch/vsp7230/Voltage_Denoising/presentation/dashboard/run12_00017_cmp20261113_causalmerged_lite_SINGLEFILE.html` | 194 MB | Same 4 runs as `_handvsnmf` (check once) |
| `/scratch/vsp7230/Voltage_Denoising/archive/papers_duplicates/` (4 PDFs) | 113 MB | Duplicate downloads (`cmp` first) |
| `/scratch/vsp7230/Voltage_Denoising/papers/reviews/access_failures/OpenBU_login_response_20260924.pdf` | 424 KB | A saved login page |
| `/scratch/vsp7230/Voltage_Denoising/.cache/dashboard_browser/` | 139 MB | Playwright install, regenerable |
| `/scratch/vsp7230/Voltage_Denoising/.cache/dashboard_browser_libs/` | 35 MB | Same |
| `/scratch/vsp7230/Voltage_Denoising/.cache/dashboard_browsers/` | 657 MB | Chromium download, regenerable |
| `/scratch/vsp7230/Voltage_Denoising/.mplconfig_lb/` | 27 KB | Matplotlib cache |
| `/scratch/vsp7230/Voltage_Denoising/archive/presentations/share_20261202_empty/` | 0 | Empty |
| `/scratch/vsp7230/Voltage_Denoising/archive/results/empty_figures/` | 0 | Empty |
| `/scratch/vsp7230/Voltage_Denoising/archive/results/empty_flash_20261123/` | 0 | Empty |
| `/scratch/vsp7230/Voltage_Denoising/archive/results/empty_rim_20261025/` | 0 | Empty |
| `/scratch/vsp7230/Voltage_Denoising/archive/results/noroi_20261023_leftovers/` | 0 | Empty |
| The 61 empty subfolders of `/scratch/vsp7230/Voltage_Denoising/archive/results/twobranch_v2/` (**not** `twobranch_v3_bs4/model_selected.pth`: move that to `models/sf_run12_twobranch_v3_bs4/`) | 0 | Empty |
| `/scratch/vsp7230/Voltage_Denoising/notes/memory/archive/CLAUDE-retired-20260909.md`, `MEMORY-retired-20260909.md`, `Recall-retired-20260909.txt` | 44 KB | Same size as the `*-before-*` copies (`cmp` first) |
| `/scratch/vsp7230/Voltage_Denoising/archive/screenshots/Screenshot 2026-12-02 at 7.39.10 PM.png` | 205 KB | Unexplained; ask the user first |
| `/scratch/vsp7230/Voltage_Denoising/archive/models/kernel_test_cancelled/` | 399 MB | Cancelled kernel-size runs (added in the re-audit) |
| `/scratch/vsp7230/Voltage_Denoising/archive/models/deepvid_public/` | **194 GiB** | USER DECISION ONLY: DenCell on public DeepVID data, flagged "prune later"; not in any deliverable |

Total about 1.69 GB, most of it the 2 dashboards (741 MB) and the browser caches (831 MB). Archiving the ECCV volume
(168 MB) and packing the pre-November logs (most of 674 MB) clears more out of the main tree, but those are moves, not
deletions.

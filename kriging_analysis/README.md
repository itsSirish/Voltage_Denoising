# Kriging / RBF reconstruction analysis — acq_00050

Per-frame reconstruction of EO-accelerated 2p resonant-scan voltage imaging from the
scattered `(y, x, value)` sample cloud, comparing **splat** vs **kriging (scipy RBF)**,
with a 4-sweep tuning + validation study. All work is on acquisition `00050`.

## TL;DR verdict (validated over 4 sweeps)

It's a **two-tool answer**, not one winner:

| goal | best method | why |
|---|---|---|
| clean structural / mean image | **kriging** — gaussian, **ε=1.78, nugget=1, kNN=24** | lowest background noise (~5.6× cleaner than splat) |
| reading voltage spikes | **splat** | spike-SNR 3.96; *amplifies* spike amplitude — kriging (a smoother) structurally can't match it |

- For the **2-stage pipeline** (per-frame recon → temporal denoiser): **front-end with splat** — preserved spike amplitude can't be recovered downstream; the denoiser mops up the noise.
- The method choice is a **smaller lever than not over-smoothing**. Signal decorrelates within **~1 px per frame** (noise-dominated); the true neuron-scale structure is **~23 px** (visible only after temporal averaging).
- **splat's background noise is spatial, not temporal** (un-imputed holes + fixed scan artifacts) — it does **not** average out over frames (bg-noise ≈11 at both 500f and 2200f), whereas kriging/raw clean up with averaging.

## The 4 sweeps (run in order)

1. **`variogram_fit.py`** — empirical semivariogram (nugget/sill/range) + directional anisotropy, per-frame.
2. **`krig_cv_sweep.py`** — **honest held-out cross-validation** of nugget × epsilon (RMSE of predicting held-out samples), replacing the earlier circular "corr-to-a-reference" metric. Auto-centres ε on the variogram range. Optimum: **ε=1.78, nugget=1**.
3. **`stats3_validate.py`** — the **task metric**: temporal-SNR + spike-SNR vs GT spikes (acq6/cond1), plus the mean-image variogram (range ≈23 px).
4. **`sweep4_neighbors.py`** — kNN **footprint** sweep; settles that a tighter footprint does **not** let kriging catch splat on spikes (spike-SNR stays ~3.57).

## Other scripts

- **`recon_methods.py`** — core: scan-model build + scattered-data recon (`splat / nearest / linear / idw / kriging[RBF]`). All other scripts import this.
- **`meanframe_panel.py`** — mean-frame comparison panel (splat vs the kriging sweep variants), full + zoom.
- **`param_explainer.py`** — figure explaining **epsilon / nugget / neighbors** (concept plot + real recon crops, low→optimal→high).
- **`make_variogram_diagram.py`** — annotated variogram teaching figure (nugget/sill/range, per-frame vs mean).
- **`roi_movie.py` / `roi_movies3.py` / `roi_movie_one.py`** — ROI-waveform movies (single method / three-up / one config).
- **`stats_movies.py`, `fine_nugget_sweep.py`, `compare_all_methods.py`, `kriging_sweep.py`, `make_panel.py`** — earlier sweeps / stats / panels.
- **`splatting.py`, `utils.py`** — thin shims re-exporting from `splat_and_reconstruct` (so `splatgui.py` and others import cleanly).

## Dependencies — NOT included (add these to run)

These scripts expect, in the same directory:

- **`splat_and_reconstruct.py`** — the lab reconstruction pipeline (scan model + splat reference). *Not republished here.*
- **`splat_params.json`** — the acq-00050 params (`drop_lines=2, eod_n_spots=5, scan_aspect=2.55, upsample=3, sigma=0.25, impute_missing=false`).
- **`roistack.tif`** (19 ROI masks), **`processed.pkl`** (GT dff/spikes), and the **raw interleaved TIFF** for acq_00050.
- Python: `numpy scipy matplotlib tifffile imageio` (+ ffmpeg); `pykrige` only for the optional lab-parity comparison.

`recon_methods.py` is included here; you must add `splat_and_reconstruct.py` + the data files alongside.

## Figures (`figures/`)

| file | what it shows |
|---|---|
| `variogram_diagram.png` | the variogram and its terms (nugget/sill/range), per-frame vs mean |
| `param_explainer.png` | what ε / nugget / neighbors do (concept + real recon crops) |
| `krig_cv_sweep.png` | held-out RMSE over nugget × epsilon → optimum ε=1.78, nugget=1 |
| `sweep4_neighbors.png` | spike-SNR / noise / amplitude vs kNN footprint |
| `validate_params.png` | mean-image variogram + temporal/spike-SNR bars |
| `meanframe_panel_2200f.png` / `_zoom` | splat vs kriging sweep, 2200-frame mean |
| `variogram_00050.png` | per-frame empirical variogram + anisotropy |
| `kriging_rbf_vs_pykrige.png` | scipy RBF vs pykrige OrdinaryKriging (subsampled) |
| `nugget_vs_frames.png` | optimal nugget falls ~1/N with frames averaged |

## Notes (`memory/`)

Project-knowledge docs carried over from the analysis sessions: reconstruction pipeline + all findings, the scan-model math (raw→FOV geometry), scan timing/conventions, and EO-2p scan geometry.

## Key numbers

- **Variogram:** nugget 7794, sill 19204, range ≈1 px (frame) / ≈23 px (mean), nugget/sill 0.41.
- **Held-out CV optimum:** gaussian, **ε=1.78, nugget=1, kNN=24** (epsilon was the dominant, previously-unswept knob).
- **Task (GT acq6/cond1):** dF/F noise — kriging 0.120 < splat 0.130 < raw 0.151; spike-SNR — **splat 3.96 > kriging 3.6 > raw 2.96**.
- **bg-noise (2200f mean):** kriging ~2.0, raw 2.7, **splat 11.2** (spatial/holes → doesn't average out).
- **Why RBF not pykrige:** pykrige `OrdinaryKriging` builds an N×N matrix over ~50k pts (~20 GB, O(N³) solve) → **OOM** on a full frame; scipy `RBFInterpolator` with local kNN=24 is bounded-memory and scales. Variogram fit (sweep 1) supplies the principled params for the fast RBF engine.

---

*Scripts and analysis generated with Claude Code.*

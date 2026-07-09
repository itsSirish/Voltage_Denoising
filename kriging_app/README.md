# Kriging Reconstruction Tuner (desktop app)

Interactive PyQt6 tool to tune **kriging reconstruction** of EOD-accelerated 2P
voltage-imaging data and find the sharp-but-not-blurry spot between **splatting**
(which leaves horizontal *bars*) and over-smoothed kriging (*blur*).

It computes kriging **live** on the precomputed sample cloud — any continuous
parameter value, not a fixed grid. Runs entirely on your desktop: the small
`data/bundle_*.npz` files ship the mean sample cloud + a short preview window, so
**no raw multi-GB tiffs and no cluster access are needed**.

![tabs](docs_not_required)  <!-- two tabs: Spatial recon | Preprocessing -->

## Install & run

Needs a machine with a display (your laptop/desktop), Python 3.10+.

```bash
python -m venv venv && source venv/bin/activate     # (or conda)
pip install -r requirements.txt
python kriging_gui.py
```

On Linux PyQt6 may need system libs (`libxcb-cursor0` etc.); on macOS/Windows the
pip wheels are self-contained.

## What you get

**Tab 1 — Spatial recon.** Left = SPLATTING reference (the bars); right = your tuned
recon. Four methods:
- **RBF kriging** — `kernel` (gaussian default / thin_plate_spline / multiquadric / …),
  `epsilon` (length scale), `smoothing` (nugget), `neighbors k`.
- **Ordinary Kriging** — true variogram BLUE: `variogram` (gaussian / exponential /
  spherical / linear), `nugget` (fraction of sill), `range` (px), `neighbors k`.
- **IDW** — inverse-distance weighting: `power p`, `neighbors k` (sharp, cheap).
- **Nearest** — k=1 Voronoi (sharpest, noisiest, no params).

Lower nugget / smoothing → sharper but grainier; higher → smoother. Two de-blockers:

- **preview frames** (next to Recompute) — `1` = instant single mean cloud + the **smooth
  (blur px)** gaussian post-blur (de-grains the single cloud the way splatting's gaussian
  spread does — the clean, instant default). `>1` = a **de-blocked per-frame preview**:
  reconstructs that many raw frames from their OWN EOD positions and averages them, washing
  out the single-EOD-phase Voronoi blockiness (especially for IDW / Nearest). The `>1` path
  runs on the background worker thread (progress in the status line, no freeze) and needs a
  raw `.tif` load; bundles fall back to single + blur. 12–48 frames is a good quick de-block.
- **✨ Final render** + **Final render frames** — the same per-frame engine for a big
  reference-quality render (500–1000 frames) behind a progress dialog.

The "sharpness" readout is the std of the Laplacian (compare *recon-to-recon*; splatting's
value is inflated by the bars — and note it also rewards *noise*, so read it alongside the
image). `recon − splat` diff toggle + Save TIFF.

**Tab 2 — Preprocessing (final output).** The FINAL output of the pipeline you tuned in
Tab 1. Click **Apply**: it reconstructs YOUR recon (idw/kriging/…) per-frame from the raw
over **MIP frames** frames, cleans the temporal SIGNAL (**Notch 60/120/180**, **High-pass**
+cutoff, **De-cardio** +band, **Motion-correct**), and shows the recon **MEAN** (anatomy) +
the **spike-window MIP** (the flash) **BEFORE vs AFTER** preprocessing, plus the recon
global-mean trace + PSD (grey=before, red=after). Anatomy is ~unchanged by design (this is a
POST-recon step on the temporal signal); the MIP + trace/PSD are where you see the effect.
Runs on a background thread — IDW/Nearest ~30–70 ms/frame, RBF ~1 s/frame (warns before a big
RBF render). Needs a **raw .tif** load (bundles carry no frames). Note a 2 Hz high-pass needs
≥~220 frames (~0.5 s) to settle, else the transient fakes a mean shift — the status line flags
it. (Findings: high-pass removes the slow <1 Hz drift; de-cardio is a near no-op; motion is
sub-0.02 px.)

**Tab 3 — Spikes & SNR (ROI).** ROI spike waveforms with a live threshold (×σ) → per-ROI
SNR / amplitude / count (the exact `spike_snr_eval` metric). Two sources on one panel:
- **Load ROI waveforms** = the FIXED reference recons (splat/kriging/idw/nearest, acq 00050).
- **★ Compute selected ROI from current config** = reconstruct that ROI's pixels straight
  from the raw with your **Tab-1 method + params**, overlaid as a ★ trace. This is how
  epsilon/nugget/method tuning flows to the SNR. Needs the **raw old-FOV3 00050 .tif**
  loaded in Tab 1 (the ROIs are defined for that acq); runs on a background thread
  (~20 s idw/nearest, ~45 s RBF for 560 frames).

**Tab 4 — Compare methods (MIP).** MEAN (structure) + spike-window MIP (the flash) for
all four methods side by side, magma, shared contrast per row.

## Load your own data (splatgui-style) — recommended

Click **Browse…** under *Raw tif*, pick a **raw ScanImage `.tif`** (the un-splatted
one). The app auto-finds `splat_params.json` in the same folder (or pick it with `…`),
then hit **Load raw .tif**. It splats + builds the cloud locally — no cluster needed.

**You need 2 files per acquisition, kept in the same folder:**
1. the **raw `.tif`** (e.g. `vis-sim-FOV2RUN1_…_00050.tif`, ~1.2 GB)
2. that run's **`splat_params.json`** (~0.5 KB)

Example source paths on the cluster (copy these to your machine):

| acq | raw .tif | params |
|---|---|---|
| FOV2 vis 00050 | `…/run2-1/vis-sim-FOV2RUN1_…_EOD-on_00050.tif` | `…/run2-1/splat_params.json` |
| FOV2 vis 00001 | `…/run2-1/vis-sim-FOV2RUN1_…_EOD-on_00001.tif` | `…/run2-1/splat_params.json` |
| FOV1 olf 00001 | `…/fov1run5/stim-OB-FOV1_…_EOD-on_00001_00001.tif` | `…/fov1run5/splat_params.json` |

`Avg frames` = how many frames to average for the mean cloud (200 is fine); `Preview win`
= frames for the preprocessing tab. Both read only those frames, so loading is fast even
from a multi-GB tif.

## Acquisitions included (`data/`) — quick examples, no raw needed

| bundle | what |
|---|---|
| `run2-1_00001` | FOV2 visual-stim, acq 00001 |
| `run2-1_00050` | FOV2 visual-stim, acq 00050 |
| `fov1run5_00001` | FOV1 olfactory, acq 00001 (different optics/grid) |
| `old-FOV3_00050` | **OLD** session FOV3 8X, acq 00050 — the held-out denoising reference (150×382 grid) |

Plus two tiny helper files for the Spikes & SNR tab (ship with the repo, ~2 MB total):
`data/roi_waveforms_00050.npz` (precomputed reference ROI traces + mean/MIP images) and
`data/roi_masks_00050.npz` (the 19 ROI + background masks, ~11 KB, used to reduce the live
tuned-config recon). The **★ tuned-config** SNR path also needs the raw old-FOV3 00050
`.tif` loaded in Tab 1.

## Adding more acquisitions (cluster only)

Bundles are baked on the cluster (where the raw tiffs + lab geometry live) with
`make_bundles.py` (kept at the repo root on the cluster, not in this folder):

```bash
python make_bundles.py --run run3-1 --acq 00020 --navg 200 --win 96
# -> kriging_app/data/bundle_run3-1_00020.npz   (commit & pull to your desktop)
```

`--run` ∈ run2-1 / run3-1 / run4-1 / fov1run5 / fov1run6.

## Files

- `kriging_gui.py` — the app (PyQt6 + pyqtgraph). Heavy per-frame renders run on a
  background `QThread` (no event-loop pumping from inside the solve — that was a macOS crash).
- `krig_backend.py` — portable recon engine (splat / RBF / ordinary kriging / IDW / nearest)
  + per-frame render + `roi_series` (ROI-pixel live recon) + preprocessing
- `roi_snr.py` — ROI spike/SNR metric + portable trace & mask bundles
- `data/bundle_*.npz` — shipped sample clouds + preview windows
- `data/roi_waveforms_00050.npz`, `data/roi_masks_00050.npz` — Spikes & SNR tab data
- `requirements.txt`

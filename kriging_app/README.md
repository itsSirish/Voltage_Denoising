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

**Tab 1 — Spatial recon (kriging).** Left = SPLATTING reference (the bars); right =
your tuned kriging. Two methods:
- **RBF kriging** — `kernel` (thin_plate_spline / gaussian / multiquadric / …),
  `epsilon` (length scale), `smoothing` (nugget), `neighbors k`.
- **Ordinary Kriging** — true variogram BLUE: `variogram` (gaussian / exponential /
  spherical / linear), `nugget` (fraction of sill), `range` (px), `neighbors k`.

Lower nugget / smoothing → sharper but grainier; higher → smoother. The "sharpness"
readout is the std of the Laplacian (compare *kriging-to-kriging*; splatting's value
is inflated by the bars). `kriging − splat` diff toggle + Save TIFF.

**Tab 2 — Preprocessing (temporal).** Click *Load preview window*, then toggle
**Notch 60/120/180**, **High-pass** (+cutoff), **De-cardio** (+band), **Motion-correct**.
Shows the drift map before/after and the global-mean trace + PSD (grey=before, red=after)
so you can *see* each step's effect. (Findings on this data: high-pass removes the
slow <1 Hz drift; de-cardio is a near no-op; motion is sub-0.02 px.)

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

## Adding more acquisitions (cluster only)

Bundles are baked on the cluster (where the raw tiffs + lab geometry live) with
`make_bundles.py` (kept at the repo root on the cluster, not in this folder):

```bash
python make_bundles.py --run run3-1 --acq 00020 --navg 200 --win 96
# -> kriging_app/data/bundle_run3-1_00020.npz   (commit & pull to your desktop)
```

`--run` ∈ run2-1 / run3-1 / run4-1 / fov1run5 / fov1run6.

## Files

- `kriging_gui.py` — the app (PyQt6 + pyqtgraph)
- `krig_backend.py` — portable recon engine (splat / RBF / ordinary kriging) + preprocessing
- `data/bundle_*.npz` — shipped sample clouds + preview windows
- `requirements.txt`

# Voltage-imaging reconstruction

Scattered-sample reconstruction of accelerated 2-photon voltage-imaging data (NYU
Neuroinformatics / Shoham Lab): the reconstruction methods, a desktop tuner GUI, and the two
metric figures used to compare the methods.

**The microscope does not record an image.** It records samples at irregular (y, x) positions —
a resonant fast-x scan plus an EOD vertical dither — so "reconstruction" means turning a
scattered point cloud back into a picture. *How* you do that is the whole question. The answer
is **`adaptive`**.

## Install

```bash
pip install -e .            # the vrecon package + the `reconstruct` command
pip install -e '.[gui]'     # ...plus PyQt6/pyqtgraph for the desktop tuner
make test                   # verify (2 of the 3 suites need no data)
```

## The four things this repo does

```bash
make recon      RAW=acq.tif    # 1. the methods -> mean image per method (B&W + colour + tif)
make movies     RAW=acq.tif    # 2. a movie per method
make figures    RAW=acq.tif    # 3. the two metric figures
make gui                       # 4. the desktop tuner
make all        RAW=acq.tif    # 1 -> 3 -> 2
```

### 1. The methods

```bash
reconstruct --raw acq.tif --method adaptive --out recon_out/   # one method
reconstruct --raw acq.tif --method compare  --out recon_out/   # all 5, one geometry pass
reconstruct --raw acq.tif --method adaptive --stack            # + the full movie tif
reconstruct --raw acq.tif --method adaptive --set c=0.35       # override any parameter
reconstruct --list                                             # methods + their defaults
```

Per method it writes `mean_<m>.tif`, `mean_<m>_bw.png`, `mean_<m>_color.png` — the slides in
`figures/means/`.

| method | family | default params |
|---|---|---|
| `splat` | lab Gaussian splatting (the reference) | grid ×3, σ 0.25 px |
| `nearest` | nearest sample / Voronoi | — |
| `linear` | Delaunay triangulation, nearest-filled | — |
| `idw` | inverse-distance weighting | `k=8, power=2` |
| `kriging` | local Gaussian RBF / GP | `epsilon=1.7757, smoothing=1.0, neighbors=24` |
| `adaptive` | adaptive-bandwidth ("balloon") Gaussian | `k=6, m=40, c=0.5, hmin=0.5` |
| `adaptive_sharp` | same, tighter | `k=4, m=40, c=0.35, hmin=0.3` |

`--method compare` = the five in the figures (splat, idw, kriging, adaptive, adaptive_sharp).

**Adaptive** sets the Gaussian width locally per output pixel: `h = max(c · d_k, hmin)`, where
`d_k` is the distance to the k-th nearest sample. The kernel widens where sampling is sparse
(filling the resonant-turnaround edge gaps) and tightens where dense (staying sharp). Every
other kernel method is stuck with one global width — a forced compromise between those two.

`REGISTRY` in `vrecon/methods.py` is the single source of truth for these defaults, and they are
the values that produced `figures/`. `tests/test_package.py` pins them so they can't drift.

Speed per frame (28-core node): `splat` ~20 ms ≪ `idw` ~160 ms < `adaptive` ~370 ms ≪
`kriging` ~1450 ms.

### 2. Movies

```bash
python scripts/make_movie.py --raw acq.tif --tag acq00050 --method adaptive
```

### 3. The two metric figures

**Spatial** (`plots/spatial_metrics.py` → `figures/metrics/spatial_metrics_acq00050.png`).
Resolution, bg-noise, edge-SNR, TV. Reads the mean images from step 1, so it is fast.

> Resolution alone is **not** a quality metric: grain *is* gradient, so the noisiest method
> (splat) scores "sharpest" at 59.4. Dividing by the noise floor is what makes it fair — and it
> flips the ranking. splat's edge-SNR collapses to **5.3**; **adaptive wins at 26.2**.

**Spike** (`plots/spike_snr_vs_threshold.py` → `figures/metrics/spike_snr_vs_threshold_acq00050.png`).
Spike-SNR and #spikes vs detection threshold, for ROI 5 and the all-ROI mean, all 5 methods.
Reconstructs the ROI pixels once and caches the traces, so re-thresholding is instant.

> SNR rises with threshold for *every* method simply because a higher bar keeps only the taller
> spikes — that is the metric moving, not the recon improving. The methods sit on top of each
> other in the all-ROI panels: **recon is photon-limited on the temporal axis and does not
> separate on spike-SNR.** Rank the methods on the spatial figure.

Why: in acq00050 only ROI 5 is comfortably above the noise floor. Against the ground-truth spike
trains (48 spikes over 19 ROIs) the median spike is just **3.8σ** tall, so at a 3σ threshold
**three of every four "spikes" are noise crossings**, and 3 ROIs (9, 12, 14) never fire at all.
`analysis/roi13_diag.py` reproduces this.

### 4. GUI

```bash
make gui        # or: cd gui && python kriging_gui.py
```

Self-contained — it ships its own data bundles, so it runs on a laptop with no cluster access.
Live method/parameter tuning against the splat reference, live edge-SNR / bg-noise, a
methods-MIP comparison tab, and a **Spikes & SNR** tab.

In that tab, *auto window* (on by default) re-windows to where the selected ROI actually fires,
searching that cell's full 2200-frame trace — rather than reusing ROI 5's window for every cell,
as the old hardcoded 1600–2160 default did (6 of 19 ROIs have no spike at all in that range). A
burst is only trusted above 4σ; when nothing clears that, the tab shows the **full trace** and
says the cell is at the noise floor instead of marking noise as spikes.

## Layout

```
vrecon/          the package — splatting, geometry, methods (+REGISTRY), pipeline, metrics, spikes
scripts/         reconstruct.py (the methods), make_movie.py (the movies)
plots/           spatial_metrics.py, spike_snr_vs_threshold.py (the two figures)
analysis/        roi13_diag.py — the evidence for the noise-floor claim above
gui/             the self-contained desktop tuner
tests/           make test
figures/         means/ (B&W + colour, per method) · metrics/ (the two figures)
docs/            PROJECT_NOTES.md — the full method log and the why
```

Data (`.tif` acquisitions, `results/`, `recon_out/`) is not shipped — point the scripts at your
own raw acquisition with `--raw`. `splat_params.json` at the root is acq00050's; another
acquisition needs its own.

## Tests

```bash
make test
```

- `tests/test_package.py` — registry defaults pinned, every method reconstructs, metrics point
  the right way. **No data needed.**
- `tests/test_gui_headless.py` — GUI builds offscreen; auto-window finds ROI 13's real spike,
  flags the silent cells, never prints `nan`. **No data needed.**
- `tests/test_recon_regression.py` — reconstructs real frames against committed reference
  statistics, so `figures/` stays reproducible. **Skips cleanly without the raw data.**

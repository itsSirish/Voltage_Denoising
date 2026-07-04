# recon_reference

Minimal, self-contained reference implementations of four scattered-data
reconstruction methods for EOD-accelerated two-photon voltage imaging, going straight
from a raw ScanImage acquisition to a reconstructed **mean projection**.

Each frame of the acquisition is decoded into a **scattered sample cloud** —
`(row, col, intensity)` points on an upsampled grid — and interpolated onto the
reconstruction grid. The *interpolation method is the only thing that changes* between
scripts; the raw decode is shared. Intended as a readable reference to replicate.

## Pipeline

```
raw ScanImage .tif  +  splat_params.json
        │
        ▼   scan_geometry.load()          resonant scan model + EOD matched-filter demux (once)
   for each frame:
        │
        ▼   scan_geometry.frame_cloud()    this frame's samples  pts (N,2), vals (N,)
        │
        ▼   <method>(pts, vals, grid.centres())     reconstruct this frame
        │
        ▼   accumulate; divide by n_frames  →  mean-projection image (fy, fx)
```

**Why per-frame-and-average, not one time-averaged cloud.** Each frame samples slightly
different sub-pixel positions (the EOD oscillation phase advances frame to frame).
Reconstructing a single time-averaged cloud freezes the samples at one phase and bakes the
scan-row sampling pattern into the mean image (it looks blocky/grainy). Reconstructing each
frame on its own and averaging the images washes that pattern out, matching the lab's
per-frame splat mean. This is the key correctness point — see any `reconstruct()`.

`scan_geometry.py` is the shared "raw → samples" step. Its scan-trajectory model and EOD
demux are faithful ports of `shohamlab/eo-accelerated-2p` (`splatting.py`/`utils.py`) so
the sample positions match the lab's `_splat_frame`; the lab repo is **not** required.

## The four methods

Each is one standalone script: a clean interpolator function + a per-frame `reconstruct()`
+ a CLI. Ordered from sharpest/noisiest to smoothest:

| script | function | idea | main knobs |
|---|---|---|---|
| `recon_nearest.py` | `nearest` | each cell = closest sample (Voronoi) | — |
| `recon_idw.py` | `idw` | weighted avg of k neighbours, weight = 1/dist^power | `--k`, `--power` |
| `recon_rbf_kriging.py` | `rbf_kriging` | local RBF fit (kriging in the RBF sense) | `--kernel`, `--epsilon`, `--smoothing`, `--k` |
| `recon_ordinary_kriging.py` | `ordinary_kriging` | local OK system with a fit-free variogram | `--model`, `--nugget`, `--range`, `--k` |

All share `--nframes`: how many frames are reconstructed and averaged into the mean
projection (more = cleaner; 100 is a good default, 500 is what the lab sweeps used).

`make_mip.py` runs all four on one acquisition (decoding each frame once) and writes the
2×2 comparison MIP + a per-method `.tif`.

## Usage

```bash
RAW=path/to/acquisition_00050.tif
PAR=path/to/splat_params.json

python recon_nearest.py           $RAW $PAR --nframes 100
python recon_idw.py               $RAW $PAR --nframes 100 --k 12 --power 2.0
python recon_rbf_kriging.py       $RAW $PAR --nframes 100 --kernel gaussian --epsilon 1.78 --smoothing 1.0
python recon_ordinary_kriging.py  $RAW $PAR --nframes 100 --nugget 0.3 --range 6.0

# all four at once + comparison montage
python make_mip.py                $RAW $PAR --nframes 100 --out mip_methods.png
```

Each method script writes `recon_<method>.tif` (float32, the mean-projection grid) and, if
matplotlib is installed, a `recon_<method>.png` preview. Point `--out` elsewhere to rename.

## Requirements

```
numpy
scipy
tifffile
matplotlib   # optional, only for the PNG previews
```

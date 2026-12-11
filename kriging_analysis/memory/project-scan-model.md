---
name: project-scan-model
description: "How raw resonant-scan voltage-imaging data becomes FOV positions — the scan model, blanking, EOD, per-sample x/y math"
metadata: 
  node_type: memory
  type: project
  originSessionId: 4d4e0461-9104-4704-8ff5-d1989b8de773
---

How the raw acquisition maps to FOV coordinates in `splat_and_reconstruct.py` (`_splat_frame` + `splat_series`). The user worked through this in detail to build intuition; this is the distilled mental model.

**Raw layout.** `load_ojami_tiff` reads `00050.tif` = 4400 pages of `(32,3606)` → reshape `(2200, 2, 32, 3606)` → after `drop_lines=2`, `(2200, 2, 30, 3606)`. ch0 = PMT fluorescence (the signal), ch1 = EOD monitor (a sinusoid to fit). **30 lines = slow-y galvo steps; 3606 samples/line = fast-x resonant sweep.** The 30×3606 raw grid is NOT an image — a "column" is a clock tick, not a pixel.

**Core principle: position is never recorded — it's recomputed from the sample clock.** Only *brightness over time* is digitized.
- **Measured** (in raw): ch0 fluorescence `s`; ch1 EOD sinusoid.
- **Modeled** (from clock + geometry): fast-x cosine; slow-y linear ramp.
- **Tuned by eye** (GUI sliders, live re-splat): `eod_amplitude`, `eod_phase_rad[even,odd]`, `reso_phase_shift_px[even,odd]`.
- **Fixed hardware**: `reso_temporal_fill_fraction`, `scan_aspect`, `eod_n_spots`.

**Blanking = the raw→FOV bridge (the key mechanism).** Resonant beam is slow at turnaround edges, fast in the middle; ScanImage only digitizes the fast middle.
- `n_modeled_line = int(n_line/fill) = int(3606/0.71) = 5078` (full modeled sweep incl. turnaround)
- `n_blanked = 5078−3606 = 1472`; split evenly → **736 skipped at each edge**.
- Recorded 3606 samples sit centered in the 5078-long swing (indices 736…4341).

**Per-sample (x,y) recipe.** For sample `(line i, pos j)`, `j=0…3605`:
- clock tick `m = i·5078 + 736 + j`
- `x = (cos(π·m/5078)/0.898 + 1)/2 · 1147`  → **resonant ONLY** (modeled). `0.898 = sin(0.71·π/2) = spatial_fill_fraction`, chosen so the recorded window edges pin exactly to x=0 and x=n_x.
- `y = m/152340·450  +  12.6·ĉ(j)`  → galvo ramp (modeled) **+** EOD offset (measured). `ĉ(j)` = ch1 matched-filtered to a clean sinusoid (`osc_matched_filt`), normalized to [−0.5,+0.5]; `12.6 = eod_amplitude·n_y = 0.028·450`.
- **EOD never touches x.** Resonant → x (and y-ramp via shared clock); EOD → y-wiggle only.
- Verified numerically: (line0,j=1000)→m=1736→x=877.87, y_ramp=5.128, y_eod=−4.002, y=1.126 (matches code arrays exactly). ~108k points/frame (30×3606).

**Grid sizing.** `n_y = n_lines·eod_n_spots·upsample = 30·5·3 = 450` (internal fine grid); `n_x = n_y·scan_aspect = 1147`. Final output = **150×382** after ÷3 zoom. So 30 galvo lines → 150 rows: **each line fans into eod_n_spots=5 output rows** (not 1).

**Three timescales (the user's big "aha").** Resonant = ONE sweep per line (½ cosine cycle), but 15 full cycles per *frame* (30 sweeps). EOD = **~168 cycles per line** (MHz, electro-optic deflector). Galvo = 1 ramp per frame (~440 Hz). The "many peaks per line" intuition is the EOD, not the resonant. **EOD = Electro-Optic Deflector** (fine-y micro-scanner, ~2–4 MHz) — NOT "electric organ discharge"; `EOD-off` in the filename = that deflector disabled.

**Bidirectional.** Resonant reverses each line; odd lines' samples are reversed (`[::-1]`), and `eod_phase_rad`/`reso_phase_shift_px` are `[even,odd]` pairs to align the two sweep directions independently (wrong → doubling/ghosting).

**The "wave" within a line** = fast vertical EOD sinusoid drawn against the slow horizontal resonant sweep (oscilloscope / Lissajous): `y(x)=sin(N·arccos x)`, compressed at edges. Two equal-frequency sinusoids would give an ellipse instead — the wave needs the big EOD:resonant frequency ratio.

Explanatory figures generated in the project folder: `scan_trajectory.png`, `axes_decomposition.png`, `resonant_speed.png`, `resonant_speed_real.png`, `timescales.png`, `lissajous_math.png`, `xy_per_sample.png`.

See [[project-eo2p-geometry]] (channels, frequencies, modeled/measured/tuned — this file is the deeper computational companion: blanking derivation, per-sample x/y math, grid sizing), [[project-recon-pipeline]] (params, data variants, kriging), and [[project-local-env]].

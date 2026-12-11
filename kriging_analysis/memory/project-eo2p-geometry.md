---
name: project-eo2p-geometry
description: "EO-accelerated-2p scan geometry — channels, axes, frequencies, what is modeled vs measured vs tuned"
metadata: 
  node_type: memory
  type: project
  originSessionId: 21095520-d58c-45e5-93b0-1e00e3d3e696
---

**Imaging modality:** electro-optic (EOD) accelerated two-photon voltage imaging. Raw tif is interleaved 2-channel; `load_ojami_tiff` reshapes (t,x,y)->(t//2, **2**, n_lines, n_line). Series axes = (time, channel, **j_slow** lines, **i_fast** samples-per-line).

**Three spatial axes (user's mental model is right):**
- **fast x** = resonant scanner (~8 kHz line rate).
- **slow y** = galvo ramp across lines (frame rate ~440 Hz).
- **EOD y** = electro-optic deflector (~3.8 MHz) dithering along the *slow-axis direction*, creating `eod_n_spots` resolvable sub-rows between galvo lines. This is the "acceleration." Final grid `n_y = n_lines * eod_n_spots * upsample`, `n_x = n_y * scan_aspect`.

**The two raw channels:**
- **ch0 = fluorescence** signal s(t) (the actual voltage signal), sampled along fast x.
- **ch1 = EOD position monitor** — a sinusoid encoding the instantaneous EOD deflection.

**Modeled vs measured vs tuned (the key clarification):**
- MODELED from the sample clock: fast-x resonant trajectory `x=cos(pi/n_modeled_line * t)/spatial_fill_fraction` (**nonlinear/sinusoidal** — this is the "nonlinear" part), and slow-y as a **linear** ramp `y=linspace(0,n_y,n_total)`.
- MEASURED: EOD y-offset, extracted from ch1 per line by `osc_matched_filt` (fits the EOD sinusoid), then added to the slow-y coordinate `v`. Even/odd lines reversed (`[::-1]`) for bidirectional resonant scan.
- TUNED in `splatgui.py` until it looks right: `eod_amplitude` (EOD deflection in px; negative flips polarity), `eod_phase_rad` [even,odd] (electronic delay), `reso_phase_shift_px` [even,odd]. **`reso_temporal_fill_fraction` is fixed** (hardware: fraction of resonant period recorded by ScanImage). `eod_intensity_correction` (bias_correction) removes EOD-position dependence of intensity.

Net: each raw sample -> scattered point (x_model, y_model+EOD, s). Recon = splat (bin+gauss-blur) or kriging over that cloud. See [[project-recon-pipeline]] and [[reference-lab-repo]].

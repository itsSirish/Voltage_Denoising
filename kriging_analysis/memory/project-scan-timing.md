---
name: project-scan-timing
description: "Acquisition timing, scan-model spatial conventions, matched-filter measurement, splat-vs-kriging grid, runnable GUI — companion to project-scan-model"
metadata: 
  node_type: memory
  type: project
  originSessionId: 4d4e0461-9104-4704-8ff5-d1989b8de773
---

Deep-dive companion to [[project-scan-model]] (which has the geometry/equations). This file = the **timing, conventions, and operational** facts from a long Socratic walkthrough of acq 00050.

**TIMING HIERARCHY** (derived from frame rate 440 Hz + filename codes `8X`=8 kHz resonant, `0p25ms`=flyback + lab's "80 MHz laser"; all self-consistent to ~1%):
- movie 5.0 s (2200 frames) → **frame/galvo 440 Hz** (2.27 ms; 32 lines + ~0.27 ms flyback) → **line/resonant 8 kHz** (line rate 16 kHz, one sweep 62.5 µs; recorded FOV crossing = 0.71·62.5 = 44.4 µs) → **EOD 2.7 MHz** (period 372 ns, 168 cyc/line) → **sample/dwell ~80 MHz** (12.3 ns/point = 1 laser pulse).
- Nesting: frame/line=36, line/EOD=168 (= the measured ω), EOD/sample=30, samples/output-column≈9.4.

**SCALE-FREE EQUATIONS:** the recon uses ONLY indices/ratios — `m,j` (counts), `5078`/`152340` (tick-counts), `1147`/`450` (pixel-counts), `ω` in rad/**sample** (not /sec). **No Hz appear** because placing a sample needs only *fractions* of a cycle/frame. The data encodes all frequency *ratios* (5078 ticks/line, 168 EOD cyc/line, 32 lines/frame, 2 lines/reso-cycle); multiply by **any one** real clock (e.g. resonant 8 kHz) to recover every absolute Hz. Absolute time = ScanImage metadata, only needed to align with external events (stim), not for geometry.

**SPATIAL CONVENTIONS** (sign of a cosine = a direction):
- x: `+cos → RIGHT` (col 1147), `−cos → LEFT` (col 0), `0 → center`. Line 0 (even) j=0 → m=736 → cos=+0.898 → RIGHT, sweeps left as j↑.
- **even line: x DECREASES with j (R→L); odd line: x INCREASES with j (L→R)** — the cosine's start-side flips per parity (j ALWAYS counts up 0→3605, never reversed).
- y_galvo **monotonic, NEVER reverses** — always increases with j (and across all 30 lines, 0→450). low j = TOP of the band (small row), high j = bottom. The "tilt" of a stripe = galvo creeping down (~10.6 fine rows) *during* the sweep; tilt *direction* flips per line because x flips, but y only ever descends. `[::-1]` flip in code is DATA reordering for odd lines, not geometry.
- y_eod: `+ → DOWN`, `− → UP` (polarity flips if eod_amplitude<0). At j=1000 line0: y_eod=−2.55 → pushed UP.

**MATCHED FILTER (how ω, φ are MEASURED from ch1):** ω = location of the FFT magnitude **peak** (bin 168) + parabolic sub-bin refine (→168.19 cyc/line, ω=0.293 rad/sample); measured once/frame (line 0), reused. φ = `angle(Xw)` where `Xw = Σ(ch1−mean)·win·e^{−iωn}` (project onto cos & sin at ω) = −2.75 rad; measured **per line** (EOD is free-running, each line starts at a different phase). Amplitude A=|Xw|·2/Σwin is **discarded** in normalize; size set by TUNED `±6.3px`. Fig: `recon_out/eod_measure_wphi.png`.

**30 ≠ 5 gotcha:** "30 samples per EOD cycle" = *temporal* sampling (80MHz/2.7MHz, set by clocks); `eod_n_spots=5` = *spatial* sub-rows per line (grid size + tuned amplitude). Different axes.

**SPLAT vs KRIGING grid (answer to "why no upsample in kriging"):** the `×3 upsample` (fine grid 450×1147 → ÷3 → 150×382) is a **splat-only** trick to fight *binning* quantization (`bincount` needs integer cells). Kriging/nearest/linear/idw do NOT bin — `frame_samples` divides coords by `up` to OUTPUT res (floats like 24.13) and they solve the **150×382 grid directly** using continuous positions; sub-pixel info lives in the floats, so no fine grid (and a 3× grid would be 9× more cells for ~no gain). Only `recon_splat` builds the fine grid + `zoom(1/up)`.

**RUNNABLE GUI:** `python splatgui.py` works now — installed **PyQt6 + pyqtgraph** in `.venv`, created shims **`splatting.py`** + **`utils.py`** (re-export from `splat_and_reconstruct`). Code uses scoped enums → PyQt6. Interactive: Browse→load raw, sliders auto-resplat (450ms debounce). **Param gotcha:** the `eod_amplitude` widget has NO scaling — it wants the **fraction 0.028**, NOT the pixel value 12.6 (12.6 → `eod_amplitude_px=12.6·n_y`= scrambles the image). Fix: "Load JSON" → `splat_params.json`.

**Artifacts (recon_out/):** `real_recon_buildup.gif` (per-frame noise→avg clean), `kriging_on_real_data.png` (notebook's scatter+kriging on real data), `eod_measure_wphi.png`, `eod_y_pipeline.png`, `cos_to_column.png`, `axes_decomposition.png`, etc. Lab `kriging.ipynb` cell-6 "Scan Model with EOD Modulation" scatter = the (u,v,s) cloud, fetched via `gh api ... repos/shohamlab/eo-accelerated-2p/contents/kriging.ipynb`.

See [[project-scan-model]], [[project-recon-pipeline]], [[project-eo2p-geometry]].

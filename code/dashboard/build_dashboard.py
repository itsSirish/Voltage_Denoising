#!/usr/bin/env python3
"""The raw-vs-denoised DASHBOARD (IMG_6473 sketch, 2026-08-13).

Layout, from the user's sketch:

    RAW (adaptive recon)        DENOISED  [method dropdown]      ( ) 30 fps
    [ full-FOV mp4          ]   [ full-FOV mp4              ]     (o) 440 fps
    -------------------------------------------------------------------------
    ROI [selector]   [ raw crop mp4 ]  [ denoised crop mp4 ]
    -------------------------------------------------------------------------
    [x] Raw       ~~~~~~~~~~~ waveform ~~~~~~~~~~~
                   ^  ^^        <- event markers in their own lane BELOW
    [x] Denoised  ~~~~~~~~~~~ waveform ~~~~~~~~~~~

WHY A FOLDER AND NOT ONE SELF-CONTAINED FILE
  The established style in this repo is a single self-contained HTML
  (figs/roi7_explorer/run12_*_ALL19_CROPS.html, 150-284 MB of base64).  That works
  for a static page you scroll once.  It does not work here: measured on this data,
  8 methods x (1 full-FOV + 19 ROI crops) is ~330 MB of mp4 = ~440 MB of base64, and
  a base64 page must be fully parsed before the FIRST frame paints.  A dashboard is
  the opposite access pattern -- you look at two movies at a time and switch.  So the
  media lands in media/ beside index.html and the browser fetches only what is
  selected: ~70 MB to first paint instead of 440.  Keep the folder together; move it
  with `scp -r`.  --selfcontained still emits the single-file version if you need to
  email one.

PLAYBACK  (rewritten 2026-08-17; playbackRate only ever slows down)
  Two encodes per panel, both 30 fps h264 at playbackRate 1.0:
     "every frame" 4400 frames -> 146.67 s : every acquired frame, nothing skipped or
                                             averaged. 14.67x slower than real time.
                                             Click a frame and the crops land on THAT frame.
     "30 Hz camera sim" 300 frames -> 10.00 s : each frame = MEAN of 14.67 raw frames.
  30 Hz averages on purpose -- that is what a 30 Hz camera does with the photons, and
  decimating would discard 93% of them and slander the baseline.  It matches the
  waveform's "bin trace to 30 Hz" checkbox.  Say so on the page: the 30 Hz panel is
  quieter partly from INTEGRATION, not only from denoising.

  A "440 Hz real time" mode existed briefly and was removed as a fake middle ground: a
  60 Hz display can only show 600 distinct images in 10 s, so real time had to drop 86%
  of the frames -- usually including any 1-frame spike -- and a click could only reach
  the nearest frame it happened to keep.  Two designs before that also failed and are
  recorded so they are not retried: a 60 fps encode at playbackRate 7.33 (decoder cannot
  keep up, drops frames), and a 440 fps encode at rate 1.0, whose file timing is provably
  exact (PTS end 9.9977, duration 10.000) and which browsers still refuse to pace.

SYNCHRONISATION
  All four players are slaved to the raw FOV video on a requestAnimationFrame loop, NOT
  on `timeupdate` -- the spec only requires timeupdate about 4x/second, which let the
  panels drift tens of frames apart and repainted the playhead 4x/second (the "skipping"
  waveform).  play() is issued for all four in one tick from a common currentTime, and a
  panel that stalls is re-pinned on its next `canplay`.

MARKERS
  The user asked for markers BELOW the trace, not vertical lines through it
  ("gets confusing").  Reference peak/dip frames from
  data/reference_events/manual_reference_events.json are drawn as glyphs in a
  dedicated marker lane under each trace's axis; nothing is ever drawn across the
  waveform itself.

    python code/eval/dashboards/build_dashboard.py --acq 00017
    python code/eval/dashboards/build_dashboard.py --acq 00005
"""
from __future__ import annotations

import sys as _vd_sys; _vd_sys.path[:0] = ['/scratch/vsp7230/Voltage_Denoising/code/eval', '/scratch/vsp7230/Voltage_Denoising/archive/code/recon_other']  # restructure 2026-12-02: moved helper modules
import argparse
import base64
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import tifffile

# DASH_FRAMES="t0:t1" cuts every movie to that frame window, so a long recording still gives a
# single-file page small enough for a browser (~500 MB of base64 is where pages stop loading).
import os as _os
if _os.environ.get("DASH_FRAMES"):
    _t0, _t1 = map(int, _os.environ["DASH_FRAMES"].split(":")); _mm = tifffile.memmap
    def _win_memmap(path, *a, **k):
        m = _mm(path, *a, **k)
        return m[_t0:_t1] if m.ndim == 3 else m
    tifffile.memmap = _win_memmap

ROOT = Path("/scratch/vsp7230/Voltage_Denoising")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from run12_gt_spikes import roi_and_bg_masks  # noqa: E402

OUTROOT = ROOT / "presentation/dashboard"
ROISTACK = ROOT / "data/run12/masks/hand_masks.tif"
REFERENCES = ROOT / "data/reference_events/manual_reference_events.json"
STIM_NPY = ROOT / "data/run12/session/stim-12.npy"   # photodiode, (2, 17*4400)
FR = 440.0

# TWO ENCODES PER PANEL, both 30 fps, both at playbackRate 1.0. See the module docstring.
#   "all"  4400 frames -> 146.67 s : every acquired frame, nothing skipped or averaged
#   "hz30"  300 frames ->  10.00 s : each frame = MEAN of 14.67 raw frames (camera exposure)
# hz30 averages deliberately; the page must say the 30 Hz panel is quieter partly from
# INTEGRATION, not only from denoising.
HZ30_FPS = 30
ALL_FPS = 30
MODES = ("hz30", "all")
SKIP_MISSING = [False]

# The RAW panel. Always the left movie; never selectable in the dropdown.
RAW = ("input", "Raw reconstruction — adaptive y-floor + sy4 EOD-clean", "#f2b544",
       ROOT / "data/run12/recon/recon_{acq}_adaptive_yfloor.tif")

# The dropdown, in order. id -> (label, colour, path template).
DENOISED = [
    ("blind", "Blind TimeSformer — clean, but inverts the doublet", "#eb6834",
     ROOT / "archive/models/superseded/run12_yfloor_4400_splataligned_to_session/denoised_{acq}.tif"),
    ("gain_s1_g080", "Band-split gain · s1 g0.80 — quiet end of the gain sweep", "#4da3ff",
     ROOT / "results/bandsplit_gain_render/s1_g0.80/denoised_{acq}.tif"),
    ("gain_s1_g090", "Band-split gain · s1 g0.90", "#7cc4ff",
     ROOT / "results/bandsplit_gain_render/s1_g0.90/denoised_{acq}.tif"),
    ("tb_bs4_ep0", "Two-branch bs4 · epoch 0 — the one you liked", "#22c55e",
     ROOT / "archive/results/twobranch_v2/twobranch_v3_bs4/denoised_{acq}.tif"),
    ("tb_bs5_ep0", "Two-branch bs5 · epoch 0", "#14b8a6",
     ROOT / "archive/results/twobranch_v2/twobranch_v3_bs5/denoised_{acq}.tif"),
    ("tb_bs4_long", "Two-branch bs4 LONG · epoch 35 of 36", "#f97316",
     ROOT / "archive/results/twobranch_v2/twobranch_long_bs4/denoised_{acq}.tif"),
    ("tb_bs5_long28", "Two-branch bs5 LONG · epoch 28 (mid-training)", "#22d3ee",
     ROOT / "archive/results/twobranch_v2/twobranch_long_bs5_ep28/denoised_{acq}.tif"),
    ("tb_spen05_ep1", "Two-branch bs5 · spatial penalty 0.5 · ep1 — bg σ 11.4, dip 0.96×, amp 1.04×",
     "#059669",
     ROOT / "archive/results/twobranch_v2/tb_lv_spen05_ep1/denoised_{acq}.tif"),
]


# ---------------------------------------------------------------------------------------
# PER-RUN CONFIG.  build() reads these as module globals, so --run rebinds them once in
# main() and nothing downstream has to know which series it is looking at.
RUN = "run12"

RUN11_RAW = ("input", "Raw reconstruction — run11 adaptive, session-aligned (lab pipeline)",
             "#f2b544",
             ROOT / "data/run11/recon/recon_{acq}_adaptive.tif")

# run11 rows are supplied with --extra-methods: which EPOCH of each run belongs on the page is
# a measured decision (results/run11_pen/scores_00017.json), not a constant.
DENOISED_RUN11: list = []

# run14 / run16: same adaptive_yfloor recon as run12 but their OWN FOV, roistack and acq set
# (17 acqs each, 4400 frames).  references stays None -- each run has an acq "00017" of its
# own, and run12's manual_reference_events are run12 ROI-7 event frames; marking another
# animal's movie with them would be a lie.  stim IS real: both stim-*.npy are (2, 17*4400),
# the same convention as run12, verified 2026-08-21.
RUN14_RAW = ("input", "Raw reconstruction — run14 adaptive y-floor + sy4 EOD-clean", "#f2b544",
             ROOT / "data/run14/recon/recon_{acq}_adaptive_yfloor.tif")
DENOISED_RUN14: list = []

RUN16_RAW = ("input", "Raw reconstruction — run16 adaptive y-floor + sy4 EOD-clean", "#f2b544",
             ROOT / "data/run16/recon/recon_{acq}_adaptive_yfloor.tif")
DENOISED_RUN16: list = []

# old FOV (FOV3, 440 Hz, 2200 frames, 150x382, 19 ROIs).  Its roistack is the ORIGINAL
# data/old_fov3/roistack.tif -- the same 19-ROI stack the whole 2026-06 era used -- not a raw_runs one.
# No manual_reference_events and no stim: the four hand-labelled peak-dip-peak events are
# run12 ROI-7 events and marking another FOV with them would be a lie.
OLDFOV_RAW = ("input", "Raw reconstruction — old FOV adaptive_sharp (EOD-cleaned)",
              "#f2b544",
              ROOT / "data/old_fov3/data_oldfov_eodclean/recon_{acq}_adaptive_sharp.tif")
DENOISED_OLDFOV: list = []

RUNS = {
    "oldfov": {"roistack": ROOT / "data/old_fov3/roistack.tif",
               "raw": OLDFOV_RAW, "denoised": DENOISED_OLDFOV,
               "references": None, "stim": None},
    "run12": {"roistack": ROOT / "data/run12/masks/hand_masks.tif",
              "raw": RAW, "denoised": DENOISED,
              "references": ROOT / "data/reference_events/manual_reference_events.json",
              "stim": ROOT / "data/run12/session/stim-12.npy"},
    # run11: no manual_reference_events (nobody has labelled it) and no stim-*.npy.  Both are
    # None, NOT a missing file -- run11 has an acq 00017 of its own, so falling through to
    # run12's reference JSON would mark this movie with another animal's event frames.
    "run11": {"roistack": ROOT / "data/run11/masks/hand_masks.tif",
              "raw": RUN11_RAW, "denoised": DENOISED_RUN11,
              "references": None, "stim": None},
    "run14": {"roistack": ROOT / "data/run14/masks/hand_masks.tif",
              "raw": RUN14_RAW, "denoised": DENOISED_RUN14,
              "references": None, "stim": ROOT / "data/run14/session/stim-14.npy"},
    "run16": {"roistack": ROOT / "data/run16/masks/hand_masks.tif",
              "raw": RUN16_RAW, "denoised": DENOISED_RUN16,
              "references": None, "stim": ROOT / "data/run16/session/stim-16.npy"},
    # V1 rate series (2026-10-28): own frame rates; stage A/B come in through --extra-methods.
    **{f"v1_{hz}": {"roistack": ROOT / f"data/v1_rates/masks/hand_masks_{hz}Hz_{acq}.tif",
                    "raw": ("input", f"Raw reconstruction — V1 {hz} Hz adaptive (aligned)", "#f2b544",
                            ROOT / "data/v1_rates/recon/recon_{acq}_adaptive.tif"),
                    "denoised": [], "references": None, "stim": None, "fr": float(hz)}
       for hz, acq in ((330, "00006"), (440, "00001"), (608, "00002"), (880, "00003"))},
}


def select_run(name: str) -> None:
    global RUN, ROISTACK, RAW, DENOISED, REFERENCES, STIM_NPY, FR
    if name not in RUNS:
        raise SystemExit(f"--run must be one of {sorted(RUNS)}")
    cfg = RUNS[name]
    RUN = name
    FR = cfg.get("fr", 440.0)
    ROISTACK, RAW, DENOISED = cfg["roistack"], cfg["raw"], cfg["denoised"]
    REFERENCES, STIM_NPY = cfg["references"], cfg["stim"]


def ffmpeg_bin() -> str:
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def crop_box(mask: np.ndarray, margin: int = 8) -> tuple[int, int, int, int]:
    """Bounding box of one ROI plus a margin, forced to even dims (yuv420p)."""
    ys, xs = np.where(mask)
    height, width = mask.shape
    y0 = max(0, int(ys.min()) - margin)
    y1 = min(height, int(ys.max()) + 1 + margin)
    x0 = max(0, int(xs.min()) - margin)
    x1 = min(width, int(xs.max()) + 1 + margin)
    if (y1 - y0) % 2:
        y1 = y1 + 1 if y1 < height else y1 - 1
    if (x1 - x0) % 2:
        x1 = x1 + 1 if x1 < width else x1 - 1
    return y0, y1, x0, x1


def outline_path(mask: np.ndarray) -> str:
    """SVG path, in pixel-edge units, of a binary mask's boundary (the page's cell-outline overlay)."""
    m = np.pad(np.asarray(mask, bool), 1); c = m[1:-1, 1:-1]; seg = []
    for nb, fmt in ((m[:-2, 1:-1], "M{x} {y}h1"), (m[2:, 1:-1], "M{x} {y1}h1"), (m[1:-1, :-2], "M{x} {y}v1"), (m[1:-1, 2:], "M{x1} {y}v1")):
        ys, xs = np.nonzero(c & ~nb)
        seg += [fmt.format(x=x, y=y, x1=x + 1, y1=y + 1) for y, x in zip(ys.tolist(), xs.tolist())]
    return "".join(seg)


def open_encoder(dest: Path, w: int, h: int, crf: int, preset: str, fps: int):
    # An odd width or height cannot be encoded as yuv420p (2x2 chroma subsampling): x264
    # exits immediately and the only symptom is a BrokenPipeError on the first push(), since
    # its stderr is discarded.  Pad to even instead of cropping so no pixel is thrown away.
    pad = ([] if (w % 2 == 0 and h % 2 == 0)
           else ["-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2:0:0"])
    cmd = [ffmpeg_bin(), "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{w}x{h}",
           "-r", str(fps), "-i", "-", *pad,
           "-c:v", "libx264", "-profile:v", "main", "-pix_fmt", "yuv420p",
           "-crf", str(crf), "-preset", preset,
           "-movflags", "+faststart", "-an", str(dest)]
    return subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)


def hz30_edges(T: int) -> list[tuple[int, int]]:
    """[start, stop) raw-frame blocks averaged into each 30 Hz output frame."""
    n = int(round(T / FR * HZ30_FPS))
    e = np.round(np.linspace(0, T, n + 1)).astype(int)
    return [(int(e[i]), int(max(e[i] + 1, e[i + 1]))) for i in range(n)]


def anchors_from(trace: np.ndarray) -> list[int]:
    """5σ peaks of the 51-frame high-pass — same rule as the ALL19 explorer, so the
    auto-detected marks on this page and that one are the same events."""
    from scipy.ndimage import uniform_filter1d
    from scipy.signal import find_peaks
    hp = trace - uniform_filter1d(trace.astype(np.float32), size=51, mode="nearest")
    d = np.diff(hp)
    sigma = float(np.median(np.abs(d - np.median(d))) * 1.4826 / np.sqrt(2.0))
    peaks, _ = find_peaks(hp, height=5.0 * sigma, distance=2)
    return peaks.astype(int).tolist()


def load_extra(path):
    """[[id, label, colour, path_template], ...] appended to DENOISED.

    Exists so the morning deliverable does not depend on the promotion queue. Every
    promotion is serialised by a --dependency=singleton job name and takes ~28 min, so a
    night that produces 20+ candidates cannot render them that way. Inference is the only
    GPU-bound part and it parallelises across the 24-GPU cap; this page is then one CPU
    build over whatever tifs exist."""
    import json as _json
    rows = _json.loads(Path(path).read_text())
    out = []
    for r in rows:
        if len(r) != 4:
            raise SystemExit(f"--extra-methods rows must be [id,label,colour,path]: {r}")
        out.append((r[0], r[1], r[2], r[3]))
    return out


def build(acq: str, method_ids: list[str] | None, fov_crf: int, crop_crf: int,
          preset: str, margin: int, chunk: int, selfcontained: bool,
          tag: str = "dashboard", html_only: bool = False,
          extra: list | None = None, rois: list[int] | None = None,
          resume: bool = False, res_crf: int = 30, want_fovres: bool = False,
          lite: bool = True) -> Path:
    # User default: skip ALL residual encoding unless explicitly requested.
    if lite:
        want_fovres = False
        if not tag.endswith('_lite'):
            tag += '_lite'
    # A focused dashboard may add an external-method JSON that repeats a built-in
    # row (for example the visually approved tb_bs4_ep0).  Keep the built-in row
    # once rather than silently rendering the same movie twice in the selector.
    registry = []
    seen_ids = set()
    for row in list(DENOISED) + list(extra or []):
        if row[0] not in seen_ids:
            registry.append(row)
            seen_ids.add(row[0])
    denoised = [m for m in registry if method_ids is None or m[0] in method_ids]
    if method_ids:
        unknown = set(method_ids) - {m[0] for m in registry}
        if unknown:
            raise SystemExit(f"unknown method ids: {sorted(unknown)}")
    methods = [(RAW[0], RAW[1], RAW[2], Path(str(RAW[3]).format(acq=acq)))]
    methods += [(k, lab, col, Path(str(t).format(acq=acq))) for k, lab, col, t in denoised]
    missing = [k for k, _l, _c, p in methods if not p.exists()]
    if missing and SKIP_MISSING[0]:
        print(f"[skip-missing] dropping {missing}", flush=True)
        methods = [m for m in methods if m[3].exists()]
        denoised = [m for m in denoised if m[0] not in missing]
        missing = []
    if missing:
        raise SystemExit(f"missing movies for {acq}: {missing}")

    outdir = OUTROOT / f"{RUN}_{acq}_{tag}"
    media = outdir / "media"
    media.mkdir(parents=True, exist_ok=True)

    roi_m, bg_m = roi_and_bg_masks(tifffile.imread(ROISTACK))
    # --rois keeps a SUBSET, in the given order, and the page keeps their original ids so a
    # cell can be matched back to the roistack.  This exists for size, not for taste: the
    # single-file page inlines every crop of every method as base64, and run11's 42 ROIs at
    # five methods is ~500 MB before the browser paints anything.
    roi_ids = list(range(roi_m.shape[0]))
    if rois:
        bad = [r for r in rois if not 0 <= r < roi_m.shape[0]]
        if bad:
            raise SystemExit(f"--rois out of range for a {roi_m.shape[0]}-ROI stack: {bad}")
        roi_ids = list(rois)
        roi_m, bg_m = roi_m[roi_ids], bg_m[roi_ids]
    n_roi = roi_m.shape[0]
    boxes = [crop_box(roi_m[r], margin) for r in range(n_roi)]
    areas = [int(roi_m[r].sum()) for r in range(n_roi)]

    Wr = roi_m.reshape(n_roi, -1).astype(np.float32)
    Wr /= np.maximum(Wr.sum(1, keepdims=True), 1)
    Wb = bg_m.reshape(n_roi, -1).astype(np.float32)
    Wb /= np.maximum(Wb.sum(1, keepdims=True), 1)

    print(f"acq {acq}: {len(methods)} movies (1 raw + {len(denoised)} denoised) "
          f"x {n_roi} ROIs -> {outdir}", flush=True)

    # ---- pass A0: the lab pipeline's ROI weights, fitted ONCE on the RAW movie ----
    # See lab_pipeline.py: refine_roi_weights picks pixels BY CORRELATION, so fitting it per
    # method would hand a spatially smoothing denoiser a friendlier ROI for free. Fit on raw,
    # apply the identical weights everywhere.
    import lab_pipeline as LAB
    raw_path = methods[0][3]
    t0 = time.time()
    rawmm = tifffile.memmap(raw_path, mode="r")
    Tn = rawmm.shape[0]
    flat_masks = roi_m.reshape(n_roi, -1)
    pix_idx = [np.flatnonzero(flat_masks[r]) for r in range(n_roi)]
    pix_tr = [np.empty((len(pix_idx[r]), Tn), np.float32) for r in range(n_roi)]
    mean_img = np.zeros((H0 := rawmm.shape[1], W0 := rawmm.shape[2]), np.float64)
    for a in range(0, Tn, chunk):
        bnd = min(a + chunk, Tn)
        blk = np.asarray(rawmm[a:bnd], np.float32)
        mean_img += blk.sum(0, dtype=np.float64)
        fl = blk.reshape(bnd - a, -1)
        for r in range(n_roi):
            pix_tr[r][:, a:bnd] = fl[:, pix_idx[r]].T
        del blk, fl
    mean_img /= Tn
    del rawmm
    lab_w, lab_keep = [], []
    for r in range(n_roi):
        w, kp = LAB.fit_weights(pix_tr[r])
        lab_w.append(w); lab_keep.append(kp)
    del pix_tr
    Ww = LAB.weight_matrix(roi_m, lab_w, lab_keep)
    # global background = mean of the pixels below the 10th percentile of the mean image,
    # from RAW, and the SAME mask for every method.
    low_mask = (mean_img < np.percentile(mean_img, 10)).reshape(-1)
    print(f"[A0] lab ROI weights fitted on raw ({sum(int(k.sum()) for k in lab_keep)}"
          f"/{sum(len(k) for k in lab_keep)} px kept)  {time.time()-t0:5.1f}s", flush=True)
    photodiode = LAB.photodiode_for(
        STIM_NPY if (STIM_NPY is not None and STIM_NPY.exists()) else None, int(acq), Tn)
    print(f"[A0] photodiode: {'found' if photodiode is not None else 'ABSENT -> global bg only'}",
          flush=True)

    # ---------------- pass A: traces + contrast pools ----------------
    # ONE contrast window per panel pooled over EVERY method, so the raw and denoised
    # panels are directly comparable. A per-method window makes the whole comparison
    # meaningless -- this is the "colors don't match" bug from the kriging GUI.
    means: dict[str, np.ndarray] = {}
    subs: dict[str, np.ndarray] = {}
    wmus: dict[str, np.ndarray] = {}      # lab refined-weight ROI trace
    gbgs: dict[str, np.ndarray] = {}      # lab global background
    fov_pool: list[np.ndarray] = []
    pools: dict[int, list[np.ndarray]] = {r: [] for r in range(n_roi)}
    T = H = W = None
    for key, _lab, _col, path in methods:
        t0 = time.time()
        mm = tifffile.memmap(path, mode="r")
        T, H, W = mm.shape
        mu = np.empty((n_roi, T), np.float32)
        sb = np.empty((n_roi, T), np.float32)
        wm = np.empty((n_roi, T), np.float32)
        gb = np.empty(T, np.float32)
        for a in range(0, T, chunk):
            b = min(a + chunk, T)
            blk = np.asarray(mm[a:b], dtype=np.float32)
            flat = blk.reshape(b - a, -1)
            mu[:, a:b] = Wr @ flat.T
            sb[:, a:b] = mu[:, a:b] - (Wb @ flat.T)
            wm[:, a:b] = Ww @ flat.T
            gb[a:b] = flat[:, low_mask].mean(1)
            fov_pool.append(blk[::37].ravel()[::7].copy())
            for r in range(n_roi):
                y0, y1, x0, x1 = boxes[r]
                pools[r].append(blk[::8, y0:y1, x0:x1].ravel().copy())
            del blk, flat
        means[key], subs[key] = mu, sb
        wmus[key], gbgs[key] = wm, gb
        del mm
        print(f"[A] {key:14s} traces+pool  {time.time()-t0:5.1f}s", flush=True)

    pool = np.concatenate(fov_pool)
    fov_contrast = tuple(float(v) for v in np.percentile(pool, [2.0, 99.7]))
    print(f"[A] FOV contrast {fov_contrast[0]:9.1f} .. {fov_contrast[1]:9.1f} "
          f"({pool.size} samples)", flush=True)
    del fov_pool, pool
    contrast: dict[int, tuple[float, float]] = {}
    for r in range(n_roi):
        pr = np.concatenate(pools[r])
        contrast[r] = tuple(float(v) for v in np.percentile(pr, [2.0, 99.7]))
        pools[r] = []
    del pools

    # ---------------- lab dF/F (the senior's pipeline) ----------------
    t0 = time.time()
    dffs: dict[str, np.ndarray] = {}
    for key, _lab, _col, _p in methods:
        out = np.empty((n_roi, T), np.float32)
        for r in range(n_roi):
            out[r] = LAB.dff_of(wmus[key][r], FR, photodiode, gbgs[key])
        dffs[key] = out
    lab_spikes = [LAB.detect_spikes(dffs[methods[0][0]][r], FR).tolist()
                  for r in range(n_roi)]
    print(f"[A] lab dF/F for {len(methods)} methods x {n_roi} ROIs  "
          f"{time.time()-t0:5.1f}s  (raw spikes/ROI: "
          f"{[len(s_) for s_ in lab_spikes]})", flush=True)

    # ---------------- pass B: encode FOV + every crop ----------------
    def crop_path(key: str, r: int, m: str) -> Path:
        return media / f"crop_{key}_roi{roi_ids[r]}_{m}.mp4"

    def fov_res_path(key: str, m: str) -> Path:
        return media / f"fovres_{key}_{m}.mp4"

    def fovres_files(key: str) -> list[Path]:
        return [fov_res_path(key, m) for m in MODES]

    def crop_res_path(key: str, r: int, m: str) -> Path:
        return media / f"cropres_{key}_roi{roi_ids[r]}_{m}.mp4"

    def res_files(key: str) -> list[Path]:
        return [crop_res_path(key, r, m) for r in range(n_roi) for m in MODES]

    def panel_files(key: str) -> list[Path]:
        f = [media / f"fov_{key}_{m}.mp4" for m in MODES]
        for r in range(n_roi):
            f += [crop_path(key, r, m) for m in MODES]
        return f

    sizes: dict[str, int] = {}
    if html_only:
        for key, _lab, _col, _p in methods:
            sizes[key] = sum(p.stat().st_size for p in panel_files(key))
        print(f"[B] --html-only: reusing {sum(sizes.values())/1e6:.0f} MB already encoded",
              flush=True)

    hz30_blocks = hz30_edges(T)
    if not html_only:
        print(f"[B] all: {T} frames @ {ALL_FPS} fps = {T/ALL_FPS:.2f} s (every frame)   "
              f"hz30: {len(hz30_blocks)} frames @ {HZ30_FPS} fps = "
              f"{len(hz30_blocks)/HZ30_FPS:.2f} s (mean of "
              f"{T/len(hz30_blocks):.2f} raw frames each)", flush=True)
    for key, _lab, _col, path in ([] if html_only else methods):
        t0 = time.time()
        # --resume: a method is complete only if EVERY one of its panel files exists and is
        # non-empty, and a method's encoders are all closed and rc-checked together, so a
        # half-encoded method can never present as complete.  Off by default -- a silent reuse
        # of stale media is exactly how a page ends up showing the wrong model.
        if resume and all(p.exists() and p.stat().st_size for p in panel_files(key)):
            sizes[key] = sum(p.stat().st_size for p in panel_files(key))
            print(f"[B] {key:14s} --resume: {sizes[key]/1e6:6.1f} MB already encoded",
                  flush=True)
            continue
        mm = tifffile.memmap(path, mode="r")
        rates = {"hz30": HZ30_FPS, "all": ALL_FPS}
        enc = {("fov", m): open_encoder(media / f"fov_{key}_{m}.mp4", W, H,
                                        fov_crf, preset, rates[m]) for m in MODES}
        for r in range(n_roi):
            y0, y1, x0, x1 = boxes[r]
            for m in MODES:
                enc[(r, m)] = open_encoder(crop_path(key, r, m),
                                           x1 - x0, y1 - y0, crop_crf, preset, rates[m])
        flo, fhi = fov_contrast

        def push(dst, arr2d, lo, hi):
            u8 = (255.0 * np.clip((arr2d - lo) / (hi - lo + 1e-9), 0, 1) + 0.5).astype(np.uint8)
            dst.stdin.write(np.ascontiguousarray(u8).tobytes())

        # ONE pass: every raw frame is read exactly once and feeds both encodes.
        for (s, e) in hz30_blocks:
            blk = np.asarray(mm[s:e], dtype=np.float32)
            mean_fr = blk.mean(axis=0)                       # the 30 Hz camera's exposure
            push(enc[("fov", "hz30")], mean_fr, flo, fhi)
            for r in range(n_roi):
                y0, y1, x0, x1 = boxes[r]
                lo, hi = contrast[r]
                push(enc[(r, "hz30")], mean_fr[y0:y1, x0:x1], lo, hi)
            for f in range(s, e):
                raw_fr = blk[f - s]                          # single raw frame, true noise
                push(enc[("fov", "all")], raw_fr, flo, fhi)
                for r in range(n_roi):
                    y0, y1, x0, x1 = boxes[r]
                    lo, hi = contrast[r]
                    push(enc[(r, "all")], raw_fr[y0:y1, x0:x1], lo, hi)
            del blk, mean_fr

        for k, p in enc.items():
            p.stdin.close()
            if p.wait() != 0:
                raise SystemExit(f"ffmpeg failed for {key} {k}")
        total = sum(p.stat().st_size for p in panel_files(key))
        sizes[key] = total
        del mm
        fov_mb = sum((media / f"fov_{key}_{m}.mp4").stat().st_size for m in MODES) / 1e6
        print(f"[B] {key:14s} fov {fov_mb:5.1f} MB + {n_roi} crops x2 modes "
              f"= {total/1e6:6.1f} MB  {time.time()-t0:5.1f}s", flush=True)

    # ---------------- pass B2: the residual crops, denoised - raw ----------------
    # A separate pass so --resume keeps every already-encoded fov/crop file: these are new
    # names, so their absence must not invalidate a method that is otherwise complete.
    # Contrast is SYMMETRIC about zero and scaled per (method, ROI) from the residual's own
    # MAD, so mid-grey is "changed nothing" and the sign is readable.
    for key, _lab, _col, path in ([] if (html_only or lite) else methods[1:]):
        if all(p.exists() and p.stat().st_size for p in res_files(key)):
            sizes[key] = sizes.get(key, 0) + sum(p.stat().st_size for p in res_files(key))
            print(f"[B2] {key:14s} residual crops already encoded", flush=True)
            continue
        t0 = time.time()
        mm = tifffile.memmap(path, mode="r")
        rmm = tifffile.memmap(methods[0][3], mode="r")
        samp = np.unique(np.linspace(0, T - 1, 96).astype(int))
        res_scale = []
        for r in range(n_roi):
            y0, y1, x0, x1 = boxes[r]
            d = (np.asarray(mm[samp][:, y0:y1, x0:x1], np.float32)
                 - np.asarray(rmm[samp][:, y0:y1, x0:x1], np.float32))
            sg = 1.4826 * float(np.median(np.abs(d - np.median(d))))
            res_scale.append(max(4.0 * sg, 1e-3))
        rates = {"hz30": HZ30_FPS, "all": ALL_FPS}
        renc = {}
        for r in range(n_roi):
            y0, y1, x0, x1 = boxes[r]
            for m in MODES:
                renc[(r, m)] = open_encoder(crop_res_path(key, r, m),
                                            x1 - x0, y1 - y0, res_crf, preset, rates[m])

        def rpush(dst, arr2d, s_):
            u8 = (255.0 * np.clip((arr2d + s_) / (2 * s_), 0, 1) + 0.5).astype(np.uint8)
            dst.stdin.write(np.ascontiguousarray(u8).tobytes())

        for (s_, e_) in hz30_blocks:
            blk = (np.asarray(mm[s_:e_], np.float32) - np.asarray(rmm[s_:e_], np.float32))
            mean_fr = blk.mean(axis=0)
            for r in range(n_roi):
                y0, y1, x0, x1 = boxes[r]
                rpush(renc[(r, "hz30")], mean_fr[y0:y1, x0:x1], res_scale[r])
            for f in range(s_, e_):
                fr_ = blk[f - s_]
                for r in range(n_roi):
                    y0, y1, x0, x1 = boxes[r]
                    rpush(renc[(r, "all")], fr_[y0:y1, x0:x1], res_scale[r])
            del blk, mean_fr
        for k, q in renc.items():
            q.stdin.close()
            if q.wait() != 0:
                raise SystemExit(f"ffmpeg failed for residual {key} {k}")
        del mm, rmm
        rb = sum(q.stat().st_size for q in res_files(key))
        sizes[key] = sizes.get(key, 0) + rb
        print(f"[B2] {key:14s} residual {n_roi} crops x2 modes = {rb/1e6:6.1f} MB  "
              f"{time.time()-t0:5.1f}s", flush=True)

    # ---------------- pass B3: the whole-movie residual, denoised - raw ----------------
    # The full FOV, not a crop: the ROI residual answers "what did it do to this cell", this
    # one answers "what did it do everywhere else" -- which is where a flattener gives itself
    # away, because the cells appear in the residual as cells.
    for key, _lab, _col, path in ([] if (html_only or not want_fovres) else methods[1:]):
        if all(q.exists() and q.stat().st_size for q in fovres_files(key)):
            sizes[key] = sizes.get(key, 0) + sum(q.stat().st_size for q in fovres_files(key))
            print(f"[B3] {key:14s} FOV residual already encoded", flush=True)
            continue
        t0 = time.time()
        mm = tifffile.memmap(path, mode="r")
        rmm = tifffile.memmap(methods[0][3], mode="r")
        samp = np.unique(np.linspace(0, T - 1, 64).astype(int))
        d = np.asarray(mm[samp], np.float32) - np.asarray(rmm[samp], np.float32)
        fs = max(4.0 * 1.4826 * float(np.median(np.abs(d - np.median(d)))), 1e-3)
        del d
        rates = {"hz30": HZ30_FPS, "all": ALL_FPS}
        fenc = {m: open_encoder(fov_res_path(key, m), W, H, res_crf, preset, rates[m])
                for m in MODES}

        def fpush(dst, arr2d):
            u8 = (255.0 * np.clip((arr2d + fs) / (2 * fs), 0, 1) + 0.5).astype(np.uint8)
            dst.stdin.write(np.ascontiguousarray(u8).tobytes())

        for (s_, e_) in hz30_blocks:
            blk = (np.asarray(mm[s_:e_], np.float32) - np.asarray(rmm[s_:e_], np.float32))
            fpush(fenc["hz30"], blk.mean(axis=0))
            for f in range(s_, e_):
                fpush(fenc["all"], blk[f - s_])
            del blk
        for m, q in fenc.items():
            q.stdin.close()
            if q.wait() != 0:
                raise SystemExit(f"ffmpeg failed for FOV residual {key} {m}")
        del mm, rmm
        fb = sum(q.stat().st_size for q in fovres_files(key))
        sizes[key] = sizes.get(key, 0) + fb
        print(f"[B3] {key:14s} FOV residual x2 modes = {fb/1e6:6.1f} MB  "
              f"(+/-{fs:.1f} ADU)  {time.time()-t0:5.1f}s", flush=True)

    # ---------------- payload ----------------
    events = ([e for e in json.loads(REFERENCES.read_text())["events"]
               if e["acquisition"] == acq] if REFERENCES is not None else [])
    payload = {
        "acquisition": acq,
        "fr": FR,
        "T": int(T),
        "fov": [int(H), int(W)],
        "n_roi": n_roi,
        "roi_ids": roi_ids,
        "run": RUN,
        "roi_area": areas,
        "roi_box": [list(boxes[r]) for r in range(n_roi)],
        "roi_outline_crop": [outline_path(roi_m[r][b[0]:b[1], b[2]:b[3]]) for r, b in enumerate(boxes)],
        "roi_outline_fov": [outline_path(roi_m[r]) for r in range(n_roi)],
        "fov_contrast": list(fov_contrast),
        "contrast": {str(r): list(contrast[r]) for r in range(n_roi)},
        "anchors": [anchors_from(means["input"][r]) for r in range(n_roi)],
        "reference_events": events,
        "lab_spikes": lab_spikes,
        "lab_note": ("dF/F, lab pipeline (shohamlab/eo-accelerated-2p): correlation-refined "
                     "ROI pixel weights (fitted ONCE on RAW so no method gets a friendlier "
                     "ROI), ridge-regress photodiode + global background, F0 = rolling 30th "
                     "percentile over 2 s, then a 150 Hz low-pass"),
        "raw_id": RAW[0],
        "modes": {
            "hz30": {"fps": HZ30_FPS, "n": int(round(T / FR * HZ30_FPS)),
                     "dur": round(T / FR, 4), "label": "30 Hz · what a 30 Hz camera sees",
                     "note": f"each frame = mean of {T / max(1, round(T / FR * HZ30_FPS)):.2f} "
                             f"raw frames — quieter partly from INTEGRATION, not only denoising"},
            "all":  {"fps": ALL_FPS, "n": int(T), "dur": round(T / ALL_FPS, 4),
                     "label": "every frame",
                     "note": f"all {T} acquired frames, single raw frames, nothing averaged "
                             f"or skipped — {FR / ALL_FPS:.2f}x slower than real time"},
        },
        "methods": [
            {"id": key, "label": lab, "color": col,
             "bytes": sizes[key],
             "fov": {m: f"media/fov_{key}_{m}.mp4" for m in MODES},
             "crop": {m: [f"media/{crop_path(key, r, m).name}" for r in range(n_roi)]
                      for m in MODES},
             "fovres": ({m: f"media/{fov_res_path(key, m).name}" for m in MODES}
                        if not lite and key != methods[0][0]
                        and all(q.exists() and q.stat().st_size for q in fovres_files(key))
                        else {}),
             # Crop residuals only exist when the optional full-FOV residual pass was
             # requested.  Keeping nonexistent paths here made --selfcontained fail
             # while trying to inline a deliberately omitted residual panel.
             "cropres": ({} if lite or key == methods[0][0]
                         or not all(q.exists() and q.stat().st_size for q in fovres_files(key))
                         else {m: [f"media/{crop_res_path(key, r, m).name}" for r in range(n_roi)]
                               for m in MODES}),
             "roi_mean": [[round(float(v), 1) for v in means[key][r]] for r in range(n_roi)],
             "roi_sub": [[round(float(v), 1) for v in subs[key][r]] for r in range(n_roi)],
             "roi_dff": [[round(float(v), 5) for v in dffs[key][r]] for r in range(n_roi)]}
            for key, lab, col, _p in methods],
    }

    index = outdir / "index.html"
    html = PAGE.replace("__PAYLOAD__", json.dumps(payload, separators=(",", ":")))
    if lite:
        from lite_dashboard import lite_html
        html = lite_html(html)
    index.write_text(html, encoding="utf-8")
    grand = sum(sizes.values())
    print(f"\nwrote {index}  (html {index.stat().st_size/1048576:.1f} MB, "
          f"media {grand/1e6:.0f} MB in {media})")
    if not selfcontained:
        print("\n*** WARNING: this index.html DOES NOT WORK in the OOD Jupyter file browser. ***\n"
              "    Jupyter serves it with `Content-Security-Policy: ... sandbox allow-scripts`,\n"
              "    which gives the page an OPAQUE ORIGIN. Scripts run fine, but the auth cookie\n"
              "    is not sent with subresource requests, so every media/*.mp4 answers 302 ->\n"
              "    /login and every player stays black. Re-run with --selfcontained and hand\n"
              "    over the SINGLEFILE. (Verified 2026-08-17 from jupyter_server/files/handlers.py:39\n"
              "    and from the live server's response headers.)", flush=True)

    if selfcontained:
        single = OUTROOT / f"{RUN}_{acq}_{tag}_SINGLEFILE.html"
        pl = json.loads(json.dumps(payload))
        def b64(rel):
            return ("data:video/mp4;base64," +
                    base64.b64encode((outdir / rel).read_bytes()).decode())
        for m in pl["methods"]:
            m["fov"] = {k: b64(v) for k, v in m["fov"].items()}
            m["crop"] = {k: [b64(c) for c in v] for k, v in m["crop"].items()}
            m["fovres"] = {k: b64(v) for k, v in m.get("fovres", {}).items()}
            m["cropres"] = {k: [b64(c) for c in v] for k, v in m.get("cropres", {}).items()}
        single_html = PAGE.replace("__PAYLOAD__", json.dumps(pl, separators=(",", ":")))
        single.write_text(lite_html(single_html) if lite else single_html, encoding="utf-8")
        print(f"wrote {single}  ({single.stat().st_size/1048576:.0f} MB single file)")
    return index


PAGE = r"""<!doctype html>
<meta charset="utf-8">
<title>Voltage denoising dashboard</title>
<style>
:root{
  --bg:#0d1117; --panel:#161b22; --line:#2a3038; --ink:#e6edf3; --dim:#8b949e;
  --accent:#58a6ff; --raw:#f2b544;
}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);
  font:14px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif}
header{display:flex;align-items:center;gap:18px;flex-wrap:wrap;
  padding:10px 16px;border-bottom:1px solid var(--line);background:var(--panel);
  position:sticky;top:0;z-index:20}
h1{font-size:15px;margin:0;font-weight:600;letter-spacing:.01em}
.sub{color:var(--dim);font-size:12px}
.grow{flex:1}
label{font-size:12px;color:var(--dim);display:inline-flex;align-items:center;gap:6px}
select,button{background:#21262d;color:var(--ink);border:1px solid var(--line);
  border-radius:6px;padding:5px 9px;font:inherit;font-size:13px}
select{max-width:min(52vw,560px)}
button{cursor:pointer}
button:hover{border-color:var(--accent)}
button.on{background:var(--accent);color:#07121f;border-color:var(--accent);font-weight:600}
.seg{display:inline-flex;border:1px solid var(--line);border-radius:6px;overflow:hidden}
.seg button{border:0;border-radius:0;padding:5px 11px}
.seg button+button{border-left:1px solid var(--line)}
main{padding:14px 16px 40px;max-width:1900px;margin:0 auto}
.movies{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}
.movies.two{grid-template-columns:1fr 1fr}
.card{background:var(--panel);border:1px solid var(--line);border-radius:10px;overflow:hidden;position:relative}
.ovl{position:absolute;pointer-events:none;overflow:visible}
.card h2{margin:0;padding:8px 12px;font-size:12px;font-weight:600;letter-spacing:.04em;
  text-transform:uppercase;border-bottom:1px solid var(--line);display:flex;gap:10px;
  align-items:center}
.card h2 .tag{width:9px;height:9px;border-radius:2px;flex:none}
.card h2 .lab{color:var(--dim);font-weight:400;text-transform:none;letter-spacing:0;
  font-size:12px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
video{display:block;width:100%;background:#000;image-rendering:pixelated}
/* The FOV movies are 468x180 native. Shown across the full page they land near 2x, which
   is what "proper size" means here -- there is NO aspect correction: splat_params'
   scan_aspect 2.6 is a splatting INPUT already baked into the 180x468 grid. Measured
   check: ROI bounding boxes are w/h ~ 0.71, not 2.6, so the grid is already ~isotropic
   and stretching it would elongate every cell. */
.movies video{max-height:none}
/* CROPS LEFT OF THE WAVEFORM AND SIZED TO IT -- roi7-explorer geometry (2026-08-18).
   The crop column has no chosen width: each crop is height:100% / width:auto, so the column
   hugs whatever the ROI box's aspect ratio implies at the waveform's own height, which JS
   publishes as --waveh from the .wf card after every layout (see the ResizeObserver below).
   The previous rule -- 26% of the page wide, each crop up to 420px tall -- stacked to ~850px
   of crop against a ~410px waveform. That is the "crop is too big" this replaces. */
.lower{display:grid;grid-template-columns:minmax(110px,max-content) minmax(0,1fr);
  gap:16px;margin-top:8px;align-items:start}
.cropcol{display:flex;flex-direction:column;gap:10px;height:var(--waveh,414px);max-width:300px}
.cropcol .card h2 .lab{font-weight:400;text-transform:none;letter-spacing:0}
.cropcol .card{flex:1 1 0;min-height:0;min-width:0;display:flex;flex-direction:column}
.cropcol .card h2{flex:0 0 auto;overflow:hidden;padding:6px 9px}
.cropcol video{flex:1 1 auto;width:auto;max-width:100%;height:100%;min-height:0;
  object-fit:contain;margin:0 auto}
.wavecol{min-width:0}
.bar{display:flex;align-items:center;gap:14px;flex-wrap:wrap;margin:16px 0 8px}
.wf{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:6px}
canvas{display:block;width:100%;cursor:crosshair}
.legend{display:flex;gap:16px;flex-wrap:wrap;color:var(--dim);font-size:12px;
  padding:2px 4px 6px}
.legend b{color:var(--ink);font-weight:600}
.sw{display:inline-block;width:20px;height:0;border-top:2px solid;vertical-align:middle;
  margin-right:5px}
.hint{color:var(--dim);font-size:12px;margin-top:6px}
.err{color:#f85149}
</style>

<header>
  <h1>Voltage denoising <span class="sub" id="acqlab"></span></h1>
  <label>denoised
    <select id="method"></select>
  </label>
  <label>ROI
    <select id="roi"></select>
    <label class="sub" style="white-space:nowrap"><input type="checkbox" id="outl" checked> cell outlines</label>
  </label>
  <div class="seg" id="rate">
    <button data-mode="all" class="on">every frame <span class="sub">all 4400, 14.7× slow</span></button>
    <button data-mode="hz30">30 Hz <span class="sub">camera sim, 10 s</span></button>
  </div>
  <div class="seg" id="speed">
    <button data-speed="1" class="on">1×</button>
    <button data-speed="0.5">0.5×</button>
    <button data-speed="0.25">0.25×</button>
  </div>
  <button id="render" title="apply the method / ROI selection above">↻ render</button>
  <span class="sub" id="ratelab"></span>
  <button id="play">▶ play</button>
  <div class="grow"></div>
  <label title="the senior's pipeline, see the note under the traces">
    <input type="checkbox" id="labdff"> dF/F (lab pipeline)</label>
  <label title="spikes detected on the RAW ROI trace: peaks above 5 robust sigma of the 51-frame running-median high-pass, more than 2 frames apart (the one-ruler detector)" style="white-space:nowrap">
    <input type="checkbox" id="spkraw"> <span style="color:#f2b544">&#9650;</span> spikes before denoising</label>
  <label title="the SAME detector run on the selected DENOISED method's ROI trace (its own 5 robust sigma)" style="white-space:nowrap">
    <input type="checkbox" id="spkden"> <span style="color:#58a6ff">&#9660;</span> spikes after denoising</label>
</header>

<main>
  <div class="movies">
    <div class="card">
      <h2><span class="tag" style="background:var(--raw)"></span>Raw
        <span class="lab" id="rawlab"></span></h2>
      <video id="vraw" muted playsinline controls preload="auto"></video>
      <svg class="ovl" id="o_vraw"></svg>
    </div>
    <div class="card">
      <h2><span class="tag" id="dtag"></span>Denoised
        <span class="lab" id="denlab"></span></h2>
      <video id="vden" muted playsinline controls preload="auto"></video>
      <svg class="ovl" id="o_vden"></svg>
    </div>
    <div class="card" id="fovrescard">
      <h2><span class="tag" style="background:#8b949e"></span>Residual
        <span class="lab">whole movie &middot; denoised &minus; raw &middot; mid-grey = unchanged</span></h2>
      <video id="vres" muted playsinline controls preload="auto"></video>
    </div>
  </div>

  <div class="bar">
    <div class="seg" id="zoomseg">
      <button data-zoom="in">＋ zoom in</button>
      <button data-zoom="out">－ zoom out</button>
      <button data-zoom="ev">⤢ fit event</button>
    </div>
    <button id="reset">reset zoom</button>
    <span class="hint">drag on a trace to zoom · double-click to reset · click to seek ·
      ← → step frame</span>
    <span class="sub" id="zoomlab"></span>
  </div>

  <div class="lower">
    <div class="cropcol">
      <div class="card">
        <h2><span class="tag" style="background:var(--raw)"></span>Raw
          <span class="lab" id="croplab"></span></h2>
        <video id="craw" muted playsinline preload="auto"></video>
        <svg class="ovl" id="o_craw"></svg>
      </div>
      <div class="card">
        <h2><span class="tag" id="ctag"></span>Denoised</h2>
        <video id="cden" muted playsinline preload="auto"></video>
        <svg class="ovl" id="o_cden"></svg>
      </div>
      <div class="card" id="rescard">
        <h2><span class="tag" style="background:#8b949e"></span>Residual
          <span class="lab">denoised &minus; raw &middot; mid-grey = unchanged</span></h2>
        <video id="cres" muted playsinline preload="auto"></video>
      </div>
    </div>
    <div class="wavecol">
      <div class="wf"><canvas id="wave"></canvas></div>
      <div class="hint" id="labnote" style="display:none"></div>
    </div>
  </div>
  <div class="legend">
    <span><span class="sw" style="border-color:#f2b544"></span>raw ROI trace</span>
    <span><span class="sw" id="lsw"></span><span id="llab">denoised</span></span>
    <span><b style="color:#3fb950">▲</b> confirmed spike peak</span>
    <span><b style="color:#e0457b">▽</b> confirmed dip (between-peak trough)</span>
    <span><b style="color:#8b949e">▮</b> auto-detected 5σ event (from raw)</span>
    <span class="sub">peaks and dips are marked only in the lane below the trace — labelled
      P1/D/P2 + frame number once you zoom in</span>
  </div>
  <div class="hint" id="foot"></div>
</main>

<script id="payload" type="application/json">__PAYLOAD__</script>
<script>
const P = JSON.parse(document.getElementById('payload').textContent);
const RAW = P.methods.find(m => m.id === P.raw_id);
const DEN = P.methods.filter(m => m.id !== P.raw_id);
const $ = id => document.getElementById(id);

let mi = 0, roi = (P.roi_ids && P.roi_ids.indexOf(7) >= 0) ? P.roi_ids.indexOf(7) : (P.n_roi > 7 ? 7 : 0), mode = 'all', speed = 1, zoom = null;
// Every mode spans all P.T raw frames, only the wall-clock length differs, so frame is the
// canonical coordinate everywhere and switching mode preserves it.
function dur() { return P.modes[mode].dur; }

// raw frame  <->  time, VIA THE MODE'S OWN VIDEO FRAME INDEX.
// Mapping straight through `dur` is only right for `all`, where video frame j IS raw frame
// j. `rt` holds 600 of 4400 (j = f x 599/4399) and `hz30` holds 300 blocks of 14.67 frames,
// so a proportional map lands between video frames and the crop shows a neighbour -- that
// was the offset. Always aim at the CENTRE of the video frame ((j + 0.5)/fps): landing on
// its leading edge lets a seek resolve one frame early.
function vidFrameOf(f) {
  const M = P.modes[mode];
  f = Math.min(P.T - 1, Math.max(0, Math.round(f)));
  if (mode === 'all') return Math.min(M.n - 1, f);
  return Math.min(M.n - 1, Math.floor(f * M.n / P.T));          // hz30: which block
}
function timeOf(f) {
  const M = P.modes[mode];
  return Math.min(M.n / M.fps - 1e-4, (vidFrameOf(f) + 0.5) / M.fps);
}
function frameOf(t) {
  const M = P.modes[mode];
  const j = Math.min(M.n - 1, Math.max(0, Math.floor(t * M.fps)));
  let f;
  if (mode === 'all') f = j;
  else f = Math.round((j + 0.5) * P.T / M.n);                   // centre of the block
  return Math.min(P.T - 1, Math.max(0, f));
}
// Discrete seek: snap to a whole frame, move every panel there, redraw.
function seekFrame(f) {
  f = Math.min(P.T - 1, Math.max(0, Math.round(f)));
  master.currentTime = timeOf(f);
  syncAll(true);
  draw();
}

document.title = `Dashboard — run12 ${P.acquisition}`;
$('acqlab').textContent =
  `${P.run || 'run12'} · acq ${P.acquisition} · ${P.T} frames @ ${P.fr} Hz · ${P.fov[0]}×${P.fov[1]} px`;
$('rawlab').textContent = RAW.label;
DEN.forEach((m, i) => $('method').add(new Option(m.label, i)));
for (let r = 0; r < P.n_roi; r++)
  $('roi').add(new Option(`ROI ${(P.roi_ids || [])[r] ?? r}  (${P.roi_area[r]} px)`, r));
$('roi').value = roi;

const vids = ['vraw', 'vden', 'vres', 'craw', 'cden', 'cres'].map(id => $(id));
const master = $('vraw');

function cur() { return DEN[mi]; }

let loadedKey = '';   // NEVER compare master.src to a 70 MB data: URI -- building
                      // `new URL(dataURI, location)` and string-comparing it on every
                      // method/ROI change is what made switching feel like a freeze.
function loadMedia() {
  const m = cur();
  const key = `${mode}|${mi}|${roi}`;
  if (key === loadedKey) return;
  const rawKey = key.split('|')[0];
  if (!loadedKey.startsWith(rawKey + '|')) master.src = RAW.fov[mode];
  $('vden').src = m.fov[mode];
  const fsrc = (m.fovres && m.fovres[mode]) ? m.fovres[mode] : '';
  $('vres').src = fsrc;
  $('fovrescard').style.display = fsrc ? '' : 'none';
  document.querySelector('.movies').classList.toggle('two', !fsrc);
  $('craw').src = RAW.crop[mode][roi];
  $('cden').src = m.crop[mode][roi];
  const rsrc = (m.cropres && m.cropres[mode]) ? m.cropres[mode][roi] : '';
  $('cres').src = rsrc;
  $('rescard').style.display = rsrc ? '' : 'none';
  loadedKey = key;
  $('denlab').textContent = m.label;
  $('croplab').textContent = `ROI ${(P.roi_ids || [])[roi] ?? roi}`;
  $('dtag').style.background = m.color;
  $('ctag').style.background = m.color;
  $('lsw').style.borderColor = m.color;
  $('llab').textContent = m.label.split('—')[0].trim();
  $('foot').textContent =
    `${(m.bytes / 1e6).toFixed(0)} MB of video for this method · full-FOV + ${P.n_roi} ROI crops`;
  applyRate();
  placeOvl();
}

// Cell outlines (the roistack the cell terms were trained on), drawn over the movies at native pixels.
// FOV: every listed cell, the selected one in amber. Crops: the selected cell.
const OVL = [['vraw', 'o_vraw', 'fov'], ['vden', 'o_vden', 'fov'], ['craw', 'o_craw', 'crop'], ['cden', 'o_cden', 'crop']];
function placeOvl() {
  const on = $('outl').checked;
  OVL.forEach(([vid, oid, kind]) => {
    const v = $(vid), s = $(oid);
    if (!on || !v.videoWidth || !P.roi_outline_fov) { s.style.display = 'none'; return; }
    Object.assign(s.style, { display: '', left: v.offsetLeft + 'px', top: v.offsetTop + 'px', width: v.offsetWidth + 'px', height: v.offsetHeight + 'px' });
    s.setAttribute('viewBox', `0 0 ${v.videoWidth} ${v.videoHeight}`); s.setAttribute('preserveAspectRatio', 'xMidYMid meet');
    const path = (d, c, o, w) => `<path d="${d}" fill="none" stroke="${c}" stroke-opacity="${o}" stroke-width="${w}" vector-effect="non-scaling-stroke"/>`;
    s.innerHTML = kind === 'fov'
      ? P.roi_outline_fov.map((d, r) => r === roi ? '' : path(d, '#5ad1e6', 0.6, 0.8)).join('') + path(P.roi_outline_fov[roi], '#ffb000', 1, 1.4)
      : path(P.roi_outline_crop[roi], '#ffb000', 1, 1.5);
  });
}
['vraw', 'vden', 'craw', 'cden'].forEach(id => $(id).addEventListener('loadedmetadata', placeOvl));
window.addEventListener('resize', placeOvl);
$('outl').addEventListener('change', placeOvl);

// playbackRate is used ONLY to slow down, never to speed up. Slowing is the direction
// browsers handle reliably -- the decoder has strictly more time per frame, so 0.5x and
// 0.25x just work. Every failure recorded in the module docstring came from asking for
// MORE than 1x, which starves the decoder; that is why the modes carry the speed-up and
// this control only ever divides. defaultPlaybackRate matters too: a new src resets
// playbackRate back to it, so setting playbackRate alone is undone by the next load.
function setRateOn(v) {
  try { v.defaultPlaybackRate = speed; v.playbackRate = speed; } catch (e) {}
}
vids.forEach(v => v.addEventListener('loadedmetadata', () => setRateOn(v)));

function applyRate() {
  vids.forEach(setRateOn);
  const M = P.modes[mode], secs = M.dur / speed;
  $('ratelab').textContent =
    `${M.label}${speed === 1 ? '' : ` at ${speed}×`} · plays for ${secs.toFixed(2)} s · ${M.note}`;
}

// ---- one clock, driven by requestAnimationFrame ------------------------------
// The old version slaved the panels on the master's `timeupdate`, which the spec only
// requires to fire about 4x/second -- at any real playback rate that let the four movies
// drift by tens of frames before a correction landed, and it repainted the waveform
// playhead 4x/second so the trace "skipped". rAF runs at the display rate (~60 Hz), so
// the playhead is smooth and drift is caught within a frame or two.
//
// Correct to one output frame, no tighter. Drift under one display refresh (~17 ms) is
// painted in the same compositor frame and cannot be seen, while every `currentTime =`
// forces a seek on a multi-MB data: URI -- over-correcting stutters worse than the drift
// it is fixing. Both modes play at 1.0x, so this is just their own frame interval.
function tolerance() {
  // 17 ms of WALL clock is 17ms x playbackRate of media time; at 0.25x the panels must be
  // four times tighter to look equally aligned.
  return Math.max(1 / P.modes[mode].fps, 0.017 * speed);
}

function syncAll(force) {
  const t = master.currentTime, tol = tolerance();
  vids.forEach(v => {
    if (v === master || v.readyState < 2) return;
    if (force || Math.abs(v.currentTime - t) > tol) v.currentTime = t;
  });
}

let rafId = null;
function tick() {
  syncAll(false);
  draw();
  rafId = master.paused ? null : requestAnimationFrame(tick);
}
function startTick() { if (rafId === null) rafId = requestAnimationFrame(tick); }

// Start every panel from the SAME time in the SAME tick, otherwise they begin staggered by
// however long each play() promise took to resolve and never recover.
async function playAll() {
  const t = master.currentTime;
  vids.forEach(v => { if (v !== master && v.readyState >= 1) v.currentTime = t; });
  await Promise.allSettled(vids.map(v => v.play()));
  startTick();
}
function pauseAll() {
  vids.forEach(v => v.pause());
  syncAll(true);
  draw();
}

master.addEventListener('seeked', () => { syncAll(true); draw(); });
master.addEventListener('play', () => { $('play').textContent = '❚❚ pause'; startTick(); });
master.addEventListener('pause', () => { $('play').textContent = '▶ play'; });
master.addEventListener('ended', () => {
  vids.forEach(v => { v.pause(); v.currentTime = 0; });
  $('play').textContent = '▶ play';
  draw();
});
// A panel that stalls (decoder hiccup at 440 fps) would otherwise silently fall behind
// and stay behind; re-pin it to the master as soon as it can play again.
vids.forEach(v => v.addEventListener('canplay', () => {
  if (v !== master && !master.paused) v.currentTime = master.currentTime;
}));

$('play').onclick = () => master.paused ? playAll() : pauseAll();

// ---- staged selection + explicit render -------------------------------------
// Swapping a method swaps two data: URIs worth tens of MB. Doing that on every keystroke
// of a <select> is what felt "glitchy". The selects now only STAGE a choice; ↻ render
// commits it, and the button lights up while a change is pending.
let pending = false;
function markPending() {
  pending = (+$('method').value !== mi) || (+$('roi').value !== roi);
  $('render').classList.toggle('on', pending);
  $('render').textContent = pending ? '↻ render (pending)' : '↻ render';
}
function commit() {
  const wasPlaying = !master.paused;
  mi = +$('method').value;
  roi = +$('roi').value;
  loadMedia();
  draw();
  markPending();
  if (wasPlaying) playAll();
}
$('method').onchange = markPending;
$('roi').onchange = markPending;
$('render').onclick = commit;

$('rate').onclick = e => {
  const b = e.target.closest('button'); if (!b) return;
  const f = frameNow(), wasPlaying = !master.paused;
  mode = b.dataset.mode;
  [...$('rate').children].forEach(x => x.classList.toggle('on', x === b));
  loadMedia();                       // swaps to the other encode of the same 10.00 s
  const restore = () => { master.currentTime = timeOf(f); syncAll(true); draw(); };
  if (master.readyState >= 1) restore();
  else master.addEventListener('loadedmetadata', restore, { once: true });
  applyRate();
  if (wasPlaying) playAll();
};
$('speed').onclick = e => {
  const b = e.target.closest('button'); if (!b) return;
  speed = +b.dataset.speed;
  [...$('speed').children].forEach(x => x.classList.toggle('on', x === b));
  applyRate();
};
$('labdff').onchange = () => { $('labnote').style.display = labOn() ? '' : 'none'; draw(); };
// ---- detected spikes (2026-11-13): before (raw) / after (selected denoised method) ----
// Detector = EXACTLY eval/score_one_ruler.py detect_events (fixed 2026-11-13: the first version used a moving average
// and merged every above-threshold run into one mark, so a doublet such as ROI 7 frames 1651 + 1655 showed as one spike):
// ROI-mean trace minus its 51-frame running MEDIAN (edges replicated), sigma = 1.4826 x MAD of that high-pass, frames above
// 5 sigma that are the maximum of their +-2-frame neighbourhood, kept peaks more than 2 frames apart.
// Always on the ROI MEAN trace (not dF/F), so the marks do not change with the dF/F toggle.
const _spk = {};
function spikesOf(m, r) {
  const k = m.id + '|' + r;
  if (_spk[k]) return _spk[k];
  const y = m.roi_mean[r], n = y.length, half = 25, hp = new Float64Array(n), win = new Float64Array(2 * half + 1);
  for (let i = 0; i < n; i++) {
    for (let j = -half; j <= half; j++) win[j + half] = y[Math.min(n - 1, Math.max(0, i + j))];
    const w = Float64Array.from(win).sort(); hp[i] = y[i] - w[half];
  }
  const med = arr => { const q = Float64Array.from(arr).sort(); const m2 = q.length >> 1; return q.length % 2 ? q[m2] : (q[m2 - 1] + q[m2]) / 2; };
  const md = med(hp), sig = 1.4826 * med(hp.map(v => Math.abs(v - md)));
  const out = [];
  if (sig > 0) for (let c = 0; c < n; c++) {
    if (!(hp[c] > 5 * sig)) continue;
    let mx = -Infinity; for (let j = Math.max(0, c - 2); j <= Math.min(n - 1, c + 2); j++) mx = Math.max(mx, hp[j]);
    if (hp[c] === mx && (!out.length || c - out[out.length - 1] > 2)) out.push(c);
  }
  return (_spk[k] = out);
}
function spikeSummary() {
  const A = spikesOf(RAW, roi), B = spikesOf(cur(), roi);
  const both = A.filter(f => B.some(g => Math.abs(g - f) <= 2)).length;
  return { A, B, both };
}
$('spkraw').onchange = draw;
$('spkden').onchange = draw;
$('reset').onclick = () => { zoom = null; draw(); };

// ---- zoom buttons (drag still works; these make it discoverable) -------------
function setZoom(a, b) {
  a = Math.max(0, Math.round(a)); b = Math.min(P.T - 1, Math.round(b));
  zoom = (b - a >= 3 && (b - a) < P.T - 1) ? [a, b] : null;
  draw();
}
$('zoomseg').onclick = e => {
  const b = e.target.closest('button'); if (!b) return;
  const [f0, f1] = view(), span = f1 - f0, mid = frameNow() >= f0 && frameNow() <= f1
    ? frameNow() : (f0 + f1) / 2;
  if (b.dataset.zoom === 'in') setZoom(mid - span / 4, mid + span / 4);
  else if (b.dataset.zoom === 'out') setZoom(mid - span, mid + span);
  else {
    // fit the nearest confirmed reference event, else the nearest auto-detected anchor
    const refs = P.reference_events.filter(x => x.roi === roi);
    const fr = [].concat(...refs.map(x => [...(x.peak_frames || []), ...(x.dip_frames || [])]));
    const cands = fr.length ? fr : P.anchors[roi];
    if (!cands.length) return;
    const c = cands.reduce((p, q) => Math.abs(q - mid) < Math.abs(p - mid) ? q : p);
    setZoom(c - 60, c + 60);
  }
};

// ---- traces -----------------------------------------------------------------
function trace(m) {
  return { y: (labOn() ? m.roi_dff : m.roi_mean)[roi], step: 1 };
}

// ---- canvas -----------------------------------------------------------------
const cv = $('wave'), ctx = cv.getContext('2d');
// Bind the crop column's height to the waveform card. A ResizeObserver rather than a call at
// the end of draw(): draw() sets cv.style.height from ROWH, and the .wf border-box only
// settles after the browser has laid that out, so reading it inside draw() is one frame stale
// on the first paint (and wrong whenever the frame-number strip appears or disappears).
(function bindCropHeight() {
  const wf = document.querySelector('.wf'), lower = document.querySelector('.lower');
  if (!wf || !lower) return;
  const fit = () => lower.style.setProperty(
      '--waveh', Math.round(wf.getBoundingClientRect().height) + 'px');
  if (window.ResizeObserver) new ResizeObserver(fit).observe(wf);
  window.addEventListener('resize', fit);
  fit();
})();
// ROWH leaves room for the marker lane PLUS a label line above it (peak "P1 1234") and
// below it (dip "D 1234"), so nothing has to be drawn across the trace.
// PAD.b holds the frame ruler (ticks + frame numbers) above the f0/f1 readout line.
const PAD = { l: 62, r: 14, t: 10, b: 46 }, LANE = 16, ROWH = 178;

// Raw and denoised are ALWAYS both drawn, always at the native 440 Hz. The old
// show/hide + neuropil + bin-to-30Hz checkboxes are gone: this page exists to compare two
// traces, so hiding one or resampling them was never the useful state.
// The residual trace is derived, never encoded: (denoised - raw) on the SAME per-ROI
// series the two rows above already carry, so it cannot disagree with them. Cached per
// method id because draw() runs on every seek.
const _resCache = {};
function residualMethod() {
  const m = cur();
  if (_resCache[m.id]) return _resCache[m.id];
  const diff = (A, B) => A.map((row, r) => row.map((v, i) => v - B[r][i]));
  const o = { id: '__res__', label: 'residual', color: '#8b949e',
              roi_mean: diff(m.roi_mean, RAW.roi_mean),
              roi_dff:  diff(m.roi_dff,  RAW.roi_dff) };
  _resCache[m.id] = o;
  return o;
}
function rows() {
  return [{ m: RAW, color: '#f2b544', name: 'raw' },
          { m: cur(), color: cur().color, name: 'denoised' },
          { m: residualMethod(), color: '#8b949e', name: 'residual' }];
}
function labOn() { return $('labdff').checked; }

function view() { return zoom || [0, P.T - 1]; }

function draw() {
  const rs = rows();
  const W0 = cv.clientWidth;
  // Reserve a header strip for per-frame numbers once frames are wide enough to label,
  // written sideways exactly like the roi7 explorer.
  const fwPre = (W0 - PAD.l - PAD.r) / Math.max(1, (zoom ? zoom[1] - zoom[0] : P.T - 1));
  const FLBL = fwPre >= 7 ? 40 : 0;
  const W = W0, H = Math.max(1, rs.length) * ROWH + PAD.t + FLBL + PAD.b;
  const dpr = window.devicePixelRatio || 1;
  cv.width = W * dpr; cv.height = H * dpr; cv.style.height = H + 'px';
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, W, H);
  if (!rs.length) return;

  const [f0, f1] = view();
  const plotW = W - PAD.l - PAD.r;
  const x = f => PAD.l + (f - f0) / Math.max(1, f1 - f0) * plotW;
  // Frame f is drawn as the column [x(f), x(f+1)); anything that points AT a frame
  // must use the column centre. Mixing x(f) (left edge) for markers with the centre
  // for dots and labels is what made the glyphs sit half a frame off the data.
  const xc = f => (x(f) + x(f + 1)) / 2;

  const fw = plotW / Math.max(1, f1 - f0);   // px per raw frame, used by every row
  const marked = zoom !== null;              // events are marked ONLY when zoomed in
  if (FLBL) {
    ctx.save();
    ctx.fillStyle = '#8b949e';
    ctx.font = '10px ui-monospace,Menlo,monospace';
    ctx.textAlign = 'right'; ctx.textBaseline = 'middle';
    const everyN = fw >= 11 ? 1 : Math.ceil(11 / fw);
    for (let f = Math.ceil(f0 / everyN) * everyN; f <= f1; f += everyN) {
      const px = xc(f);
      if (px < PAD.l || px > PAD.l + plotW) continue;
      ctx.save();
      ctx.translate(px, PAD.t + FLBL - 4);
      ctx.rotate(-Math.PI / 2);
      ctx.fillText(String(f), 0, 0);
      ctx.restore();
    }
    ctx.restore();
  }
  const refs = P.reference_events.filter(e => e.roi === roi);
  const anchors = P.anchors[roi];
  $('zoomlab').textContent = zoom
    ? `zoom ${f1 - f0 + 1} frames (${((f1 - f0 + 1) / P.fr * 1000).toFixed(0)} ms)`
    : `full ${P.T} frames`;

  rs.forEach((row, ri) => {
    const top = PAD.t + FLBL + ri * ROWH;
    const h = ROWH - LANE - 32;
    const { y, step } = trace(row.m);
    const i0 = Math.max(0, Math.floor(f0 / step)), i1 = Math.min(y.length - 1, Math.ceil(f1 / step));
    let lo = Infinity, hi = -Infinity;
    for (let i = i0; i <= i1; i++) { if (y[i] < lo) lo = y[i]; if (y[i] > hi) hi = y[i]; }
    const pad = (hi - lo) * 0.08 || 1; lo -= pad; hi += pad;
    const yy = v => top + h - (v - lo) / (hi - lo) * h;

    // frame
    ctx.strokeStyle = '#2a3038'; ctx.lineWidth = 1;
    ctx.strokeRect(PAD.l + .5, top + .5, plotW, h);

    // NO event background rectangles. Removed 2026-08-17: the green/pink peak-dip-peak
    // highlights and then the neutral anchor bands were both called distracting. Events
    // are shown ONLY as markers in the lane below, and only once zoomed in (see `marked`).
    // The alternating per-frame column shading further down is a different thing -- that is
    // the frame grid, not an event highlight, and it stays.
    // label + scale
    ctx.fillStyle = '#8b949e'; ctx.font = '11px ui-monospace,Menlo,monospace';
    ctx.textAlign = 'right';
    const fmt = v => labOn() ? v.toFixed(2) : v.toFixed(0);
    ctx.fillText(fmt(hi), PAD.l - 6, top + 10);
    ctx.fillText(fmt(lo), PAD.l - 6, top + h);
    ctx.textAlign = 'left';
    ctx.fillStyle = row.color; ctx.font = '12px system-ui';
    ctx.fillText(row.name === 'raw' ? 'Raw'
                 : row.name === 'residual' ? 'Residual  \u2014  denoised \u2212 raw'
                 : 'Denoised', PAD.l + 8, top + 14);

    // zero reference
    if (lo < 0 && hi > 0) {
      ctx.strokeStyle = 'rgba(139,148,158,.45)'; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(PAD.l, yy(0) + .5); ctx.lineTo(PAD.l + plotW, yy(0) + .5);
      ctx.stroke();
    }
    // per-frame column shading: once a frame is wide enough to see, give every frame its
    // own alternating block so a single frame can actually be pinpointed and clicked.
    if (fw >= 3) {
      for (let i = i0; i <= i1; i++) {
        if (i % 2) continue;
        ctx.fillStyle = 'rgba(255,255,255,.030)';
        ctx.fillRect(x(i * step), top + 1, Math.max(1, fw * step), h - 2);
      }
    }

    // trace — min/max envelope when more than one sample lands per pixel, otherwise a
    // STEP (staircase): a sample is held flat across its own frame, which is what the data
    // actually is. A smooth polyline interpolates between frames and invents values.
    ctx.strokeStyle = row.color; ctx.lineWidth = 1; ctx.beginPath();
    const per = (i1 - i0) / plotW;
    if (per > 1.2) {
      for (let px = 0; px < plotW; px++) {
        const a = i0 + Math.floor(px * per), b = Math.min(i1, i0 + Math.floor((px + 1) * per));
        let mn = Infinity, mx = -Infinity;
        for (let i = a; i <= b; i++) { if (y[i] < mn) mn = y[i]; if (y[i] > mx) mx = y[i]; }
        if (mn === Infinity) continue;
        ctx.moveTo(PAD.l + px + .5, yy(mn)); ctx.lineTo(PAD.l + px + .5, yy(mx));
      }
      ctx.stroke();
    } else {
      for (let i = i0; i <= i1; i++) {
        const xa = x(i * step), xb = x((i + 1) * step), yv = yy(y[i]);
        i === i0 ? ctx.moveTo(xa, yv) : ctx.lineTo(xa, yv);   // riser to this frame
        ctx.lineTo(xb, yv);                                   // held across the frame
      }
      ctx.stroke();
      if (fw >= 6) {                                          // one dot per sample
        ctx.fillStyle = row.color;
        for (let i = i0; i <= i1; i++) {
          ctx.beginPath();
          ctx.arc((x(i * step) + x((i + 1) * step)) / 2, yy(y[i]), 1.9, 0, 6.2832);
          ctx.fill();
        }
      }
    }

    // ---- MARKER LANE (below the axis) ----
    // Markers appear ONLY when zoomed in. At full view the events are hundreds of frames
    // apart and the glyphs just clutter the trace; zoomed in they are what you are looking at.
    const ly = top + h + 14;   // gap holds the "P1 <frame>" label line
    ctx.fillStyle = '#161b22'; ctx.fillRect(PAD.l, ly, plotW, LANE);
    ctx.strokeStyle = '#2a3038'; ctx.strokeRect(PAD.l + .5, ly + .5, plotW, LANE);
    if (!marked) {
      ctx.fillStyle = '#5b6472'; ctx.font = '10px system-ui'; ctx.textAlign = 'center';
      ctx.fillText('zoom in to mark events', PAD.l + plotW / 2, ly + LANE - 4);
    }
    // detected spikes (toggles): orange up-triangles = found on RAW, blue down-triangles = found on
    // the selected DENOISED trace. Shown at every zoom; drawn in the lane, never across the trace.
    if (row.name !== 'residual' && ($('spkraw').checked || $('spkden').checked)) {
      const S = spikeSummary();
      if ($('spkraw').checked) {
        ctx.fillStyle = '#f2b544';
        for (const f of S.A) { if (f < f0 || f > f1) continue; const px = xc(f);
          ctx.beginPath(); ctx.moveTo(px, ly + 1); ctx.lineTo(px - 4, ly + 8); ctx.lineTo(px + 4, ly + 8); ctx.closePath(); ctx.fill(); }
      }
      if ($('spkden').checked) {
        ctx.fillStyle = '#58a6ff';
        for (const f of S.B) { if (f < f0 || f > f1) continue; const px = xc(f);
          ctx.beginPath(); ctx.moveTo(px - 4, ly + 8); ctx.lineTo(px + 4, ly + 8); ctx.lineTo(px, ly + 15); ctx.closePath(); ctx.fill(); }
      }
      if (ri === 0) {
        ctx.font = '12px system-ui'; ctx.textAlign = 'right';
        const parts = [];
        if ($('spkraw').checked) parts.push(`\u25B2 before: ${S.A.length}`);
        if ($('spkden').checked) parts.push(`\u25BC after (${cur().id}): ${S.B.length}`);
        if ($('spkraw').checked && $('spkden').checked) parts.push(`in both (\u00B12 frames): ${S.both}`);
        ctx.fillStyle = '#c9d1d9'; ctx.fillText(parts.join('   '), PAD.l + plotW - 6, top + 14);
      }
    }
    // auto-detected events: thin ticks at the bottom of the lane
    ctx.strokeStyle = '#6e7681';
    ctx.beginPath();
    for (const f of (marked ? anchors : [])) {
      if (f < f0 || f > f1) continue;
      ctx.moveTo(xc(f) + .5, ly + LANE - 5); ctx.lineTo(xc(f) + .5, ly + LANE - 1);
    }
    ctx.stroke();
    // confirmed reference events: filled ▲ peaks, hollow ▽ dips.
    // Zoomed in far enough that glyphs no longer collide, each one is LABELLED with its
    // role in the peak-dip-peak triplet and its frame number. Still inside the lane --
    // nothing is ever drawn across the waveform (vertical lines "get confusing").
    const labelled = (f1 - f0) <= 400;
    for (const e of (marked ? refs : [])) {
      const peaks = (e.peak_frames || []).slice().sort((a, b) => a - b);
      const dips = (e.dip_frames || []).slice().sort((a, b) => a - b);
      peaks.forEach((f, pi) => {
        if (f < f0 || f > f1) return;
        const px = xc(f);
        ctx.fillStyle = '#3fb950'; ctx.beginPath();
        ctx.moveTo(px, ly + 3); ctx.lineTo(px - 4.5, ly + 11); ctx.lineTo(px + 4.5, ly + 11);
        ctx.closePath(); ctx.fill();
        if (labelled) {
          ctx.fillStyle = '#3fb950'; ctx.font = '10px ui-monospace,Menlo,monospace';
          ctx.textAlign = 'center';
          ctx.fillText(`P${pi + 1} ${f}`, px, ly - 2);
        }
      });
      dips.forEach((f, di) => {
        if (f < f0 || f > f1) return;
        const px = xc(f);
        ctx.strokeStyle = '#e0457b'; ctx.lineWidth = 1.4; ctx.beginPath();
        ctx.moveTo(px - 4.5, ly + 4); ctx.lineTo(px + 4.5, ly + 4); ctx.lineTo(px, ly + 12);
        ctx.closePath(); ctx.stroke();
        if (labelled) {
          ctx.fillStyle = '#e0457b'; ctx.font = '10px ui-monospace,Menlo,monospace';
          ctx.textAlign = 'center';
          ctx.fillText(`D ${f}`, px, ly + LANE + 10);
        }
      });
    }
    // auto-detected anchors get their frame number too, once there is room for it
    if (labelled && (f1 - f0) <= 150) {
      ctx.fillStyle = '#6e7681'; ctx.font = '9px ui-monospace,Menlo,monospace';
      ctx.textAlign = 'center';
      for (const f of anchors) {
        if (f < f0 || f > f1) continue;
        if (refs.some(e => [...(e.peak_frames || []), ...(e.dip_frames || [])]
                            .some(g => Math.abs(g - f) < 2))) continue;
        ctx.fillText(String(f), xc(f), ly + LANE - 6);
      }
    }
  });

  // playhead + x axis
  const f = frameNow();
  if (f >= f0 && f <= f1) {
    ctx.strokeStyle = 'rgba(88,166,255,.85)'; ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(xc(f) + .5, PAD.t); ctx.lineTo(xc(f) + .5, H - PAD.b); ctx.stroke();
  }
  // ---- FRAME RULER: ticks + frame numbers along the axis, no lines into the plot ----
  {
    const span = f1 - f0;
    // a "nice" step that yields ~8 ticks
    const raw = span / 8;
    const pow = Math.pow(10, Math.floor(Math.log10(Math.max(1, raw))));
    const stepF = [1, 2, 5, 10].map(k => k * pow).find(v => v >= raw) || pow * 10;
    const ry = H - PAD.b + 4;
    ctx.strokeStyle = '#3a424c'; ctx.lineWidth = 1;
    ctx.fillStyle = '#8b949e'; ctx.font = '10px ui-monospace,Menlo,monospace';
    ctx.textAlign = 'center';
    ctx.beginPath();
    for (let f = Math.ceil(f0 / stepF) * stepF; f <= f1; f += stepF) {
      const px = xc(f);
      if (px < PAD.l + 14 || px > PAD.l + plotW - 14) continue;
      ctx.moveTo(px + .5, ry); ctx.lineTo(px + .5, ry + 4);
      ctx.fillText(String(f), px, ry + 14);
    }
    ctx.stroke();
  }
  ctx.fillStyle = '#8b949e'; ctx.font = '11px ui-monospace,Menlo,monospace';
  ctx.textAlign = 'left';
  ctx.fillText(`frame ${f0}   ${(f0 / P.fr).toFixed(2)} s`, PAD.l, H - 8);
  ctx.textAlign = 'right';
  ctx.fillText(`frame ${f1}   ${(f1 / P.fr).toFixed(2)} s`, PAD.l + plotW, H - 8);
  ctx.textAlign = 'center';
  ctx.fillStyle = '#58a6ff';
  ctx.fillText(`▲ frame ${f}`, Math.min(Math.max(xc(f), PAD.l + 50), PAD.l + plotW - 50), H - 8);

  if (drag) {
    ctx.fillStyle = 'rgba(88,166,255,.18)';
    ctx.fillRect(Math.min(drag.a, drag.b), PAD.t, Math.abs(drag.b - drag.a), H - PAD.t - PAD.b);
  }
}

function frameNow() { return frameOf(master.currentTime); }

// ---- zoom / seek ------------------------------------------------------------
let drag = null;
function frameAt(clientX) {
  const r = cv.getBoundingClientRect();
  const [f0, f1] = view();
  const plotW = cv.clientWidth - PAD.l - PAD.r;
  const t = (clientX - r.left - PAD.l) / plotW;
  // FLOOR, not round. The trace draws frame i as the column spanning [x(i), x(i+1)), so the
  // frame under the cursor is the one whose column CONTAINS it. Rounding returns the nearest
  // column EDGE instead, which put every click half a column out -- i.e. one frame late for
  // any click past the middle of a column.
  const f = f0 + Math.min(1, Math.max(0, t)) * (f1 - f0);
  return Math.min(P.T - 1, Math.max(0, Math.floor(f)));
}
cv.addEventListener('mousedown', e => {
  const r = cv.getBoundingClientRect();
  drag = { a: e.clientX - r.left, b: e.clientX - r.left, f: frameAt(e.clientX) };
});
window.addEventListener('mousemove', e => {
  if (!drag) return;
  drag.b = e.clientX - cv.getBoundingClientRect().left;
  draw();
});
window.addEventListener('mouseup', e => {
  if (!drag) return;
  const moved = Math.abs(drag.b - drag.a) > 6;
  const f = frameAt(e.clientX);
  if (moved) {
    const [a, b] = [drag.f, f].sort((p, q) => p - q);
    if (b - a >= 3) zoom = [a, b];
  } else {
    // A click is a DISCRETE frame selection: it snaps to a whole frame and drags both
    // FOV movies, both ROI crops and both waveform rows to it in one go.
    drag = null;
    seekFrame(f);
    return;
  }
  drag = null; draw();
});
cv.addEventListener('dblclick', () => { zoom = null; draw(); });

// Trackpad two-finger scroll = zoom, anchored on the frame under the cursor, exactly like
// the roi7 explorer. passive:false because we must preventDefault to stop the page scrolling.
cv.addEventListener('wheel', e => {
  e.preventDefault();
  const [f0, f1] = view();
  const span = f1 - f0;
  const anchor = frameAt(e.clientX);
  // ctrl+wheel is what a pinch gesture reports; treat it the same, just more sensitive.
  const k = Math.exp((e.ctrlKey ? 2.5 : 1.0) * e.deltaY * 0.002);
  const newSpan = Math.max(8, Math.min(P.T - 1, span * k));
  if (newSpan >= P.T - 1) { zoom = null; draw(); return; }
  const frac = span > 0 ? (anchor - f0) / span : 0.5;   // keep that frame under the cursor
  setZoom(anchor - frac * newSpan, anchor + (1 - frac) * newSpan);
}, { passive: false });
window.addEventListener('resize', draw);

// arrow keys step frame by frame — the whole point on a 3-frame doublet
window.addEventListener('keydown', e => {
  if (e.target.tagName === 'SELECT' || e.target.tagName === 'INPUT') return;
  if (e.key === ' ') { e.preventDefault(); master.paused ? playAll() : pauseAll(); }
  const d = e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : 0;
  if (d) {
    e.preventDefault(); pauseAll();
    master.currentTime = timeOf(frameNow() + d);
  }
});

vids.forEach(v => v.addEventListener('error', () => {
  const box = v.closest('.card');
  if (box && !box.querySelector('.err')) {
    const d = document.createElement('div');
    d.className = 'err';
    d.style.padding = '10px 12px';
    d.textContent = 'could not load ' + (v.getAttribute('src') || '(no src)') +
      ' — keep index.html and media/ in the same folder, and if your browser blocks ' +
      'file:// media, serve it with:  python3 -m http.server  in this directory';
    box.appendChild(d);
  }
}));

$('labnote').textContent = P.lab_note || '';
loadMedia();
applyRate();
markPending();
master.addEventListener('loadeddata', draw, { once: true });
draw();
</script>
"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="run12", choices=sorted(RUNS),
                    help="which acquisition series: picks the roistack, the raw movie, and "
                         "whether reference events / a photodiode exist at all")
    ap.add_argument("--acq", default="00017")
    ap.add_argument("--rois", help="comma list of ROI indices to keep (default all). run11 "
                                   "has 42; a single-file page cannot carry them all")
    ap.add_argument("--methods", help="comma list of denoised ids; default = all")
    ap.add_argument("--fov-crf", type=int, default=26)
    ap.add_argument("--crop-crf", type=int, default=23)
    ap.add_argument("--preset", default="slow")
    ap.add_argument("--with-residuals", action="store_true",
                    help="explicitly request residual videos and traces; default is lite only")
    ap.add_argument("--fovres", action="store_true", dest="want_fovres",
                    help="also encode the WHOLE-MOVIE residual (denoised - raw over the full "
                         "FOV) and show it as a third panel beside raw and denoised. Off by "
                         "default: it is the single heaviest thing on the page.")
    ap.add_argument("--res-crf", type=int, default=30, dest="res_crf",
                    help="CRF for the residual videos only. Residual is noise-like and costs "
                         "~9x an ordinary crop at the same CRF, while being read for structure "
                         "rather than detail -- so it gets its own, higher, value.")
    ap.add_argument("--margin", type=int, default=8)
    ap.add_argument("--chunk", type=int, default=550)
    ap.add_argument("--selfcontained", action="store_true",
                    help="also emit a single-file base64 copy (~440 MB for 8 methods)")
    ap.add_argument("--tag", default="dashboard",
                    help="output dir suffix: presentation/dashboard/run12_<acq>_<tag>/. Use a distinct "
                         "tag for a focused comparison so it cannot overwrite the full board.")
    ap.add_argument("--html-only", action="store_true", dest="html_only",
                    help="rebuild index.html from media/ already on disk; no re-encoding")
    ap.add_argument("--extra-methods", help="JSON [[id,label,colour,path_template],...]")
    ap.add_argument("--skip-missing", action="store_true",
                    help="drop rows whose tif is absent instead of failing -- the morning "
                         "build must not die because one overnight run did not finish")
    ap.add_argument("--resume", action="store_true",
                    help="skip any method whose media is already fully encoded")
    ap.add_argument("--list", action="store_true", help="print the method registry and exit")
    args = ap.parse_args()
    if args.list:
        select_run(args.run)
        print(f"{'id':16s} path")
        for k, lab, _c, t in [RAW] + DENOISED:
            print(f"{k:16s} {t}\n{'':16s} {lab}")
        return
    select_run(args.run)
    ids = [s for s in args.methods.split(",")] if args.methods else None
    roi_sel = [int(x) for x in args.rois.split(",")] if args.rois else None
    SKIP_MISSING[0] = bool(args.skip_missing)
    build(args.acq, ids, args.fov_crf, args.crop_crf, args.preset,
          args.margin, args.chunk, args.selfcontained, args.tag, args.html_only,
          load_extra(args.extra_methods) if args.extra_methods else None, roi_sel,
          args.resume, args.res_crf, args.want_fovres or args.with_residuals,
          lite=not args.with_residuals)


if __name__ == "__main__":
    main()

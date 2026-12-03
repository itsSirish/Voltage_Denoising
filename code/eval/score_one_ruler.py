#!/usr/bin/env python3
"""ONE RULER for the method comparison — ours and every rival, same script, same events.

Why this file exists
--------------------
Three background-sigma estimators are in circulation in this project and they disagree by
up to 3.5x on the same input (137.8 / 468.7 / 486.7 for run12 00017 raw). The 2026-08-28
comparison table was produced by an inline script that was never saved, so its numbers
cannot be reproduced or extended. This is that script, checked in, so every future row is
measured the same way.

The ruler
---------
  bg sigma     successive-difference MAD over pixels OUTSIDE every ROI dilated `--bg_dilate`
               px:  sigma = 1.4826 * MAD(diff_t x) / sqrt(2).  Robust to spikes and to any
               slow drift; the sqrt(2) undoes the differencing.
  cell sigma   the same estimator over pixels INSIDE the ROI union.  Contains real signal,
               so it is a companion number, never a target.
  amplitude    per event, on the 51-frame high-passed ROI-mean trace:
                   amp = hp_method[t_event] / hp_raw[t_event]
               reported as the median over events, its p25/p75, and a per-ROI median.
               1.0 = the event survives at full height; 0 = it was flattened away.
  d'           median event height / bg sigma, on the SAME movie.  A denoiser that halves
               the spike and quarters the noise still wins here, which is the trade the
               project actually cares about; bg sigma alone ranks a flattener first
               (measured: on simulated ground truth, rho(bg sigma, true amplitude) = +1.00).

Events are frozen, not re-detected per method: they are found once on `--ref` (5 sigma of
the 51-frame high-pass of each ROI trace) and every row is scored on that same list, so a
method cannot improve its own score by moving the goalposts.

Usage
-----
  python eval/score_one_ruler.py --out figs/x/oneruler.json \
      --ref experiments/new_runs/recon/run12_yfloor_inputs/recon_00017_adaptive_yfloor.tif \
      --roistack data/run12/masks/hand_masks.tif \
      name1=path/to/denoised.tif name2=...
"""
import argparse, json, os, sys
import numpy as np
import tifffile
from scipy import ndimage as ndi

CHUNK = 400  # frames per read; a 4400x180x468 float32 movie is 1.5 GB


def load_masks(roistack, bg_dilate):
    rs = tifffile.imread(roistack) > 0
    if rs.ndim != 3:
        raise SystemExit(f"roistack must be (n_roi,H,W), got {rs.shape}")
    cell = rs.any(0)
    bg = ~ndi.binary_dilation(cell, iterations=bg_dilate)
    return rs, cell, bg


def read_masked(path, cell, bg, rois, ref_T=None, t_offset=None):
    """One pass over the movie -> (bg pixel matrix, cell pixel matrix, per-ROI traces, T, t_off).

    Handles the two shape mismatches on disk: SUPPORT drops `input_frames-1` frames from
    the ends, and the two-branch stack sometimes writes reflect-padded 192x480 frames.

    TEMPORAL ALIGNMENT (added 2026-09-03 -- this was documented above but never implemented,
    so every temporally-cropped row was scored at the WRONG frames).  A method that drops
    frames from the ends returns T < ref_T, and its frame 0 corresponds to reference frame
    `t_off`.  Events are frozen on the reference, so the candidate must be indexed at
    `t - t_off` or the event list lands on the wrong samples entirely.  Measured on
    run12 00017 SUPPORT ep399 by trace cross-correlation: T=4340 vs ref 4400, best lag 30
    (r=0.78; r<=0.02 at every other lag), i.e. exactly the symmetric (ref_T - T)//2 that is
    assumed here -- consistent with the centred spatial crop just below.  Pass `t_offset`
    to override when a method is not symmetric.
    """
    m = tifffile.memmap(path, mode="r")
    T, H, W = m.shape
    h, w = cell.shape
    if (H, W) != (h, w):
        if H < h or W < w:
            raise SystemExit(f"{path}: {H}x{W} smaller than the mask {h}x{w}")
        oy, ox = (H - h) // 2, (W - w) // 2
    else:
        oy = ox = 0
    bgs, cells = [], []
    traces = {r: [] for r in rois}
    for t0 in range(0, T, CHUNK):
        a = np.asarray(m[t0:t0 + CHUNK], dtype=np.float32)
        if oy or ox:
            a = a[:, oy:oy + h, ox:ox + w]
        bgs.append(a[:, bg])
        cells.append(a[:, cell])
        for r in rois:
            traces[r].append(a[:, rois[r]].mean(1))
    del m
    if t_offset is not None:
        ot = int(t_offset)
    elif ref_T is not None and T < ref_T:
        ot = (ref_T - T) // 2
    else:
        ot = 0
    if ot:
        print(f"[ruler] {os.path.basename(path)}: T={T} vs ref {ref_T} -> frame 0 aligns to "
              f"reference frame {ot}; events indexed at t-{ot}", flush=True)
    return (np.concatenate(bgs), np.concatenate(cells),
            {r: np.concatenate(v) for r, v in traces.items()}, T, ot)


def sd_mad(a):
    """Successive-difference MAD sigma over a (T, npix) block."""
    d = np.diff(a, axis=0).ravel()
    return float(1.4826 * np.median(np.abs(d - np.median(d))) / np.sqrt(2))


def highpass(t, win=51):
    return t - ndi.median_filter(t, size=win, mode="nearest")


def detect_events(traces, k=5.0, win=51, refractory=2):
    """5-sigma local maxima of the 51-frame high-passed ROI trace, on the reference movie."""
    ev = {}
    for r, t in traces.items():
        hp = highpass(t, win)
        sig = 1.4826 * np.median(np.abs(hp - np.median(hp)))
        if sig <= 0:
            ev[r] = []
            continue
        cand = np.where(hp > k * sig)[0]
        keep = []
        for c in cand:
            lo, hi = max(0, c - refractory), min(len(hp), c + refractory + 1)
            if hp[c] == hp[lo:hi].max() and (not keep or c - keep[-1] > refractory):
                keep.append(int(c))
        ev[r] = keep
    return ev


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("methods", nargs="+", help="name=path/to/denoised.tif")
    ap.add_argument("--ref", required=True, help="raw/reference movie: events and amp=1 come from it")
    ap.add_argument("--roistack", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--bg_dilate", type=int, default=8)
    ap.add_argument("--hp_win", type=int, default=51)
    ap.add_argument("--detect_k", type=float, default=5.0)
    ap.add_argument("--events_from", default="", help="reuse the event list in an existing ruler JSON")
    ap.add_argument("--ref_name", default="raw")
    a = ap.parse_args()

    rs, cell, bg = load_masks(a.roistack, a.bg_dilate)
    rois = {i: rs[i] for i in range(rs.shape[0])}
    print(f"[ruler] {rs.shape[0]} ROIs, {int(cell.sum())} cell px, {int(bg.sum())} bg px "
          f"(outside ROIs dilated {a.bg_dilate} px)", flush=True)

    print(f"[ruler] reference {a.ref}", flush=True)
    rbg, rcell, rtr, rT, _ = read_masked(a.ref, cell, bg, rois)

    if a.events_from:
        prev = json.load(open(a.events_from))
        ev = {i: list(v) for i, v in enumerate(prev["events_per_roi"]) if v}
        print(f"[ruler] events frozen from {a.events_from}", flush=True)
    else:
        ev = {r: v for r, v in detect_events(rtr, a.detect_k, a.hp_win).items() if v}
    n_ev = sum(len(v) for v in ev.values())
    print(f"[ruler] {n_ev} events on {len(ev)} ROIs: "
          + ", ".join(f"ROI{r}:{v}" for r, v in sorted(ev.items())), flush=True)
    if n_ev == 0:
        raise SystemExit("no events detected — nothing to score")

    rhp = {r: highpass(rtr[r], a.hp_win) for r in ev}
    rheight = {(r, t): float(rhp[r][t]) for r in ev for t in ev[r]}

    rows = []

    def score(name, path, bgm, cellm, tr, T, ot=0):
        bs, cs = sd_mad(bgm), sd_mad(cellm)
        hp = {r: highpass(tr[r], a.hp_win) for r in ev}
        amps, per = [], {}
        heights = []
        n_out = 0
        for r in sorted(ev):
            v = []
            for t in ev[r]:
                ti = t - ot                      # frozen event frame -> this movie's index
                if ti < 0 or ti >= len(hp[r]):
                    n_out += 1
                    continue
                heights.append(float(hp[r][ti]))
                v.append(float(hp[r][ti]) / rheight[(r, t)])
            if v:
                amps += v
                per[str(r)] = float(np.median(v))
        amps = np.array(amps)
        row = dict(name=name, path=path, frames=int(T), t_offset=int(ot),
                   events_outside_movie=int(n_out),
                   bg_sigma=round(bs, 3), cell_sigma=round(cs, 3),
                   noise_cut=round(rowsref["bg_sigma"] / bs, 2) if rowsref else 1.0,
                   amp=round(float(np.median(amps)), 4),
                   amp_p25=round(float(np.percentile(amps, 25)), 4),
                   amp_p75=round(float(np.percentile(amps, 75)), 4),
                   median_height=round(float(np.median(heights)), 1),
                   dprime=round(float(np.median(heights)) / bs, 2) if bs > 0 else None,
                   n_events=int(len(amps)), amp_per_roi=per)
        rows.append(row)
        print(f"  {name:24s} bg {row['bg_sigma']:9.2f}  cut {row['noise_cut']:6.2f}x  "
              f"cell {row['cell_sigma']:9.2f}  amp {row['amp']:.3f} "
              f"[{row['amp_p25']:.3f},{row['amp_p75']:.3f}]  d' {row['dprime']}", flush=True)

    rowsref = None
    score(a.ref_name, a.ref, rbg, rcell, rtr, rT, 0)
    rowsref = rows[0]
    rows[0]["noise_cut"] = 1.0

    for spec in a.methods:
        if "=" not in spec:
            print(f"[ruler] SKIP malformed '{spec}' (want name=path)", file=sys.stderr)
            continue
        name, path = spec.split("=", 1)
        # optional explicit temporal alignment: name=path@OFFSET (frame 0 of this movie
        # corresponds to reference frame OFFSET).  Omit it and a shorter movie is assumed
        # to be symmetrically cropped, which is what SUPPORT does.
        toff = None
        if "@" in path:
            path, _off = path.rsplit("@", 1)
            toff = int(_off)
        if not os.path.exists(path):
            print(f"[ruler] SKIP {name}: missing {path}", file=sys.stderr)
            continue
        mbg, mcell, mtr, T, ot = read_masked(path, cell, bg, rois, ref_T=rT, t_offset=toff)
        score(name, path, mbg, mcell, mtr, T, ot)

    out = dict(
        ref=a.ref, roistack=a.roistack, bg_dilate=a.bg_dilate,
        estimator="successive-difference MAD, bg = outside all ROIs dilated %d px" % a.bg_dilate,
        amplitude=f"ratio of the {a.hp_win}-frame high-passed ROI-mean trace at each frozen event frame",
        events_detected_on=f"{a.ref_name}, {a.detect_k} sigma of the {a.hp_win}-frame high-pass",
        n_events=n_ev,
        events_per_roi=[ev.get(i, []) for i in range(rs.shape[0])],
        rows=rows,
    )
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    json.dump(out, open(a.out, "w"), indent=1)
    print(f"[ruler] wrote {a.out}")


if __name__ == "__main__":
    main()

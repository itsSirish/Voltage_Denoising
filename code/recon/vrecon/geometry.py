"""geometry.py — the scan model: raw interleaved frame -> scattered samples (y, x, value).

The microscope writes a resonant fast-x / coarse slow-y raster, and an EOD (electro-optic
deflector) dithers the beam vertically within each line. So a raw "frame" is NOT an image: it
is a set of samples at irregular (y, x) positions, and every reconstruction method in
`vrecon.methods` is just a different way of turning that scattered cloud back into a picture.

  build_scan_model()  the (y, x) of every sample slot, from the resonant + raster geometry
  frame_samples()     one raw frame -> (py, px, val) at OUTPUT resolution, EOD included

The EOD offset is re-measured per line by a matched filter (`splatting.osc_matched_filt`)
rather than assumed, because its phase drifts.
"""
import numpy as np

from . import splatting as S


def build_scan_model(n_lines, n_line, p):
    """Sample positions on the FINE (upsampled) grid -> (sm, n_y, n_x).

    sm[i, j] = (y, x) of sample j on line i. Geometry matches `splatting.splat_series`:
    x follows the resonant cosine sweep (so samples bunch at the turnarounds), y advances
    linearly, and alternate lines are phase-shifted and read in opposite directions.
    """
    up = p["splat_grid_upsample_factor"]
    n_y = int(n_lines * p["eod_n_spots"] * up)
    n_x = int(n_y * p["scan_aspect"])
    nml = int(n_line / p["reso_temporal_fill_fraction"])
    nbl = nml - n_line
    ntot = n_lines * nml
    sff = np.sin(p["reso_temporal_fill_fraction"] * np.pi / 2)
    t = np.arange(ntot)
    y = np.linspace(0, n_y, ntot)
    x = np.cos(np.pi / nml * t) / sff
    x = (x + 1.0) / 2.0 * n_x
    ps = p["reso_phase_shift_px"]
    odd = (np.arange(n_line) + nbl / 2 - ps[0]).astype(int)
    even = (np.arange(n_line) + nbl / 2 + ps[1]).astype(int)
    sm = np.zeros((n_lines, n_line, 2), np.float32)
    for i in range(n_lines):
        m = even if i % 2 == 0 else odd
        sm[i, :, 0] = y[m + i * nml]
        sm[i, :, 1] = x[m + i * nml]
    return sm, n_y, n_x


def frame_samples(frame, sm, n_y, n_x, p, up):
    """One raw frame -> scattered points (py, px, val) at OUTPUT (not fine) resolution.

    py/px are float positions in output pixels; val is the fluorescence sample. This is the
    input every scattered-data method in `vrecon.methods` consumes. Channel 0 is fluorescence,
    channel 1 is the EOD monitor: its per-line offset is matched-filtered (the phase drifts,
    so it is measured, not assumed), normalized to [-0.5, 0.5], and scaled by eod_amplitude.
    """
    v = sm[:, :, 0].astype(np.float32, copy=True)
    u = sm[:, :, 1]
    s = np.empty(v.shape, np.float32)
    eod_amp_px = p["eod_amplitude"] * n_y
    eod_freq = None
    for i in range(frame.shape[1]):
        le = frame[1, i, :]
        le, eod_freq = S.osc_matched_filt(le, eod_freq, phase_shift=p["eod_phase_rad"][i % 2])
        le = (le - le.min()) / (le.max() - le.min()) - 0.5
        le = (eod_amp_px * le).astype(np.float32, copy=False)
        if i % 2 == 0:
            v[i, :] += le
            s[i, :] = frame[0, i, :]
        else:                                   # odd lines are scanned right-to-left
            v[i, :] += le[::-1]
            s[i, :] = frame[0, i, :][::-1]
    py = (v.ravel() / up).astype(np.float64)
    px = (u.ravel() / up).astype(np.float64)
    val = s.ravel().astype(np.float64)
    return py, px, val

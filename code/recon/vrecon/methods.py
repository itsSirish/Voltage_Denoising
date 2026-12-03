"""methods.py — the reconstruction methods, and the ONE registry of their parameters.

Every method answers the same question: given a frame's scattered samples (py, px, val)
from `vrecon.geometry.frame_samples`, what is the value at each output pixel?

    splat           Gaussian kernel-density splat  (the lab reference pipeline)
    nearest         nearest sample / Voronoi
    linear          Delaunay triangulation, nearest-filled
    idw             inverse-distance weighting over k neighbours
    kriging         Gaussian RBF / GP interpolation, local kNN
    adaptive        Gaussian with a LOCAL, density-adaptive bandwidth   <- headline method
    adaptive_sharp  same, tighter bandwidth (sharper, grainier)

`splat` is the odd one out: it works on the raw frame directly (it needs the fine grid before
downsampling), so it takes `(frame, sm, n_y, n_x, p)`. Every other method takes the scattered
cloud `(py, px, val, oy, ox)`.

REGISTRY is the single source of truth for each method's default parameters. These are the
values that produced the archive/code/figures_old in `archive/code/figures_old/` — previously they were copy-pasted into ten
different scripts as `ADA = {...}` / `KR = {...}` blocks, which is exactly how they drift.
"""
import numpy as np
import scipy.ndimage
from scipy.interpolate import RBFInterpolator, griddata
from scipy.spatial import cKDTree

from . import splatting as S
from .geometry import build_scan_model, frame_samples  # re-exported: callers want them here

# RBF kernels that need an explicit length-scale (epsilon); the rest are scale-free.
SCALE_KERNELS = {"multiquadric", "inverse_multiquadric", "inverse_quadratic", "gaussian"}


# ------------------------------------------------------------------ the methods
def recon_splat(frame, sm, n_y, n_x, p):
    """Reference Gaussian-kernel splat on the fine grid, then downsample.

    Normalized convolution: deposit each sample into its fine-grid cell (numerator) and count
    the deposits (denominator), blur BOTH with the same Gaussian, divide. Empty cells inherit
    their neighbours' mean instead of reading zero.
    """
    up = p["splat_grid_upsample_factor"]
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
            v[i, :] += le; s[i, :] = frame[0, i, :]
        else:
            v[i, :] += le[::-1]; s[i, :] = frame[0, i, :][::-1]
    ii = np.clip(v, 0, n_y - 1).astype(np.int32)
    jj = np.clip(u, 0, n_x - 1).astype(np.int32)
    idx = ii.ravel().astype(np.int64) * n_x + jj.ravel().astype(np.int64)
    num = np.bincount(idx, weights=s.ravel().astype(np.float32),
                      minlength=n_y * n_x).reshape(n_y, n_x).astype(np.float32)
    den = np.bincount(idx, minlength=n_y * n_x).reshape(n_y, n_x).astype(np.float32)
    kt = p.get("kernel_type", "gauss")
    S._apply_kernel(num, kt, p["splat_sigma_px"], up, 8.0)
    S._apply_kernel(den, kt, p["splat_sigma_px"], up, 8.0)
    img = np.divide(num, np.maximum(den, 1e-18)).astype(np.float32)
    fy, fx = n_y // up, n_x // up
    return scipy.ndimage.zoom(img, zoom=1.0 / up, order=1)[:fy, :fx]


def _grid_q(oy, ox):
    """The output pixel grid as a flat (N, 2) query array."""
    gy, gx = np.mgrid[0:oy, 0:ox]
    return np.column_stack([gy.ravel(), gx.ravel()]).astype(np.float64), (oy, ox)


def recon_nearest(py, px, val, oy, ox, tree=None):
    """Nearest sample (Voronoi). The sharpest and the blockiest: no smoothing at all."""
    if tree is None:
        tree = cKDTree(np.column_stack([py, px]))
    q, shp = _grid_q(oy, ox)
    _, idx = tree.query(q, k=1)
    return val[idx].reshape(shp).astype(np.float32)


def recon_linear(py, px, val, oy, ox, tree=None):
    """Delaunay linear interpolation; pixels outside the hull fall back to nearest."""
    gy, gx = np.mgrid[0:oy, 0:ox]
    out = griddata((py, px), val, (gy, gx), method="linear")
    nan = ~np.isfinite(out)
    if nan.any():
        out[nan] = griddata((py, px), val, (gy[nan], gx[nan]), method="nearest")
    return out.astype(np.float32)


def recon_idw(py, px, val, oy, ox, k=8, power=2.0, tree=None):
    """Inverse-distance weighting over the k nearest samples, weight = 1/d^power."""
    if tree is None:
        tree = cKDTree(np.column_stack([py, px]))
    q, shp = _grid_q(oy, ox)
    d, idx = tree.query(q, k=k)
    w = 1.0 / (d ** power + 1e-12)
    out = (w * val[idx]).sum(1) / w.sum(1)
    return out.reshape(shp).astype(np.float32)


def recon_kriging(py, px, val, oy, ox, neighbors=24, kernel="gaussian",
                  smoothing=1.0, epsilon=1.7757, tree=None):
    """Gaussian-RBF (GP) interpolation over local kNN.

    `smoothing` is the kriging NUGGET. Keep it >= ~1: a tiny nugget makes the RBF overshoot
    wildly (out-of-range values -> speckle). The optimal nugget falls ~1/N as frames are
    averaged (~8 at N=20, 4 at N=60, 2 at N=120), so for per-frame work raise it to ~8-10.

    Near-coincident samples are averaged first (many raw samples snap to the same output cell);
    without that the RBF system has degenerate rows and goes singular. If it still fails we
    escalate the nugget, and as a last resort fall back to IDW so one bad frame can't kill a run.
    """
    pts = np.column_stack([py, px])
    _, inv = np.unique(np.round(pts, 3), axis=0, return_inverse=True)
    n = int(inv.max()) + 1
    sy = np.bincount(inv, weights=pts[:, 0], minlength=n)
    sx = np.bincount(inv, weights=pts[:, 1], minlength=n)
    sv = np.bincount(inv, weights=val, minlength=n)
    cnt = np.bincount(inv, minlength=n)
    upts = np.column_stack([sy / cnt, sx / cnt])
    uval = sv / cnt
    q, shp = _grid_q(oy, ox)
    kw = dict(neighbors=min(neighbors, len(uval)), kernel=kernel)
    if kernel in SCALE_KERNELS:
        kw["epsilon"] = epsilon
    for sm in (smoothing, max(smoothing, 1.0) * 10, 100.0):
        try:
            rbf = RBFInterpolator(upts, uval, smoothing=sm, **kw)
            return rbf(q).reshape(shp).astype(np.float32)
        except np.linalg.LinAlgError:
            continue
    return recon_idw(upts[:, 0], upts[:, 1], uval, oy, ox)


def recon_adaptive(
    py,
    px,
    val,
    oy,
    ox,
    k=6,
    m=40,
    c=0.5,
    hmin=0.5,
    hymin=None,
    tree=None,
):
    """Adaptive-bandwidth ("balloon") Gaussian kernel regression. THE HEADLINE METHOD.

    Every other kernel method uses ONE global width, which is a forced compromise: wide enough
    to fill the sparse resonant-turnaround edges means over-smoothing the dense FOV centre.
    Here the width is LOCAL: at each output pixel h = max(c * dist_to_kth_sample, hmin). The
    kernel WIDENS where sampling is sparse (fills edge gaps, de-blocks the turnaround) and
    TIGHTENS where dense (keeps the centre sharp).

        k     which neighbour sets the bandwidth (smaller k = more locally adaptive)
        m     neighbour budget per pixel (>= k; caps the widest kernel)
        c     global smoothness multiplier on the adaptive width
        hmin  floor on h, in output px (never resolve below the grid pitch)
    """
    if tree is None:
        tree = cKDTree(np.column_stack([py, px]))
    q, shp = _grid_q(oy, ox)
    m = int(min(m, len(val)))
    d, idx = tree.query(q, k=m)
    if m == 1:
        d, idx = d[:, None], idx[:, None]
    kk = min(k, m) - 1
    h = np.maximum(c * d[:, kk], hmin)                 # per-pixel adaptive bandwidth
    if hymin is None:
        # Preserve the published isotropic methods bit-for-bit.
        w = np.exp(-(d / h[:, None]) ** 2)
    else:
        # The EOD sine sweep produces alternating dense/sharp and sparse/soft
        # output rows.  Keep the locally adaptive x bandwidth, but prevent the
        # y bandwidth from becoming narrower than the calibrated resolution
        # floor.  This equalizes row resolution inside the reconstruction
        # rather than blurring the finished image.
        points = np.column_stack([py, px])
        dy = points[idx, 0] - q[:, None, 0]
        dx = points[idx, 1] - q[:, None, 1]
        hy = np.maximum(h, float(hymin))
        w = np.exp(
            -(dx / h[:, None]) ** 2
            - (dy / hy[:, None]) ** 2
        )
    est = (w * val[idx]).sum(1) / (w.sum(1) + 1e-12)
    return est.reshape(shp).astype(np.float32)



# ---------------------------------------------------------------------- registry
# The one place a method's defaults live. `scatter` = consumes (py, px, val); `tree` = wants a
# prebuilt cKDTree (so a frame builds it once and shares it across methods).
REGISTRY = {
    "splat":          dict(fn=recon_splat,    scatter=False, tree=False, params={}),
    "nearest":        dict(fn=recon_nearest,  scatter=True,  tree=True,  params={}),
    "linear":         dict(fn=recon_linear,   scatter=True,  tree=False, params={}),
    "idw":            dict(fn=recon_idw,      scatter=True,  tree=True,
                           params=dict(k=8, power=2.0)),
    "kriging":        dict(fn=recon_kriging,  scatter=True,  tree=False,
                           params=dict(neighbors=24, kernel="gaussian",
                                       smoothing=1.0, epsilon=1.7757)),
    "adaptive":       dict(fn=recon_adaptive, scatter=True,  tree=True,
                           params=dict(k=6, m=40, c=0.5, hmin=0.5)),
    "adaptive_yfloor": dict(fn=recon_adaptive, scatter=True, tree=True,
                            params=dict(k=6, m=40, c=0.5, hmin=0.5, hymin=0.65)),
    "adaptive_sharp": dict(fn=recon_adaptive, scatter=True,  tree=True,
                           params=dict(k=4, m=40, c=0.35, hmin=0.3)),
}

#: methods used for the headline comparison, in presentation order
COMPARE = ["splat", "idw", "kriging", "adaptive", "adaptive_sharp"]
#: every method
ALL = list(REGISTRY)


def method_params(name, **overrides):
    """Default params for `name`, with any explicit overrides applied."""
    if name not in REGISTRY:
        raise KeyError(f"unknown method {name!r}; known: {sorted(REGISTRY)}")
    p = dict(REGISTRY[name]["params"])
    p.update({k: v for k, v in overrides.items() if v is not None})
    return p


def dedup(py, px, val):
    """Average samples that land on the same output cell (to 1e-3 px).

    The raw scan oversamples: many samples snap to one output pixel. Collapsing them first is
    not cosmetic — duplicate points make the kriging RBF system singular, and they bias IDW /
    adaptive by letting one physical location vote many times. Every script that produced the
    archive/code/figures_old in `archive/code/figures_old/` deduped before reconstructing, so this is the default.
    """
    pts = np.column_stack([py, px])
    _, inv = np.unique(np.round(pts, 3), axis=0, return_inverse=True)
    n = int(inv.max()) + 1
    cnt = np.bincount(inv, minlength=n)
    return (np.bincount(inv, weights=py, minlength=n) / cnt,
            np.bincount(inv, weights=px, minlength=n) / cnt,
            np.bincount(inv, weights=val, minlength=n) / cnt)


def recon_one(frame, sm, n_y, n_x, p, oy, ox, methods, overrides=None, dedup_samples=True):
    """Run several methods on ONE raw frame -> {name: image}.

    The scattered cloud and its kD-tree are built once and shared, so asking for five methods
    costs one geometry pass, not five.
    """
    overrides = overrides or {}
    up = p["splat_grid_upsample_factor"]
    out = {}
    need_scatter = any(REGISTRY[m]["scatter"] for m in methods)
    py = px = val = tree = None
    if need_scatter:
        py, px, val = frame_samples(frame, sm, n_y, n_x, p, up)
        if dedup_samples:
            py, px, val = dedup(py, px, val)
        if any(REGISTRY[m]["tree"] for m in methods):
            tree = cKDTree(np.column_stack([py, px]))
    for m in methods:
        spec = REGISTRY[m]
        kw = method_params(m, **overrides.get(m, {}))
        if not spec["scatter"]:
            out[m] = spec["fn"](frame, sm, n_y, n_x, p)
        elif spec["tree"]:
            out[m] = spec["fn"](py, px, val, oy, ox, tree=tree, **kw)
        else:
            out[m] = spec["fn"](py, px, val, oy, ox, **kw)
    return out

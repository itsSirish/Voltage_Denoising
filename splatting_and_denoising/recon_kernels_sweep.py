#!/usr/bin/env python3
"""recon_kernels_sweep.py — dense multi-family splat kernel sweep.

Kernel families and parameter ranges
─────────────────────────────────────
The splat pipeline does:
   bincount → convolve(numerator, kernel)
             ÷ convolve(denominator, kernel)   [on the 2× upsampled grid]
   → zoom(1/2) to final resolution

This script drives splat_and_reconstruct.py via params JSON: for each kernel it
sets splatting.kernel_type + splatting.splat_sigma_px (= sigma for gauss, else
half-width radius) + splatting.kernel_beta, then runs the splat. The kernel
families live in splat_and_reconstruct._apply_kernel, so this works correctly
under multiprocessing. splat_and_reconstruct.py MUST be the kernel-enabled
version (with _apply_kernel supporting all 7 families).

Families (with dense parameter sweeps):
  nearest   — delta (no smoothing, raw bincount)
  gauss     — σ = 0.05…2.50  (35 values, fine steps around lab baseline 0.75)
  kaiser    — radius × β combinations (6 radii × 3 β values = 18)
  tri       — radius = 0.25…2.50  (12 values)
  box       — radius = 0.25…2.50  (12 values)
  epan      — radius = 0.25…2.50  (12 values, Epanechnikov)
  jinc      — radius = 0.50…3.00  (10 values, jinc/Bessel)

Total: 1 + 35 + 18 + 12 + 12 + 12 + 10 = 100 kernels

Outputs per kernel:
  <out>/recon_kernels_sweep/<family>/<slug>/
      splatted.tif, splatted_mean.png, splatted.gif, params.json, .done

Per-family summary (GIF + mean PNG grid):
  <out>/recon_kernels_sweep/<family>/
      <family>_sweep_<trial>.gif
      <family>_sweep_means_<trial>.png
      <family>_sweep_means_<trial>/   ← flat folder of per-kernel mean PNGs

Top-level summary across all families:
  <out>/recon_kernels_sweep/
      sweep_params.json
      all_means_<trial>.png           ← full grid montage all 100 kernels
      all_sweep_<trial>.gif           ← cycling single-panel all 100 kernels

Usage:
  python recon_kernels_sweep.py /scratch/.../raw.tif \\
      --out /scratch/ka3655/Neuroinformatics/run016_out/trial_00011 \\
      --trial 00011 --gif-frames 400 --gif-fps 20

  python recon_kernels_sweep.py ... --dry-run
  python recon_kernels_sweep.py ... --skip-existing
  python recon_kernels_sweep.py ... --families gauss kaiser   # subset
"""

import argparse, importlib.util, json, math, os, sys, time
import imageio.v2 as imageio
import numpy as np
from scipy.signal import fftconvolve
import viz_movie

# ── paths ─────────────────────────────────────────────────────────────────────
PYTHON    = "python3"
SCRIPTS   = "/Users/kaushik/Documents/OTHER_PROJECTS/splat"
DATA         = "/scratch/vsp7230/Voltage_Denoising/data"
SPLAT_SCRIPT = os.path.join(SCRIPTS, "splat_and_reconstruct.py")
ROI_DEFAULT  = os.path.join(DATA, "roistack.tif")

# ── kernel table ──────────────────────────────────────────────────────────────
# Each entry: (family, slug, params_dict, description)
# params_dict keys used by make_kernel(): radius, sigma, beta

def _s(v):
    return f"{v:.2f}".replace(".", "p").rstrip("0").rstrip("p") or "0"

KERNELS = []

# nearest (1 kernel)
KERNELS.append(("nearest", "nearest", {},
                 "delta / raw bincount — sharpest, holey"))

# gauss (35 kernels)  σ = splat_sigma_px; effective on 2× grid = σ×2
for _sig in [0.05,0.08,0.10,0.12,0.15,0.18,
             0.20,0.22,0.25,0.28,
             0.30,0.33,0.36,0.40,0.44,0.48,
             0.50,0.55,0.60,0.65,
             0.70,0.75,0.80,0.85,0.90,0.95,
             1.00,1.10,1.20,1.30,1.40,1.50,
             1.75,2.00,2.50]:
    lab = "  ← lab baseline" if _sig == 0.75 else ""
    KERNELS.append(("gauss", f"gauss_{_s(_sig)}",
                    {"sigma": _sig},
                    f"Gaussian σ={_sig:.2f} px  (eff {_sig*2:.2f} px){lab}"))

# kaiser (18 kernels)  radius × β
for _r in [0.5, 1.0, 1.5, 2.0, 2.5, 3.0]:
    for _b in [4, 8, 12]:
        KERNELS.append(("kaiser", f"kaiser_r{_s(_r)}_b{_b}",
                        {"radius": _r, "beta": _b},
                        f"Kaiser-Bessel radius={_r:.1f} β={_b}"))

# tri (12 kernels)
for _r in [0.25,0.50,0.75,1.00,1.25,1.50,1.75,2.00,2.25,2.50,3.00,4.00]:
    KERNELS.append(("tri", f"tri_{_s(_r)}",
                    {"radius": _r},
                    f"Triangular/Bartlett radius={_r:.2f} px"))

# box (12 kernels)
for _r in [0.25,0.50,0.75,1.00,1.25,1.50,1.75,2.00,2.25,2.50,3.00,4.00]:
    KERNELS.append(("box", f"box_{_s(_r)}",
                    {"radius": _r},
                    f"Box/flat radius={_r:.2f} px"))

# epan (12 kernels)
for _r in [0.25,0.50,0.75,1.00,1.25,1.50,1.75,2.00,2.25,2.50,3.00,4.00]:
    KERNELS.append(("epan", f"epan_{_s(_r)}",
                    {"radius": _r},
                    f"Epanechnikov radius={_r:.2f} px"))

# jinc (10 kernels)
for _r in [0.50,0.75,1.00,1.25,1.50,2.00,2.50,3.00,3.50,4.00]:
    KERNELS.append(("jinc", f"jinc_{_s(_r)}",
                    {"radius": _r},
                    f"Jinc (Bessel) radius={_r:.2f} px"))

FAMILIES = sorted(set(k[0] for k in KERNELS))


# ── kernel builder ────────────────────────────────────────────────────────────

def make_kernel(family, params, upsample=2):
    """Return a normalised 2D convolution kernel for the given family."""
    if family == "nearest":
        k = np.zeros((1, 1), np.float64); k[0, 0] = 1.0; return k

    if family == "gauss":
        s = float(params["sigma"]) * upsample
        if s < 1e-6:
            k = np.zeros((1,1), np.float64); k[0,0] = 1.0; return k
        r = max(1, int(math.ceil(4 * s)))
        x = np.arange(-r, r + 1, dtype=np.float64)
        k1 = np.exp(-0.5 * (x / s) ** 2); k1 /= k1.sum()
        return np.outer(k1, k1)

    if family == "kaiser":
        a    = float(params["radius"]) * upsample
        beta = float(params["beta"])
        r    = max(1, int(math.ceil(a)))
        x    = np.arange(-r, r + 1, dtype=np.float64)
        denom = np.i0(beta)
        w    = np.i0(beta * np.sqrt(np.maximum(1 - (x / r) ** 2, 0))) / denom
        k1   = w; k1 /= k1.sum()
        return np.outer(k1, k1)

    if family == "tri":
        a = float(params["radius"]) * upsample
        r = max(1, int(math.ceil(a)))
        x = np.arange(-r, r + 1, dtype=np.float64)
        k1 = np.maximum(0.0, 1.0 - np.abs(x) / a)
        if k1.sum() < 1e-12: k1[:] = 1.0
        k1 /= k1.sum()
        return np.outer(k1, k1)

    if family == "box":
        a = float(params["radius"]) * upsample
        r = max(1, int(math.ceil(a)))
        x = np.arange(-r, r + 1, dtype=np.float64)
        k1 = (np.abs(x) <= a).astype(np.float64)
        if k1.sum() < 1e-12: k1[:] = 1.0
        k1 /= k1.sum()
        return np.outer(k1, k1)

    if family == "epan":
        a = float(params["radius"]) * upsample
        r = max(1, int(math.ceil(a)))
        x = np.arange(-r, r + 1, dtype=np.float64)
        u = x / a
        k1 = np.maximum(0.0, 0.75 * (1.0 - u ** 2))
        if k1.sum() < 1e-12: k1[:] = 1.0
        k1 /= k1.sum()
        return np.outer(k1, k1)

    if family == "jinc":
        a = float(params["radius"]) * upsample
        r = max(1, int(math.ceil(a)))
        x = np.arange(-r, r + 1, dtype=np.float64)
        y = np.arange(-r, r + 1, dtype=np.float64)
        xx, yy = np.meshgrid(x, y)
        rr = np.sqrt(xx ** 2 + yy ** 2) / a * np.pi
        from scipy.special import j1
        k = np.where(rr < 1e-8, 1.0, 2.0 * j1(rr) / (rr + 1e-30))
        k = np.maximum(k, 0.0)
        if k.sum() < 1e-12: k[:] = 1.0
        k /= k.sum()
        return k

    raise ValueError(f"unknown kernel family: {family!r}")


# map a KERNELS-table entry to splat_params["splatting"] overrides.
# splat_sigma_px carries sigma for gauss, half-width radius for every other family.
def kernel_to_params(family, kparams):
    if family == "nearest":
        return {"kernel_type": "nearest", "splat_sigma_px": 0.0}
    if family == "gauss":
        return {"kernel_type": "gauss", "splat_sigma_px": float(kparams["sigma"])}
    if family == "kaiser":
        return {"kernel_type": "kaiser",
                "splat_sigma_px": float(kparams["radius"]),
                "kernel_beta":    float(kparams["beta"])}
    # tri, box, epan, jinc — all radius-based
    return {"kernel_type": family, "splat_sigma_px": float(kparams["radius"])}


# ── monkeypatch _splat_frame ──────────────────────────────────────────────────

def load_splat_module():
    # Use the real module name (splat_and_reconstruct) and add its directory
    # to sys.path so multiprocessing workers can re-import it by name
    mod_name = os.path.splitext(os.path.basename(SPLAT_SCRIPT))[0]
    mod_dir  = os.path.dirname(os.path.abspath(SPLAT_SCRIPT))
    if mod_dir not in sys.path:
        sys.path.insert(0, mod_dir)
    spec = importlib.util.spec_from_file_location(mod_name, SPLAT_SCRIPT)
    mod  = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = mod   # register under real name before exec
    spec.loader.exec_module(mod)
    return mod


def patch_splat_module(mod, kernel_2d):
    """Replace the two gaussian_filter calls in _splat_frame with fftconvolve."""
    import scipy.ndimage as _nd
    _orig = mod._splat_frame

    def _patched_frame(frame, dst, scan_model,
                       eod_amplitude_px, eod_phase_rad,
                       splat_sigma_px, splat_grid_upsample_factor,
                       impute_missing=True):
        # reproduce _splat_frame up to the gaussian_filter calls
        v        = scan_model[:, :, 0].astype(np.float32, copy=True)
        u        = scan_model[:, :, 1].astype(np.float32, copy=False)
        s        = np.empty(v.shape, dtype=np.float32)
        eod_freq = None
        for i in range(frame.shape[1]):
            line_s   = frame[0, i, :]
            line_eod = frame[1, i, :]
            line_eod, eod_freq = mod.osc_matched_filt(
                line_eod, eod_freq,
                phase_shift=eod_phase_rad[int(i % 2)])
            line_eod = (line_eod - line_eod.min()) / (line_eod.max() - line_eod.min() + 1e-30) - 0.5
            line_eod = (eod_amplitude_px * line_eod).astype(np.float32, copy=False)
            if i % 2 == 0:
                v[i, :] += line_eod;  s[i, :]  = line_s
            else:
                v[i, :] += line_eod[::-1]; s[i, :] = line_s[::-1]

        n_y, n_x = dst.shape
        ii  = np.clip(v, 0, n_y - 1).astype(np.int32, copy=False)
        jj  = np.clip(u, 0, n_x - 1).astype(np.int32, copy=False)
        idx = (ii.ravel().astype(np.int64) * np.int64(n_x) +
               jj.ravel().astype(np.int64))
        weights     = s.ravel().astype(np.float32)
        numerator   = np.bincount(idx, weights=weights,
                                  minlength=n_y * n_x).reshape(n_y, n_x).astype(np.float32)
        denominator = np.bincount(idx,
                                  minlength=n_y * n_x).reshape(n_y, n_x).astype(np.float32)

        # ── kernel convolution (replaces gaussian_filter) ─────────────────────
        k = kernel_2d.astype(np.float32)
        if k.shape == (1, 1):   # nearest: no-op
            pass
        else:
            numerator   = fftconvolve(numerator,   k, mode="same").astype(np.float32)
            denominator = fftconvolve(denominator, k, mode="same").astype(np.float32)

        if impute_missing:
            impute_mask = denominator == 0
        np.divide(numerator, np.maximum(denominator, 1e-18), out=dst)
        if impute_missing:
            mod.impute_with_ckdtree(dst, impute_mask, inplace=True)
        if splat_grid_upsample_factor > 1:
            import scipy.ndimage as _snd
            final_n_y = n_y // splat_grid_upsample_factor
            final_n_x = n_x // splat_grid_upsample_factor
            dst[:final_n_y, :final_n_x] = _snd.zoom(
                dst, zoom=1 / splat_grid_upsample_factor,
                order=1)[:final_n_y, :final_n_x]

    mod._splat_frame = _patched_frame


# ── run one kernel (in-process via monkeypatched module) ─────────────────────

def run_kernel(raw, family, slug, params, desc,
               kernel_dir, base_params_path, plo, phi,
               dry, skip_existing, verbose):
    done_flag = os.path.join(kernel_dir, ".done")
    if skip_existing and os.path.exists(done_flag):
        print(f"  [{slug}] already done — skipping"); return True

    os.makedirs(kernel_dir, exist_ok=True)

    if dry:
        print(f"  DRY [{slug}]  {desc}"); return True

    # import the splat module (for its functions — NO monkeypatching).
    # The kernel logic lives in splat_and_reconstruct._apply_kernel, so this
    # works correctly under multiprocessing — workers re-import the same module.
    mod = load_splat_module()

    import copy
    if base_params_path and os.path.exists(base_params_path):
        splat_params = mod.load_params(base_params_path)
    else:
        splat_params = copy.deepcopy(mod.DEFAULT_PARAMS)

    # map this kernel to splatting params and apply
    overrides = kernel_to_params(family, params)
    splat_params["splatting"].update(overrides)

    # save params_override.json (just the kernel overrides)
    with open(os.path.join(kernel_dir, "params_override.json"), "w") as f:
        json.dump(overrides, f, indent=2)
    # save params_merged.json (full resolved params actually used)
    with open(os.path.join(kernel_dir, "params_merged.json"), "w") as f:
        json.dump(splat_params, f, indent=2)

    # load raw + splat
    t0 = time.time()
    series = mod.load_ojami_tiff(
        raw, n_frames=splat_params["preprocessing"].get("n_frames"), verbose=verbose)

    out_tif = os.path.join(kernel_dir, "splatted.tif")
    mod._process_series(out_tif, series, splat_params,
                        save_preview=True, verbose=verbose)

    # normalise plo–phi
    import tifffile
    stk = tifffile.imread(out_tif).astype(np.float32)
    lo  = float(np.nanpercentile(stk, plo))
    hi  = float(np.nanpercentile(stk, phi))
    stk = np.clip((stk - lo) / max(hi - lo, 1e-12), 0.0, 1.0).astype(np.float32)
    tifffile.imwrite(out_tif, stk)

    elapsed = time.time() - t0
    print(f"  [{slug}]  done in {elapsed:.1f}s  "
          f"(kernel_type={overrides['kernel_type']}, "
          f"width={overrides['splat_sigma_px']})")

    # save params.json (full record)
    record = {
        "family":         family,
        "slug":           slug,
        "description":    desc,
        "kernel_params":  params,
        "kernel_overrides": overrides,
        "plo": plo, "phi": phi,
        "raw": raw, "tif": out_tif,
        "preprocessing":  splat_params["preprocessing"],
        "splatting_base": {k: v for k, v in splat_params["splatting"].items()
                           if k not in ("splat_sigma_px", "kernel_type", "kernel_beta")},
    }
    with open(os.path.join(kernel_dir, "params.json"), "w") as f:
        json.dump(record, f, indent=2)
    open(done_flag, "w").close()
    return True


# ── viz summaries (via viz_movie) ─────────────────────────────────────────────

def _panel_item(tif, label, n=60):
    mov = viz_movie.load_movie(tif, n=n)
    small = viz_movie.rollmean_frames(mov)
    step = max(1, len(small) // viz_movie.GRID_MAXFR)
    return {"label": label, "stem": label, "mean": mov.mean(0),
            "small": small[::step][:viz_movie.GRID_MAXFR]}


def make_family_summary(sweep_dir, family_dir, family_kernels, trial, n_frames, fps):
    family = family_kernels[0][0]
    items = [_panel_item(os.path.join(family_dir, slug, "splatted.tif"),
                         slug.replace(f"{family}_", ""))
             for _, slug, _, _ in family_kernels
             if os.path.exists(os.path.join(family_dir, slug, "splatted.tif"))]
    if not items:
        print(f"  [{family}] no splatted.tif found — skip"); return
    viz_movie.make_panel(items, os.path.join(family_dir, f"{family}_panel_{trial}.png"),
                         f"{family} kernel sweep (trial {trial})")
    viz_movie.make_sweep_all(items, os.path.join(family_dir, f"{family}_sweep_ALL_{trial}.gif"), fps=fps)
    print(f"  [{family}] panel + sweep_ALL ({len(items)} kernels)")


def make_top_summary(sweep_dir, all_kernels, trial, n_frames, fps):
    print("\nbuilding top-level summary...")
    items = [_panel_item(os.path.join(sweep_dir, family, slug, "splatted.tif"), slug)
             for family, slug, _, _ in all_kernels
             if os.path.exists(os.path.join(sweep_dir, family, slug, "splatted.tif"))]
    if not items:
        print("  no results — skip"); return
    viz_movie.make_panel(items, os.path.join(sweep_dir, f"all_means_{trial}.png"),
                         f"all kernel families (trial {trial})")
    viz_movie.make_sweep_all(items, os.path.join(sweep_dir, f"all_sweep_{trial}.gif"), fps=fps)
    print(f"  wrote top-level panel + sweep ({len(items)} kernels)")


# ── self-check: verify the on-disk splat module actually applies kernels ──────

def selfcheck(raw, base_params_path):
    """Abort early if kernels don't change the output (stale on-disk module, etc.)."""
    import copy, inspect, tempfile, tifffile
    print("[selfcheck] verifying kernel support in:", SPLAT_SCRIPT)
    mod = load_splat_module()

    # 1. API check — does _splat_frame accept kernel_type, and does _apply_kernel exist?
    sig = inspect.signature(mod._splat_frame)
    if "kernel_type" not in sig.parameters or not hasattr(mod, "_apply_kernel"):
        sys.exit(
            "\n" + "!" * 70 +
            "\nFATAL: the splat_and_reconstruct.py on disk does NOT support kernels.\n"
            f"  path: {SPLAT_SCRIPT}\n"
            "  It has no _apply_kernel() / no 'kernel_type' arg in _splat_frame.\n"
            "  → Deploy the kernel-enabled splat_and_reconstruct.py to that path,\n"
            "    then re-run. (This is why all your mean images are identical.)\n"
            + "!" * 70)

    # 2. functional check — nearest vs gauss σ=2.5 on a few frames must differ
    NF = 30
    if base_params_path and os.path.exists(base_params_path):
        base = mod.load_params(base_params_path)
        print(f"[selfcheck] base params: {base_params_path}")
    else:
        base = copy.deepcopy(mod.DEFAULT_PARAMS)
        print(f"[selfcheck] base params NOT FOUND at {base_params_path} — using DEFAULT_PARAMS")
    base["preprocessing"]["n_frames"] = NF
    base["splatting"]["use_multiprocessing"] = False

    series = mod.load_ojami_tiff(raw, n_frames=NF, verbose=False)
    means = {}
    for tag, ov in [("nearest",  {"kernel_type": "nearest", "splat_sigma_px": 0.0}),
                    ("gauss2.5", {"kernel_type": "gauss",   "splat_sigma_px": 2.5})]:
        p = copy.deepcopy(base); p["splatting"].update(ov)
        tmp = tempfile.mktemp(suffix=".tif")
        mod._process_series(tmp, series, p, save_preview=False, verbose=False)
        means[tag] = tifffile.imread(tmp).astype(np.float32).mean(axis=0)
        try: os.unlink(tmp)
        except OSError: pass

    d = float(np.abs(means["nearest"] - means["gauss2.5"]).max())
    rv_near = means["nearest"].mean(axis=1).std()
    rv_g25  = means["gauss2.5"].mean(axis=1).std()
    print(f"[selfcheck] nearest row-var={rv_near:.4f}   gauss2.5 row-var={rv_g25:.4f}")
    print(f"[selfcheck] nearest vs gauss σ=2.5  max|Δ| = {d:.5f}")
    if d < 1e-4:
        sys.exit(
            "\n" + "!" * 70 +
            "\nFATAL: kernels produce IDENTICAL output — kernel is NOT being applied.\n"
            "  The on-disk splat_and_reconstruct.py is almost certainly stale.\n"
            f"  Re-deploy the kernel-enabled version to {SPLAT_SCRIPT}\n"
            + "!" * 70)
    print("[selfcheck] PASS — kernels change the output, proceeding.\n")


# ── main ──────────────────────────────────────────────────────────────────────

def verify_kernel_support(mod, verbose=False):
    """End-to-end proof that the loaded splat module APPLIES kernels.

    Splats a tiny synthetic interleaved frame twice — once with kernel_type=nearest
    (no smoothing) and once with a wide gaussian — and confirms the two splatted
    stacks differ. If they're identical, the on-disk splat_and_reconstruct.py is the
    wrong/old version (doesn't call _apply_kernel), so the whole sweep would produce
    identical images. Abort early with an exact diagnosis instead.
    """
    import inspect, tempfile, numpy as np, tifffile

    print("\nverifying kernel support in splat_and_reconstruct.py ...")

    # static checks first (fast, specific error messages)
    if not hasattr(mod, "_apply_kernel"):
        sys.exit("FATAL: splat_and_reconstruct.py has NO _apply_kernel function.\n"
                 "       You are running an old/wrong splat module. Deploy the "
                 "kernel-enabled splat_and_reconstruct.py to:\n"
                 f"       {SPLAT_SCRIPT}")
    sig = inspect.signature(mod._splat_frame)
    if "kernel_type" not in sig.parameters:
        sys.exit("FATAL: _splat_frame() does not accept 'kernel_type'.\n"
                 "       The on-disk splat module is the wrong version. Deploy the "
                 "kernel-enabled splat_and_reconstruct.py to:\n"
                 f"       {SPLAT_SCRIPT}")
    if "_apply_kernel(" not in inspect.getsource(mod._splat_frame):
        sys.exit("FATAL: _splat_frame() never calls _apply_kernel — kernels are ignored.\n"
                 "       Deploy the kernel-enabled splat_and_reconstruct.py to:\n"
                 f"       {SPLAT_SCRIPT}")

    # functional end-to-end check on a tiny synthetic interleaved frame
    tmp = tempfile.mkdtemp(prefix="kverify_")
    T, Y, X = 6, 32, 120
    rng = np.random.default_rng(0)
    fluo = (rng.random((T, Y, X)) * 50 + 30).astype(np.int16)
    nn   = np.arange(X)
    eod  = np.stack([16800 + 400*np.cos(2*np.pi*0.05*nn + 0.3*y)
                     for y in range(Y)])[None].repeat(T, 0).astype(np.int16)
    inter = np.empty((2*T, Y, X), np.int16)
    inter[0::2] = fluo; inter[1::2] = eod
    raw_path = os.path.join(tmp, "verify_raw.tif")
    tifffile.imwrite(raw_path, inter)

    import copy
    base = copy.deepcopy(mod.DEFAULT_PARAMS)
    base["preprocessing"]["drop_lines"] = 2
    base["preprocessing"]["n_frames"]   = None
    base["splatting"].update({
        "eod_n_spots": 5, "eod_amplitude": 0.028, "eod_phase_rad": [0.7, -0.7],
        "eod_intensity_correction": False, "reso_phase_shift_px": [0, 0],
        "reso_temporal_fill_fraction": 0.71, "scan_aspect": 2.55,
        "splat_grid_upsample_factor": 3, "impute_missing": False,
        "use_multiprocessing": False,    # tiny + avoids Pool overhead for the check
    })

    def _splat_once(kernel_type, width):
        p = copy.deepcopy(base)
        p["splatting"]["kernel_type"]    = kernel_type
        p["splatting"]["splat_sigma_px"] = width
        p["splatting"]["kernel_beta"]    = 8.0
        series = mod.load_ojami_tiff(raw_path, n_frames=None, verbose=False)
        out = os.path.join(tmp, f"{kernel_type}_{width}.tif")
        mod._process_series(out, series, p, save_preview=False, verbose=False)
        return tifffile.imread(out).astype(np.float32)

    a = _splat_once("nearest", 0.0)
    b = _splat_once("gauss",   3.0)
    diff = float(np.abs(a.mean(0) - b.mean(0)).max())

    import shutil; shutil.rmtree(tmp, ignore_errors=True)

    if diff < 1e-9:
        sys.exit("FATAL: splatting with kernel_type=nearest vs gauss σ=3 produced "
                 "IDENTICAL output.\n"
                 "       The deployed splat is NOT applying kernels. Deploy the "
                 "kernel-enabled splat_and_reconstruct.py to:\n"
                 f"       {SPLAT_SCRIPT}\n"
                 "       (This is exactly why every mean projection looked the same.)")
    print(f"  OK — kernels change the splat output (nearest vs gauss σ=3: "
          f"max|Δmean| = {diff:.4f}). Proceeding.\n")


_SWEEP_WORKER_CTX = {}
_ROI_CACHE = {}

def _get_roi(roi_src, tif):
    if not roi_src or not os.path.exists(roi_src):
        return None, None
    shape = tuple(viz_movie.load_movie(tif, n=1).shape[1:])
    if shape not in _ROI_CACHE:
        _ROI_CACHE[shape] = viz_movie.load_roi(roi_src, shape=shape)
    return _ROI_CACHE[shape]


def _run_one_global(kernel_tuple, ctx):
    family, slug, params, desc = kernel_tuple
    sweep_dir  = ctx["sweep_dir"]
    family_dir = os.path.join(sweep_dir, family)
    kernel_dir = os.path.join(family_dir, slug)
    os.makedirs(family_dir, exist_ok=True)
    ok = run_kernel(ctx["raw"], family, slug, params, desc,
                    kernel_dir, ctx["base_params"],
                    ctx["plo"], ctx["phi"],
                    ctx["dry_run"], ctx["skip_existing"], ctx["verbose"])
    if ok and not ctx["dry_run"]:
        tif = os.path.join(kernel_dir, "splatted.tif")
        if os.path.exists(tif):
            roi, contour = _get_roi(ctx.get("roi_src"), tif)
            viz_movie.visualize(tif, kernel_dir, "splatted", roi=roi, contour=contour,
                                title=slug, fps=ctx["gif_fps"], n=ctx["gif_frames"])
    return slug, ok


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("raw",              help="path to raw interleaved .tif")
    ap.add_argument("--out",            default="./run016_out/trial_00011")
    ap.add_argument("--trial",          default="00011")
    ap.add_argument("--base-params",    default=os.path.join(DATA, "splat_params.json"))
    ap.add_argument("--gif-frames",     type=int, default=400)
    ap.add_argument("--gif-fps",        type=int, default=20)
    ap.add_argument("--plo",            type=float, default=10.0)
    ap.add_argument("--phi",            type=float, default=99.5)
    ap.add_argument("--families",       nargs="*", default=None,
                    help=f"run only these families (default: all). choices: {FAMILIES}")
    ap.add_argument("--kernels",        nargs="*", default=None,
                    help="run only these slugs (default: all)")
    ap.add_argument("--dry-run",        action="store_true")
    ap.add_argument("--skip-existing",  action="store_true")
    ap.add_argument("--verbose",        action="store_true")
    ap.add_argument("--no-summary",     action="store_true")
    ap.add_argument("--parallel",       type=int, default=1, metavar="N",
                    help="number of parallel workers for kernel runs (default 1)")
    ap.add_argument("--skip-selfcheck", action="store_true",
                    help="skip the 30-frame kernel verification (not recommended)")
    ap.add_argument("--rois", default=ROI_DEFAULT, help="roistack.tif for dF/F overlays")
    args = ap.parse_args()

    sweep_dir = os.path.join(args.out, "recon_kernels_sweep")
    os.makedirs(sweep_dir, exist_ok=True)

    # filter
    kernels = KERNELS
    if args.families:
        kernels = [k for k in kernels if k[0] in args.families]
    if args.kernels:
        kernels = [k for k in kernels if k[1] in args.kernels]
    if not kernels:
        sys.exit("ERROR: no kernels matched filters")

    # manifest
    manifest = {
        "raw": args.raw, "trial": args.trial,
        "plo": args.plo, "phi": args.phi,
        "gif_frames": args.gif_frames,
        "n_kernels": len(kernels),
        "kernels": [{"family": f, "slug": s, "params": p, "description": d}
                    for f, s, p, d in kernels],
    }
    with open(os.path.join(sweep_dir, "sweep_params.json"), "w") as f:
        json.dump(manifest, f, indent=2)
    print(f"running {len(kernels)} kernels across "
          f"{len(set(k[0] for k in kernels))} families\n")

    # load base params once to print + confirm
    if not args.dry_run and os.path.exists(args.base_params):
        mod_tmp = load_splat_module()
        base_p = mod_tmp.load_params(args.base_params)
        print("=" * 65)
        print("BASE PARAMS (non-kernel, same for all kernels):")
        print(f"  preprocessing.drop_lines            = {base_p['preprocessing']['drop_lines']}")
        print(f"  preprocessing.n_frames              = {base_p['preprocessing']['n_frames']}")
        sp = base_p["splatting"]
        for key in ("eod_n_spots","eod_amplitude","eod_phase_rad","eod_intensity_correction",
                    "reso_phase_shift_px","reso_temporal_fill_fraction",
                    "scan_aspect","splat_grid_upsample_factor","impute_missing"):
            print(f"  splatting.{key:<30} = {sp.get(key)}")
        print(f"  [splat_sigma_px / kernel_type set per-kernel below]")
        print(f"  [use_multiprocessing = {sp.get('use_multiprocessing')} — kernel logic is in the module, so MP is safe]")
        print("=" * 65)

    # ── self-check: confirm kernels actually change output before the full run ──
    if not args.dry_run and not args.skip_selfcheck:
        selfcheck(args.raw, args.base_params)

        # PROVE the deployed splat actually applies kernels before running 100 of them
        verify_kernel_support(mod_tmp, verbose=args.verbose)

    # ── run kernels (sequential or parallel) ─────────────────────────────────
    import concurrent.futures

    def _run_one(kernel_tuple):
        return _run_one_global(kernel_tuple, _SWEEP_WORKER_CTX)

    results = {}
    _SWEEP_WORKER_CTX.update({
        "sweep_dir": sweep_dir, "raw": args.raw, "base_params": args.base_params,
        "plo": args.plo, "phi": args.phi, "dry_run": args.dry_run,
        "skip_existing": args.skip_existing, "verbose": args.verbose,
        "gif_frames": args.gif_frames, "gif_fps": args.gif_fps,
        "roi_src": args.rois,
    })
    n_workers = min(args.parallel, len(kernels))

    if n_workers <= 1:
        for k in kernels:
            slug, ok = _run_one(k)
            results[slug] = ok
    else:
        print(f"parallel workers: {n_workers}")
        with concurrent.futures.ProcessPoolExecutor(max_workers=n_workers) as ex:
            futs = {ex.submit(_run_one, k): k[1] for k in kernels}
            done = 0
            for fut in concurrent.futures.as_completed(futs):
                done += 1
                slug_done = futs[fut]
                try:
                    slug, ok = fut.result()
                    results[slug] = ok
                    print(f"  [{done}/{len(kernels)}] {slug}  {'OK' if ok else 'FAILED'}")
                except Exception as e:
                    results[slug_done] = False
                    print(f"  [{done}/{len(kernels)}] {slug_done}  EXCEPTION: {e}")

    # per-family summaries → {family}_all_mean_pngs/ and {family}_all_gifs/ at sweep root
    if not args.dry_run and not args.no_summary:
        active_families = sorted(set(k[0] for k in kernels))
        for fam in active_families:
            fam_kernels = [k for k in kernels if k[0] == fam]
            fam_dir     = os.path.join(sweep_dir, fam)
            print(f"\n[{fam}] building family summary ({len(fam_kernels)} kernels)...")
            make_family_summary(sweep_dir, fam_dir, fam_kernels,
                                args.trial, args.gif_frames, args.gif_fps)

    # report
    ok_n   = sum(1 for v in results.values() if v)
    fail_n = len(results) - ok_n
    print(f"\n{'─'*65}")
    print(f"  {'FAMILY':<8} {'SLUG':<24} STATUS")
    print(f"{'─'*65}")
    for family, slug, params, _ in kernels:
        status = "OK" if results.get(slug) else "FAILED"
        lab    = "  ← baseline" if (family=="gauss" and params.get("sigma")==0.75) else ""
        print(f"  {family:<8} {slug:<24} {status}{lab}")
    print(f"{'─'*65}")
    print(f"  {ok_n} OK   {fail_n} failed")
    print(f"\nDONE. results in: {os.path.abspath(sweep_dir)}")


if __name__ == "__main__":
    main()

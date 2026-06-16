#!/usr/bin/env python3
"""viz_movie.py — canonical movie visualization (single source of truth).

visualize() writes, per (T,H,W) movie:
    {stem}_mean.png            temporal-mean anatomy
    {stem}_movie.gif           rolling-mean movie, no ROI
    {stem}_cells_dff.gif       anatomy + ROIs flashing by dF/F        (if ROIs given)
    {stem}_cells_rollmean.gif  rolling-mean movie + cyan ROI contours  (if ROIs given)

Every other script imports from here so the method stays identical everywhere.
The CLI re-visualizes align+moco / BM4D outputs under a sweep tree and builds
per-family panels inside each family dir.
"""

import argparse, glob, math, os, pickle, shutil, sys
import numpy as np
import tifffile
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.cm as cm
from scipy.ndimage import uniform_filter1d, binary_erosion, zoom
try:
    import imageio.v2 as imageio
except ImportError:
    import imageio

ROLL_WIN   = 20
GIF_FPS    = 20
GRID_NCOLS = 6
GRID_MAXFR = 40

DATA      = "/scratch/vsp7230/Voltage_Denoising/data"
ROI_TIF   = os.path.join(DATA, "roistack.tif")
ROI_PKL   = os.path.join(DATA, "extracted.pkl")
SWEEP_OUT = "/scratch/ka3655/Neuroinformatics/run016_out/trial_00011/recon_kernels_sweep"

STAGES = {
    "amc":      "splatted_amc.tif",
    "amc_bm4d": "splatted_amc_bm4d.tif",
    "bm4d":     "splatted_bm4d.tif",
}


def to_uint8(arr, plo=1.0, phi=99.5):
    a = np.asarray(arr, np.float32)
    lo, hi = np.percentile(a, [plo, phi])
    if hi <= lo: hi = lo + 1.0
    return np.clip((a - lo) / (hi - lo) * 255 + 0.5, 0, 255).astype(np.uint8)


def gray_rgb(img, p=(2, 99.5)):
    lo, hi = np.percentile(img, p)
    g = np.clip((img - lo) / (hi - lo + 1e-9), 0, 1)
    return np.stack([g, g, g], -1)


def up2(f):
    return np.repeat(np.repeat(f, 2, 0), 2, 1)


def load_movie(path, n=None):
    with tifffile.TiffFile(path) as tf:
        T = len(tf.pages) if n is None else min(len(tf.pages), n)
        return tf.asarray(key=range(T)).astype(np.float32)


def _mask_stack(arr):
    arr = np.asarray(arr)
    if arr.ndim == 3:
        return arr > (0.5 if arr.max() <= 1 else arr.max() * 0.5)
    if arr.ndim == 2:
        if np.issubdtype(arr.dtype, np.integer) and arr.max() > 1:
            return np.stack([arr == lab for lab in np.unique(arr) if lab != 0])
        return (arr > (0.5 if arr.max() <= 1 else arr.max() * 0.5))[None]
    raise ValueError(f"unexpected ROI shape {arr.shape}")


def load_roi(src, shape=None):
    """Return (roi_bool (N,H,W), contour (H,W)). src = .tif/.pkl path or ndarray.
    Masks are resized to `shape` (H,W) with nearest interpolation if given."""
    if isinstance(src, np.ndarray):
        arr = src
    elif isinstance(src, str) and src.endswith(".tif"):
        arr = tifffile.imread(src)
    elif isinstance(src, str):
        arr = pickle.load(open(src, "rb"))["roi_masks"]
    else:
        raise ValueError("ROI src must be a .tif/.pkl path or ndarray")
    masks = _mask_stack(arr)
    if shape is not None and masks.shape[1:] != tuple(shape):
        H, W = shape
        masks = np.stack([zoom(m.astype(np.float32),
                               (H / m.shape[0], W / m.shape[1]), order=0) > 0.5
                          for m in masks])
    roi = masks.astype(bool)
    contour = np.zeros(roi.shape[1:], bool)
    for m in roi:
        contour |= m ^ binary_erosion(m)
    return roi, contour


def dff_overlay_frames(mov, roi, base):
    nR, T = roi.shape[0], mov.shape[0]
    F = np.stack([mov[:, roi[i]].mean(1) for i in range(nR)], 0)
    F0 = np.median(F, axis=1, keepdims=True)
    dff = uniform_filter1d((F - F0) / (F0 + 1e-6), size=5, axis=1)
    dmax = np.percentile(np.abs(dff), 99) + 1e-6
    out = []
    for ti in range(T):
        fr = base.copy()
        for i in range(nR):
            a = min(max(0.0, dff[i, ti]) / dmax, 1.0)
            col = np.array(cm.hot(0.3 + 0.7 * a)[:3])
            fr[roi[i]] = (1 - a) * base[roi[i]] + a * col
        out.append((fr * 255).astype(np.uint8))
    return out


def rollmean_frames(mov):
    roll = uniform_filter1d(mov, size=ROLL_WIN, axis=0)
    return [(gray_rgb(roll[ti]) * 255).astype(np.uint8) for ti in range(roll.shape[0])]


def rollmean_contour_frames(mov, contour):
    roll = uniform_filter1d(mov, size=ROLL_WIN, axis=0)
    out = []
    for ti in range(roll.shape[0]):
        g = gray_rgb(roll[ti]); g[contour] = [0, 1, 1]
        out.append((g * 255).astype(np.uint8))
    return out


def save_mean_png(mean_img, out_png, title=""):
    fig, ax = plt.subplots(figsize=(6, 3), facecolor="black")
    ax.imshow(to_uint8(mean_img), cmap="gray", aspect="auto", interpolation="nearest")
    ax.set_title(title, color="white", fontsize=8, pad=3); ax.axis("off")
    fig.tight_layout(pad=0.2)
    fig.savefig(out_png, dpi=120, bbox_inches="tight", facecolor="black")
    plt.close(fig)


def visualize(mov, out_dir, stem, roi=None, contour=None, title="", fps=GIF_FPS, n=None):
    """Write the 4 canonical artifacts for one movie. Returns panel data
    {stem, mean, small} where `small` is strided base-res frames for grids."""
    if isinstance(mov, str):
        mov = load_movie(mov, n=n)
    os.makedirs(out_dir, exist_ok=True)
    mean_img = mov.mean(0)
    save_mean_png(mean_img, os.path.join(out_dir, f"{stem}_mean.png"), title or stem)

    movie = rollmean_frames(mov)
    imageio.mimsave(os.path.join(out_dir, f"{stem}_movie.gif"),
                    [up2(f) for f in movie], fps=fps, loop=0)

    has_roi = roi is not None and tuple(roi.shape[1:]) == mov.shape[1:]
    if has_roi:
        base = gray_rgb(mean_img)
        dff = dff_overlay_frames(mov, roi, base)
        imageio.mimsave(os.path.join(out_dir, f"{stem}_cells_dff.gif"),
                        [up2(f) for f in dff], fps=fps, loop=0)
        rc = rollmean_contour_frames(mov, contour)
        imageio.mimsave(os.path.join(out_dir, f"{stem}_cells_rollmean.gif"),
                        [up2(f) for f in rc], fps=fps, loop=0)
        small = dff
    else:
        small = movie
    step = max(1, len(small) // GRID_MAXFR)
    return {"stem": stem, "label": stem, "mean": mean_img, "small": small[::step][:GRID_MAXFR]}


def make_panel(items, out_png, title):
    items = [it for it in items if it is not None]
    if not items:
        return
    n = len(items); ncols = min(GRID_NCOLS, n); nrows = math.ceil(n / ncols)
    fig, axes = plt.subplots(nrows, ncols, figsize=(ncols * 2.8, nrows * 2.2), facecolor="black")
    axes = np.array(axes).reshape(nrows, ncols)
    for idx, it in enumerate(items):
        r, c = divmod(idx, ncols)
        axes[r, c].imshow(to_uint8(it["mean"]), cmap="gray", aspect="auto", interpolation="nearest")
        axes[r, c].set_title(it.get("label", it["stem"]), color="white", fontsize=5, pad=1)
        axes[r, c].axis("off")
    for idx in range(n, nrows * ncols):
        r, c = divmod(idx, ncols); axes[r, c].set_visible(False)
    fig.suptitle(title, color="white", fontsize=8)
    fig.tight_layout(pad=0.3)
    os.makedirs(os.path.dirname(out_png), exist_ok=True)
    fig.savefig(out_png, dpi=130, bbox_inches="tight", facecolor="black")
    plt.close(fig)


def make_sweep_all(items, out_gif, fps=GIF_FPS):
    items = [it for it in items if it is not None and it.get("small") is not None and len(it["small"])]
    if not items:
        return
    if len({it["small"][0].shape[:2] for it in items}) != 1:
        return
    T = min(len(it["small"]) for it in items)
    H, W, _ = items[0]["small"][0].shape
    nco = min(GRID_NCOLS, len(items)); nro = math.ceil(len(items) / nco)
    frames = []
    for fi in range(T):
        canvas = np.zeros((nro * H, nco * W, 3), np.uint8)
        for idx, it in enumerate(items):
            r, c = divmod(idx, nco)
            canvas[r * H:(r + 1) * H, c * W:(c + 1) * W] = it["small"][fi]
        frames.append(canvas)
    os.makedirs(os.path.dirname(out_gif), exist_ok=True)
    imageio.mimsave(out_gif, frames, fps=fps, loop=0)


def find_splatted(sweep_dir, families):
    skip = ("_cells_mean_pngs", "_cells_gifs", "_all_mean_pngs", "_all_gifs")
    hits = []
    for fam in families:
        fam_dir = os.path.join(sweep_dir, fam)
        if not os.path.isdir(fam_dir):
            print(f"  [warn] family dir not found: {fam_dir}"); continue
        for pattern in ("*/splatted.tif", "*/*/splatted.tif"):
            found = [h for h in sorted(glob.glob(os.path.join(fam_dir, pattern)))
                     if not any(s in h for s in skip)]
            if found:
                hits.extend(found); break
    return sorted(hits)


def slug_and_family(splat_tif):
    parts = splat_tif.replace("\\", "/").split("/")
    idx = parts.index("splatted.tif")
    return parts[idx - 1], (parts[idx - 2] if idx >= 2 else "unknown")


def clean_old(sweep_dir, dry):
    n_files = 0
    for ext in ("*.gif", "*.png"):
        for f in glob.glob(os.path.join(sweep_dir, "**", ext), recursive=True):
            n_files += 1
            if not dry: os.remove(f)
    n_dirs = 0
    suffixes = ("_cells_mean_pngs", "_cells_gifs", "_all_mean_pngs", "_all_gifs")
    for d in sorted(glob.glob(os.path.join(sweep_dir, "**"), recursive=True)):
        if os.path.isdir(d) and d.endswith(suffixes):
            n_dirs += 1
            if not dry: shutil.rmtree(d, ignore_errors=True)
    tag = "[dry-run] would delete" if dry else "deleted"
    print(f"{tag} {n_files} png/gif files and {n_dirs} collection dirs under {sweep_dir}")


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sweep-out", default=SWEEP_OUT)
    ap.add_argument("--families", nargs="+", default=["gauss"])
    ap.add_argument("--stages", nargs="+", default=list(STAGES), choices=list(STAGES))
    ap.add_argument("--roi-tif", default=ROI_TIF)
    ap.add_argument("--roi-pkl", default=ROI_PKL)
    ap.add_argument("--no-clean", action="store_true")
    ap.add_argument("--skip-existing", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    roi_src = args.roi_tif if os.path.exists(args.roi_tif) else args.roi_pkl
    if not args.dry_run and not (os.path.exists(args.roi_tif) or os.path.exists(args.roi_pkl)):
        sys.exit(f"No ROI source found: {args.roi_tif} or {args.roi_pkl}")

    if args.skip_existing and not args.no_clean:
        print("[skip-existing] cleaning disabled")
    if not args.no_clean and not args.skip_existing:
        clean_old(args.sweep_out, args.dry_run)

    splats = find_splatted(args.sweep_out, args.families)
    if not splats:
        sys.exit(f"No splatted.tif found under {args.sweep_out} for families {args.families}")
    print(f"found {len(splats)} slug folders")

    roi = contour = None
    collected = {}
    for i, t in enumerate(splats, 1):
        folder = os.path.dirname(t)
        slug, fam = slug_and_family(t)
        print(f"\n[{i}/{len(splats)}] {folder}")
        for stage in args.stages:
            tif = os.path.join(folder, STAGES[stage])
            if not os.path.exists(tif):
                continue
            stem = STAGES[stage][:-4]
            dff_gif  = os.path.join(folder, f"{stem}_cells_dff.gif")
            mean_png = os.path.join(folder, f"{stem}_mean.png")
            print(f"  [{fam}/{slug}/{stage}]")
            if args.dry_run:
                continue
            if args.skip_existing and os.path.exists(dff_gif) and os.path.exists(mean_png):
                print("    skip (exists)")
                continue
            if roi is None:
                shape = load_movie(tif, n=1).shape[1:]
                roi, contour = load_roi(roi_src, shape=shape)
                print(f"  ROI masks from {roi_src}  ({roi.shape[0]} masks @ {shape})")
            res = visualize(tif, folder, stem, roi=roi, contour=contour, title=f"{slug} — {stage}")
            res["label"] = slug
            collected.setdefault((fam, stage), []).append(res)
            print("    wrote 4 artifacts")

    for (fam, stage), items in sorted(collected.items()):
        mean_dir = os.path.join(args.sweep_out, fam, f"{stage}_cells_mean_pngs")
        gif_dir  = os.path.join(args.sweep_out, fam, f"{stage}_cells_gifs")
        make_panel(items, os.path.join(mean_dir, f"{fam}_{stage}_panel.png"), f"{fam} — {stage}")
        make_sweep_all(items, os.path.join(gif_dir, f"{fam}_{stage}_sweep_ALL.gif"))
        print(f"[collect] {fam}/{stage}: {len(items)} configs")

    print(f"\nDONE — outputs under {args.sweep_out}")


if __name__ == "__main__":
    main()

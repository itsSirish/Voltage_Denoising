#!/usr/bin/env python3
"""dashboard.py - animated + static pipeline dashboard comparing splatted /
SUPPORT / BM4D with ROI traces, plus the canonical viz_movie artifacts per stage.

Stacks are spatially resized to the splatted grid and trimmed to a common
acquisition window (SUPPORT drops support_head_drop frames from each end) so the
cursor maps to the same physical time in every panel.

Outputs in <out>/results/:
  dashboard.png  dashboard.gif
  {stage}_rois.gif  {stage}_mean_rois.png        (dashboard's own ROI overlays)
  {stage}_mean.png  {stage}_movie.gif  {stage}_cells_dff.gif  {stage}_cells_rollmean.gif

Usage:
  python dashboard.py --raw raw.tif --splatted splatted.tif \
    --support SUPPORT/support_denoised_stack.tif --bm4d BM4D/bm4d_denoised_stack.tif \
    --out trial_00011 --roi-ids 5 13 17
"""

import argparse, os
import imageio.v2 as imageio
import matplotlib; matplotlib.use("Agg")
import matplotlib.gridspec as gridspec
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import tifffile

import viz_movie

RAW_DEFAULT      = ("/scratch/sd5963/voltage_denoising_2026/data/"
                    "vis-stim-force1s-FOV3_440Hz_8X_2p5x1SAM_0p71t-0p9s-FF_"
                    "0p25ms-fb_bin1_filter_on_EOD-off_00001.tif")
ROIS_DEFAULT     = "/scratch/sd5963/voltage_denoising_2026/data/roistack.tif"
SPLATTED_DEFAULT = "./run016_out/trial_00011/splatted.tif"
SUPPORT_DEFAULT  = "./run016_out/trial_00011/SUPPORT/support_denoised_stack.tif"
BM4D_DEFAULT     = "./run016_out/trial_00011/BM4D/bm4d_denoised_stack.tif"

# SUPPORT drops this many frames from each end (input_frames=61 → half=30)
SUPPORT_HEAD_DROP = 30

ROI_COLORS = np.array([
    [255,  64,  64], [ 64, 200,  64], [ 80, 140, 255],
    [255, 200,   0], [255,  64, 255], [  0, 220, 220],
], np.uint8)

STAGE_COLORS = {
    "splatted":           "#888888",
    "splatted_aligned":   "#4488ff",
    "aligned_to_session": "#44bb44",
    "SUPPORT":            "#ff8800",
    "BM4D":               "#dd2222",
}
STAGE_LABELS = {
    "splatted":           "splatted",
    "splatted_aligned":   "splatted_aligned (INPUT)",
    "aligned_to_session": "aligned_to_session",
    "SUPPORT":            "SUPPORT (ours)",
    "BM4D":               "BM4D (ours)",
}


# ── data loading ────────────────────────────────────────────────────────────

def load_tif(path):
    with tifffile.TiffFile(path) as tf:
        return np.stack([p.asarray() for p in tf.pages]).astype(np.float32)

def load_raw_strip(path, n_frames=60):
    with tifffile.TiffFile(path) as tf:
        n = min(n_frames * 2, len(tf.pages))
        raw = np.stack([tf.pages[i].asarray() for i in range(n)]).astype(np.float32)
    raw = raw.reshape(raw.shape[0] // 2, 2, *raw.shape[1:])
    ch0, ch1 = raw[:, 0], raw[:, 1]
    return (ch0 if ch0.mean() < ch1.mean() else ch1).mean(0)

def load_rois(path, H, W):
    from scipy.ndimage import zoom
    roi = np.asarray(tifffile.imread(path))
    masks = []
    stack = roi if roi.ndim == 3 else roi[None]
    for m in stack:
        mb = m > (m.max() * 0.5 if m.max() > 1 else 0)
        if mb.shape != (H, W):
            mb = zoom(mb.astype(np.float32),
                      (H / mb.shape[0], W / mb.shape[1]), order=0) > 0.5
        if mb.any():
            masks.append(mb)
    return masks


# ── spatial alignment: resize stack to match (H,W) if needed ─────────────────

def spatial_align(stk, H, W, label="stack"):
    """Return stk resized to (T,H,W) if its spatial dims don't match."""
    if stk.shape[1] == H and stk.shape[2] == W:
        return stk
    print(f"  WARNING: {label} is {stk.shape[1]}x{stk.shape[2]}, "
          f"resizing to {H}x{W} to match splatted/ROI grid.")
    from scipy.ndimage import zoom
    zy = H / stk.shape[1]
    zx = W / stk.shape[2]
    return np.stack([zoom(fr, (zy, zx), order=1) for fr in stk])


# ── temporal alignment: trim all stacks to the same acquisition window ────────

def align_stacks_temporal(splatted, support, bm4d_stk, support_head_drop=30):
    """
    SUPPORT drops `support_head_drop` frames from each end.
    So SUPPORT frame 0  ↔  splatted frame `support_head_drop`.
    We trim every stack to the common acquisition window.

    Returns (sp_trim, sup_trim, bm_trim) all with the same T,
    plus acq_start (the splatted frame index where t=0 begins).
    """
    T_sp  = splatted.shape[0]
    T_sup = support.shape[0]
    T_bm  = bm4d_stk.shape[0]

    # common window: [head_drop : head_drop + min(T_sup, T_bm, T_sp-head_drop)]
    head = support_head_drop
    T_common = min(T_sup, T_bm, T_sp - head)
    if T_common <= 0:
        raise ValueError(
            f"Cannot align stacks: T_sp={T_sp}, T_sup={T_sup}, T_bm={T_bm}, "
            f"head_drop={head}")

    sp_trim  = splatted[head : head + T_common]
    sup_trim = support[:T_common]
    bm_trim  = bm4d_stk[:T_common]

    print(f"  temporal alignment: head_drop={head}, common_T={T_common}")
    print(f"    splatted  [{head}:{head+T_common}]  (of {T_sp})")
    print(f"    SUPPORT   [0:{T_common}]              (of {T_sup})")
    print(f"    BM4D      [0:{T_common}]              (of {T_bm})")
    return sp_trim, sup_trim, bm_trim


# ── roi helpers ──────────────────────────────────────────────────────────────

def select_active_rois(masks, stack, n):
    stds = [stack[:, m].mean(1).std() for m in masks]
    idx  = [int(i) for i in np.argsort(stds)[::-1][:n]]
    return [masks[i] for i in idx], idx

def roi_outlines(masks):
    from scipy.ndimage import binary_erosion
    return [m ^ binary_erosion(m) for m in masks]

def overlay_rois_hw(img_u8_hw, outlines):
    rgb = np.repeat(img_u8_hw[:, :, None], 3, axis=2).copy()
    for k, ol in enumerate(outlines):
        rgb[ol] = ROI_COLORS[k % len(ROI_COLORS)]
    return rgb

def overlay_rois_thw(stack_u8, outlines):
    rgb = np.repeat(stack_u8[:, :, :, None], 3, axis=3).copy()
    for k, ol in enumerate(outlines):
        rgb[:, ol] = ROI_COLORS[k % len(ROI_COLORS)]
    return rgb


# ── image helpers ────────────────────────────────────────────────────────────

def to_uint8(arr, p_lo=1.0, p_hi=99.5):
    a = np.asarray(arr, np.float32)
    lo, hi = np.percentile(a, [p_lo, p_hi])
    if hi <= lo: hi = lo + 1.0
    return (np.clip((a - lo) / (hi - lo), 0, 1) * 255 + 0.5).astype(np.uint8)

def to_uint8_rgb(arr_hw):
    return np.repeat(to_uint8(arr_hw)[:, :, None], 3, axis=2)

def resize_hw(img, out_h, out_w):
    from scipy.ndimage import zoom
    if img.ndim == 2:
        return zoom(img.astype(np.float32),
                    (out_h / img.shape[0], out_w / img.shape[1]), order=1)
    return np.stack([zoom(img[:, :, c].astype(np.float32),
                          (out_h / img.shape[0], out_w / img.shape[1]), order=1)
                     for c in range(img.shape[2])], axis=2)


# ── trace computation ─────────────────────────────────────────────────────────

def compute_traces(stack, masks, f0_pct=10):
    traces = []
    for m in masks:
        raw  = stack[:, m].mean(1).astype(np.float64)
        f0   = np.percentile(raw, f0_pct)
        if abs(f0) < 1e-6: f0 = 1e-6
        dfof = (raw - f0) / abs(f0)
        std  = dfof.std()
        traces.append((dfof - dfof.mean()) / (std if std > 1e-10 else 1.0))
    return np.column_stack(traces) if traces else np.zeros((len(stack), 0))


# ── individual GIF / PNG outputs ──────────────────────────────────────────────

def save_gif(stack, outlines, path, gif_fps):
    rgb = overlay_rois_thw(to_uint8(stack), outlines)
    imageio.mimsave(path, list(rgb), duration=1.0 / max(gif_fps, 1), loop=0)
    print(f"  wrote {path}")

def save_mean_png(stack, outlines, path):
    imageio.imwrite(path, overlay_rois_hw(to_uint8(stack.mean(0)), outlines))
    print(f"  wrote {path}")


# ── static mean dashboard PNG ─────────────────────────────────────────────────

def make_dashboard_png(raw_strip, stages_data, outlines, roi_ids, fps, out_png):
    n_stages = len(stages_data)
    has_raw  = raw_strip is not None
    hr = ([0.8] if has_raw else []) + [3.0] + [2.2] * n_stages
    fig = plt.figure(figsize=(22, sum(hr) * 1.1), facecolor="#111111")
    gs  = gridspec.GridSpec(len(hr), 1, height_ratios=hr, hspace=0.55,
                            left=0.12, right=0.98, top=0.96, bottom=0.04)
    row = 0
    if has_raw:
        ax = fig.add_subplot(gs[row]); row += 1
        ax.imshow(to_uint8(raw_strip), cmap="gray", aspect="auto",
                  interpolation="nearest")
        ax.set_title("raw line-scan  (data channel, scan space — what the sensor sees)",
                     color="white", fontsize=9, pad=3)
        ax.axis("off")
    gs_imgs = gridspec.GridSpecFromSubplotSpec(
        1, n_stages, subplot_spec=gs[row], wspace=0.04); row += 1
    for col, (key, sdata) in enumerate(stages_data.items()):
        ax = fig.add_subplot(gs_imgs[col])
        ax.imshow(overlay_rois_hw(to_uint8(sdata["mean"]), outlines),
                  aspect="auto", interpolation="nearest")
        ax.set_title(STAGE_LABELS[key], color="white", fontsize=7, pad=2)
        ax.axis("off")
    max_t = max(sdata["traces"].shape[0] / fps for sdata in stages_data.values())
    for key, sdata in stages_data.items():
        ax  = fig.add_subplot(gs[row]); row += 1
        T   = sdata["traces"].shape[0]
        t   = np.arange(T) / fps
        off = np.nanpercentile(np.abs(sdata["traces"]), 95) * 1.5 or 1.0
        for j in range(sdata["traces"].shape[1]):
            c = ROI_COLORS[j % len(ROI_COLORS)] / 255.0
            ax.plot(t, sdata["traces"][:, j] + j * off, color=c, lw=0.8)
            ax.text(-0.005 * max_t, j * off, f"ROI {roi_ids[j]}",
                    ha="right", va="center", fontsize=7, color=c)
        ax.set_xlim(0, max_t); ax.set_yticks([])
        ax.set_ylabel(STAGE_LABELS[key], fontsize=7, color=STAGE_COLORS[key],
                      rotation=0, labelpad=90, va="center")
        ax.tick_params(colors="white", labelsize=7)
        ax.set_facecolor("#111111")
        [s.set_color("#444444") for s in ax.spines.values()]
        [s.set_visible(False) for s in [ax.spines["top"], ax.spines["right"],
                                        ax.spines["left"]]]
    fig.patch.set_facecolor("#111111")
    fig.savefig(out_png, dpi=150, bbox_inches="tight", facecolor="#111111")
    plt.close(fig)
    print(f"  wrote {out_png}")


# ── animated dashboard GIF ────────────────────────────────────────────────────
#
# KEY DESIGN:
#   • The GIF is built frame-by-frame using matplotlib, so the image-panel row
#     uses the EXACT same GridSpec/wspace/padding as the PNG.
#   • All stacks already have the same T (temporal alignment done in main).
#   • The bottom trace panel shows per-frame mean ROI intensities (bar chart)
#     at the current acquisition frame — so it acts like a moving cursor that
#     also shows signal magnitude, and all panels read from the same frame index.

def make_dashboard_gif(raw_strip, stages_data, outlines, roi_ids, fps,
                       out_gif, stride, gif_fps):
    import io
    from PIL import Image

    keys     = list(stages_data.keys())
    n_stages = len(stages_data)
    has_raw  = raw_strip is not None

    # ── figure layout (mirrors PNG exactly) ──────────────────────────────────
    # height ratios: [raw?] + [image_panels] + [n_stages × trace]
    # We render each GIF frame as a matplotlib figure then read it back as RGB.
    hr = ([0.6] if has_raw else []) + [2.5] + [1.8] * n_stages + [0.8]
    # last 0.8 slot = per-frame bar chart (the "cursor" panel)
    FIG_W   = 18.0   # inches — same aspect as PNG
    FIG_H   = sum(hr) * 0.9
    DPI     = 100
    GIFPX_W = int(FIG_W * DPI)   # pixel width of each GIF frame

    # ── pre-compute full trace arrays (same for every GIF frame) ─────────────
    max_t = max(sd["traces"].shape[0] / fps for sd in stages_data.values())

    # ── per-stage raw signal (for the per-frame bar) ──────────────────────────
    # compute_traces already z-scores; we want the raw mean-per-ROI per frame
    # stored as (T, n_rois) so we can index by frame.
    stage_raw = {}
    for key, sd in stages_data.items():
        stage_raw[key] = sd["traces"]   # already (T, n_rois) z-scored

    # ── determine frame indices ───────────────────────────────────────────────
    T_common = list(stages_data.values())[0]["traces"].shape[0]
    gif_idxs = list(range(0, T_common, stride))
    print(f"  building dashboard.gif: {len(gif_idxs)} frames "
          f"(T_common={T_common}, stride={stride})")

    gif_frames = []

    for gi, t_idx in enumerate(gif_idxs):
        if gi % 50 == 0:
            print(f"    frame {gi}/{len(gif_idxs)}")
        t_now = t_idx / fps

        # ── build figure ─────────────────────────────────────────────────────
        fig = plt.figure(figsize=(FIG_W, FIG_H), facecolor="#111111", dpi=DPI)
        gs  = gridspec.GridSpec(
            len(hr), 1,
            height_ratios=hr,
            hspace=0.50,
            left=0.12, right=0.98, top=0.97, bottom=0.03)

        row = 0

        # — raw strip (static) ————————————————————————————————————————————————
        if has_raw:
            ax = fig.add_subplot(gs[row]); row += 1
            ax.imshow(to_uint8(raw_strip), cmap="gray", aspect="auto",
                      interpolation="nearest")
            ax.set_title(
                "raw line-scan  (data channel, scan space — what the sensor sees)",
                color="white", fontsize=7, pad=2)
            ax.axis("off")

        # — image panels (current acquisition frame) ——————————————————————————
        gs_imgs = gridspec.GridSpecFromSubplotSpec(
            1, n_stages, subplot_spec=gs[row], wspace=0.04); row += 1
        for col, key in enumerate(keys):
            ax  = fig.add_subplot(gs_imgs[col])
            stk = stages_data[key]["stack"]
            fi  = min(t_idx, len(stk) - 1)
            img = overlay_rois_hw(to_uint8(stk[fi]), outlines)
            ax.imshow(img, aspect="auto", interpolation="nearest")
            ax.set_title(STAGE_LABELS[key], color="white", fontsize=6, pad=2)
            ax.axis("off")

        # — full trace panels + cursor line ————————————————————————————————————
        for key, sd in stages_data.items():
            ax  = fig.add_subplot(gs[row]); row += 1
            T   = sd["traces"].shape[0]
            t   = np.arange(T) / fps
            off = np.nanpercentile(np.abs(sd["traces"]), 95) * 1.5 or 1.0
            for j in range(sd["traces"].shape[1]):
                c = ROI_COLORS[j % len(ROI_COLORS)] / 255.0
                ax.plot(t, sd["traces"][:, j] + j * off, color=c, lw=0.6, alpha=0.9)
                ax.text(0.001 * max_t, j * off + off * 0.15,
                        f"ROI {roi_ids[j]}", fontsize=5, color=c, va="center")
            # moving cursor
            ax.axvline(t_now, color="#ffff44", lw=1.2, alpha=0.9)
            ax.set_xlim(0, max_t); ax.set_yticks([])
            ax.set_facecolor("#111111")
            ax.tick_params(colors="white", labelsize=5)
            [sp.set_color("#333333") for sp in ax.spines.values()]
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)
            ax.spines["left"].set_visible(False)
            clr = STAGE_COLORS[key]
            ax.set_ylabel(STAGE_LABELS[key], fontsize=5, color=clr,
                          rotation=0, labelpad=85, va="center")

        # — per-frame mean intensity bar chart ————————————————————————————————
        # One grouped bar per stage, showing current-frame mean z-score per ROI.
        ax_bar = fig.add_subplot(gs[row]); row += 1
        n_rois  = len(roi_ids)
        x       = np.arange(n_rois)
        bar_w   = 0.8 / n_stages
        for si, key in enumerate(keys):
            vals = stage_raw[key][min(t_idx, stage_raw[key].shape[0]-1)]  # (n_rois,)
            for j in range(n_rois):
                c = ROI_COLORS[j % len(ROI_COLORS)] / 255.0
                ax_bar.bar(x[j] + si * bar_w, vals[j], width=bar_w * 0.9,
                           color=c, alpha=0.6 + 0.4 * (si / max(n_stages-1, 1)))
        ax_bar.set_xticks(x + bar_w * (n_stages - 1) / 2)
        ax_bar.set_xticklabels([f"ROI {i}" for i in roi_ids],
                               color="white", fontsize=6)
        ax_bar.set_facecolor("#111111")
        ax_bar.tick_params(colors="white", labelsize=5)
        [sp.set_color("#333333") for sp in ax_bar.spines.values()]
        ax_bar.spines["top"].set_visible(False); ax_bar.spines["right"].set_visible(False)
        ax_bar.set_ylabel("z-score\n(this frame)", fontsize=5, color="#aaaaaa",
                          rotation=0, labelpad=60, va="center")
        ax_bar.axhline(0, color="#555555", lw=0.5)
        ax_bar.set_title(f"t = {t_now:.3f} s", color="#aaaaaa",
                         fontsize=6, pad=2, loc="right")

        # ── rasterize → numpy ─────────────────────────────────────────────────
        fig.canvas.draw()
        w, h = fig.canvas.get_width_height()
        buf  = (np.frombuffer(fig.canvas.buffer_rgba(), dtype=np.uint8)
                .reshape(h, w, 4)[:, :, :3].copy())
        plt.close(fig)
        gif_frames.append(buf)

    duration = stride / fps
    imageio.mimsave(out_gif, gif_frames, duration=duration, loop=0)
    print(f"  wrote {out_gif}  ({len(gif_frames)} frames)")


# ── CLI ───────────────────────────────────────────────────────────────────────

def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raw",      default=RAW_DEFAULT)
    ap.add_argument("--splatted", default=SPLATTED_DEFAULT)
    ap.add_argument("--support",  default=SUPPORT_DEFAULT)
    ap.add_argument("--bm4d",     default=BM4D_DEFAULT)
    ap.add_argument("--rois",     default=ROIS_DEFAULT)
    ap.add_argument("--out",      default="./run016_out/trial_00011")
    ap.add_argument("--fps",      type=float, default=440.0)
    ap.add_argument("--n-rois",   type=int,   default=3)
    ap.add_argument("--roi-ids",  type=int,   nargs="*", default=None)
    ap.add_argument("--gif-fps",  type=int,   default=20)
    ap.add_argument("--stride",   type=int,   default=10,
                    help="frame stride for animated GIF (default 10)")
    ap.add_argument("--support-head-drop", type=int, default=SUPPORT_HEAD_DROP,
                    help="frames SUPPORT drops from each end (default 30)")
    args = ap.parse_args()

    res_dir = os.path.join(args.out, "results")
    os.makedirs(res_dir, exist_ok=True)

    # ── load stacks ──────────────────────────────────────────────────────────
    print("loading splatted...")
    splatted = load_tif(args.splatted)
    T_sp, H, W = splatted.shape
    print(f"  {splatted.shape}")

    print("loading SUPPORT...")
    support = load_tif(args.support)[:, :, ::-1].copy()
    print(f"  {support.shape}")

    print("loading BM4D...")
    bm4d_stk = load_tif(args.bm4d)[:, :, ::-1].copy()
    print(f"  {bm4d_stk.shape}")

    # ── spatial align BM4D (and SUPPORT) to splatted grid ────────────────────
    support  = spatial_align(support,  H, W, "SUPPORT")
    bm4d_stk = spatial_align(bm4d_stk, H, W, "BM4D")

    # ── temporal alignment: trim to common acquisition window ─────────────────
    sp_trim, sup_trim, bm_trim = align_stacks_temporal(
        splatted, support, bm4d_stk, args.support_head_drop)
    T_common = sp_trim.shape[0]

    # ── ROI masks (built on the splatted spatial grid) ────────────────────────
    print("loading ROI masks...")
    all_masks = load_rois(args.rois, H, W)
    print(f"  {len(all_masks)} masks")

    if args.roi_ids:
        sel_masks = [all_masks[i] for i in args.roi_ids if i < len(all_masks)]
        sel_ids   = [i for i in args.roi_ids if i < len(all_masks)]
    else:
        sel_masks, sel_ids = select_active_rois(all_masks, sp_trim, args.n_rois)
    print(f"  using ROIs {sel_ids}")

    ols = roi_outlines(sel_masks)

    # ── raw strip ─────────────────────────────────────────────────────────────
    raw_strip = None
    if args.raw:
        try:
            print("loading raw strip...")
            raw_strip = load_raw_strip(args.raw, n_frames=60)
            imageio.imwrite(os.path.join(res_dir, "raw_linescan.png"),
                            to_uint8_rgb(raw_strip))
            print(f"  {raw_strip.shape}")
        except Exception as e:
            print(f"  skip raw strip: {e}")

    # ── individual GIFs + mean PNGs  (all same T_common, same frame index) ───
    print("saving individual outputs (aligned, same frame count)...")
    for label, stk in [("splatted", sp_trim), ("support", sup_trim), ("bm4d", bm_trim)]:
        save_mean_png(stk, ols, os.path.join(res_dir, f"{label}_mean_rois.png"))
        save_gif(stk, ols, os.path.join(res_dir, f"{label}_rois.gif"), args.gif_fps)

    # canonical viz_movie artifacts per stage (mean, plain movie, dF/F, rollmean+contours)
    vm_roi, vm_contour = (viz_movie.load_roi(args.rois, shape=(H, W))
                          if args.rois and os.path.exists(args.rois) else (None, None))
    for label, stk in [("splatted", sp_trim), ("support", sup_trim), ("bm4d", bm_trim)]:
        viz_movie.visualize(stk, res_dir, label, roi=vm_roi, contour=vm_contour,
                            title=label, fps=args.gif_fps)

    # ── stages dict ───────────────────────────────────────────────────────────
    # The three repeated "splatted" panels all use the same sp_trim data.
    stages_data = {}
    for key, stk in [
        ("splatted",           sp_trim),
        ("splatted_aligned",   sp_trim),
        ("aligned_to_session", sp_trim),
        ("SUPPORT",            sup_trim),
        ("BM4D",               bm_trim),
    ]:
        stages_data[key] = {
            "stack":  stk,
            "mean":   stk.mean(0),
            "traces": compute_traces(stk, sel_masks),
        }

    # ── static PNG dashboard ──────────────────────────────────────────────────
    print("building dashboard.png (static mean)...")
    make_dashboard_png(raw_strip, stages_data, ols, sel_ids, args.fps,
                       os.path.join(res_dir, "dashboard.png"))

    # ── animated GIF dashboard ────────────────────────────────────────────────
    print("building dashboard.gif (animated)...")
    make_dashboard_gif(raw_strip, stages_data, ols, sel_ids, args.fps,
                       os.path.join(res_dir, "dashboard.gif"),
                       stride=args.stride, gif_fps=args.gif_fps)

    print(f"\nDONE. results in: {os.path.abspath(res_dir)}")


if __name__ == "__main__":
    main()

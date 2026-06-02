"""Chain GIF + ANIMATED ROI traces (Erdem request: traces below the panels that
'move like the gifs').

Layout (one animated GIF):
  Row 1 (full width): raw line-scan (data channel, scan space)
  Row 2: 5 spatial panels  splatted | splatted_aligned | aligned_to_session |
         SUPPORT (ours) | ViT (ours)   -- anatomy + dF/F overlay, frame t
  Row 3: 5 TRACE panels (aligned under row 2): each approach's 19 ROI dF/F traces
         over the WHOLE trial, stacked & offset; a vertical PLAYHEAD sweeps left->
         right marking the current frame, so spikes scroll under the cursor as the
         movie plays.

Memory-safe: reads one full movie at a time (compute full-trial traces + slice the
subsampled spatial frames, then free it). SUPPORT output is trimmed `sup_trim`
frames each end -> its traces/frames are offset by +sup_trim to stay co-registered.

Usage: python make_chain_traces_gif.py --acq 00050 --sup <s.tif> --vit <v.tif> \
         --input_stage splatted_aligned --tag heldout100_splatted_aligned [--step 8]
"""
import os, argparse, glob, json, numpy as np, tifffile, imageio.v2 as imageio
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from scipy.ndimage import uniform_filter1d, gaussian_filter

OUT = "/scratch/sd5963/voltage_denoising_2026/figs"; os.makedirs(OUT, exist_ok=True)
DATA = "/scratch/sd5963/voltage_denoising_2026/data"; FR = 440
x0, x1, y0, y1 = 47, 334, 1, 149          # recon-space crop (matches make_chain_gif.py)
LS_DS = 3

ap = argparse.ArgumentParser()
ap.add_argument("--acq", default="00050")
ap.add_argument("--sup", default="")
ap.add_argument("--vit", default="")
ap.add_argument("--den_json", default="",
                help="JSON list of denoiser panels to append AFTER the 3 input stages: "
                     '[{"label":..,"path":..,"trim":0,"color":"#.."}]. When given it '
                     "overrides --sup/--vit. color optional (auto-assigned from a palette).")
ap.add_argument("--sup_trim", type=int, default=30)
ap.add_argument("--input_stage", default="splatted_aligned",
                choices=["splatted", "splatted_aligned", "aligned_to_session"])
ap.add_argument("--tag", default="")
ap.add_argument("--step", type=int, default=8, help="frame subsample for the animation")
ap.add_argument("--win_s", type=float, default=1.0,
                help="zoomed trace window in seconds; the x-axis pages through the trial "
                     "in chunks of this width (whole trial is ~5 s) so spikes are visible")
ap.add_argument("--perframe_norm", action="store_true",
                help="subtract each frame's global mean from every movie (all approaches) to "
                     "remove global brightness flicker; display/trace normalization only")
ap.add_argument("--rois", default="auto",
                help="comma-list of ROI indices to show, or 'auto' for the most-active ones")
ap.add_argument("--n_rois", type=int, default=3, help="how many ROIs when --rois auto")
ap.add_argument("--note", default="SUPPORT ep33 / ViT ep15, training in progress",
                help="parenthetical note in the title (e.g. checkpoint epochs)")
ap.add_argument("--fps", type=int, default=16)
ap.add_argument("--out", default="")
opt = ap.parse_args()
ACQ = opt.acq

def fp(pat):
    g = [x for x in glob.glob(f"{DATA}/*{ACQ}{pat}") if os.path.getsize(x) > 1e5]
    return sorted(g, key=len)[0]

# label, path, frame offset (SUPPORT trimmed), color
# Row 2 always starts with the 3 raw recon stages (input references), then any
# number of denoiser panels (SUPPORT + ViT variants) supplied via --den_json.
STAGES = [
    ("splatted",           fp("_splatted.tif"),                    0, "#888888"),
    ("splatted_aligned",   fp("_splatted_aligned.tif"),            0, "#1f77b4"),
    ("aligned_to_session", fp("_splatted_aligned_to_session.tif"), 0, "#2ca02c"),
]
_PALETTE = ["#ff7f0e", "#d62728", "#9467bd", "#8c564b", "#e377c2", "#17becf",
            "#bcbd22", "#7f7f7f"]
if opt.den_json:
    spec = json.loads(opt.den_json)
    DEN = []
    for j, d in enumerate(spec):
        DEN.append((d["label"], d["path"], int(d.get("trim", 0)),
                    d.get("color") or _PALETTE[j % len(_PALETTE)]))
else:                                            # backward-compatible single SUPPORT+ViT
    DEN = [("SUPPORT (ours)", opt.sup, opt.sup_trim, "#ff7f0e"),
           ("ViT (ours)",     opt.vit, 0,            "#d62728")]
DEN = [d for d in DEN if d[1]]                   # drop empties
DEN_LABELS = {d[0] for d in DEN}                 # labels that are denoiser outputs (no "(INPUT)")
APPROACHES = STAGES + DEN
ls_p = fp(".tif")

roi = tifffile.imread(f"{DATA}/roistack.tif")          # (19,150,382)
masks = [roi[i] > 0 for i in range(roi.shape[0])]
NROI = len(masks)

def read_full(p):
    with tifffile.TiffFile(p) as tf:
        n = len(tf.pages)
        return (tf.asarray(key=range(n)) if n > 1 else tf.asarray()).astype(np.float32)

def roi_dff(mov):                                      # mov (T,150,382) -> dff (NROI,T)
    H, W = mov.shape[1:]
    tr = np.stack([mov[:, :H, :W][:, masks[i][:H, :W]].mean(1) for i in range(NROI)], 0)
    F0 = np.percentile(tr, 20, axis=1, keepdims=True)
    return (tr - F0) / (np.abs(F0) + 1e-3)

# determine global trial length from a recon stage (page-co-indexed)
with tifffile.TiffFile(fp("_splatted_aligned.tif")) as tf:
    NT = len(tf.pages)
render_abs = list(range(0, NT, opt.step))              # absolute frames we animate
NR = len(render_abs)
print(f"[traces_gif] acq={ACQ} NT={NT} step={opt.step} render_frames={NR}", flush=True)

# per approach: full-trial dff traces (abs-frame indexed) + subsampled cropped spatial frames
DFF = {}            # label -> (NROI, NT) padded to absolute frames (nan outside valid)
SPAT = {}           # label -> (NR, h, w) spatial crop at render frames
for lbl, path, off, color in APPROACHES:
    mov = read_full(path)
    T = mov.shape[0]
    if opt.perframe_norm:                              # remove per-frame global offset (flicker)
        mov = mov - mov.reshape(T, -1).mean(1)[:, None, None]
    d = roi_dff(mov)                                   # (NROI, T) local frames
    dabs = np.full((NROI, NT), np.nan, np.float32)
    for li in range(T):
        a = li + off
        if 0 <= a < NT: dabs[:, a] = d[:, li]
    DFF[lbl] = dabs
    fr = np.full((NR, y1 - y0, x1 - x0), np.nan, np.float32)
    for i, a in enumerate(render_abs):
        li = a - off
        if 0 <= li < T: fr[i] = mov[li, y0:y1, x0:x1]
    SPAT[lbl] = fr
    del mov
    print(f"  {lbl:22s} T={T} off={off}", flush=True)

# line-scan render frames (even data pages = 2*abs)
ls_keys = [2 * a for a in render_abs]
ls = tifffile.imread(ls_p, key=ls_keys).astype(np.float32)[:, :, ::LS_DS]
ls_lo, ls_hi = np.percentile(ls, 2), np.percentile(ls, 99.5)

# spatial dF/F + anatomy per approach (over the rendered frames)
def sp_dff(stack):
    m = np.where(np.isnan(stack), np.nanmean(stack), stack)
    F0 = np.nanpercentile(m, 20, axis=0)
    d = uniform_filter1d((m - F0) / (np.abs(F0) + 1e-3), 5, axis=0)
    return gaussian_filter(d, (0, 0.6, 0.6))
def sp_anat(stack):
    a = gaussian_filter(np.nanmean(stack, 0), 0.6)
    return np.clip((a - np.percentile(a, 60)) / (np.percentile(a, 99.6) - np.percentile(a, 60) + 1e-6), 0, 1)

SPD = {nm: sp_dff(SPAT[nm]) for nm, *_ in APPROACHES}
SPA = {nm: sp_anat(SPAT[nm]) for nm, *_ in APPROACHES}
SPSC = {nm: (np.nanpercentile(SPD[nm], 50), np.nanpercentile(SPD[nm], 99.3)) for nm, *_ in APPROACHES}

# pick which ROIs to show (default: a few most-active, by dF/F std on the INPUT stage)
tt = np.arange(NT) / FR
if opt.rois.strip().lower() == "auto":
    act = np.nanstd(DFF[opt.input_stage], axis=1)        # per-ROI activity on the input
    SEL = sorted(np.argsort(act)[::-1][:opt.n_rois].tolist())
else:
    SEL = [int(x) for x in opt.rois.split(",") if x.strip() != ""]
NS = len(SEL)
print(f"[traces_gif] showing ROIs {SEL} (of {NROI})", flush=True)

# trace stacking for the SELECTED rois only; z-scale each, offset by row index
def stacked(dabs):
    d = dabs[SEL]                                        # (NS, NT)
    sd = np.nanstd(d, axis=1, keepdims=True); sd[sd == 0] = 1
    z = (d - np.nanmean(d, axis=1, keepdims=True)) / sd
    return np.clip(z, -3, 8) * 0.30 + np.arange(NS)[:, None]   # (NS, NT)
STK = {nm: stacked(DFF[nm]) for nm, *_ in APPROACHES}
COLOR = {nm: c for nm, _, _, c in APPROACHES}

def lbl_panel(stage):
    return f"{stage} (INPUT)" if stage == opt.input_stage else stage

NAPP = len(APPROACHES)
def render(i):
    f = render_abs[i]; tnow = f / FR
    # rows: [line-scan] [spatial panels] + one FULL-WIDTH trace strip per approach
    fig = plt.figure(figsize=(15, 4.0 + 1.25 * NAPP))
    gs = fig.add_gridspec(2 + NAPP, NAPP,
                          height_ratios=[0.8, 2.2] + [1.0] * NAPP, hspace=0.45, wspace=0.05)
    # row0 line-scan
    axt = fig.add_subplot(gs[0, :])
    axt.imshow(np.clip((ls[i] - ls_lo) / (ls_hi - ls_lo), 0, 1), cmap="gray", aspect="auto", vmin=0, vmax=1)
    axt.set_title("raw line-scan (data channel, scan space — what the sensor sees)", fontsize=11, weight="bold")
    axt.axis("off")
    # row1 spatial panels (side by side; images squeeze fine)
    for c, (nm, _, _, _) in enumerate(APPROACHES):
        ax = fig.add_subplot(gs[1, c]); lo, hi = SPSC[nm]
        img = np.clip(SPA[nm] * 0.5 + np.clip((SPD[nm][i] - lo) / (hi - lo), 0, 1) * 0.85, 0, 1)
        ax.imshow(img, cmap="gray", vmin=0, vmax=1)
        ax.set_title(nm if nm in DEN_LABELS else lbl_panel(nm),
                     fontsize=9 if NAPP <= 5 else 6.5, weight="bold"); ax.axis("off")
    # zoomed, PAGING window: x-axis shows one win_s chunk at a time, advancing as
    # playback crosses chunk boundaries -> spikes are wide enough to observe.
    win = opt.win_s; total = NT / FR
    chunk = int(tnow // win)
    x_lo = chunk * win; x_hi = min(x_lo + win, total)
    # one FULL-WIDTH trace strip per approach (un-squeezed, zoomed to current chunk)
    for k, (nm, _, _, _) in enumerate(APPROACHES):
        axb = fig.add_subplot(gs[2 + k, :])
        axb.plot(tt, STK[nm].T, lw=0.9, color=COLOR[nm], alpha=0.95)
        axb.axvline(tnow, color="k", lw=1.3)
        axb.set_xlim(x_lo, x_hi); axb.set_ylim(-0.6, NS - 0.4)
        # approach name as a horizontal in-axis tag (top-left) so long labels never
        # overflow their short strip and pile up in the y-axis column.
        axb.text(0.004, 0.97, nm, transform=axb.transAxes, ha="left", va="top",
                 fontsize=8.5, weight="bold", color=COLOR[nm],
                 bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.7))
        axb.set_yticks(np.arange(NS)); axb.set_yticklabels([f"ROI {r}" for r in SEL], fontsize=7)
        axb.tick_params(labelsize=7)
        if k == NAPP - 1: axb.set_xlabel(f"time (s)  —  {NS} ROIs (dF/F, z-scored), zoomed window", fontsize=9)
    fig.suptitle(f"Voltage-imaging pipeline + denoising + ROI traces — acq_{ACQ}  t={tnow:.3f}s   "
                 f"[zoom window {x_lo:.2f}–{x_hi:.2f}s of {total:.1f}s]   "
                 f"({opt.note})", fontsize=11)
    fig.tight_layout(rect=[0, 0, 1, 0.98]); fig.canvas.draw()
    b = np.asarray(fig.canvas.buffer_rgba())[..., :3].copy(); plt.close(fig); return b

frames = [render(i) for i in range(NR)]
sfx = ("_" + opt.tag if opt.tag else "") + ("_perframe_norm" if opt.perframe_norm else "")
out = opt.out or f"{OUT}/movie_chain_traces_{ACQ}{sfx}.gif"
imageio.mimsave(out, frames, fps=opt.fps)
print("saved", out, "frames=", len(frames), flush=True)

"""19-ROI time-series across all 5 pipeline approaches, for the viz package.

Adds the per-ROI traces requested by Erdem: for one trial, extract each of the 19
ROI masks' mean fluorescence over time from all 5 movie versions
  splatted | splatted_aligned | aligned_to_session | SUPPORT (ours) | ViT (ours)
convert to dF/F, and plot them overlaid per ROI so the denoising can be judged
trace-by-trace and spikes inspected.

Outputs:
  figs/roi_timeseries_<acq>_<stage>.html  -- INTERACTIVE (plotly): 19 stacked,
        shared x-axis, drag-to-zoom into any spike window, rangeslider at bottom,
        click legend to toggle an approach. This is the "zoom into spikes" view.
  figs/roi_timeseries_<acq>_<stage>.png   -- static 4x5 grid overview for the
        existing figs/ package.

Memory-safe: loads ONE movie at a time (peak ~1 movie), so it fits a 24G job.
SUPPORT output is trimmed `sup_trim` frames each end -> its time axis is offset
by +sup_trim so it stays co-registered with the other stages.
Usage: python make_roi_timeseries.py --acq 00050 --stage splatted_aligned \
         --sup <support_den.tif> --vit <vit_den.tif> [--mode dff|raw]
"""
import os, argparse, glob, numpy as np, tifffile
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import plotly.graph_objects as go
from plotly.subplots import make_subplots

REPO = "/scratch/sd5963/voltage_denoising_2026"
DATA = f"{REPO}/data"; FIGS = f"{REPO}/figs"; FR = 440
os.makedirs(FIGS, exist_ok=True)

ap = argparse.ArgumentParser()
ap.add_argument("--acq", default="00050")
ap.add_argument("--stage", default="splatted_aligned", help="which stage SUPPORT/ViT denoised (label only)")
ap.add_argument("--sup", required=True)
ap.add_argument("--vit", required=True)
ap.add_argument("--sup_trim", type=int, default=30)
ap.add_argument("--mode", default="dff", choices=["dff", "raw"])
opt = ap.parse_args()
ACQ = opt.acq

def fp(pat):
    g = [x for x in glob.glob(f"{DATA}/*{ACQ}{pat}") if os.path.getsize(x) > 1e5]
    return sorted(g, key=len)[0]

# (label, path, frame->global-frame offset, color)
APPROACHES = [
    ("splatted",            fp("_splatted.tif"),                    0,            "#888888"),
    ("splatted_aligned",    fp("_splatted_aligned.tif"),            0,            "#1f77b4"),
    ("aligned_to_session",  fp("_splatted_aligned_to_session.tif"), 0,            "#2ca02c"),
    ("SUPPORT (ours)",      opt.sup,                                opt.sup_trim, "#ff7f0e"),
    ("ViT (ours)",          opt.vit,                                0,            "#d62728"),
]

roi = tifffile.imread(f"{DATA}/roistack.tif")          # (19,150,382) uint8
masks = [roi[i] > 0 for i in range(roi.shape[0])]
NROI = len(masks)
H, W = roi.shape[1:]
print(f"[roi_ts] acq={ACQ} stage={opt.stage} mode={opt.mode} nroi={NROI}", flush=True)

def read_full(p):
    with tifffile.TiffFile(p) as tf:                   # robust read (bare splatted = phantom series)
        n = len(tf.pages)
        return (tf.asarray(key=range(n)) if n > 1 else tf.asarray()).astype(np.float32)

def to_dff(tr):                                        # tr: (NROI, T)
    if opt.mode == "raw":
        return tr
    F0 = np.percentile(tr, 20, axis=1, keepdims=True)
    return (tr - F0) / (np.abs(F0) + 1e-3)

# extract per-ROI traces from each movie one at a time (memory-safe)
data = {}                                              # label -> (t_seconds, dff[NROI,T], color)
for lbl, path, off, color in APPROACHES:
    mov = read_full(path)                              # (T,Hm,Wm)
    T = mov.shape[0]
    hh, ww = min(H, mov.shape[1]), min(W, mov.shape[2])
    tr = np.stack([mov[:, :hh, :ww][:, masks[i][:hh, :ww]].mean(1) for i in range(NROI)], 0)  # (NROI,T)
    del mov
    tsec = (np.arange(T) + off) / FR
    data[lbl] = (tsec, to_dff(tr), color)
    print(f"  {lbl:22s} T={T} -> traces {tr.shape}", flush=True)

ylab = "dF/F" if opt.mode == "dff" else "fluor (a.u.)"

# ---------- interactive plotly (zoomable) ----------
fig = make_subplots(rows=NROI, cols=1, shared_xaxes=True, vertical_spacing=0.004,
                    subplot_titles=[f"ROI {i}" for i in range(NROI)])
for r in range(NROI):
    for lbl, (tsec, dff, color) in data.items():
        fig.add_trace(go.Scatter(x=tsec, y=dff[r], mode="lines", name=lbl,
                                  legendgroup=lbl, showlegend=(r == 0),
                                  line=dict(width=0.8, color=color)), row=r + 1, col=1)
fig.update_xaxes(rangeslider=dict(visible=True, thickness=0.03), row=NROI, col=1)
fig.update_xaxes(title_text="time (s)", row=NROI, col=1)
fig.update_layout(height=210 * NROI, width=1400, hovermode="x unified",
                  title=f"19 ROI time-series — all 5 approaches — acq {ACQ} ({opt.stage}) — {ylab}<br>"
                        f"<sub>drag to zoom into spikes; click legend to toggle an approach; "
                        f"SUPPORT ep33 / ViT ep15 (training in progress)</sub>",
                  legend=dict(orientation="h", y=1.01, x=0))
html = f"{FIGS}/roi_timeseries_{ACQ}_{opt.stage}.html"
fig.write_html(html, include_plotlyjs="cdn")
print("saved", html, flush=True)

# ---------- static PNG overview (4x5 grid) ----------
ncol = 5; nrow = int(np.ceil(NROI / ncol))
figm, axes = plt.subplots(nrow, ncol, figsize=(4 * ncol, 2.4 * nrow), sharex=True)
axes = axes.flat
for r in range(NROI):
    ax = axes[r]
    for lbl, (tsec, dff, color) in data.items():
        ax.plot(tsec, dff[r], lw=0.5, color=color, label=lbl)
    ax.set_title(f"ROI {r}", fontsize=9); ax.grid(alpha=0.2)
    if r % ncol == 0: ax.set_ylabel(ylab, fontsize=8)
for j in range(NROI, len(axes)): axes[j].axis("off")
for ax in axes[max(0, len(axes) - ncol):]: ax.set_xlabel("time (s)", fontsize=8)
axes[0].legend(fontsize=7, loc="upper right", ncol=1)
figm.suptitle(f"19 ROI time-series — all 5 approaches — acq {ACQ} ({opt.stage}, {ylab}) — "
              f"SUPPORT ep33 / ViT ep15 (training in progress)", fontsize=12, weight="bold")
figm.tight_layout(rect=[0, 0, 1, 0.97])
png = f"{FIGS}/roi_timeseries_{ACQ}_{opt.stage}.png"
figm.savefig(png, dpi=130)
print("saved", png, flush=True)

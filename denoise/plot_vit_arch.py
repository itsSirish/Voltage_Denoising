"""Architecture diagram for the MAE-ST center-frame voltage denoiser (Track B).
Numbers are the REAL 80-trial training config (vit/model.py + train_vit80.sbatch):
k=4 -> T=8 context frames, img 160x384, patch 16 -> 10x24=240 spatial tokens,
dim=768/depth=12/heads=12 encoder, dec 384/4/6, 92.84M params.
"""
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle
import numpy as np

OUT = "/scratch/sd5963/voltage_denoising_2026/figs/vit_architecture.png"
fig, ax = plt.subplots(figsize=(15.5, 8.6)); ax.set_xlim(0, 100); ax.set_ylim(0, 100); ax.axis("off")

C = dict(inp="#cfe8ff", embed="#ffe0b3", enc="#c7e9c0", dec="#dcd0ff",
         head="#ffd0d6", out="#b8f0d8", note="#f5f5f5", blind="#ffb3b3")

def box(x, y, w, h, text, fc, fs=9, bold=False, ec="#333"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.25,rounding_size=1.2",
                 fc=fc, ec=ec, lw=1.3))
    ax.text(x + w/2, y + h/2, text, ha="center", va="center", fontsize=fs,
            weight="bold" if bold else "normal", linespacing=1.35)

def arrow(x1, y1, x2, y2, txt="", style="-|>", color="#333", rad=0.0, fs=8):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle=style,
                 mutation_scale=14, lw=1.5, color=color,
                 connectionstyle=f"arc3,rad={rad}"))
    if txt:
        ax.text((x1+x2)/2, (y1+y2)/2 + 1.6, txt, ha="center", va="bottom", fontsize=fs, color=color)

ax.text(50, 97.5, "MAE-ST Center-Frame Denoiser  (Track B, 92.84M params)",
        ha="center", fontsize=15, weight="bold")
ax.text(50, 94, "predict the held-out noisy center frame t from its temporal neighbours "
        "{t-4..t-1, t+1..t+4}  —  center is NEVER seen (blind region, temporal thickness=1)",
        ha="center", fontsize=9.5, style="italic", color="#444")

# ---- INPUT: 8 context frames + blind center ----
fy = 76
ax.text(8.5, fy+11.5, "INPUT  (B, T=8, 1, 160×384)", ha="center", fontsize=9, weight="bold")
xs = np.linspace(1.5, 14.5, 9)
for i, x in enumerate(xs):
    if i == 4:
        ax.add_patch(Rectangle((x-0.55, fy), 1.5, 8, fc=C["blind"], ec="#b00", lw=1.4, hatch="xx"))
        ax.text(x+0.2, fy-2.2, "t\n(blind)", ha="center", va="top", fontsize=7, color="#b00", weight="bold")
    else:
        off = i-4
        ax.add_patch(Rectangle((x-0.55, fy), 1.5, 8, fc=C["inp"], ec="#357"))
        ax.text(x+0.2, fy-2.2, f"t{off:+d}", ha="center", va="top", fontsize=7, color="#357")
ax.text(8.5, fy-6.5, "context frames fed in; center frame is the TARGET only", ha="center", fontsize=7.5, color="#666")

# ---- Patch embed ----
box(20, 70, 15, 14,
    "Patch Embed\nConv2d k=16, s=16\n(tubelet temporal=1)\n\n160×384 → 10×24\n= 240 tokens/frame\n→ dim 768",
    C["embed"], fs=8.3, bold=False)
arrow(15.5, 80, 20, 80)

# ---- pos emb ----
box(20, 56, 15, 11,
    "+ Positional Emb\n(separable, sin-cos)\nspatial(240) ⊕ temporal(8)",
    C["note"], fs=8)
arrow(27.5, 70, 27.5, 67)

# ---- token tensor note ----
box(38, 64, 11, 10, "8 × 240\n= 1920\ncontext\ntokens", C["note"], fs=8.5, bold=True)
arrow(35, 67, 38, 69)

# ---- ENCODER ----
box(52, 58, 19, 24,
    "ENCODER\nViT-Base\n\n12 × Transformer Block\n(pre-norm, MHSA 12 heads,\nMLP ratio 4)\ndim = 768\n\nfull self-attention over\nall 1920 context tokens",
    C["enc"], fs=8.6, bold=False)
arrow(49, 69, 52, 70)
ax.text(61.5, 83.4, "(optional VideoMAE warm-start — ablation)", ha="center", fontsize=7.5, style="italic", color="#777")

# ---- DECODER ----
box(75, 50, 21, 30,
    "DECODER  (shallow)\n\nLinear 768→384 (memory)\n+ 240 learnable CENTER\nqueries (spatial pos only,\nNO temporal → 'the held-out\nframe')\n\n4 × Block, dim 384, 6 heads\njoint self-attn:\n[memory ⊕ queries]",
    C["dec"], fs=8.3)
arrow(71, 70, 75, 68)

# ---- head + unpatchify ----
box(78, 33, 15, 13,
    "take query outputs\n→ LayerNorm\n→ Linear 384 → 256\n(=1×16×16 patch)\n→ unpatchify",
    C["head"], fs=8.4)
arrow(85.5, 50, 85.5, 46)

# ---- OUTPUT ----
box(60, 30, 14, 11, "OUTPUT\npredicted center\nframe t\n(B, 1, 160×384)\n→ crop 150×382", C["out"], fs=8.6, bold=True)
arrow(78, 39.5, 74, 36)

# ---- LOSS ----
box(38, 30, 18, 11,
    "LOSS  (valid region only)\n0.5·L1 + 0.5·L2\nvs the noisy center frame t",
    C["note"], fs=8.6)
arrow(60, 35, 56, 35)
# target frame feeding loss
ax.add_patch(Rectangle((8, 31), 1.6, 8, fc=C["blind"], ec="#b00", lw=1.3, hatch="xx"))
ax.text(8.8, 28.5, "noisy frame t\n(TARGET)", ha="center", va="top", fontsize=7.5, color="#b00")
arrow(9.6, 35, 38, 35, color="#b00", rad=-0.12)

# ---- why-it-works box ----
ax.add_patch(FancyBboxPatch((1.5, 2.5), 97, 18, boxstyle="round,pad=0.4,rounding_size=1.5",
             fc="#fbfbe8", ec="#bbb", lw=1.1))
ax.text(3, 18.2, "Why this design (grounded in denoise/noise_gate.py):", fontsize=9.5, weight="bold")
ax.text(3, 14.6,
        "• Temporal noise is WHITE → center frame's noise is independent of every context frame → optimal output = E[signal_t | context] = denoised center.\n"
        "• Whole-center-frame blind region (temporal thickness 1): NO frame-t pixel is ever visible → zero spatial leak → the 1px spatial-noise\n"
        "   correlation that forces SUPPORT to use bs_size=3 is irrelevant here.\n"
        "• PROPERTY (not a bug): structurally SPIKE-BLIND — a 1–3 ms spike (~0.5–1.3 frames @440 Hz) lives in frame t but not its neighbours, so it\n"
        "   can't be predicted from context. This recovers slow SUBTHRESHOLD Vm; spikes need same-frame SPATIAL neighbours (Track A / SUPPORT).\n"
        "   → Tracks A (SUPPORT, spikes) and B (ViT, subthreshold) are COMPLEMENTARY.",
        fontsize=8.1, linespacing=1.5, va="top")

fig.savefig(OUT, dpi=140, bbox_inches="tight")
print("saved", OUT)

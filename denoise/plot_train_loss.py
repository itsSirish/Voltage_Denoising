"""Train-loss curves for all 5 grid runs (TRAIN ONLY — no val pass exists).
Parses ViT slurm stdout (`epN bM/T loss=...`) and SUPPORT .log
(`Epoch [e/N] Batch [b/T] loss : ...`). Global step = epoch*batches_per_epoch + b.
Two panels: ViT (3 runs) and SUPPORT (2 runs). Saves a PNG to figs/.
"""
import re, numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

SLURM = "/scratch/sd5963/slurm_logs"
DEN   = "/scratch/sd5963/voltage_denoising_2026/denoise"
OUT   = "/scratch/sd5963/voltage_denoising_2026/figs/train_loss_curves.png"

vit_runs = {
    "ViT · splatted (9902597)":          f"{SLURM}/vd_vit80.9902597.out",
    "ViT · splatted_aligned (9902598)":  f"{SLURM}/vd_vit80.9902598.out",
    "ViT · aligned pretrained (9902642)":f"{SLURM}/vd_vit80.9902642.out",
}
sup_runs = {
    "SUPPORT · splatted (9902626)":         f"{DEN}/results_support_splatted_80/logs/vd_splatted_80.log",
    "SUPPORT · splatted_aligned (9902600)": f"{DEN}/results_support_splatted_aligned_80/logs/vd_splatted_aligned_80.log",
}

vit_re = re.compile(r"ep(\d+) b(\d+)/(\d+) loss=([0-9.]+)")
sup_re = re.compile(r"Epoch \[(\d+)/\d+\] Batch \[(\d+)/(\d+)\] loss : ([0-9.]+)")

def parse(path, rx):
    xs, ys = [], []
    for line in open(path, errors="ignore"):
        m = rx.search(line)
        if not m: continue
        ep, b, T, loss = int(m[1]), int(m[2]), int(m[3]), float(m[4])
        xs.append(ep * T + b); ys.append(loss)
    return np.array(xs, float), np.array(ys, float)

fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 4.6))
for ax, runs, rx, title in [(a1, vit_runs, vit_re, "ViT (MAE-ST, 92.8M)  —  3 epochs"),
                            (a2, sup_runs, sup_re, "SUPPORT (blind-spot)  —  3 epochs")]:
    for lbl, p in runs.items():
        x, y = parse(p, rx)
        ax.plot(x, y, lw=0.7, alpha=0.5)
        # smoothed overlay (rolling mean) so the trend is legible
        if len(y) > 50:
            k = 25; ys = np.convolve(y, np.ones(k)/k, mode="valid")
            ax.plot(x[k-1:], ys, lw=2.0, label=f"{lbl}  (final {y[-1]:.4f})")
        else:
            ax.plot(x, y, lw=2.0, label=lbl)
        # epoch boundaries
        if len(x):
            T = x.max() / 3
            for e in (1, 2):
                ax.axvline(e * T, color="k", ls=":", lw=0.6, alpha=0.4)
    ax.set_title(title, fontsize=11, weight="bold")
    ax.set_xlabel("training step (epoch boundaries dotted)")
    ax.set_ylabel("train loss  (0.5·L1 + 0.5·L2)")
    ax.legend(fontsize=8, loc="upper right")
    ax.grid(alpha=0.25)

fig.suptitle("Voltage denoising — TRAIN loss (no validation pass; held-out SNR gain is the generalization metric)",
             fontsize=12)
fig.tight_layout(rect=[0, 0, 1, 0.96])
fig.savefig(OUT, dpi=130)
print("saved", OUT)

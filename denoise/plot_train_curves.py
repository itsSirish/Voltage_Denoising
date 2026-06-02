"""Training curves for the 100-epoch CHAIN runs (resumable, auto-resubmitting).

The chain trainers run a per-epoch 3-split eval (train / val / test) and write every
acq's full metric set to results_*/<exp>/metrics.jsonl. We read the JSONL (not the
CSV: the CSV header is written once but the column set grew mid-run when the preserve
corr/amp fields were added, so later CSV rows are column-misaligned; JSONL is one
self-describing dict per row and immune to that).

2x2 figure:
  [0,0] ViT  train loss / epoch        [0,1] ViT  SNR-gain / epoch  (train+val+test)
  [1,0] SUPPORT train loss / epoch     [1,1] SUPPORT SNR-gain / epoch (train+val+test)

In the gain panels: color = experiment, linestyle = split (train dotted, val solid,
test dashed). ViT and SUPPORT gain come from different eval scripts and are NOT on the
same scale -> separate panels. SUPPORT diverged to NaN at ep34 (marked); NaN gains are
dropped so its curves naturally end at the last finite epoch.

Excludes the cancelled `aux` experiments and the smoke / _80 runs -> only present runs.
"""
import re, glob, os, json, collections, numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

DEN   = "/scratch/sd5963/voltage_denoising_2026/denoise"
SLURM = "/scratch/sd5963/slurm_logs"
OUT   = "/scratch/sd5963/voltage_denoising_2026/figs/train_curves_100.png"

RE_SUP_LOSS = re.compile(r"Epoch \[(\d+)/\d+\] Batch \[(\d+)/(\d+)\] loss : ([0-9.eE+-]+)")
EXCLUDE = ("aux", "smoke", "_80")          # cancelled / smoke / 3-epoch round
SPLITS  = [("train", ":", 0.9, 3), ("val", "-", 0.95, 4), ("test", "--", 0.55, 3)]

def load_jsonl(p):
    return [json.loads(l) for l in open(p, errors="ignore") if l.strip()]

def metric_series(rows, split, key):
    """epoch -> mean of `key` over that split's acqs (NaN dropped)."""
    by = collections.defaultdict(list)
    for r in rows:
        if r.get("split") == split and r.get(key) is not None:
            v = r[key]
            if v == v: by[int(r["epoch"])].append(v)
    eps = sorted(by)
    return np.array(eps), np.array([float(np.mean(by[e])) for e in eps])

def loss_series_jsonl(rows):
    by = {}
    for r in rows:
        tl = r.get("train_loss")
        if tl is not None and tl == tl: by[int(r["epoch"])] = float(tl)
    eps = sorted(by); return np.array(eps), np.array([by[e] for e in eps])

def discover(pattern):
    out = {}
    for p in sorted(glob.glob(pattern)):
        if any(x in p for x in EXCLUDE): continue
        out[os.path.basename(os.path.dirname(p))] = p
    return out

vit = discover(f"{DEN}/results_vit/*/metrics.jsonl")
# SUPPORT dirs are results_support_<stage>_100; relabel to vd_<stage>_100 and keep
# the stage so the trainer .log (where batch loss lives) can be found.
sup, sup_stage = {}, {}
for d, p in discover(f"{DEN}/results_support_*_100/metrics.jsonl").items():
    stage = d[len("results_support_"):-len("_100")]
    exp = f"vd_{stage}_100"; sup[exp] = p; sup_stage[exp] = stage

fig, ax = plt.subplots(2, 2, figsize=(15, 9))
cyc = plt.rcParams["axes.prop_cycle"].by_key()["color"]

def plot_gain(a, exps, color):
    for exp, p in exps.items():
        rows = load_jsonl(p); c = color[exp]
        for split, ls, al, ms in SPLITS:
            e, y = metric_series(rows, split, "snr_gain_mean")
            if len(e): a.plot(e, y, color=c, ls=ls, alpha=al, marker=".", ms=ms,
                              label=f"{exp} {split.upper()}")

# ---- ViT ----
vcolor = {exp: cyc[i % len(cyc)] for i, exp in enumerate(vit)}
for exp, p in vit.items():
    e, y = loss_series_jsonl(load_jsonl(p))
    if len(e): ax[0,0].plot(e, y, color=vcolor[exp], marker=".", ms=4,
                            label=f"{exp}  (ep{e.max()}, loss {y[-1]:.4f})")
plot_gain(ax[0,1], vit, vcolor)
ax[0,0].set_title("ViT (MAE-ST 92.8M) — train loss / epoch", weight="bold")
ax[0,0].set_xlabel("epoch"); ax[0,0].set_ylabel("train loss (0.5·L1+0.5·L2)")
ax[0,1].set_title("ViT — SNR-gain / epoch: train(:) val(–) test(– –)  (vit/epoch_eval scale)", weight="bold")
ax[0,1].set_xlabel("epoch"); ax[0,1].set_ylabel("SNR gain")

# ---- SUPPORT (loss only in the trainer .log; gain in jsonl) ----
scolor = {exp: cyc[i % len(cyc)] for i, exp in enumerate(sup)}
for exp, p in sup.items():
    stage = sup_stage[exp]
    acc = collections.defaultdict(list)
    for L in glob.glob(f"{DEN}/results_support_{stage}_100/logs/*.log"):
        for line in open(L, errors="ignore"):
            m = RE_SUP_LOSS.search(line)
            if m:
                v = float(m[4])
                if v == v: acc[int(m[1])].append(v)
    eps = sorted(acc)
    if eps:
        y = np.array([np.mean(acc[e]) for e in eps])
        ax[1,0].plot(np.array(eps), y, color=scolor[exp], marker=".", ms=4, label=exp)
plot_gain(ax[1,1], sup, scolor)
for a in (ax[1,0], ax[1,1]):
    a.axvline(34, color="red", ls=":", lw=1.2)
    a.text(34.5, a.get_ylim()[0], "NaN divergence\n(ep34)", color="red", fontsize=8, va="bottom")
ax[1,0].set_title("SUPPORT (blind-spot) — train loss / epoch (mean of batches)", weight="bold")
ax[1,0].set_xlabel("epoch"); ax[1,0].set_ylabel("train loss")
ax[1,1].set_title("SUPPORT — SNR-gain / epoch: train(:) val(–) test(– –)  (support_epoch_eval scale)", weight="bold")
ax[1,1].set_xlabel("epoch"); ax[1,1].set_ylabel("SNR gain")

for a in ax.flat:
    a.grid(alpha=0.25); a.legend(fontsize=6.5, loc="best", ncol=1)
fig.suptitle("Voltage denoising — 100-epoch chain training curves (train loss + per-epoch train/val/test SNR-gain)",
             fontsize=13, weight="bold")
fig.tight_layout(rect=[0, 0, 1, 0.97])
fig.savefig(OUT, dpi=130)
print("saved", OUT, "| ViT exps:", list(vit), "| SUPPORT exps:", list(sup))

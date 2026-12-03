"""ROI-count ablation curves (2026-11-01): how many hand ROIs does the tiny ep2 recipe need?
Reads ablate_20261101/runs/rc_*/oneruler.json + roicount_20261101/{plan,perroi_noise}.json.
Writes roicount_20261101/roicount_summary.json and roicount_curves.png."""
import json, os, numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

R = "/scratch/vsp7230/Voltage_Denoising/"
RUNS = R + "archive/experiments/3_ablations/2026-11-01_tiny_pipeline_ablations/outputs/runs/"; OUT = R + "experiments/new_runs/roi_count_curves/"
plan = json.load(open(OUT + "plan.json")); noise = json.load(open(OUT + "perroi_noise.json"))["movies"]
ev = json.load(open(R + "data/reference_events/oneruler_00017.json"))["events_per_roi"]
nev = {r: len(e) for r, e in enumerate(ev) if e}            # eval ROIs: 0,4,5,6,7,8,15,17
ALL = list(range(19))


def trained(name):
    if name == "rc_k0": return []
    if name == "rc_k19": return ALL
    if name == "rc_k18": return [r for r in ALL if r != 7]
    if name == "rc_k1": return [15]
    o, k = name.split("_")[1], int(name.split("_k")[1]); return plan["orders"][o][:k]


rows = []
for name in sorted(os.listdir(RUNS)):
    f = RUNS + name + "/oneruler.json"
    if not name.startswith("rc_") or not os.path.exists(f): continue
    r = json.load(open(f))["rows"][1]; tr = set(trained(name)); amp = {int(k): v for k, v in r["amp_per_roi"].items()}
    held = [x for x in nev if x not in tr and x not in (7, 15)]; seen = [x for x in nev if x in tr and x not in (7, 15)]
    wmean = lambda s: float(sum(amp[x] * nev[x] for x in s) / sum(nev[x] for x in s)) if s else None
    row = dict(name=name, k=len(tr), order=name.split("_")[1] if name[3] in "ab" else "-", trained=sorted(tr),
               roi7_amp=amp[7], roi15_amp=amp[15], others_heldout_amp=wmean(held), others_trained_amp=wmean(seen),
               others_heldout=held, amp=r["amp"], bg_sigma=r["bg_sigma"], cell_sigma=r["cell_sigma"], dprime=r["dprime"])
    if name in noise:
        nz = noise[name]; raw = noise["raw"]
        row["roi7_trace_sigma"] = nz[7]["trace_sigma"]; row["roi15_trace_sigma"] = nz[15]["trace_sigma"]
        row["roi7_pix_sigma"] = nz[7]["pix_sigma"]; row["roi15_pix_sigma"] = nz[15]["pix_sigma"]
        # SNR gain over raw: (amp x raw height) / denoised quiet-trace sigma, divided by raw height / raw sigma
        row["roi7_snr_gain"] = amp[7] * raw[7]["trace_sigma"] / nz[7]["trace_sigma"]
        row["roi15_snr_gain"] = amp[15] * raw[15]["trace_sigma"] / nz[15]["trace_sigma"]
    rows.append(row)
rows.sort(key=lambda x: (x["k"], x["order"]))
json.dump(rows, open(OUT + "roicount_summary.json", "w"), indent=1)
for x in rows:
    print(f"{x['name']:9s} k={x['k']:2d} ROI7 {x['roi7_amp']:.2f} ROI15 {x['roi15_amp']:.2f} "
          f"held {x['others_heldout_amp'] if x['others_heldout_amp'] is None else round(x['others_heldout_amp'],2)} "
          f"trained {x['others_trained_amp'] if x['others_trained_amp'] is None else round(x['others_trained_amp'],2)} "
          f"amp {x['amp']:.3f} bg {x['bg_sigma']:.1f} cell {x['cell_sigma']:.1f} d' {x['dprime']:.1f} "
          f"ROI7 pix/trace {x.get('roi7_pix_sigma', 0):.0f}/{x.get('roi7_trace_sigma', 0):.1f} ROI15 {x.get('roi15_pix_sigma', 0):.0f}/{x.get('roi15_trace_sigma', 0):.1f}")

# ---- figure: 4 small multiples, x = number of training ROIs (even spacing), order a / order b / shared points ----
INK, INK2, MUTED, GRID, AXIS, SURF = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#fcfcfb"
CA, CB, CS = "#2a78d6", "#eb6834", "#0b0b0b"
KS = [0, 1, 2, 4, 8, 12, 18, 19]; xpos = {k: i for i, k in enumerate(KS)}
plt.rcParams.update({"font.size": 9, "axes.edgecolor": AXIS, "axes.labelcolor": INK2, "xtick.color": MUTED,
                     "ytick.color": MUTED, "axes.facecolor": SURF, "figure.facecolor": SURF})
panels = [("roi7_amp", "ROI 7 spike amplitude (held out except at k=19)", (0, 1.05)),
          ("roi7_snr_gain", "ROI 7 spike-to-noise gain over raw\n(amplitude ÷ quiet ROI-trace noise, raw = 1)", (0, None)),
          ("others_heldout_amp", "Other untrained cells: spike amplitude\n(event-weighted; ROIs 0,4,5,6,8,17 not in training set)", (0, 1.05)),
          ("dprime", "d′ = spike height / background noise (pooled)", None)]
fig, axs = plt.subplots(2, 2, figsize=(10, 7), constrained_layout=True)
for ax, (key, title, yl) in zip(axs.ravel(), panels):
    shared = [x for x in rows if x["order"] == "-" and x[key] is not None]
    for o, c, mk in (("a", CA, "o"), ("b", CB, "s")):
        pts = sorted([x for x in shared if x["k"] in (1,)] + [x for x in rows if x["order"] == o and x[key] is not None]
                     + [x for x in shared if x["k"] == 18], key=lambda x: x["k"])
        ax.plot([xpos[p["k"]] for p in pts], [p[key] for p in pts], color=c, lw=2, marker=mk, ms=7, mec=SURF, mew=1.5,
                label=f"order {o}", zorder=3)
    for p in shared:
        if p["k"] in (0, 19):
            ax.plot(xpos[p["k"]], p[key], marker="D", ms=8, color=CS, mec=SURF, mew=1.5, ls="none", zorder=4,
                    label="no masks (k=0) / all 19 incl. ROI 7" if p["k"] == 0 else None)
    ax.set_xticks(range(len(KS))); ax.set_xticklabels([str(k) for k in KS[:-1]] + ["19\n(+ROI 7)"])
    ax.set_title(title, loc="left", color=INK, fontsize=9.5)
    ax.grid(axis="y", color=GRID, lw=0.6); ax.set_axisbelow(True)
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    if yl: ax.set_ylim(*yl)
    if key == "roi7_snr_gain": ax.axhline(1, color=MUTED, lw=1, ls=":"); ax.text(-0.3, 1.05, "raw", color=MUTED, ha="left", va="bottom", fontsize=8)
    ax.set_xlabel("hand ROIs used in training (ROI 15 always first)")
axs[0, 0].axhline(next(x["roi7_amp"] for x in rows if x["k"] == 19), color=MUTED, lw=1, ls=":")
axs[0, 0].legend(frameon=False, fontsize=8, loc="lower right")
fig.suptitle("ROI-count ablation · tiny model · held-out Run12 acq 17", x=0.01, ha="left", color=INK, fontsize=11)
fig.savefig(OUT + "roicount_curves.png", dpi=150)
print("wrote", OUT + "roicount_curves.png")

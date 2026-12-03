"""Collect one-ruler scores (amp, amp_p25, bg sigma, d', events) for the 2026-11-11 runs into one table.
Datasets: the six new cur_<DS> runs (+ the baselines scored with them), Run12 and 880 (existing dend_merged_rep4 runs = same recipe),
and the Run12 experiments of the same night (split-half cell terms, rerun, frame-aware NMF cut). Writes summary.json + summary.md."""
import json, os

K = "/scratch/vsp7230/Voltage_Denoising/"
O = K + "experiments/new_runs/recipe11nov/"
src = {"run12": K + "archive/experiments/3_ablations/2026-11-01_tiny_pipeline_ablations/outputs/runs/dend_merged_rep4/oneruler.json", "v1_880": K + "experiments/new_runs/v1_880_dendrites/runs/dend_merged_rep4/oneruler.json"}
for ds in ["run11", "run14", "run16", "v1_330", "v1_440", "v1_608"]:
    src[ds] = O + f"runs/cur_{ds}/oneruler.json"
exp = {e: K + f"archive/experiments/3_ablations/2026-11-01_tiny_pipeline_ablations/outputs/runs/{e}/oneruler.json" for e in ["dend_merged_rep4_rerun", "fsig_dend_merged_rep4", "split_dend_merged_rep4", "split2_dend_merged_rep4"]}
keys = ["amp", "amp_p25", "bg_sigma", "dprime", "noise_cut", "n_events"]
out, md = {}, ["# Current recipe on all data + Run12 experiments (one ruler: amp = spike height kept vs raw at raw-detected events; bg = background noise sigma; d' = event detectability)", ""]
for title, table in (("datasets", src), ("run12_experiments", exp)):
    out[title] = {}
    md += [f"## {title}", "", "| set | method | " + " | ".join(keys) + " |", "|---|---|" + "---|" * len(keys)]
    for ds, p in table.items():
        if not os.path.exists(p):
            md.append(f"| {ds} | (not finished) |" + " |" * len(keys)); out[title][ds] = None; continue
        rows = json.load(open(p))["rows"]
        out[title][ds] = [{k: r.get(k) for k in ["name"] + keys} for r in rows]
        for r in rows:
            md.append(f"| {ds} | {r['name']} | " + " | ".join("" if r.get(k) is None else (f"{r[k]:.3f}" if isinstance(r[k], float) else str(r[k])) for k in keys) + " |")
    md.append("")
for name in ["perroi_speckle_split.json", "perroi_noise_split.json"]:
    p = K + "archive/experiments/3_ablations/2026-11-01_tiny_pipeline_ablations/outputs/visual/" + name
    if os.path.exists(p):
        md += [f"## {name}", "", "```", json.dumps(json.load(open(p)), indent=None)[:3000], "```", ""]
cx = K + "leak_20261111/crosshalf.json"
if os.path.exists(cx):
    out["crosshalf"] = {k: v["median"] for k, v in json.load(open(cx))["methods"].items()}
lk = K + "leak_20261111/leak.json"
if os.path.exists(lk):
    out["leak_probe"] = {k: v["median"] for k, v in json.load(open(lk))["models"].items()}
out["footprints"] = {ds: json.load(open(O + f"fp/{ds}/counts.json")) for ds in ["run11", "run14", "run16", "v1_330", "v1_440", "v1_608"] if os.path.exists(O + f"fp/{ds}/counts.json")}
out["footprints"]["run12"] = {"after_border": 16, "cell": 14, "dend": 14, "merged": 9}
fs = K + "framesigma_20261111/compare.json"
if os.path.exists(fs):
    out["framesigma"] = {**json.load(open(K + "framesigma_20261111/report.json")), **{k: v for k, v in json.load(open(fs)).items() if "coverage" not in k}}
json.dump(out, open(O + "summary.json", "w"), indent=1)
open(O + "summary.md", "w").write("\n".join(md))
print("\n".join(md))

"""2026-11-13: which hand ROIs each merged NMF footprint covers (>= 20% of the ROI's pixels inside the footprint), and whether
those cells fire together in acq 17 (frozen raw events, +-2 frames)."""
import json, numpy as np, tifffile
R = '/scratch/vsp7230/Voltage_Denoising/'; E = R + ''
fp = tifffile.imread(E + 'archive/experiments/3_ablations/2026-11-01_tiny_pipeline_ablations/outputs/footprints_dend_merged/footprints_roistack.tif') > 0
hand = tifffile.imread(R + 'data/run12/masks/hand_masks.tif') > 0
ev = json.load(open(E + 'data/reference_events/oneruler_00017.json'))['events_per_roi']; out = []
for k, f in enumerate(fp):
    cells = [(r, round(float((f & h).sum() / h.sum()), 2)) for r, h in enumerate(hand) if (f & h).sum() / h.sum() >= 0.2]
    rs = [r for r, _ in cells]; shared = {}
    for i in rs:
        for j in rs:
            if i < j: shared[f'{i}-{j}'] = [sum(any(abs(a - b) <= 2 for b in ev[j]) for a in ev[i]), len(ev[i]), len(ev[j])]
    out.append(dict(footprint=k, px=int(f.sum()), cells=cells, shared_spikes_acq17=shared)); print(out[-1])
json.dump(out, open(E + 'experiments/new_runs/baselines_compare/footprint_cells.json', 'w'), indent=1)

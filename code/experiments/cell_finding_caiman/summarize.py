"""Markdown tables from the eval_*/eval.json files of caiman_20261113 (run as a cpu_short job).
Columns: K | hand ROIs covered (>= 20% of the ROI) | hand-pixel cover | median best IoU | components spanning >= 2 hand ROIs |
extra (cover no ROI >= 20%) | extra with mean-image ring contrast >= 1.2 | extra with >= 3 raw spike-band events (z > 4.5) |
spiking-in-acq-17 hand cells found (of 0,4,5,6,7,8,15,17).
Stricter cell-level match: hand ROIs whose best IoU with one component is >= 0.3 (a blob over several cells covers them but matches none).
usage: summarize.py EVAL_DIR [EVAL_DIR ...] > tables.md"""
import sys, json, os
for d in sys.argv[1:]:
    e = json.load(open(os.path.join(d, 'eval.json')))
    print(f'\n### {os.path.basename(d.rstrip("/"))}  (mean image: {os.path.basename(e["mean"].split(",")[0])}{" ..." if "," in e["mean"] else ""}; '
          f'raw evidence movies: {len(e["trace"].split(",")) if e["trace"] else 0})\n')
    print('| set | K | hand ROIs covered | ROIs IoU >= 0.3 | hand-pixel cover | median best IoU | spans 2+ hand ROIs | extra | extra, ring contrast >= 1.2 | extra, >= 3 raw events | spiking-17 found |')
    print('|---|---|---|---|---|---|---|---|---|---|---|')
    for n, s in e['sets'].items():
        C = {c['k']: c for c in s['components']}
        span = '; '.join(f"#{k}: {C[k]['covers']}" for k in s['span_two_cells']) or '-'
        ex = s['extra']; m3 = [r for r, v in enumerate(s['best_iou']) if v >= 0.3]; sp3 = [r for r in e['spiking17'] if r in m3]
        print(f"| {n} | {s['K']} | {s['n_hand_covered']} {s['hand_covered']} | {len(m3)} | {s['hand_pixel_cover']:.2f} | {s['median_best_iou']:.2f} | {span} | "
              f"{len(ex)} | {sum(C[k]['ring_contrast'] >= 1.2 for k in ex)} | {sum(C[k]['raw_events'] >= 3 for k in ex)} | "
              f"{s['n_spiking17_found']}/8 {s['spiking17_found']} (IoU>=.3: {len(sp3)}) |")

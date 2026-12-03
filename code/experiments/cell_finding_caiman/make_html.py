"""Build compare.html (self-contained: PNGs embedded as base64) from a manifest JSON:
  {"title": str, "intro_html": str, "sections_before": [{"title","html"}], "panels": [{"id","label","group","roistack","mean":"train"|"acq17","note"}],
   "sections_after": [{"title","html"}]}
For each panel: outlines of the components on the mean image (cyan = covers a hand ROI, magenta = covers none) next to the 19 hand ROIs
(yellow) on the same image, and a coverage row (hand ROIs covered >= 20%, matched at IoU >= .3, median best IoU, spiking-in-acq-17 cells
0,4,5,6,7,8,15,17 matched at IoU >= .3, components covering no hand ROI, components covering two or more).
usage: make_html.py MANIFEST OUT_HTML"""
import sys, os, json, io, base64, html, numpy as np, tifffile
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
MAN, OUT = sys.argv[1], sys.argv[2]
R = '/scratch/vsp7230/Voltage_Denoising/'; D = R + 'data/run12/recon/'
man = json.load(open(MAN)); hand = tifffile.imread(R + 'data/run12/masks/hand_masks.tif') > 0; NH = len(hand); SPK = [0, 4, 5, 6, 7, 8, 15, 17]
means = {'train': np.mean([np.asarray(tifffile.memmap(D + f'recon_{a:05d}_adaptive_yfloor.tif', mode='r')[::25], np.float32).mean(0) for a in range(1, 17)], 0),
         'acq17': np.asarray(tifffile.memmap(D + 'recon_00017_adaptive_yfloor.tif', mode='r')[::10], np.float32).mean(0)}
from scipy.ndimage import center_of_mass


def metrics(S):
    n = len(S); ha = hand.reshape(NH, -1).sum(1)
    if n == 0: return dict(K=0, covered=[], iou30=[], med=0.0, spk=[], extra=0, span2=0, cov=np.zeros((0, NH)))
    inter = (S.reshape(n, 1, -1) & hand.reshape(1, NH, -1)).sum(2); ar = S.reshape(n, -1).sum(1)
    cov = inter / ha[None]; iou = inter / (ar[:, None] + ha[None] - inter); i3 = [r for r in range(NH) if iou[:, r].max() >= .3]
    return dict(K=n, covered=[r for r in range(NH) if cov[:, r].max() >= .2], iou30=i3, med=float(np.median(iou.max(0))),
                spk=[r for r in SPK if r in i3], extra=int(sum((cov[k] < .2).all() for k in range(n))), span2=int(sum((cov[k] >= .2).sum() >= 2 for k in range(n))), cov=cov)


def fig(S, mt, mean, label):
    vmin, vmax = np.percentile(mean, 1), np.percentile(mean, 99.5)
    f, ax = plt.subplots(1, 2, figsize=(14, 3.0), dpi=100)
    for a in ax: a.imshow(mean, cmap='gray', vmin=vmin, vmax=vmax); a.set_xticks([]); a.set_yticks([])
    for k in range(len(S)):
        ax[0].contour(S[k], [0.5], colors=['#22d3ee' if (mt['cov'][k] >= .2).any() else '#f472b6'], linewidths=0.9)
    for r, hm in enumerate(hand):
        ax[1].contour(hm, [0.5], colors=['#facc15'], linewidths=0.9); cy, cx = center_of_mass(hm)
        ax[1].text(cx, cy, str(r), color='#facc15', fontsize=7, ha='center', va='center')
        ax[0].contour(hm, [0.5], colors=['#facc15'], linewidths=0.4, linestyles=':')
    ax[0].set_title(f'{label}: {len(S)} components (cyan = on a hand cell, pink = not; dotted = hand ROIs)', fontsize=9)
    ax[1].set_title('19 hand-drawn ROIs (scoring only)', fontsize=9)
    f.tight_layout(); b = io.BytesIO(); f.savefig(b, format='png'); plt.close(f); return base64.b64encode(b.getvalue()).decode()


rows, figs = [], []
for p in man['panels']:
    if not os.path.exists(p['roistack']): print('missing', p['roistack'], flush=True); continue
    S = tifffile.imread(p['roistack']) > 0
    S = S.reshape(-1, *hand.shape[1:]) if S.size else np.zeros((0,) + hand.shape[1:], bool)
    S = S[S.reshape(len(S), S.shape[1] * S.shape[2]).any(1)] if len(S) else S; mt = metrics(S)
    rows.append((p, mt)); figs.append((p, fig(S, mt, means[p.get('mean', 'train')], p['label'])))
    print(p['id'], mt['K'], len(mt['covered']), len(mt['iou30']), flush=True)
css = """:root{--bg:#fbfaf7;--fg:#1f2328;--mut:#5b6570;--line:#d8dde3;--acc:#0e7490;--card:#ffffff;--hi:#fff7d6}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--bg:#15181c;--fg:#e8eaed;--mut:#a3acb5;--line:#343a42;--acc:#5ec8dc;--card:#1c2026;--hi:#3a3420}}
:root[data-theme="dark"]{--bg:#15181c;--fg:#e8eaed;--mut:#a3acb5;--line:#343a42;--acc:#5ec8dc;--card:#1c2026;--hi:#3a3420}
body{background:var(--bg);color:var(--fg);font:15px/1.55 -apple-system,Segoe UI,Helvetica,Arial,sans-serif;margin:0;padding:0 16px}
main{max-width:1100px;margin:0 auto;padding:24px 0 64px} h1{font-size:26px;margin:8px 0 4px} h2{font-size:20px;margin:36px 0 8px;border-bottom:1px solid var(--line);padding-bottom:4px}
h3{font-size:16px;margin:22px 0 6px} p,li{color:var(--fg)} .mut{color:var(--mut);font-size:13px}
.tw{overflow-x:auto;margin:8px 0 16px} table{border-collapse:collapse;font-size:13px;min-width:600px} th,td{border:1px solid var(--line);padding:5px 8px;text-align:left;vertical-align:top}
th{background:var(--card)} tr.ours td{background:var(--hi)} img{max-width:100%;height:auto;border:1px solid var(--line);border-radius:4px;background:#000}
.card{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:10px 14px;margin:12px 0} code{font-size:12px}"""
h = [f"<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
     f"<title>{html.escape(man['title'])}</title><style>{css}</style></head><body><main><h1>{html.escape(man['title'])}</h1>{man['intro_html']}"]
for s in man.get('sections_before', []): h.append(f"<h2>{s['title']}</h2>{s['html']}")
h.append("<h2>Coverage of the 19 hand-drawn cells, every method</h2><p class='mut'>Covered = a component covers at least 20% of the cell's pixels. "
         "Matched = one component overlaps the cell with IoU at least 0.3 (a blob over several cells covers them but matches none). "
         "Spiking cells = the 8 hand cells that fire in held-out recording 17 (ROIs 0, 4, 5, 6, 7, 8, 15, 17), counted when matched.</p>"
         "<div class='tw'><table><tr><th>method</th><th>input</th><th>components</th><th>cells covered</th><th>cells matched (IoU&ge;.3)</th>"
         "<th>median best IoU</th><th>spiking cells matched (of 8)</th><th>components on no hand cell</th><th>components over 2+ cells</th></tr>")
for p, mt in rows:
    h.append(f"<tr class='{'ours' if p.get('ours') else ''}'><td>{html.escape(p['label'])}</td><td>{html.escape(p.get('input', ''))}</td><td>{mt['K']}</td>"
             f"<td>{len(mt['covered'])} <span class='mut'>{mt['covered']}</span></td><td>{len(mt['iou30'])}</td><td>{mt['med']:.2f}</td>"
             f"<td>{len(mt['spk'])} <span class='mut'>{mt['spk']}</span></td><td>{mt['extra']}</td><td>{mt['span2']}</td></tr>")
h.append("</table></div>")
h.append("<h2>Component outlines, method by method</h2><p class='mut'>Left: the method's components on the mean image (cyan = covers a hand cell, "
         "pink = covers none; dotted yellow = hand ROIs for reference). Right: the 19 hand-drawn ROIs on the same image.</p>")
grp = None
for p, b64 in figs:
    if p.get('group') != grp: grp = p.get('group'); h.append(f"<h3>{html.escape(grp or '')}</h3>")
    h.append(f"<div class='card'><b>{html.escape(p['label'])}</b> <span class='mut'>{p.get('note', '')}</span><br><img alt='{html.escape(p['label'])}' src='data:image/png;base64,{b64}'></div>")
for s in man.get('sections_after', []): h.append(f"<h2>{s['title']}</h2>{s['html']}")
h.append("</main></body></html>")
open(OUT, 'w').write('\n'.join(h)); print('wrote', OUT, round(os.path.getsize(OUT) / 1e6, 2), 'MB', flush=True)
json.dump([dict(id=p['id'], label=p['label'], K=mt['K'], covered=mt['covered'], iou30=mt['iou30'], med=round(mt['med'], 3), spk=mt['spk'], extra=mt['extra'],
                span2=mt['span2']) for p, mt in rows], open(os.path.splitext(OUT)[0] + '_coverage.json', 'w'), indent=1)

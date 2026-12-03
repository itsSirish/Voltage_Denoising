"""Assemble the compare.html manifest from the result JSONs + hand-written HTML fragments (intro.html, step1.html, step2.html,
caveats.html, step_table.html in this folder). usage: build_manifest.py EXPDIR OUT_JSON"""
import sys, os, json, glob, html
E = sys.argv[1].rstrip('/') + '/'; J = os.path.dirname(os.path.abspath(__file__)) + '/'
X = '/scratch/vsp7230/Voltage_Denoising/'
frag = lambda n: open(J + n).read() if os.path.exists(J + n) else ''
lst = lambda v: f"{len(v)} <span class='mut'>{v}</span>"

# ---- step 1 table
rows = []
for f in sorted(glob.glob(E + 'step1_cnmfV/cnmfV_*.json')):
    d = json.load(open(f)); hi = [p for p in d['pairs'] if p['map_corr'] >= .8]; rm = d['sets']['border']['score']
    med = lambda v: sorted(v)[len(v) // 2] if v else float('nan')
    rows.append(f"<tr><td>CNMF on V, gSig {d['params']['gSig'][0]}, nb {d['params']['nb']}</td><td>{d['K']}</td>"
                f"<td>{', '.join(f'{k}: {len(v)}' for k, v in d['accepted'].items() if v is not None)}</td>"
                f"<td>{len(hi)} of {d['K']}</td><td>{med([p['support_iou'] for p in hi]):.2f}</td><td>{med([p['time_corr'] for p in hi]):.2f}</td>"
                f"<td>{lst(rm['iou30'])}</td><td>{d['seconds']} s</td></tr>")
s1 = ("<div class='tw'><table><tr><th>solver on the same V</th><th>components</th><th>kept by CaImAn's evaluation (SNR/r; + CNN)</th>"
      "<th>components that match one of our 30 NMF maps (map correlation &ge; .8)</th><th>median footprint overlap (IoU) of those</th>"
      "<th>median correlation of their time courses</th><th>hand cells matched (IoU &ge; .3), after our map rule + border rule</th><th>run time</th></tr>"
      + ''.join(rows) + "</table></div>")
# ---- step 2 table
sb = json.load(open(E + 'sweep_best.json')) if os.path.exists(E + 'sweep_best.json') else {}
ub = json.load(open(E + 'union_best.json')) if os.path.exists(E + 'union_best.json') else {}
names = {'cnmfe_raw': 'CNMF-E on the raw movie', 'cnmfe_hp': 'CNMF-E on the high-passed movie', 'cnmf_raw': 'CNMF on the raw movie', 'volpy': 'VolPy (Mask R-CNN)'}
demo = {'cnmfe_raw': ('g3', 0.8, 10), 'cnmfe_hp': ('g3', 0.8, 10), 'cnmf_raw': ('g4', 4, '-')}
r2 = []
for t, nm in names.items():
    if t not in sb: continue
    b = sb[t]['best']
    if t == 'volpy':
        dm = [r for r in sb[t]['demo'] if not r['blur']][0]
        dtxt = f"conf .7, size 5-22, no blur: {dm['K']} comps, {lst(dm['iou30'])}"
        btxt = f"blur {b['blur']}, conf {b['conf']}, size {b['size']}: {b['K']} comps, {lst(b['iou30'])}"
    else:
        dr = [r for r in sb[t]['rows'] if r['gSig'] == int(demo[t][0][1:]) and str(r['p1']) == str(demo[t][1]) and str(r['p2']) == str(demo[t][2])]
        dtxt = (f"gSig {demo[t][0][1:]}, {demo[t][1]} / {demo[t][2]}: {dr[0]['accepted']} accepted, {lst(dr[0]['iou30'])}" if dr else
                f"not in grid (nearest settings in the sweep)")
        btxt = f"gSig {b['gSig']}, {b['p1']} / {b['p2']}: {b['K_all']} found, {b['accepted']} accepted, {lst(b['iou30'])}"
    u = ub.get(t, {}); va = u.get('variants', {})
    kf = lambda k: (len(va[k]['iou30']), len(va[k]['covered']), va[k]['K'] > 0, -va[k]['extra'], -va[k]['K'])
    acc_k = [k for k in va if not k.startswith('acq17') and 'noeval' not in k]; ne_k = [k for k in va if not k.startswith('acq17') and 'noeval' in k]
    ba = max(acc_k, key=kf) if acc_k else None; bn = max(ne_k, key=kf) if ne_k else None
    ttxt = (f"{ba}: {va[ba]['K']} comps, {lst(va[ba]['iou30'])}" if ba else '-') + (
            f"<br><span class='mut'>without CaImAn's rejection, {bn}: {va[bn]['K']} comps, {len(va[bn]['iou30'])} matched</span>" if bn else '')
    a17 = u.get('variants', {}).get('acq17'); a17t = f"{a17['K']} comps, {lst(a17['iou30'])}" if a17 else '-'
    r2.append(f"<tr><td>{nm}</td><td>{sb[t].get('n_settings', len(sb[t].get('rows', [])))}</td><td>{dtxt}</td><td>{btxt}</td><td>{ttxt}</td><td>{a17t}</td></tr>")
s2 = ("<div class='tw'><table><tr><th>tool</th><th>settings tried (on training recording 16)</th><th>recommended (demo) setting &rarr; hand cells matched</th>"
      "<th>best setting (chosen with the hand ROIs) &rarr; hand cells matched</th><th>best training set (all 16 recordings)</th>"
      "<th>held-out recording 17 alone</th></tr>" + ''.join(r2) + "</table></div>")
# ---- panels
P = []
def add(i, label, group, path, mean='train', note='', inp='', ours=False):
    if os.path.exists(path): P.append(dict(id=i, label=label, group=group, roistack=path, mean=mean, note=note, input=inp, ours=ours))
g = 'Ours'
add('ours', 'Ours: spike-band NMF + post-processing (current, 11 footprints)', g, X + 'data/run12/masks/nmf_cofiring_footprints.tif',
    note='NMF on V, map rule, border, cell filter, dendrites, co-firing merge', inp='V (spike band), acq 1-16', ours=True)
add('ours_maps', 'Ours: NMF maps after the map + border rule (before cell filter / dendrites / merge)', g, E + 'step1_cnmfV/nmf_H_border/footprints_roistack.tif', inp='V, acq 1-16', ours=True)
g = 'Step 1: same input V, CaImAn CNMF as the solver'
for v in ['g4_nb1', 'g5_nb1', 'g3_nb1']:
    gs = v[1]
    add(f'cnmfV_{v}', f'CNMF on V (gSig {gs}): maps after the same map + border rule', g, E + f'step1_cnmfV/cnmfV_{v}_border/footprints_roistack.tif', inp='V, acq 1-16')
    add(f'cnmfV_{v}_post', f'CNMF on V (gSig {gs}) + our post-processing (cell filter, dendrites, co-firing merge)', g,
        E + f'step1_post/cnmfV_{v}/cofire/footprints_roistack.tif', inp='V, acq 1-16')
g = 'Step 2: off-the-shelf pipelines, training recordings (1-16)'
add('volpy_demo', 'VolPy, demo setting (16-recording summary)', g, E + 'footprints/train_volpy_joint_demo/footprints_roistack.tif', inp='raw, acq 1-16')
for t, nm in names.items():
    va = ub.get(t, {}).get('variants', {})
    kf = lambda k: (len(va[k]['iou30']), len(va[k]['covered']), va[k]['K'] > 0, -va[k]['extra'], -va[k]['K'])
    for lab, ks in [('tool output', [k for k in va if not k.startswith('acq17') and 'noeval' not in k]),
                    ("all components, CaImAn's rejection switched off", [k for k in va if not k.startswith('acq17') and 'noeval' in k])]:
        if not ks: continue
        bk = max(ks, key=kf)
        path = E + ('footprints/train_volpy_joint/footprints_roistack.tif' if bk == 'joint_summary' else f'footprints/train_{t}_{bk}/footprints_roistack.tif')
        add(f'{t}_train_{bk}', f'{nm}, best setting, {bk} ({lab})', g, path, inp=('high-passed' if 'hp' in t else 'raw') + ', acq 1-16')
g = 'Held-out recording 17 alone (one 10-s movie)'
add('ours17', 'Ours: spike-band NMF + border rule on recording 17 alone (2026-11-13 run)', g, X + 'experiments/new_runs/caiman_cell_finding/nmf_acq17/raw/nmf_K30/footprints_roistack.tif', mean='acq17', inp='V of acq 17', ours=True)
for t, nm in names.items():
    add(f'{t}_17', f'{nm}, best setting, recording 17 alone', g, E + f'footprints/acq17_{t}/footprints_roistack.tif', mean='acq17', inp='acq 17')
man = dict(title='Cell footprints: our spike-band NMF vs CaImAn', intro_html=frag('intro.html'),
           sections_before=[dict(title='Step 1 &mdash; same input, different solver', html=frag('step1.html') + s1),
                            dict(title='Step 2 &mdash; off-the-shelf tools with their recommended pipelines and a parameter sweep', html=frag('step2.html') + s2)],
           panels=P, sections_after=[dict(title='The pipelines step by step', html=frag('step_table.html')),
                                     dict(title='Caveats', html=frag('caveats.html'))])
json.dump(man, open(sys.argv[2], 'w'), indent=1); print('panels', len(P), flush=True)

"""Collect the STEP-2 sweeps (training recording acq 16), pick the best setting per tool and write the phase-2 task list
(best setting on every recording acq 1-17, plus a 10x-averaged concatenation of acq 1-16 for raw-input tools).
'Best' uses the hand ROIs (an ORACLE choice, generous to the off-the-shelf tools): most hand ROIs matched at IoU >= .3 by the tool's
own accepted components, then most matched by all components (before CaImAn's rejection), then most covered (>= 20%),
then fewest extra components, then fewer components.
VolPy: the same key over (blur, confidence, size range) on the joint 16-recording summary.
usage: select_best.py EXPDIR TASKFILE_OUT [TOOLS: comma list of cnmfe_raw,cnmfe_hp,cnmf_raw,volpy; default all]
(sweep_best.json is updated, not replaced, so tools can be selected as their sweeps finish)"""
import sys, os, json, glob
E, TF = sys.argv[1].rstrip('/') + '/', sys.argv[2]
D = '/scratch/vsp7230/Voltage_Denoising/data/run12/recon/'
TOOLS = sys.argv[3].split(',') if len(sys.argv) > 3 else ['cnmfe_raw', 'cnmfe_hp', 'cnmf_raw', 'volpy']
key = lambda s: (len(s['iou30']), len(s['covered']), s['K'] > 0, -s['extra'], -s['K'])
out = json.load(open(E + 'sweep_best.json')) if os.path.exists(E + 'sweep_best.json') else {}; lines = []
for tool in [t for t in ['cnmfe_raw', 'cnmfe_hp', 'cnmf_raw'] if t in TOOLS]:
    rows = []
    for f in sorted(glob.glob(E + f'sweep/{tool}/*/fit.json')):
        d = json.load(open(f)); sc = d['scores'].get('accepted') or d['scores']['all']
        rows.append(dict(name=os.path.basename(os.path.dirname(f)), gSig=d['params']['gSig'][0], p1=d['params'].get('min_corr', d['params'].get('K')),
                         p2=d['params'].get('min_pnr', '-'), K_all=d['K'], accepted=sc['K'], covered=sc['covered'], iou30=sc['iou30'],
                         spiking_iou30=sc['spiking_iou30'], extra=sc['extra'], all_iou30=d['scores']['all']['iou30'], seconds=d['seconds']))
    if not rows: continue
    best = max(rows, key=lambda r: (len(r['iou30']), len(r['all_iou30']), len(r['covered']), r['accepted'] > 0, -r['extra'], -r['accepted']))   # ties: cells in ALL components; empty sets last
    out[tool] = dict(n_settings=len(rows), best=best, rows=rows)
    method, inp = tool.split('_')
    p1, p2 = best['p1'], best['p2']
    for a in range(1, 18):
        lines.append(f"p2/{tool}/acq{a:05d} {method} {inp} {D}recon_{a:05d}_adaptive_yfloor.tif 1 {best['gSig']} {p1} {p2}")
    if inp == 'raw':
        movs = ','.join(f'{D}recon_{a:05d}_adaptive_yfloor.tif' for a in range(1, 17))
        lines.append(f"p2/{tool}/concat_tavg10 {method} {inp} {movs} 10 {best['gSig']} {p1} {p2}")
    print(tool, 'settings', len(rows), 'best', {k: best[k] for k in ['name', 'K_all', 'accepted', 'iou30', 'covered', 'extra']}, flush=True)
vrows = []
for f in sorted(glob.glob(E + 'volpy/train_joint_blur*/volpy.json')):
    d = json.load(open(f))
    for s in d['sweep']: vrows.append(dict(blur=d['blur'], **s))
if vrows and 'volpy' in TOOLS:
    vb = max(vrows, key=key); out['volpy'] = dict(best=vb, demo=[r for r in vrows if r['conf'] == 0.7 and r['size'] == '5-22'], n_settings=len(vrows))
    print('volpy best', vb, flush=True)
json.dump(out, open(E + 'sweep_best.json', 'w'), indent=1)
open(TF, 'w').write('\n'.join(lines) + '\n')
print('phase-2 tasks', len(lines), flush=True)

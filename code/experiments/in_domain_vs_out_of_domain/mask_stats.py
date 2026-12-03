"""2026-11-20 Conclusive mask test. Run12 held-out acq 17, frozen 33 raw events. All runs: same no-mask starting point (A2), then stage B (cell terms)
on a chosen set of hand masks, stop epoch 2, sampler 4x extra. Test cells 5,7,8,15 (the cells with >=2 raw spikes, except 6). Folds: test pair never masked:
f1 {7,8}, f2 {5,15}, f3 {7,15}, f4 {5,8}. Conditions for a test cell: none (no masks at all) / k2,k4,k8 random OTHER cells / all 17 others / own (all 19).
Unit = (run, test cell); metrics averaged over that cell's spikes. CI: bootstrap over runs within each cell (stratified), averaged over cells.
Tests: stratified permutation (shuffle condition labels among runs within each cell), two-sided, 20000 perms."""
import json, glob, os, pickle, numpy as np, tifffile
R = '/scratch/vsp7230/Voltage_Denoising/'; E = R + ''; RUNS = E + 'archive/experiments/3_ablations/2026-11-01_tiny_pipeline_ablations/outputs/runs/'; O = E + 'experiments/new_runs/mask_stats/'
REF = R + 'data/run12/recon/recon_00017_adaptive_yfloor.tif'
hand = tifffile.imread(R + 'data/run12/masks/hand_masks.tif') > 0; ev = json.load(open(E + 'data/reference_events/oneruler_00017.json'))['events_per_roi']
CELLS = [5, 7, 8, 15]; FOLD = {'1': (7, 8), '2': (5, 15), '3': (7, 15), '4': (5, 8)}
IDX = [np.flatnonzero(hand[c].ravel()) for c in CELLS]
def traces(p):
    m = tifffile.memmap(p, mode='r'); T = m.shape[0]; out = np.zeros((len(CELLS), T), np.float32)
    for t0 in range(0, T, 400):
        a = np.asarray(m[t0:t0 + 400], np.float32).reshape(min(400, T - t0), -1)
        for i, ix in enumerate(IDX): out[i, t0:t0 + 400] = a[:, ix].mean(1)
    return out
def win(t, e): return t[e - 6:e + 7] - t[e - 30:e - 4].mean()
cache = O + 'traces_cache.pkl'; C = pickle.load(open(cache, 'rb')) if os.path.exists(cache) else {}
if 'raw' not in C: C['raw'] = traces(REF)
runs = sorted(d.split('/')[-1] for d in glob.glob(RUNS + 'gen*_*') if glob.glob(d + '/denoised_00017_ep2.tif') and os.path.exists(d + '/oneruler.json'))
for r in runs:
    if r not in C: C[r] = traces(RUNS + r + '/denoised_00017_ep2.tif'); print('traces', r, flush=True)
pickle.dump(C, open(cache, 'wb'))
raw = C['raw']
def metrics(d):
    res = {}
    for i, c in enumerate(CELLS):
        es = [e for e in ev[c] if 31 <= e < raw.shape[1] - 7]; ok, h, W, Wr = [], [], [], []
        for e in es:
            a, b = win(d[i], e), win(raw[i], e); W.append(a); Wr.append(b); pr = 3 + int(np.argmax(b[3:10])); ok.append(3 + int(np.argmax(a[3:10])) == pr); h.append(a[pr] / b[pr])
        res[c] = dict(peak_ok=float(np.mean(ok)), shape_r=float(np.corrcoef(np.concatenate(W), np.concatenate(Wr))[0, 1]), height=float(np.median(h)))
    return res
def cond(run, c):
    if run.startswith(('gen_k0_', 'gen2_k0_')): return 'none'
    if run.startswith(('gen_k19_', 'gen2_k19_')): return 'own'
    f = run.split('_')[1][1:]; k = run.split('_')[2]
    return k if c in FOLD[f] else None          # non-test cells of fold runs are masked -> not used
U = []   # units
for r in runs:
    rr = [x for x in json.load(open(RUNS + r + '/oneruler.json'))['rows'] if x['name'] != 'raw'][0]; M = metrics(C[r])
    for c in CELLS:
        k = cond(r, c)
        if k: U.append(dict(run=r, cell=c, cond=k, bg=rr['bg_sigma'], **M[c]))
json.dump(U, open(O + 'units.json', 'w'), indent=0)
ORDER = ['none', 'k2', 'k4', 'k8', 'kall', 'own']; LAB = {'none': 'no masks', 'k2': '2 other\ncells', 'k4': '4 other\ncells', 'k8': '8 other\ncells', 'kall': 'all 17\nother cells', 'own': 'own mask\n(all 19)'}
rng = np.random.default_rng(20261120)
def by_cell(key, k): return {c: np.array([u[key] for u in U if u['cond'] == k and u['cell'] == c]) for c in CELLS}
def stat(key, k):
    d = {c: v for c, v in by_cell(key, k).items() if len(v)}
    mu = np.mean([v.mean() for v in d.values()]); bs = [np.mean([rng.choice(v, len(v)).mean() for v in d.values()]) for _ in range(5000)]
    return dict(mean=round(float(mu), 3), lo=round(float(np.percentile(bs, 2.5)), 3), hi=round(float(np.percentile(bs, 97.5)), 3), n_runs=len({u['run'] for u in U if u['cond'] == k}),
                n_units=int(sum(len(v) for v in d.values())), per_cell={str(c): round(float(v.mean()), 3) for c, v in d.items()})
def perm(key, a, b, n=20000):
    A, B = by_cell(key, a), by_cell(key, b); cs = [c for c in CELLS if len(A[c]) and len(B[c])]
    obs = np.mean([B[c].mean() - A[c].mean() for c in cs]); cnt = 0
    for _ in range(n):
        s = []
        for c in cs:
            z = rng.permutation(np.r_[A[c], B[c]]); s.append(z[len(A[c]):].mean() - z[:len(A[c])].mean())
        cnt += abs(np.mean(s)) >= abs(obs) - 1e-12
    return dict(diff=round(float(obs), 3), p=round((cnt + 1) / (n + 1), 5), cells_same_sign=f"{sum(np.sign(B[c].mean() - A[c].mean()) == np.sign(obs) for c in cs)}/{len(cs)}")
KEYS = [('peak_ok', 'spike peak in the right frame'), ('shape_r', 'spike shape vs raw (r)'), ('height', 'spike height kept'), ('bg', 'background σ (whole frame)')]
S = {key: {k: stat(key, k) for k in ORDER if any(u['cond'] == k for u in U)} for key, _ in KEYS}
P = {key: {f'{a}->{b}': perm(key, a, b) for a, b in (('none', 'k8'), ('none', 'kall'), ('k8', 'kall'), ('kall', 'own'), ('none', 'own'))} for key, _ in KEYS}
json.dump(dict(stats=S, tests=P, runs=runs), open(O + 'mask_stats.json', 'w'), indent=1)
print(json.dumps(S, indent=0)[:3000]); print(json.dumps(P, indent=1))
# ---------- figure ----------
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
plt.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['Helvetica', 'Arial', 'Liberation Sans', 'DejaVu Sans'], 'font.size': 11,
                     'axes.spines.top': False, 'axes.spines.right': False, 'savefig.facecolor': 'white', 'svg.fonttype': 'none'})
COL = {'none': '#9a9a9a', 'k2': '#a6dba0', 'k4': '#5aae61', 'k8': '#1b7837', 'kall': '#00441b', 'own': '#762a83'}
fig, axs = plt.subplots(1, 4, figsize=(19, 5.2)); ks = [k for k in ORDER if k in S['peak_ok']]; x = {k: i for i, k in enumerate(ks)}
for ax, (key, ttl) in zip(axs, KEYS):
    for k in ks:
        v = [u[key] for u in U if u['cond'] == k]; ax.scatter(x[k] + rng.uniform(-0.18, 0.18, len(v)), v, s=12, color=COL[k], alpha=0.35, lw=0)
        s = S[key][k]; ax.errorbar(x[k], s['mean'], yerr=[[s['mean'] - s['lo']], [s['hi'] - s['mean']]], fmt='o', color='k', ms=7, capsize=5, lw=2, zorder=5)
    ax.set_xticks(range(len(ks))); ax.set_xticklabels([LAB[k] for k in ks], fontsize=9.5); ax.set_title(ttl, loc='left', fontsize=12)
    top = max(u[key] for u in U); span = top - min(u[key] for u in U); yb = top + 0.06 * span
    for a, b in (('none', 'kall'), ('kall', 'own')):
        if a in x and b in x:
            t = P[key][f'{a}->{b}']; ax.plot([x[a], x[a], x[b], x[b]], [yb - 0.02 * span, yb, yb, yb - 0.02 * span], 'k-', lw=0.8)
            ax.text((x[a] + x[b]) / 2, yb + 0.01 * span, f"p={t['p']:.3g}" if t['p'] >= 1e-4 else 'p<1e-4', ha='center', fontsize=9); yb += 0.12 * span
    if key == 'bg': ax.set_yscale('log')
axs[0].set_ylabel('per test cell × run (dots); mean ± 95% CI')
nr = {k: S['peak_ok'][k]['n_runs'] for k in ks}
fig.text(0.01, -0.06, 'Test cells ROI 5, 7, 8, 15 are NEVER masked in the "other cells" conditions (4 folds, each cell held out in 2 folds). Runs per condition: '
         + ', '.join(f"{LAB[k].replace(chr(10), ' ')} {nr[k]}" for k in ks) + '. CI: bootstrap over runs within each cell; p: permutation test within cell.', fontsize=9.5)
fig.tight_layout(); fig.savefig(O + 'mask_stats.png', dpi=170, bbox_inches='tight'); fig.savefig(O + 'mask_stats.svg', bbox_inches='tight'); print('STATS_DONE')

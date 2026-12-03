"""2026-11-16 timing fidelity at spikes (prof: peaks and troughs). Per run and hand ROI with raw spikes in acq 17: event-locked ROI-mean
trace e-6..e+6 minus mean(e-30..e-5). peak_ok = share of spikes whose denoised peak (within e-3..e+3) is at the same frame as raw's;
shape_r = correlation of denoised vs raw event-locked traces (all spikes concatenated); height = denoised/raw at the raw peak frame."""
import sys, json, glob, numpy as np, tifffile
R = '/scratch/vsp7230/Voltage_Denoising/'; E = R + ''; RUNS = E + 'archive/experiments/3_ablations/2026-11-01_tiny_pipeline_ablations/outputs/runs/'
REF = R + 'data/run12/recon/recon_00017_adaptive_yfloor.tif'
hand = tifffile.imread(R + 'data/run12/masks/hand_masks.tif') > 0; ev = json.load(open(E + 'data/reference_events/oneruler_00017.json'))['events_per_roi']
cells = [r for r, e in enumerate(ev) if len(e) >= 2]
def tr(p):
    m = tifffile.memmap(p, mode='r'); return np.stack([np.asarray(m[:, hand[r]], np.float32).mean(1) for r in cells])
def win(t, e): return t[e - 6:e + 7] - t[e - 30:e - 4].mean()
raw = tr(REF); out = {}
runs = [RUNS + n for n in ('nmf_cofire_rep4', 'nmf_cofire_past', 'nmf_iter1_cofire', 'nmf_iter1_merged', 'hand_past_rep4_s1', 'hand_past_rep4_s2', 'hand_past_rep4_s3', 'hand_rep4_s3', 'causal_dend_merged_rep4', 'nmf_past_s2', 'nmf_past_s3', 'nmf_s2', 'nmf_s3', 'hand_long9')]
for rd in runs:
    f = sorted(glob.glob(rd + '/denoised_00017_ep*.tif'))
    if not f: continue
    d = tr(f[0]); res = {}
    for i, r in enumerate(cells):
        es = [e for e in ev[r] if 31 <= e < raw.shape[1] - 7]; ok = []; W, Wr = [], []; h = []
        for e in es:
            a, b = win(d[i], e), win(raw[i], e); W.append(a); Wr.append(b)
            pr = 3 + int(np.argmax(b[3:10])); pd = 3 + int(np.argmax(a[3:10])); ok.append(pd == pr); h.append(a[pr] / b[pr])
        res[str(r)] = dict(n=len(es), peak_ok=round(float(np.mean(ok)), 3), shape_r=round(float(np.corrcoef(np.concatenate(W), np.concatenate(Wr))[0, 1]), 3),
                           height=round(float(np.median(h)), 3))
    out[rd.split('/')[-1]] = res; print(rd.split('/')[-1], json.dumps({k: (v['peak_ok'], v['shape_r']) for k, v in res.items()}), flush=True)
json.dump(out, open(E + 'experiments/new_runs/footprints_cofire/timing_final.json', 'w'), indent=1); print('TIMING_DONE')

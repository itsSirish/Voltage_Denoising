"""2026-11-13: footprint 3 holds two hand cells (ROI 15, 9 spikes in acq 17, and ROI 14, 0 spikes). At ROI 15's spikes, how much does
ROI 14 brighten (event-locked change inside ROI 14 / inside ROI 15), raw vs each denoiser? Same for ROI 7 -> ROI 6 (footprint 0 touches ROI 6)."""
import sys, json, numpy as np, tifffile
R = '/scratch/vsp7230/Voltage_Denoising/'; E = R + ''
ev = json.load(open(E + 'data/reference_events/oneruler_00017.json'))['events_per_roi']
REF = R + 'data/run12/recon/recon_00017_adaptive_yfloor.tif'
hand = tifffile.imread(R + 'data/run12/masks/hand_masks.tif') > 0; RT = tifffile.memmap(REF, mode='r').shape[0]; out = {}
for arg in ['raw=' + REF] + sys.argv[1:]:
    name, path = arg.split('=', 1); m = tifffile.memmap(path, mode='r'); off = (RT - m.shape[0]) // 2; res = {}
    for src, dst in ((15, 14), (7, 6)):
        es = [t for t in ev[src] if t - 30 >= off and t < off + m.shape[0]]
        mp = np.mean([np.asarray(m[t - off], np.float32) - np.asarray(m[t - 30 - off:t - 4 - off], np.float32).mean(0) for t in es], 0)
        res[f'{src}->{dst}'] = round(float(mp[hand[dst]].mean() / mp[hand[src]].mean()), 3)
    out[name] = res; print(name, res, flush=True)
json.dump(out, open(E + 'experiments/new_runs/footprints_cofire/leak_final.json', 'w'), indent=1)

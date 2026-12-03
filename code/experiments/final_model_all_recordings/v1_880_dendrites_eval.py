"""880 Hz (V1 acq 00003) checks beyond the one-ruler, same definitions as the Run12 ones (2026-11-02):
  texture      per hand ROI: robust SD over the ROI's pixels of (frame - 25-frame running mean), each frame's ROI mean removed, on quiet
               frames (> 10 frames from any one-ruler event) in frames 2000-6000 (= visual/perroi_speckle.py)
  trace_sigma  per hand ROI: MAD sigma of the 51-frame high-passed ROI-mean trace, frames > 15 from that ROI's events (= perroi_noise.py)
  dendrites    per footprint source: soma = its blob NMF footprint, dendrite = dendrite-capable support > 8 px from the soma; events =
               raw soma-trace peaks (51-frame HP, > 3.5 sigma, >= 4 frames apart); response = frame t minus median of t-30..t-6;
               retention = pooled response sum / raw; noise = robust SD of the response at 600 quiet frames (= ablate_20261101/dend_eval.py)
Hand ROIs are used only here, for evaluation.
usage: eval880.py OUT.json EVENTS_ONERULER.json DEND_DIR name=movie.tif ...   (raw added automatically)"""
import sys, json, numpy as np, tifffile
from scipy.ndimage import uniform_filter1d, median_filter, distance_transform_edt
from scipy.signal import find_peaks
R = "/scratch/vsp7230/Voltage_Denoising/"
RAW = R + "data/v1_rates/recon/recon_00003_adaptive.tif"
hand = tifffile.imread(R + "data/v1_rates/masks/hand_masks_880Hz_00003.tif") > 0
ev = json.load(open(sys.argv[2]))["events_per_roi"]; DD = sys.argv[3].rstrip("/") + "/"
info = json.load(open(DD + "footprints.json"))["info"]
old = tifffile.imread(R + "experiments/new_runs/footprints_nmf/v1_880_K30_s2.5/footprints_roistack.tif") > 0
new = tifffile.imread(DD + "footprints_roistack.tif") > 0
soma = [old[i["src"]] for i in info]; dend = [new[j] & (distance_transform_edt(~soma[j]) > 8) for j in range(len(info))]
movies = [("raw", RAW)] + [tuple(a.split("=", 1)) for a in sys.argv[4:]]
mad = lambda a: 1.4826 * np.median(np.abs(a - np.median(a)))
n = tifffile.memmap(RAW, mode="r").shape[0]; nR = len(hand)

bad = set(t + d for e in ev for t in e for d in range(-10, 11))
keep = np.array([t - 2000 for t in range(2000, 6000) if t not in bad])
Wh = np.stack([m.ravel() / m.sum() for m in hand]).astype(np.float32)
Ws = np.stack([s.ravel() / s.sum() for s in soma]).astype(np.float32)
Wd = np.stack([d.ravel() / max(1, d.sum()) for d in dend]).astype(np.float32)


def traces(path, Wm):
    mv = tifffile.memmap(path, mode="r"); out = np.empty((len(Wm), n), np.float32)
    for a in range(0, n, 2000):
        b = min(n, a + 2000); out[:, a:b] = (np.asarray(mv[a:b], np.float32).reshape(b - a, -1) @ Wm.T).T
    return out


rs = traces(RAW, Ws); band = rs - median_filter(rs, size=(1, 51), mode="nearest")
sev = [[int(t) for t in find_peaks(band[j], height=3.5 * mad(band[j]), distance=4)[0] if 30 <= t < n] for j in range(len(info))]
busy = np.zeros(n, bool)
for e in sev:
    for t in e: busy[max(0, t - 15):t + 16] = True
quiet = np.sort(np.random.default_rng(0).choice(np.flatnonzero(~busy & (np.arange(n) >= 30)), 600, replace=False))


def resp(tr, frames):
    return np.array([tr[t] - np.median(tr[t - 30:t - 5]) for t in frames])


res = {"soma_events": [len(e) for e in sev], "dend_px": [int(d.sum()) for d in dend], "movies": {}}
for name, path in movies:
    x = np.asarray(tifffile.memmap(path, mode="r")[2000:6000], np.float32)
    d = (x - uniform_filter1d(x, 25, axis=0, mode="nearest"))[keep]; del x
    tex = []
    for m in hand:
        q = d[:, m]; q = q - q.mean(1, keepdims=True); tex.append(float(1.4826 * np.median(np.abs(q))))
    del d
    th = traces(path, Wh); hp = th - median_filter(th, size=(1, 51), mode="nearest"); tsig = []
    for r in range(nR):
        b = np.zeros(n, bool)
        for t in ev[r]: b[max(0, t - 15):t + 16] = True
        b[:30] = b[-30:] = True; tsig.append(float(mad(hp[r][~b])))
    ts, td = traces(path, Ws), traces(path, Wd); per = []
    for j in range(len(info)):
        if not sev[j] or dend[j].sum() < 10: per.append(None); continue
        per.append(dict(soma_resp=float(resp(ts[j], sev[j]).sum()), dend_resp=float(resp(td[j], sev[j]).sum()),
                        soma_noise=float(mad(resp(ts[j], quiet))), dend_noise=float(mad(resp(td[j], quiet)))))
    res["movies"][name] = dict(texture=tex, trace_sigma=tsig, dend=per)
    print(name, "texture median", round(float(np.median(tex)), 1), "max", round(max(tex), 1), "ROI", int(np.argmax(tex)), flush=True)
rawp = res["movies"]["raw"]["dend"]
ok = [j for j, p in enumerate(rawp) if p and p["dend_resp"] > 0]
for name, m in res["movies"].items():
    p = m["dend"]
    m["dend_retention"] = float(sum(p[j]["dend_resp"] for j in ok) / sum(rawp[j]["dend_resp"] for j in ok)) if ok else None
    m["soma_retention"] = float(sum(p[j]["soma_resp"] for j in ok) / sum(rawp[j]["soma_resp"] for j in ok)) if ok else None
    m["dend_noise_median"] = float(np.median([p[j]["dend_noise"] for j in ok])) if ok else None
    print(f"{name:20s} dend_ret {m['dend_retention']} soma_ret {m['soma_retention']} dend_noise {m['dend_noise_median']}", flush=True)
res["dend_sources_used"] = ok
json.dump(res, open(sys.argv[1], "w"), indent=1)

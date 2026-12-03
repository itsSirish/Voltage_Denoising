"""How fast can the denoiser run while the microscope records? (2026-11-01)

Times the model only (no reconstruction, no TIFF I/O) at the Run12 geometry (img 192x480, T=9 window,
spatial_blind branch, laine 48, bs 5) for the shipped size (dim 768 / depth 12, 121M) and the smaller
transformers, at several patch sizes. Random weights: speed does not depend on them.

Reports per config: ms per call and frames/s at batch 1..32, fp32 and fp16 autocast; a streaming loop
(one real acq-17 frame arrives -> GPU ring buffer -> model -> result back to host) at batch 1; and the
fwd+bwd training-step time at batch 8 (to budget the patch-size runs). Output JSON is turned into
latency/throughput statements by the caller: a symmetric window must also WAIT for k=4 future frames
(4/fs), a causal one does not.
usage: bench_realtime.py OUT.json
"""
import json, sys, time, os
import numpy as np, torch, tifffile
sys.path.insert(0, "/scratch/vsp7230/Voltage_Denoising/code/dencell")
from model_v3 import SUPPORTFormerV3

OUT = sys.argv[1]
dev = "cuda"
IMG = (192, 480); T = 9
CFGS = [  # name, dim, depth, heads, patch
    ("big_p16", 768, 12, 12, 16), ("small_p16", 192, 4, 4, 16),
    ("tiny_p16", 96, 2, 4, 16), ("tiny_p8", 96, 2, 4, 8), ("tiny_p4", 96, 2, 4, 4)]
BATCHES = [1, 2, 4, 8, 16, 32]
# VD_BENCH_STAGE: all | sweep (per-config batch sweep + train step) | rest (branch split, torch.compile, streaming, CPU)
STAGE = os.environ.get("VD_BENCH_STAGE", "all")
res = {"gpu": torch.cuda.get_device_name(0), "torch": torch.__version__, "img": IMG, "T": T,
       "host": os.uname().nodename, "stage": STAGE, "configs": {}}
print(res["gpu"], torch.__version__, flush=True)


def build(dim, depth, heads, patch):
    return SUPPORTFormerV3(in_channels=T, img_size=IMG, patch=patch, dim=dim, depth=depth, heads=heads,
                           backbone="factorized", center_mode="spatial_blind", laine_ch=48, bs_radius=5)


def timeit(fn, n_min=10, t_min=2.0):
    for _ in range(3):
        fn()
    torch.cuda.synchronize(); ts = []; t_end = time.time() + t_min
    while len(ts) < n_min or time.time() < t_end:
        t0 = time.perf_counter(); fn(); torch.cuda.synchronize(); ts.append(time.perf_counter() - t0)
        if len(ts) >= 200:
            break
    return float(np.median(ts))


for name, dim, depth, heads, patch in (CFGS if STAGE in ("all", "sweep") else []):
    m = build(dim, depth, heads, patch).to(dev).eval()
    r = {"params_M": sum(p.numel() for p in m.parameters()) / 1e6, "dim": dim, "depth": depth, "patch": patch,
         "infer": {}, "train_step_b8_s": None}
    print(f"== {name} params {r['params_M']:.2f}M", flush=True)
    for prec in ("fp32", "fp16"):
        for b in BATCHES:
            if b * m.n_sp > 65535:   # temporal attention runs B*n_sp sequences: CUDA grid limit (patch 4 at b16 crashed)
                r["infer"][f"{prec}_b{b}"] = "grid_limit"; break
            x = torch.randn(b, T, *IMG, device=dev)
            try:
                with torch.no_grad(), torch.autocast("cuda", dtype=torch.float16, enabled=prec == "fp16"):
                    s = timeit(lambda: m(x))
                r["infer"][f"{prec}_b{b}"] = {"s_per_call": s, "fps": b / s}
                print(f"  {prec} b{b}: {1e3 * s:.2f} ms/call  {b / s:.0f} frames/s", flush=True)
            except torch.cuda.OutOfMemoryError:
                r["infer"][f"{prec}_b{b}"] = "OOM"; print(f"  {prec} b{b}: OOM", flush=True)
                torch.cuda.empty_cache(); break
            del x; torch.cuda.empty_cache()
    # training step (fwd+bwd+adam), batch 8, amp -- what the training jobs do
    mt = build(dim, depth, heads, patch).to(dev).train()
    optim = torch.optim.AdamW(mt.parameters(), 1e-4); scaler = torch.cuda.amp.GradScaler()
    x = torch.randn(8, T, *IMG, device=dev)
    def step():
        optim.zero_grad(set_to_none=True)
        with torch.autocast("cuda", dtype=torch.float16):
            loss = (mt(x) - x[:, T // 2:T // 2 + 1]).abs().mean()
        scaler.scale(loss).backward(); scaler.step(optim); scaler.update()
    try:
        r["train_step_b8_s"] = timeit(step, n_min=5, t_min=3.0)
        print(f"  train step b8 amp: {r['train_step_b8_s']:.3f} s", flush=True)
    except (torch.cuda.OutOfMemoryError, RuntimeError) as e:
        r["train_step_b8_s"] = type(e).__name__; print("  train step:", type(e).__name__, flush=True)
    r["peak_mem_GB"] = torch.cuda.max_memory_allocated() / 1e9
    del mt, optim, x; torch.cuda.empty_cache(); torch.cuda.reset_peak_memory_stats()
    res["configs"][name] = r
    del m; torch.cuda.empty_cache()
    json.dump(res, open(OUT, "w"), indent=1)

# ---- where the time goes (fp16): temporal transformer vs same-frame blind-spot CNN; and torch.compile ----
res["branches"] = {}; res["compiled"] = {}
for name, dim, depth, heads, patch in ([CFGS[0], CFGS[2], CFGS[3]] if STAGE != "sweep" else []):
    m = build(dim, depth, heads, patch).to(dev).eval()
    for b in (1, 16):
        x = torch.randn(b, T, *IMG, device=dev); ctx = torch.cat([x[:, :T // 2], x[:, T // 2 + 1:]], 1); c = x[:, T // 2:T // 2 + 1]
        with torch.no_grad(), torch.autocast("cuda", dtype=torch.float16):
            st = timeit(lambda: m.forward_temporal(ctx)); ss = timeit(lambda: m.spatial_bs(c)); sa = timeit(lambda: m(x))
        res["branches"][f"{name}_b{b}"] = {"temporal_ms": 1e3 * st, "spatial_cnn_ms": 1e3 * ss, "full_ms": 1e3 * sa}
        print("branches", name, b, res["branches"][f"{name}_b{b}"], flush=True)
    for mode in ("default", "reduce-overhead"):
        try:
            mc = torch.compile(m, mode=None if mode == "default" else mode, dynamic=False)
            for b in (1, 16):
                x = torch.randn(b, T, *IMG, device=dev)
                with torch.no_grad(), torch.autocast("cuda", dtype=torch.float16):
                    t0 = time.time(); mc(x); torch.cuda.synchronize(); tc = time.time() - t0
                    s = timeit(lambda: mc(x).clone())
                res["compiled"][f"{name}_{mode}_b{b}"] = {"ms_per_call": 1e3 * s, "fps": b / s, "compile_s": tc}
                print("compiled", name, mode, b, res["compiled"][f"{name}_{mode}_b{b}"], flush=True)
        except Exception as e:
            res["compiled"][f"{name}_{mode}"] = f"{type(e).__name__}: {str(e)[:200]}"; print("compile failed", name, mode, e, flush=True)
        torch._dynamo.reset()
    del m; torch.cuda.empty_cache()
    json.dump(res, open(OUT, "w"), indent=1)

# ---- streaming loop on real frames: frame arrives -> GPU ring buffer -> denoise frame t -> back to host ----
D = "/scratch/vsp7230/Voltage_Denoising/data/run12/recon/recon_00017_adaptive_yfloor.tif"
mv = tifffile.imread(D, key=range(1200)).astype(np.float32)
H0, W0 = mv.shape[1:]; top, left = (IMG[0] - H0) // 2, (IMG[1] - W0) // 2
mv = (mv - mv.mean()) / mv.std()
host = torch.zeros(len(mv), *IMG).pin_memory(); host[:, top:top + H0, left:left + W0] = torch.from_numpy(mv)
res["streaming"] = {}
for name, dim, depth, heads, patch in (CFGS[:4] if STAGE != "sweep" else []):
    m = build(dim, depth, heads, patch).to(dev).eval()
    for prec in ("fp32", "fp16"):
        for causal in (False, True):
            ring = torch.zeros(T, *IMG, device=dev); lat = []
            # causal: slots = 8 past frames + current; symmetric: frame t is denoised once t+4 has arrived
            with torch.no_grad(), torch.autocast("cuda", dtype=torch.float16, enabled=prec == "fp16"):
                torch.cuda.synchronize(); t_all = time.perf_counter()
                for i in range(len(host)):
                    t0 = time.perf_counter()
                    ring = torch.roll(ring, -1, 0); ring[-1].copy_(host[i], non_blocking=True)
                    if i < T - 1:
                        continue
                    if causal:   # slot order of dataset.window_frames(causal=True): 4 oldest, current, 4 newest past
                        win = torch.cat([ring[:4], ring[8:9], ring[4:8]], 0)[None]
                    else:        # centre = ring[4] (frame i-4), future frames ring[5:9]
                        win = ring[None]
                    y = m(win).float().cpu()
                    lat.append(time.perf_counter() - t0)
                torch.cuda.synchronize(); wall = time.perf_counter() - t_all
            lat = np.array(lat[20:])
            key = f"{name}_{prec}_{'causal' if causal else 'symmetric'}"
            res["streaming"][key] = {"fps": float(len(host) / wall), "lat_ms_median": float(1e3 * np.median(lat)),
                                     "lat_ms_p99": float(1e3 * np.percentile(lat, 99))}
            print("stream", key, res["streaming"][key], flush=True)
    del m; torch.cuda.empty_cache()
    json.dump(res, open(OUT, "w"), indent=1)

# ---- CPU: tiny model, batch 1 (no GPU on the rig?) ----
torch.set_num_threads(int(os.environ.get("SLURM_CPUS_PER_TASK", "8")))
res["cpu"] = {"threads": torch.get_num_threads()}
for name, dim, depth, heads, patch in ([CFGS[2], CFGS[1]] if STAGE != "sweep" else []):
    m = build(dim, depth, heads, patch).eval(); x = torch.randn(1, T, *IMG)
    with torch.no_grad():
        for _ in range(2):
            m(x)
        ts = []
        for _ in range(8):
            t0 = time.perf_counter(); m(x); ts.append(time.perf_counter() - t0)
    res["cpu"][name] = {"s_per_frame": float(np.median(ts)), "fps": float(1 / np.median(ts))}
    print("cpu", name, res["cpu"][name], flush=True)
json.dump(res, open(OUT, "w"), indent=1)
print("DONE")

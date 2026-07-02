"""make_bundles.py — CLUSTER tool: bake a portable bundle (.npz) for the desktop
kriging_app. Uses the raw-capable krig_backend (this dir) to build the mean sample
cloud + a short splatted preview window, then writes a small self-contained .npz
into kriging_app/data/ (no raw tif / lab repo needed to use it afterwards).

USAGE:
    python make_bundles.py --run run2-1 --acq 00050 --navg 200 --win 96
    python make_bundles.py --run fov1run5 --acq 00001 --navg 120 --win 96
"""
import argparse, os
import numpy as np
from krig_backend import Cloud   # raw-capable (this dir, imports lab geometry)
from recon_kernels import read_window, positions   # same primitives the cloud is built from


def anchor_v(C, kframes=12):
    """(K,N) per-frame VERTICAL sample positions for `kframes` anchor frames spread
    across the navg window. u is fixed by the scan model (frame-invariant) so only v is
    baked; the portable GUI pairs each row with the cloud's shared u (= pts[:,1]) and
    kriges+averages them for the smooth per-frame render. Matches geometry.build_cloud."""
    series = read_window(C.raw, 0, C.navg)
    if C.dl > 0:
        series = series[:, :, C.dl:, :]
    nfr = series.shape[0]
    anchors = np.linspace(0, nfr - 1, int(kframes)).astype(int)
    V = [positions(series[f], C.sm, C.eod_amp_px, C.eod_phase)[0].ravel().astype(np.float32)
         for f in anchors]
    return np.stack(V)

DRIVE = "/scratch/vsp7230/Voltage_Denoising/DRIVE"
ROOT = "/scratch/vsp7230/Voltage_Denoising"
RUNS = {
    "run2-1": (f"{DRIVE}/3-30-26-force1s-vis-stim/run2-1", "FOV2 vis"),
    "run3-1": (f"{DRIVE}/3-30-26-force1s-vis-stim/run3-1", "FOV3 vis"),
    "run4-1": (f"{DRIVE}/3-30-26-force1s-vis-stim/run4-1", "FOV4 vis"),
    "fov1run5": (f"{DRIVE}/fov1/fov1run5", "FOV1 olfactory"),
    "fov1run6": (f"{DRIVE}/fov1/fov1run6", "FOV1 olfactory"),
    "old-FOV3": (f"{ROOT}/data", "OLD FOV3 8X (held-out ref)"),
}
OUT_DIR = "/scratch/vsp7230/Voltage_Denoising/kriging_app/data"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="run2-1", choices=list(RUNS))
    ap.add_argument("--acq", default="00050")
    ap.add_argument("--navg", type=int, default=1000,
                    help="frames averaged into the sample values; ~1000 matches the "
                         "full-stack mean projection, ~200 is visibly grainy")
    ap.add_argument("--win", type=int, default=96, help="preview window length (frames)")
    ap.add_argument("--win_start", type=int, default=0)
    ap.add_argument("--win_ds", type=int, default=2, help="spatial downsample of window")
    ap.add_argument("--kframes", type=int, default=12,
                    help="anchor frames whose positions are baked for the smooth "
                         "per-frame render (K≈12 → band-free; K=1 is the grainy single cloud)")
    o = ap.parse_args()
    os.makedirs(OUT_DIR, exist_ok=True)

    run_dir, label = RUNS[o.run]
    pp = os.path.join(run_dir, "splat_params.json")
    print(f"building cloud {o.run} acq {o.acq} (navg={o.navg})...", flush=True)
    C = Cloud(run_dir, o.acq, pp, navg=o.navg, kmax=24)
    print(f"  cloud points: {len(C.pts)}", flush=True)

    print(f"baking {o.kframes} anchor-frame positions for the smooth per-frame render...", flush=True)
    v_anchors = anchor_v(C, o.kframes)                      # (K,N) float32
    print(f"  v_anchors: {v_anchors.shape}", flush=True)

    print(f"lab-style per-frame splat mean over navg={o.navg} frames...", flush=True)
    mean_im = C.splat_window(0, o.navg).mean(0).astype(np.float32)   # = lab _splatted mean

    print(f"splatting preview window [{o.win_start},{o.win_start+o.win})...", flush=True)
    win = C.splat_window(o.win_start, o.win)                 # (T,fy,fx) f32
    if o.win_ds > 1:                                          # block-mean downsample
        T, H, W = win.shape; f = o.win_ds
        H2, W2 = H // f, W // f
        win = win[:, :H2 * f, :W2 * f].reshape(T, H2, f, W2, f).mean((2, 4)).astype(np.float32)

    out = os.path.join(OUT_DIR, f"bundle_{o.run}_{o.acq}.npz")
    np.savez_compressed(
        out,
        pts=C.pts.astype(np.float32), vals=C.vals.astype(np.float32),
        n_y=C.n_y, n_x=C.n_x, up=C.up, fy=C.fy, fx=C.fx,
        sigma_px=np.float32(C.sigma_px), lo=np.float32(C.lo), hi=np.float32(C.hi),
        fr=np.float32(440.0), window=win, win_ds=np.int32(o.win_ds),
        mean_im=mean_im, v_anchors=v_anchors,
        label=f"{label} {o.run} acq {o.acq}")
    print(f"wrote {out}  ({os.path.getsize(out)/1e6:.1f} MB)  window {win.shape}", flush=True)


if __name__ == "__main__":
    main()

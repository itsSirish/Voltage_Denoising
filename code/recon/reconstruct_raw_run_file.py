#!/usr/bin/env python
"""Reconstruct one raw-runs TIFF with one registered interpolation method."""

import argparse
import os
import sys

import numpy as np
import tifffile

ROOT = "/scratch/vsp7230/Voltage_Denoising"
REPO = os.path.join(ROOT, "code/recon")
sys.path.insert(0, REPO)

from vrecon.methods import method_params
from vrecon.pipeline import recon_stack


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True)
    ap.add_argument("--params", required=True)
    ap.add_argument(
        "--method",
        required=True,
        choices=["adaptive_sharp", "adaptive", "adaptive_yfloor", "idw"],
    )
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--procs", type=int, default=30)
    ap.add_argument("--frames", type=int, default=0, help="0 reconstructs all frames")
    opt = ap.parse_args()

    os.makedirs(opt.out_dir, exist_ok=True)
    stem = os.path.splitext(os.path.basename(opt.raw))[0]
    out = os.path.join(opt.out_dir, f"{stem}_recon_{opt.method}.tif")
    tmp = os.path.join(opt.out_dir, f".{stem}_recon_{opt.method}.dat")

    if os.path.getsize(opt.raw) == 0:
        raise ValueError(f"empty input: {opt.raw}")
    if os.path.exists(out) and os.path.getsize(out) > 0:
        print(f"[raw-run-recon] output exists; leaving untouched: {out}", flush=True)
        return
    if os.path.exists(tmp):
        os.unlink(tmp)

    print(
        f"[raw-run-recon] raw={opt.raw} method={opt.method} "
        f"params={method_params(opt.method)} frames={opt.frames or 'all'} procs={opt.procs}",
        flush=True,
    )
    try:
        mov = recon_stack(
            opt.raw,
            opt.params,
            opt.method,
            tmp,
            frames=opt.frames,
            procs=opt.procs,
        )
        print(f"[raw-run-recon] reconstructed shape={mov.shape} dtype={mov.dtype}", flush=True)
        tifffile.imwrite(out, np.asarray(mov, dtype=np.float32), bigtiff=True)
        del mov
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)

    print(f"[raw-run-recon] wrote {out} bytes={os.path.getsize(out)}", flush=True)


if __name__ == "__main__":
    main()

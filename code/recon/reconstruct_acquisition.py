#!/usr/bin/env python
import argparse
import glob
import os
import tempfile

import numpy as np
import tifffile

from vrecon.pipeline import recon_stack


def find_raw(data_dir: str, acq: str) -> str:
    pat = os.path.join(data_dir, f"*EOD-off_{acq}.tif")
    hits = sorted(
        p for p in glob.glob(pat)
        if "_splatted" not in os.path.basename(p)
        and "_interpolated" not in os.path.basename(p)
    )
    if not hits:
        raise FileNotFoundError(f"no raw tif for acq={acq} under {data_dir}")
    if len(hits) > 1:
        print(f"[adaptive-acq] multiple raw matches for {acq}; using {hits[0]}", flush=True)
    return hits[0]


def sanitize_raw_if_needed(raw: str, out_dir: str) -> tuple[str, str | None]:
    with tifffile.TiffFile(raw) as tf:
        shapes = [tuple(page.shape) for page in tf.pages]
        good = [i for i, shape in enumerate(shapes) if shape == (32, 3606)]

    if len(good) == len(shapes):
        return raw, None
    if not good:
        raise ValueError(f"{raw} has no valid 32x3606 pages")

    tmp = tempfile.NamedTemporaryFile(
        suffix=f".{os.path.basename(raw)}.clean.tif",
        dir=out_dir,
        delete=False,
    )
    tmp.close()
    bad = len(shapes) - len(good)
    print(
        f"[adaptive-acq] sanitizing {raw}: keeping {len(good)} valid pages, "
        f"dropping {bad} malformed pages",
        flush=True,
    )
    with tifffile.TiffFile(raw) as tf, tifffile.TiffWriter(tmp.name, bigtiff=True) as tw:
        for i in good:
            tw.write(tf.pages[i].asarray())
    return tmp.name, tmp.name


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--acq", required=True)
    ap.add_argument("--method", default="adaptive", choices=["adaptive", "adaptive_sharp"])
    ap.add_argument("--root", default="/scratch/vsp7230/Voltage_Denoising")
    ap.add_argument("--data", default="/scratch/vsp7230/Voltage_Denoising/data")
    ap.add_argument("--params", default="/scratch/vsp7230/Voltage_Denoising/data/old_fov3/splat_params.json")
    ap.add_argument("--out_dir", default="/scratch/vsp7230/Voltage_Denoising/experiments/new_runs/recon")
    ap.add_argument("--procs", type=int, default=30)
    opt = ap.parse_args()

    os.makedirs(opt.out_dir, exist_ok=True)
    raw = find_raw(opt.data, opt.acq)
    out = os.path.join(opt.out_dir, f"recon_{opt.acq}_{opt.method}_f0-2200.tif")
    tmp = os.path.join(opt.out_dir, f".recon_{opt.acq}_{opt.method}.dat")

    if os.path.exists(out) and os.path.getsize(out) > 0:
        print(f"[adaptive-acq] output exists; leaving untouched: {out}", flush=True)
        return

    if os.path.exists(tmp):
        os.unlink(tmp)

    clean_raw = None
    try:
        raw_for_recon, clean_raw = sanitize_raw_if_needed(raw, opt.out_dir)
        print(
            f"[adaptive-acq] method={opt.method} acq={opt.acq} "
            f"raw={raw_for_recon} out={out} procs={opt.procs}",
            flush=True,
        )
        mov = recon_stack(raw_for_recon, opt.params, opt.method, tmp, frames=0, procs=opt.procs)
        print("[adaptive-acq] reconstructed", mov.shape, mov.dtype, flush=True)
        tifffile.imwrite(out, np.asarray(mov, dtype=np.float32), bigtiff=True)
        del mov
    finally:
        if clean_raw and os.path.exists(clean_raw):
            os.unlink(clean_raw)

    if os.path.exists(tmp):
        os.unlink(tmp)

    print("[adaptive-acq] wrote", out, os.path.getsize(out), flush=True)


if __name__ == "__main__":
    main()

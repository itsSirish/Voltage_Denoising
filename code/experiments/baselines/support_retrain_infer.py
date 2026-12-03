#!/usr/bin/env python3
"""support_retrain_20261113 inference: stock SUPPORT checkpoint -> denoised movie.

Same procedure as archive/experiments/5_baselines/2026-09-10_baseline_closure/outputs/closure_20260911/support_repair/infer.py and
archive/code/baselines_other/wrappers_and_rest/wrappers/infer_support_shoham.py (upstream DatasetSUPPORT_test_stitch, every frame is a temporal
centre once, whole-movie mean/std normalisation, output restored to input intensities, the first
and last (input_frames-1)/2 frames are dropped -> 4340 frames for a 4400-frame movie; frame i of
the output = input frame i+30). Model code = this experiment's source snapshot. Writes to a
temporary name and renames, so a partial file never looks finished.
"""
import argparse
import os
import sys
import time

import numpy as np
import tifffile
import torch

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "source")
sys.path.insert(0, SRC)
from model.SUPPORT import SUPPORT  # noqa: E402
from src.utils.dataset import DatasetSUPPORT_test_stitch  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data_file", required=True)
    ap.add_argument("--model_file", required=True)
    ap.add_argument("--output_file", required=True)
    ap.add_argument("--input_frames", type=int, default=61)
    ap.add_argument("--patch_size", type=int, nargs=2, default=[128, 128])
    ap.add_argument("--patch_interval", type=int, nargs=2, default=[64, 64])
    ap.add_argument("--batch_size", type=int, default=16)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--depth", type=int, default=5)
    ap.add_argument("--bs_size", type=int, nargs=2, required=True)
    ap.add_argument("--mid_channels", type=int, nargs="+", default=[64, 128, 256, 512, 1024])
    ap.add_argument("--max_frames", type=int, default=0, help="smoke only: use the first N frames")
    opt = ap.parse_args()
    t0 = time.time()
    dev = torch.device("cuda")
    patch_size = [opt.input_frames, *opt.patch_size]
    patch_interval = [1, *opt.patch_interval]
    model = SUPPORT(in_channels=opt.input_frames, mid_channels=opt.mid_channels, depth=opt.depth,
                    blind_conv_channels=64, one_by_one_channels=[32, 16], last_layer_channels=[64, 32, 16],
                    bs_size=opt.bs_size, bp=False).to(dev)
    model.load_state_dict(torch.load(opt.model_file, map_location=dev))
    model.eval()
    movie = tifffile.imread(opt.data_file).astype(np.float32)
    if opt.max_frames:
        movie = np.ascontiguousarray(movie[:opt.max_frames])
    print(f"device={torch.cuda.get_device_name(0)} input={movie.shape} patch={patch_size} interval={patch_interval} "
          f"model={opt.model_file}", flush=True)
    ds = DatasetSUPPORT_test_stitch(torch.from_numpy(movie), patch_size=patch_size, patch_interval=patch_interval)
    loader = torch.utils.data.DataLoader(ds, batch_size=opt.batch_size, num_workers=opt.workers, pin_memory=True)
    out = np.zeros(ds.noisy_image.shape, dtype=np.float32)
    with torch.inference_mode():
        for b, batch in enumerate(loader):
            noisy, _, co = batch
            den = model(noisy.to(dev, non_blocking=True)).cpu().numpy()
            tc = noisy.shape[1] // 2
            for k in range(noisy.shape[0]):
                out[int(co["init_s"][k]) + tc,
                    int(co["stack_start_h"][k]):int(co["stack_end_h"][k]),
                    int(co["stack_start_w"][k]):int(co["stack_end_w"][k])] = \
                    den[k, 0, int(co["patch_start_h"][k]):int(co["patch_end_h"][k]),
                        int(co["patch_start_w"][k]):int(co["patch_end_w"][k])]
            if b % 500 == 0:
                print(f"inference batch {b}/{len(loader)} {time.time() - t0:.0f}s", flush=True)
    out = out * float(ds.std_image.numpy()) + float(ds.mean_image.numpy())
    trim = (opt.input_frames - 1) // 2
    out = out[trim:-trim]
    if not np.isfinite(out).all():
        raise SystemExit("non-finite output")
    os.makedirs(os.path.dirname(os.path.abspath(opt.output_file)), exist_ok=True)
    tmp = opt.output_file + ".partial.tif"
    tifffile.imwrite(tmp, out.astype(np.float32), imagej=True, metadata={"axes": "TYX"})
    os.replace(tmp, opt.output_file)
    print(f"saved {opt.output_file} shape={out.shape} seconds={time.time() - t0:.0f}", flush=True)


if __name__ == "__main__":
    main()

"""ROI-free coherent-transient flags for balanced SUPPORTFormer sampling.

The ROI sampler in ``constrained_event.py`` is a strong training label: it first
averages every movie inside anatomical masks.  This module deliberately does not
accept a mask.  For each candidate center frame it:

1. subtracts the mean of the 2*k temporal neighbours;
2. removes the frame-wide spatial median (common-mode reconstruction motion);
3. averages the residual over 5x5 neighborhoods;
4. scores the mean of the strongest ``topk`` pixels relative to the frame median.

The top ``event_top_fraction`` frames in *each acquisition* are event seeds.  A
small temporal radius is added before mapping flags to VoltageWindowDataset.  This
detects localized, spatially coherent, temporally fast deviations without knowing
where any cell/ROI is.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import numpy as np
import tifffile
from scipy.ndimage import uniform_filter


def _movie_scores(path: str, n: int, k: int, topk: int, chunk: int = 128):
    """Return valid center frames and their ROI-free coherent-transient scores."""
    frames = np.arange(k, n - k, dtype=np.int32)
    scores = np.empty(len(frames), dtype=np.float32)
    topk = max(1, int(topk))
    with tifffile.TiffFile(path) as tf:
        out = 0
        for a in range(k, n - k, chunk):
            b = min(n - k, a + chunk)
            lo, hi = a - k, b + k
            block = tf.asarray(key=range(lo, hi)).astype(np.float32)
            # Prefix sums make every (2k+1)-frame temporal window O(1).  The
            # target itself is removed, leaving the same temporal blind baseline
            # used by the model and by train.py's image-derived saliency.
            csum = np.concatenate(
                [np.zeros((1,) + block.shape[1:], np.float32),
                 np.cumsum(block, axis=0, dtype=np.float32)], axis=0)
            local = np.arange(a, b, dtype=np.int32) - lo
            window_sum = csum[local + k + 1] - csum[local - k]
            center = block[local]
            dev = center - (window_sum - center) / float(2 * k)
            dev -= np.median(dev.reshape(len(local), -1), axis=1)[:, None, None]
            coh = uniform_filter(dev, size=(1, 5, 5), mode="nearest")
            sal = np.abs(coh).reshape(len(local), -1)
            scale = np.median(sal, axis=1) + 1e-6
            kk = min(topk, sal.shape[1])
            strong = np.partition(sal, sal.shape[1] - kk, axis=1)[:, -kk:]
            scores[out:out + len(local)] = strong.mean(axis=1) / scale
            out += len(local)
    return frames, scores


def _fullframe_event_flags(ds, event_top_fraction: float, event_radius: int,
                           topk: int, min_score: float, cache_path: str):
    """Map mask-free coherent-transient detections onto dataset sample indices."""
    if not (0.0 < event_top_fraction < 1.0):
        raise ValueError("event_top_fraction must be in (0,1)")
    if cache_path and os.path.exists(cache_path):
        z = np.load(cache_path, allow_pickle=True)
        flags = z["flags"].astype(bool)
        if (len(flags) == len(ds)
                and float(z["event_top_fraction"]) == float(event_top_fraction)
                and int(z["topk"]) == int(topk)
                and int(z["event_radius"]) == int(event_radius)):
            print(f"[maskfree-event] cache={cache_path} events={flags.sum()}/{len(flags)}",
                  flush=True)
            return flags

    by_file = []
    audit = []
    for fi, path in enumerate(ds.files):
        n = ds.nframes[fi]
        frames, scores = _movie_scores(path, n, ds.k, topk)
        quantile_cut = float(np.quantile(scores, 1.0 - event_top_fraction))
        cut = max(float(min_score), quantile_cut)
        seeds = frames[scores >= cut]
        ef = np.zeros(n, dtype=bool)
        for t in seeds:
            ef[max(ds.k, int(t) - event_radius):
               min(n - ds.k, int(t) + event_radius + 1)] = True
        by_file.append(ef)
        top_order = np.argsort(scores)[-min(12, len(scores)):][::-1]
        top_frames = frames[top_order].astype(int).tolist()
        row = {
            "file": os.path.basename(path), "n": int(n), "cut": cut,
            "quantile_cut": quantile_cut, "seed_count": int(len(seeds)),
            "event_window_count": int(ef.sum()), "top_frames": top_frames,
            "top_scores": scores[top_order].astype(float).tolist(),
        }
        audit.append(row)
        print(f"[maskfree-event] {row['file']} cut={cut:.2f} seeds={len(seeds)} "
              f"windows={ef.sum()} top={top_frames[:6]}", flush=True)

    flags = np.fromiter((by_file[fi][t] for fi, t in ds.index),
                        dtype=bool, count=len(ds))
    if cache_path:
        os.makedirs(os.path.dirname(cache_path), exist_ok=True)
        np.savez(
            cache_path, flags=flags,
            event_top_fraction=float(event_top_fraction), topk=int(topk),
            event_radius=int(event_radius), min_score=float(min_score),
            audit_json=json.dumps(audit),
        )
    print(f"[maskfree-event] total events={flags.sum()}/{len(flags)} "
          f"({100.0 * flags.mean():.2f}%)", flush=True)
    return flags


def main():
    ap = argparse.ArgumentParser(description="Audit the ROI-free event detector")
    ap.add_argument("--data-root", required=True)
    ap.add_argument("--stage", default="adaptive_yfloor")
    ap.add_argument("--acqs", required=True)
    ap.add_argument("--k", type=int, default=4)
    ap.add_argument("--top-fraction", type=float, default=0.01)
    ap.add_argument("--radius", type=int, default=2)
    ap.add_argument("--topk", type=int, default=128)
    ap.add_argument("--min-score", type=float, default=4.5)
    ap.add_argument("--cache", required=True)
    args = ap.parse_args()
    os.environ["VD_DATA_ROOT"] = args.data_root
    from dataset import VoltageWindowDataset
    ds = VoltageWindowDataset(
        stage=args.stage, k=args.k,
        acqs=[a for a in args.acqs.split(",") if a])
    flags = _fullframe_event_flags(
        ds, args.top_fraction, args.radius, args.topk, args.min_score, args.cache)
    z = np.load(args.cache, allow_pickle=True)
    print(json.dumps({
        "cache": str(Path(args.cache).resolve()),
        "events": int(flags.sum()), "samples": int(len(flags)),
        "audit": json.loads(str(z["audit_json"])),
    }, indent=2))


if __name__ == "__main__":
    main()

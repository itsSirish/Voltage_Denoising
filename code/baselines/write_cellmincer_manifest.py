#!/usr/bin/env python3
"""Write a CellMincer TYX manifest using the TIFF's actual dimensions."""

from __future__ import annotations

import argparse
from pathlib import Path

import tifffile
import yaml


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--sampling-rate", type=float, default=440.0)
    args = parser.parse_args()

    with tifffile.TiffFile(args.input) as tif:
        shape = tif.series[0].shape
    if len(shape) != 3:
        raise ValueError(f"Expected TYX TIFF, got {shape}")
    n_frames, height, width = map(int, shape)
    manifest = {
        "height": height,
        "width": width,
        "n_frames": n_frames,
        "n_frames_per_segment": n_frames,
        "n_segments": 1,
        "order": "tyx",
        "sampling_rate": args.sampling_rate,
        "infer_active_t_range": True,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w") as handle:
        yaml.safe_dump(manifest, handle, sort_keys=False)
    print(f"[cm-manifest] {args.input.name}: {shape} -> {args.output}", flush=True)


if __name__ == "__main__":
    main()

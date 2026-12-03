#!/usr/bin/env python3
"""Apply a static multiplicative EOD flat-field to a reconstructed movie.

The gain field is estimated from the movie's temporal mean in log-intensity
space.  Applying one fixed gain image to every frame removes the scan-locked
mean bands while preserving the temporal waveform at each pixel up to that
calibrated gain.  The source TIFF is never modified.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import tifffile


ROOT = Path("/scratch/vsp7230/Voltage_Denoising")
PACKAGE = ROOT / "code/recon"
sys.path.insert(0, str(PACKAGE))

from vrecon import metrics as MET  # noqa: E402


def temporal_mean(stack: np.ndarray, frames: int, chunk_frames: int) -> np.ndarray:
    acc = np.zeros(stack.shape[1:], dtype=np.float64)
    for start in range(0, frames, chunk_frames):
        stop = min(start + chunk_frames, frames)
        acc += np.sum(stack[start:stop], axis=0, dtype=np.float64)
    return (acc / frames).astype(np.float32)


def correlation(a: np.ndarray, b: np.ndarray) -> float:
    x = np.asarray(a, dtype=np.float64).ravel()
    y = np.asarray(b, dtype=np.float64).ravel()
    x -= x.mean()
    y -= y.mean()
    return float((x @ y) / (np.linalg.norm(x) * np.linalg.norm(y) + 1e-12))


def contrast_limits(image: np.ndarray) -> tuple[float, float]:
    values = image[np.isfinite(image) & (image > 0)]
    if values.size == 0:
        values = image[np.isfinite(image)]
    vmin, vmax = np.percentile(values, [35.0, 99.5])
    return float(vmin), float(max(vmax, vmin + 1.0))


def render(image: np.ndarray, path: Path, cmap: str) -> None:
    vmin, vmax = contrast_limits(image)
    height, width = image.shape
    fig = plt.figure(figsize=(width / 60, height / 60))
    axis = fig.add_axes([0, 0, 1, 1])
    axis.axis("off")
    axis.imshow(
        image,
        cmap=cmap,
        vmin=vmin,
        vmax=vmax,
        interpolation="bicubic",
        interpolation_stage="rgba",
    )
    fig.savefig(path, dpi=200, facecolor=("black" if cmap == "gray" else "white"))
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--frames", type=int, default=0, help="0 means the complete movie")
    parser.add_argument("--chunk-frames", type=int, default=128)
    parser.add_argument("--sx", type=float, required=True)
    parser.add_argument("--sy", type=float, default=8.0)
    parser.add_argument("--gain-min", type=float, default=0.5)
    parser.add_argument("--gain-max", type=float, default=2.05)
    parser.add_argument("--diagnostics", type=Path)
    parser.add_argument(
        "--no-diagnostics",
        action="store_true",
        help="write only a JSON sidecar beside the output stack",
    )
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    if args.gain_min <= 0 or args.gain_max <= args.gain_min:
        parser.error("gain bounds must satisfy 0 < gain-min < gain-max")
    if args.output.exists() and not args.overwrite:
        parser.error(f"output already exists: {args.output}")

    source = tifffile.memmap(args.input, mode="r")
    if source.ndim != 3 or source.shape[0] == 0:
        raise ValueError(f"expected a nonempty (time, y, x) TIFF, got {source.shape}")
    frames = source.shape[0] if args.frames <= 0 else min(args.frames, source.shape[0])
    raw_mean = temporal_mean(source, frames, args.chunk_frames)
    clean_mean = MET.destripe_gaussx_log(raw_mean, sx=args.sx, sy=args.sy)
    gain = np.divide(
        clean_mean,
        raw_mean,
        out=np.ones_like(clean_mean),
        where=np.isfinite(raw_mean) & (np.abs(raw_mean) > 1e-6),
    )
    gain = np.clip(gain, args.gain_min, args.gain_max).astype(np.float32)
    target_mean = (raw_mean * gain).astype(np.float32)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    temporary = args.output.with_name(f".{args.output.stem}.partial.tif")
    if temporary.exists():
        temporary.unlink()
    output = tifffile.memmap(
        temporary,
        shape=(frames, *source.shape[1:]),
        dtype=np.float32,
        bigtiff=True,
    )
    check_sum = np.zeros(source.shape[1:], dtype=np.float64)
    for start in range(0, frames, args.chunk_frames):
        stop = min(start + args.chunk_frames, frames)
        corrected = np.asarray(source[start:stop], dtype=np.float32) * gain[None, :, :]
        output[start:stop] = corrected
        check_sum += np.sum(corrected, axis=0, dtype=np.float64)
        print(f"[eod-flatfield] {stop}/{frames}", flush=True)
    output.flush()
    del output
    os.replace(temporary, args.output)
    written_mean = (check_sum / frames).astype(np.float32)

    relative_mean_error = float(
        np.linalg.norm(written_mean - target_mean)
        / (np.linalg.norm(target_mean) + 1e-12)
    )
    report = {
        "input": str(args.input),
        "output": str(args.output),
        "frames": frames,
        "shape": list(source.shape[1:]),
        "sx": args.sx,
        "sy": args.sy,
        "gain_min_observed": float(gain.min()),
        "gain_max_observed": float(gain.max()),
        "gain_p01_p50_p99": [
            float(value) for value in np.percentile(gain, [1.0, 50.0, 99.0])
        ],
        "stripe6_before": MET.stripe_index(raw_mean, 6),
        "stripe6_after": MET.stripe_index(target_mean, 6),
        "banding_before": MET.banding(raw_mean),
        "banding_after": MET.banding(target_mean),
        "mean_correlation": correlation(raw_mean, target_mean),
        "written_mean_relative_error": relative_mean_error,
    }
    if args.no_diagnostics:
        report_path = args.output.with_suffix(".json")
    else:
        diagnostics = args.diagnostics or args.output.parent / f"{args.output.stem}_diagnostics"
        diagnostics.mkdir(parents=True, exist_ok=True)
        tifffile.imwrite(diagnostics / "raw_mean.tif", raw_mean)
        tifffile.imwrite(diagnostics / "clean_mean.tif", target_mean)
        tifffile.imwrite(diagnostics / "gain.tif", gain)
        render(target_mean, diagnostics / "clean_mean_bw.png", "gray")
        render(target_mean, diagnostics / "clean_mean_color.png", "magma")
        report_path = diagnostics / "report.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n")
    if relative_mean_error > 1e-5:
        raise RuntimeError(f"written stack mean check failed: relative error {relative_mean_error}")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

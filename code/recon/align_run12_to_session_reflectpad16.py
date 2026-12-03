#!/usr/bin/env python3
"""Transfer a lab splat spatial-alignment stage to another reconstruction.

The run12 `*_splatted_aligned.tif` stacks are Fourier-shifted versions of the
corresponding `*_splatted.tif` stacks. The optional
`*_splatted_aligned_to_session.tif` stage additionally includes the constant
per-acquisition session-registration shift. This script recovers the chosen
stage's cumulative per-frame subpixel translation by direct phase correlation,
verifies that a Fourier shift reproduces the lab output, and applies the
identical shift to the adaptive-yfloor+sy4 reconstruction.

The motion field is therefore not re-estimated from the noisier adaptive
reconstruction and cannot silently use a different coordinate convention.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
import tifffile
from scipy.ndimage import fourier_shift, gaussian_filter, laplace
from skimage.registration import phase_cross_correlation


ROOT = Path("/scratch/vsp7230/Voltage_Denoising")
RUN = ROOT / "data/run12/raw"
RECON = ROOT / "experiments/new_runs/recon/run12"
HERE = ROOT / "experiments/new_runs/recon/run12_alignment"
REFERENCE_STAGES = (
    "splatted_aligned",
    "splatted_aligned_to_session",
)


def locate(
    acq: str,
    reference_stage: str = "splatted_aligned",
    padding: int = 0,
) -> tuple[Path, Path, Path, Path]:
    if reference_stage not in REFERENCE_STAGES:
        raise ValueError(
            f"unknown reference stage {reference_stage!r}; "
            f"expected one of {REFERENCE_STAGES}"
        )
    splat = next(RUN.glob(f"*_{acq}_splatted.tif"))
    aligned = next(RUN.glob(f"*_{acq}_{reference_stage}.tif"))
    target = next(
        RECON.glob(f"*_{acq}_recon_adaptive_yfloor_eodclean_sy4.tif")
    )
    output_suffix = (
        "_splataligned.tif"
        if reference_stage == "splatted_aligned"
        else "_splataligned_to_session.tif"
    )
    padding_tag = f"_reflectpad{padding}" if padding > 0 else ""
    output = target.with_name(
        target.stem
        + output_suffix.removesuffix(".tif")
        + padding_tag
        + ".tif"
    )
    return splat, aligned, target, output


def fft_shift(
    frame: np.ndarray,
    shift_yx: np.ndarray,
    padding: int = 0,
) -> np.ndarray:
    """Subpixel translation without wrapping the opposite image edge."""
    if padding < 0:
        raise ValueError("padding must be non-negative")
    source = (
        np.pad(frame, padding, mode="reflect")
        if padding > 0
        else frame
    )
    transformed = np.fft.fftn(source)
    shifted = np.fft.ifftn(fourier_shift(transformed, shift_yx)).real
    if padding > 0:
        shifted = shifted[
            padding:padding + frame.shape[0],
            padding:padding + frame.shape[1],
        ]
    return shifted.astype(np.float32)


def sharpness(image: np.ndarray) -> float:
    return float(laplace(image.astype(np.float32, copy=False)).var())


def run(
    acq: str,
    overwrite: bool = False,
    reference_stage: str = "splatted_aligned",
    padding: int = 0,
) -> None:
    splat_path, aligned_path, target_path, output_path = locate(
        acq, reference_stage, padding=padding
    )
    if output_path.exists() and not overwrite:
        print(f"{acq}: reusing existing {output_path}", flush=True)
        return
    aligned = tifffile.memmap(aligned_path, mode="r")
    target = tifffile.memmap(target_path, mode="r")
    if aligned.shape != target.shape:
        raise ValueError(
            f"aligned splat {aligned.shape} != target {target.shape}"
        )
    frame_count, height, width = target.shape
    output = tifffile.memmap(
        output_path,
        shape=target.shape,
        dtype=np.float32,
        bigtiff=True,
    )
    shifts = np.empty((frame_count, 2), dtype=np.float32)
    verification_correlation = np.empty(frame_count, dtype=np.float32)
    reference_mean = np.zeros((height, width), dtype=np.float64)
    aligned_mean = np.zeros_like(reference_mean)
    started = time.time()
    with tifffile.TiffFile(splat_path) as splat_tif:
        if len(splat_tif.pages) != frame_count:
            raise ValueError(
                f"splat pages {len(splat_tif.pages)} != {frame_count}"
            )
        for frame in range(frame_count):
            source = splat_tif.pages[frame].asarray().astype(np.float32)
            reference = np.asarray(aligned[frame], dtype=np.float32)
            source_hp = source - gaussian_filter(source, 3.0)
            reference_hp = reference - gaussian_filter(reference, 3.0)
            shift_yx, _, _ = phase_cross_correlation(
                reference_hp,
                source_hp,
                upsample_factor=20,
                normalization=None,
            )
            shifts[frame] = shift_yx
            reproduced = fft_shift(source, shift_yx, padding=padding)
            interior = np.s_[8:-8, 8:-8]
            verification_correlation[frame] = np.corrcoef(
                reproduced[interior].ravel(),
                reference[interior].ravel(),
            )[0, 1]
            target_frame = np.asarray(target[frame], dtype=np.float32)
            output[frame] = fft_shift(
                target_frame, shift_yx, padding=padding
            )
            reference_mean += target_frame
            aligned_mean += output[frame]
            if (frame + 1) % 200 == 0:
                elapsed = time.time() - started
                print(
                    f"{acq}: {frame+1}/{frame_count} "
                    f"({(frame+1)/elapsed:.1f} frames/s)",
                    flush=True,
                )
    output.flush()
    reference_mean /= frame_count
    aligned_mean /= frame_count
    magnitude = np.linalg.norm(shifts, axis=1)
    report = {
        "status": (
            "adaptive-yfloor+sy4 warped with the exact per-frame "
            f"splatted->{reference_stage} translations"
        ),
        "acquisition": acq,
        "reference_stage": reference_stage,
        "splat_source": str(splat_path),
        "splat_aligned_reference": str(aligned_path),
        "target_reconstruction": str(target_path),
        "output": str(output_path),
        "transform": "subpixel Fourier translation per frame",
        "edge_handling": (
            f"reflect-pad {padding}px, shift, then crop"
            if padding > 0
            else "legacy unpadded circular Fourier shift"
        ),
        "shift_yx_convention": (
            "shift applied to splatted source to reproduce "
            f"{reference_stage}; the identical shift is applied to the "
            "adaptive reconstruction at the same temporal frame index"
        ),
        "shift_magnitude_px": {
            "median": float(np.median(magnitude)),
            "p95": float(np.percentile(magnitude, 95)),
            "maximum": float(magnitude.max()),
        },
        "splat_reproduction_correlation": {
            "median": float(np.median(verification_correlation)),
            "p05": float(np.percentile(verification_correlation, 5)),
            "minimum": float(verification_correlation.min()),
        },
        "target_mean_sharpness": {
            "before": sharpness(reference_mean),
            "after": sharpness(aligned_mean),
            "ratio_after_over_before": (
                sharpness(aligned_mean) / max(sharpness(reference_mean), 1e-12)
            ),
        },
    }
    shift_path = output_path.with_name(output_path.stem + "_shifts.npz")
    np.savez_compressed(
        shift_path,
        shift_yx=shifts,
        splat_reproduction_correlation=verification_correlation,
    )
    report["shifts"] = str(shift_path)
    report_tag = (
        "splataligned"
        if reference_stage == "splatted_aligned"
        else "splataligned_to_session"
    )
    if padding > 0:
        report_tag += f"_reflectpad{padding}"
    report_path = HERE / f"run12_{acq}_adaptive_{report_tag}_report.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2), flush=True)
    print(f"wrote {output_path}", flush=True)
    print(f"wrote {shift_path}", flush=True)
    print(f"wrote {report_path}", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--acquisitions", nargs="+", default=["00017", "00005"]
    )
    parser.add_argument(
        "--reference-stage",
        choices=REFERENCE_STAGES,
        default="splatted_aligned",
        help=(
            "lab spatial-alignment stage to reproduce; the to-session choice "
            "includes within-acquisition motion and session registration"
        ),
    )
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument(
        "--padding",
        type=int,
        default=16,
        help=(
            "reflect padding before Fourier translation; 16 prevents "
            "opposite-edge wrap for the observed run12 shifts"
        ),
    )
    args = parser.parse_args()
    HERE.mkdir(parents=True, exist_ok=True)
    for value in args.acquisitions:
        run(
            f"{int(value):05d}",
            overwrite=args.overwrite,
            reference_stage=args.reference_stage,
            padding=args.padding,
        )


if __name__ == "__main__":
    main()

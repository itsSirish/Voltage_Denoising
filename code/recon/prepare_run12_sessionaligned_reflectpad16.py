#!/usr/bin/env python3
"""Prepare the canonical pre-denoising run12 coordinate root.

Every adaptive-yfloor+sy4 acquisition receives the lab-derived within-
acquisition motion trajectory plus the session-registration translation.
Fourier shifts use a 16-pixel reflected guard border so opposite-edge content
cannot wrap into the training image.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from align_run12_to_session_reflectpad16 import locate, run


ROOT = Path("/scratch/vsp7230/Voltage_Denoising")
HERE = ROOT / "experiments/new_runs/recon/run12_alignment"; HERE.mkdir(parents=True, exist_ok=True)
OUTDIR = ROOT / "data/run12/recon"
REFERENCE_STAGE = "splatted_aligned_to_session"
PADDING = 16


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--acquisitions",
        nargs="+",
        default=[f"{value:05d}" for value in range(1, 18)],
    )
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    acquisitions = [f"{int(value):05d}" for value in args.acquisitions]
    OUTDIR.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for acq in acquisitions:
        run(
            acq,
            overwrite=args.overwrite,
            reference_stage=REFERENCE_STAGE,
            padding=PADDING,
        )
        _, _, _, aligned_recon = locate(
            acq,
            reference_stage=REFERENCE_STAGE,
            padding=PADDING,
        )
        report = (
            HERE
            / f"run12_{acq}_adaptive_splataligned_to_session_"
            f"reflectpad{PADDING}_report.json"
        )
        if not aligned_recon.exists() or not report.exists():
            raise FileNotFoundError(
                f"incomplete prepared acquisition {acq}: "
                f"stack={aligned_recon.exists()} report={report.exists()}"
            )
        link = OUTDIR / f"recon_{acq}_adaptive_yfloor.tif"
        if link.is_symlink():
            if link.resolve() != aligned_recon.resolve():
                raise RuntimeError(
                    f"refusing to replace mismatched symlink {link}"
                )
        elif link.exists():
            raise RuntimeError(
                f"refusing to replace non-symlink path {link}"
            )
        else:
            link.symlink_to(aligned_recon)
        manifest[acq] = {
            "derived_stack": str(aligned_recon),
            "transform_report": str(report),
            "dataset_link": str(link),
        }
        print(f"{acq}: ready {link}", flush=True)
    output_report = {
        "status": "complete",
        "purpose": "canonical pre-denoising run12 training coordinate root",
        "order": [
            "adaptive-yfloor+sy4 reconstruction",
            "lab within-acquisition motion correction",
            "session registration",
            "denoising (not performed by this script)",
        ],
        "edge_handling": f"reflect-pad {PADDING}px before Fourier shift",
        "data_root": str(OUTDIR),
        "acquisitions": manifest,
    }
    report_path = (
        HERE / "run12_sessionaligned_reflectpad16_data_root.json"
    )
    report_path.write_text(json.dumps(output_report, indent=2) + "\n")
    print(f"wrote {report_path}", flush=True)


if __name__ == "__main__":
    main()

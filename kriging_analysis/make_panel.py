"""
make_panel.py — render the recon-method comparison panel from saved mean TIFFs
with proper, background-aware contrast (decoupled from the expensive recon).

Structure lives in a narrow band just above the background median, so we clip
vmin near the background and stretch the bright-cell tail to white -> dark-bg /
bright-cell look. Scale is shared across methods for a fair comparison and is
computed from a hole-free method (zeros in the splat image are ignored).

    python make_panel.py --frames 300
    python make_panel.py --frames 300 --plo 30 --phi 99.7
"""
import argparse
import os

import matplotlib.pyplot as plt
import numpy as np
import tifffile

METHODS = ["splat", "nearest", "linear", "idw", "kriging"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", type=int, default=300)
    ap.add_argument("--methods", nargs="+", default=METHODS)
    ap.add_argument("--out", default="recon_out")
    ap.add_argument("--plo", type=float, default=35.0, help="low percentile -> black")
    ap.add_argument("--phi", type=float, default=99.5, help="high percentile -> white")
    ap.add_argument("--ref", default="linear", help="method used to set shared scale")
    args = ap.parse_args()

    means = {m: tifffile.imread(os.path.join(args.out, f"mean_{m}_{args.frames}f.tif")).astype(np.float64)
             for m in args.methods}

    ref = means.get(args.ref, means[args.methods[0]])
    refnz = ref[ref > 0]
    vmin, vmax = np.percentile(refnz, [args.plo, args.phi])
    print(f"shared scale from '{args.ref}' nonzero p[{args.plo},{args.phi}] = "
          f"[{vmin:.1f}, {vmax:.1f}]  (background median ~{np.median(refnz):.0f})")

    ncol = len(args.methods)
    fig, ax = plt.subplots(1, ncol, figsize=(4.2 * ncol, 4.6), constrained_layout=True)
    if ncol == 1:
        ax = [ax]
    for a, m in zip(ax, args.methods):
        a.imshow(means[m], cmap="gray", vmin=vmin, vmax=vmax)
        a.set_title(m, fontsize=12)
        a.set_xticks([]); a.set_yticks([])
    fig.suptitle(f"Mean image ({args.frames} frames) — scattered-data recon "
                 f"(shared scale {vmin:.0f}-{vmax:.0f})", fontsize=13)
    panel = os.path.join(args.out, f"recon_methods_panel_{args.frames}f.png")
    fig.savefig(panel, dpi=150)
    print("saved:", panel)


if __name__ == "__main__":
    main()

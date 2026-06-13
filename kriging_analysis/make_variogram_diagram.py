"""
make_variogram_diagram.py — a clearly-annotated teaching figure of the variogram,
labelling nugget / partial sill / sill / range / lag / semivariance on REAL data.

Left  : the PER-FRAME variogram (sweep 1 npz) — range ~1px, the curve that sets the
        kriging params (shoots up immediately because a single frame is mostly noise).
Right : the MEAN-IMAGE variogram (recomputed from the 500f kriging mean tiff) —
        range ~23px, the gentle classic shape where every term is easy to see.
"""
import os
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import tifffile
from scipy.optimize import curve_fit


def spherical(h, c0, sill, a):
    h = np.asarray(h, float)
    return np.where(h < a, c0 + (sill - c0) * (1.5 * h / a - 0.5 * (h / a) ** 3), sill)


def grid_variogram(img, maxlag):
    g = []
    for h in range(1, maxlag + 1):
        d = []
        for ax in (0, 1):
            a = np.take(img, range(0, img.shape[ax] - h), axis=ax)
            b = np.take(img, range(h, img.shape[ax]), axis=ax)
            d.append(0.5 * np.mean((a - b) ** 2))
        g.append(np.mean(d))
    return np.arange(1, maxlag + 1), np.array(g)


def annotate(ax, cen, gam, c0, sill, a, maxlag, title, unit_note):
    ax.plot(cen, gam, "o", color="0.45", ms=4, label="measured γ(h)")
    hh = np.linspace(0, maxlag, 400)
    ax.plot(hh, spherical(hh, c0, sill, a), "-", color="tab:blue", lw=2.5, label="spherical fit")
    # guide lines
    ax.axhline(c0, color="tab:red", ls="--", lw=1.4)
    ax.axhline(sill, color="tab:green", ls="--", lw=1.4)
    ax.axvline(a, color="tab:purple", ls="--", lw=1.4)
    # shade correlated vs uncorrelated
    ax.axvspan(0, a, color="tab:blue", alpha=0.06)
    ax.text(a / 2, sill * 0.12, "correlated\n(kriging borrows\ninfo here)", ha="center",
            va="center", fontsize=8, color="tab:blue")
    ax.text(min(a + (maxlag - a) / 2, maxlag * 0.85), sill * 0.12,
            "uncorrelated\n(no info)", ha="center", va="center", fontsize=8, color="0.4")
    # NUGGET
    ax.annotate("NUGGET c₀\n= noise floor\n(two samples at the same\nspot still differ this much)",
                xy=(0, c0), xytext=(maxlag * 0.30, c0 + (sill - c0) * 0.05),
                fontsize=8.5, color="tab:red", va="bottom",
                arrowprops=dict(arrowstyle="->", color="tab:red"))
    # SILL
    ax.annotate("SILL = c₀+c₁\n= total variance\n(plateau: distance buys nothing more)",
                xy=(maxlag * 0.7, sill), xytext=(maxlag * 0.33, sill * 0.78),
                fontsize=8.5, color="tab:green", va="top",
                arrowprops=dict(arrowstyle="->", color="tab:green"))
    # PARTIAL SILL double arrow
    xp = maxlag * 0.06
    ax.annotate("", xy=(xp, sill), xytext=(xp, c0),
                arrowprops=dict(arrowstyle="<->", color="tab:orange", lw=1.8))
    ax.text(xp + maxlag * 0.015, (c0 + sill) / 2, "partial sill c₁\n= structured\n(correlated) variance",
            fontsize=8.5, color="tab:orange", va="center")
    # RANGE
    ax.annotate("RANGE a\n= decorrelation distance\n(curve reaches the sill here)",
                xy=(a, sill * 0.45), xytext=(a + maxlag * 0.04, sill * 0.45),
                fontsize=8.5, color="tab:purple", va="center",
                arrowprops=dict(arrowstyle="->", color="tab:purple"))
    ax.set_xlabel("lag  h   =  distance between two points (pixels)  →", fontsize=10)
    ax.set_ylabel("semivariance  γ(h)\n= ½ · avg squared difference  →", fontsize=10)
    ax.set_title(title + "\n" + unit_note, fontsize=10)
    ax.set_xlim(0, maxlag); ax.set_ylim(0, sill * 1.15)
    ax.legend(loc="lower right", fontsize=8)


def main():
    os.makedirs("recon_out", exist_ok=True)
    fig, ax = plt.subplots(1, 2, figsize=(16, 6.5))

    # LEFT: per-frame (real sweep-1 data)
    d = np.load("recon_out/variogram_00050.npz")
    cen = d["cen"]; gam = d["gamma_all"]; c0 = float(d["nugget"]); sill = float(d["sill"]); a = float(d["rng"])
    annotate(ax[0], cen, gam, c0, sill, a, 15.0,
             "PER-FRAME variogram (single noisy frame)",
             f"nugget={c0:.0f}  sill={sill:.0f}  range≈{a:.1f}px  (noise-dominated → shoots up at once)")

    # RIGHT: mean-image (recomputed, clean classic shape)
    img = tifffile.imread("recon_out/mean_krig_e1.78_n1_k24_500f.tif").astype(float)
    cen2, gam2 = grid_variogram(img, 40)
    p0 = [gam2[0], gam2[-5:].mean(), 20.0]
    popt, _ = curve_fit(spherical, cen2, gam2, p0=p0,
                        bounds=([0, 0, 1], [gam2.max() * 2, gam2.max() * 4, 40]), maxfev=40000)
    annotate(ax[1], cen2, gam2, popt[0], popt[1], popt[2], 40.0,
             "MEAN-IMAGE variogram (500 frames averaged → noise gone)",
             f"nugget={popt[0]:.1f}  sill={popt[1]:.1f}  range≈{popt[2]:.0f}px  (real neuron-scale structure)")

    fig.suptitle("The variogram and its terms — acq_00050 (real data)", fontsize=14, weight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    plt.savefig("recon_out/variogram_diagram.png", dpi=145); plt.close(fig)
    print("saved -> recon_out/variogram_diagram.png")
    print(f"per-frame : nugget={c0:.0f} sill={sill:.0f} range={a:.2f}px  nug/sill={c0/sill:.2f}")
    print(f"mean-image: nugget={popt[0]:.1f} sill={popt[1]:.1f} range={popt[2]:.1f}px  nug/sill={popt[0]/popt[1]:.2f}")


if __name__ == "__main__":
    main()

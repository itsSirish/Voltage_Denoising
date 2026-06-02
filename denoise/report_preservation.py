"""
Report ROI-mean signal-preservation numbers for the CURRENT denoisers, on already-
denoised artifacts (no re-denoising). This is the figure Erdem asked for: does the
model throw away real ROI signal?

Per ROI we compare the raw vs denoised ROI-mean trace and report:
  corr     -- Pearson corr (shape/dynamics preserved; ~1 = good)
  amp      -- std(denoised)/std(raw) ROI-mean (amplitude preserved; <<1 = attenuated)

SUPPORT output is trimmed `--sup_trim` frames each end (infer_support.py out[m:-m]),
so its raw counterpart is sliced raw[trim:trim+len(den)] to stay co-registered. ViT
copies the edges, no trim. Memory-safe: reads raw once, then one denoised movie at a
time (del + free between methods) to stay under the login cgroup cap.
"""
import argparse, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import eval_metrics as EM


def per_roi(raw, den):
    roi, bg = EM._masks()
    rm_raw = EM._extract(raw, roi, bg)[0]
    rm_den = EM._extract(den, roi, bg)[0]
    cors, amps = [], []
    for r in range(rm_raw.shape[0]):
        a = rm_raw[r] - rm_raw[r].mean(); b = rm_den[r] - rm_den[r].mean()
        denom = np.sqrt((a * a).sum() * (b * b).sum()) + 1e-9
        cors.append(float((a * b).sum() / denom))
        amps.append(float(b.std() / (a.std() + 1e-9)))
    return np.array(cors), np.array(amps)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--acq", default="00050")
    ap.add_argument("--stage", default="splatted_aligned")
    ap.add_argument("--vit", required=True, help="ViT denoised tif (no trim)")
    ap.add_argument("--sup", required=True, help="SUPPORT denoised tif (trimmed)")
    ap.add_argument("--sup_trim", type=int, default=30)
    opt = ap.parse_args()

    raw = EM.read_tif(EM.acq_path(opt.acq, opt.stage))[:, :150, :382]
    print(f"raw {opt.stage} acq{opt.acq}: {raw.shape}")

    results = {}
    # ViT: aligned from frame 0
    den = EM.read_tif(opt.vit)[:, :150, :382]
    F = min(len(raw), len(den))
    results["ViT"] = per_roi(raw[:F], den[:F])
    print(f"ViT den {den.shape} -> aligned {F} frames"); del den

    # SUPPORT: den[i] <-> raw[i+trim]
    den = EM.read_tif(opt.sup)[:, :150, :382]
    t = opt.sup_trim; rr = raw[t:t + len(den)]
    F = min(len(rr), len(den))
    results["SUPPORT"] = per_roi(rr[:F], den[:F])
    print(f"SUPPORT den {den.shape} -> aligned {F} frames (trim={t})"); del den

    print("\n=== ROI-mean signal preservation (raw vs denoised ROI-mean trace) ===")
    print(f"{'method':<9} {'corr_mean':>9} {'corr_med':>9} {'amp_mean':>9} {'amp_med':>9}  "
          f"{'min_corr':>8} (worst ROI)")
    for m, (c, a) in results.items():
        wi = int(np.argmin(c))
        print(f"{m:<9} {c.mean():>9.3f} {np.median(c):>9.3f} {a.mean():>9.3f} {np.median(a):>9.3f}  "
              f"{c[wi]:>8.3f} (ROI{wi})")

    print("\n=== per-ROI corr / amp ===")
    R = len(next(iter(results.values()))[0])
    print("ROI  " + "  ".join(f"{m:>16}" for m in results))
    for r in range(R):
        cells = "  ".join(f"c={results[m][0][r]:.2f} a={results[m][1][r]:.2f}" for m in results)
        print(f"{r:>3}  {cells}")


if __name__ == "__main__":
    main()

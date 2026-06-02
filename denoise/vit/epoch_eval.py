"""Per-epoch 3-split evaluation for the ViT denoiser, called from train.py after
each epoch. Denoises a FIXED frame window of a few trials per split with the current
in-memory model, computes the full metric set (eval_metrics), and appends rows to
metrics.csv / metrics.jsonl. Kept light (small window, few trials) so it adds little
per-epoch overhead over a 100-epoch run."""
import os, sys, csv, json, time
import numpy as np
import torch

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from dataset import pad_to
import eval_metrics as EM

# fixed eval window + trials per split (subset for speed; deterministic)
EVAL_S, EVAL_E = 600, 800            # 200 frames, same window the chain GIFs use
EVAL_TRIALS = {                       # a few per split; val/test small enough to do all
    "train": ["00011", "00021", "00045"],
    "val":   ["00005", "00015", "00025", "00035", "00045", "00055", "00065", "00075"],
    "test":  ["00010", "00020", "00030", "00040", "00050", "00060", "00070", "00080"],
}


@torch.no_grad()
def _denoise_window(model, mv, mean, std, k, img_size, dev, bs=32):
    """Denoise frames [k, len-k) of mv (F,150,382) -> (F,150,382), edges copied."""
    mvp, (py, px) = pad_to(mv, img_size)
    Tn = mvp.shape[0]; out = mvp.copy()
    mvt = torch.from_numpy((mvp - mean) / std)
    centers = list(range(k, Tn - k))
    for s in range(0, len(centers), bs):
        bt = centers[s:s + bs]
        ctx = torch.stack([mvt[list(range(t - k, t)) + list(range(t + 1, t + 1 + k))] for t in bt])
        ctx = ctx.unsqueeze(2).to(dev)
        pred = model(ctx).squeeze(1).cpu().numpy()
        for bi, t in enumerate(bt):
            out[t] = pred[bi] * std + mean
    H0, W0 = mv.shape[1:]
    return out[:, py:py + H0, px:px + W0]


def run_epoch_eval(model, epoch, stage, mean, std, k, img_size, results_dir, exp, dev,
                   global_step=None, train_loss=None, lr=None, epoch_time=None):
    model.eval()
    repcache = {}
    csv_path = f"{results_dir}/{exp}/metrics.csv"
    jsonl_path = f"{results_dir}/{exp}/metrics.jsonl"
    rows = []
    for split, acqs in EVAL_TRIALS.items():
        for acq in acqs:
            try:
                raw = EM.read_tif(EM.acq_path(acq, stage), EVAL_S, EVAL_E)[:, :150, :382]
            except Exception as e:
                print(f"[eval] skip {split}/{acq}: {e}", flush=True); continue
            den = _denoise_window(model, raw, mean, std, k, img_size, dev)
            m = EM.metrics_for_movie(den, raw, acq, stage, EVAL_S, repcache,
                                     norm_mean=mean, norm_std=std)
            m.update(dict(epoch=epoch, split=split, acq=acq, model="vit", stage=stage,
                          global_step=global_step, train_loss=train_loss, lr=lr,
                          epoch_time_s=epoch_time))
            rows.append(m)
    # per-split means for a compact console line
    def mean_of(split, key):
        vs = [r[key] for r in rows if r["split"] == split and r[key] == r[key]]
        return float(np.mean(vs)) if vs else float("nan")
    print(f"[eval ep{epoch}] "
          f"train PSNRn={mean_of('train','psnr_vs_noisy'):.2f} "
          f"val PSNRn={mean_of('val','psnr_vs_noisy'):.2f}/PSNRr={mean_of('val','psnr_vs_repavg'):.2f} "
          f"SSIMr={mean_of('val','ssim_vs_repavg'):.3f} gain={mean_of('val','snr_gain_mean'):.3f} | "
          f"test PSNRn={mean_of('test','psnr_vs_noisy'):.2f}/PSNRr={mean_of('test','psnr_vs_repavg'):.2f} "
          f"gain={mean_of('test','snr_gain_mean'):.3f} | "
          f"preserve val corr={mean_of('val','roi_mean_corr'):.3f} amp={mean_of('val','roi_amp_ratio'):.3f}", flush=True)
    # write
    if rows:
        cols = sorted({c for r in rows for c in r})
        new = not os.path.exists(csv_path)
        with open(csv_path, "a", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cols)
            if new: w.writeheader()
            for r in rows: w.writerow(r)
        with open(jsonl_path, "a") as f:
            for r in rows: f.write(json.dumps(r) + "\n")
    model.train()
    return rows

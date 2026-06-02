"""Per-epoch 3-split evaluation for the SUPPORT denoiser, called from SUPPORT/src/train.py
after each epoch. Denoises a fixed frame window of a few trials per split with the
current in-memory model (stitched-patch inference, mirroring infer_support.py), computes
the full metric set (eval_metrics), and appends rows to metrics.csv / metrics.jsonl."""
import os, sys, csv, json
import numpy as np
import torch

HERE = os.path.dirname(os.path.abspath(__file__))   # .../denoise/SUPPORT/src -> but placed at denoise/
sys.path.insert(0, "/scratch/sd5963/voltage_denoising_2026/denoise")
sys.path.insert(0, "/scratch/sd5963/voltage_denoising_2026/denoise/SUPPORT")
sys.path.insert(0, "/scratch/sd5963/voltage_denoising_2026/denoise/SUPPORT/src")
import eval_metrics as EM
from src.utils.dataset import DatasetSUPPORT_test_stitch

EVAL_S, EVAL_E = 600, 800
EVAL_TRIALS = {
    "train": ["00011", "00021", "00045"],
    "val":   ["00005", "00015", "00025", "00035", "00045", "00055", "00065", "00075"],
    "test":  ["00010", "00020", "00030", "00040", "00050", "00060", "00070", "00080"],
}


@torch.no_grad()
def _denoise_window(model, img, dev, bs=16):
    """img (F,150,382) float32 -> denoised (F-2m,150,382), m=(in_channels-1)//2."""
    demo = torch.from_numpy(img).type(torch.FloatTensor)
    testset = DatasetSUPPORT_test_stitch(demo, patch_size=[61, 64, 64], patch_interval=[1, 32, 32])
    loader = torch.utils.data.DataLoader(testset, batch_size=bs)
    out = np.zeros(testset.noisy_image.shape, dtype=np.float32)
    for noisy, _, sc in loader:
        noisy = noisy.to(dev); den = model(noisy); T = noisy.size(1)
        for bi in range(noisy.size(0)):
            ssw, sew = int(sc['stack_start_w'][bi]), int(sc['stack_end_w'][bi])
            psw, pew = int(sc['patch_start_w'][bi]), int(sc['patch_end_w'][bi])
            ssh, seh = int(sc['stack_start_h'][bi]), int(sc['stack_end_h'][bi])
            psh, peh = int(sc['patch_start_h'][bi]), int(sc['patch_end_h'][bi])
            sss = int(sc['init_s'][bi])
            out[sss + (T // 2), ssh:seh, ssw:sew] = den[bi].squeeze()[psh:peh, psw:pew].cpu()
    out = out * testset.std_image.numpy() + testset.mean_image.numpy()
    m = (model.in_channels - 1) // 2
    return out[m:-m], m


def run_epoch_eval(model, epoch, stage, results_dir, exp, dev):
    """stage = splatted | splatted_aligned. Writes metrics rows for this epoch."""
    was_training = model.training
    model.eval()
    repcache = {}
    csv_path = f"{results_dir}/metrics.csv"
    jsonl_path = f"{results_dir}/metrics.jsonl"
    rows = []
    for split, acqs in EVAL_TRIALS.items():
        for acq in acqs:
            try:
                raw_full = EM.read_tif(EM.acq_path(acq, stage), EVAL_S, EVAL_E)[:, :150, :382]
            except Exception as e:
                print(f"[seval] skip {split}/{acq}: {e}", flush=True); continue
            try:
                den, m = _denoise_window(model, raw_full, dev)
            except Exception as e:
                print(f"[seval] denoise fail {split}/{acq}: {e}", flush=True); continue
            # align raw to the trimmed denoised window (SUPPORT trims m frames each end)
            raw = raw_full[m:-m]
            mt = EM.metrics_for_movie(den, raw, acq, stage, EVAL_S + m, repcache)
            mt.update(dict(epoch=epoch, split=split, acq=acq, model="support", stage=stage))
            rows.append(mt)
    def mean_of(split, key):
        vs = [r[key] for r in rows if r["split"] == split and r[key] == r[key]]
        return float(np.mean(vs)) if vs else float("nan")
    print(f"[seval ep{epoch}] "
          f"val PSNRn={mean_of('val','psnr_vs_noisy'):.2f}/PSNRr={mean_of('val','psnr_vs_repavg'):.2f} "
          f"SSIMr={mean_of('val','ssim_vs_repavg'):.3f} gain={mean_of('val','snr_gain_mean'):.3f} | "
          f"test PSNRr={mean_of('test','psnr_vs_repavg'):.2f} gain={mean_of('test','snr_gain_mean'):.3f}",
          flush=True)
    if rows:
        cols = sorted({c for r in rows for c in r})
        new = not os.path.exists(csv_path)
        with open(csv_path, "a", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cols)
            if new: w.writeheader()
            for r in rows: w.writerow(r)
        with open(jsonl_path, "a") as f:
            for r in rows: f.write(json.dumps(r) + "\n")
    if was_training: model.train()
    return rows

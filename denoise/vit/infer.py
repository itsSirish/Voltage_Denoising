"""
Run the trained MAE-ST denoiser over a full movie: for each center frame t in
[k, T-k), predict it from its temporal context. Frames outside that range
(first/last k) are copied through unchanged. Output is cropped back to 150x382.
"""
import argparse, os, sys
import numpy as np
import torch
import tifffile

sys.path.insert(0, os.path.dirname(__file__))
from model import MAEST_Denoiser
from dataset import pad_to


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data_file", required=True)
    ap.add_argument("--model_file", required=True)
    ap.add_argument("--norm", required=True, help="norm.npz from training")
    ap.add_argument("--output_file", required=True)
    ap.add_argument("--batch_size", type=int, default=32)
    ap.add_argument("--patch", type=int, default=16)
    ap.add_argument("--dim", type=int, default=768)
    ap.add_argument("--depth", type=int, default=12)
    ap.add_argument("--max_frames", type=int, default=0)
    opt = ap.parse_args()
    dev = "cuda" if torch.cuda.is_available() else "cpu"

    z = np.load(opt.norm, allow_pickle=True)
    mean, std, k = float(z["mean"]), float(z["std"]), int(z["k"])
    img_size = tuple(int(v) for v in z["img_size"])
    model = MAEST_Denoiser(img_size=img_size, patch=opt.patch, n_context=2 * k,
                           dim=opt.dim, depth=opt.depth).to(dev)
    model.load_state_dict(torch.load(opt.model_file, map_location=dev))
    model.eval()

    # robust full-stack read: some stages (splatted) have pages NOT in a series,
    # so a plain imread returns only the first frame -> read pages explicitly.
    with tifffile.TiffFile(opt.data_file) as _tf:
        _n = len(_tf.pages)
        mv = (_tf.asarray(key=range(_n)) if _n > 1 else _tf.asarray()).astype(np.float32)
    if opt.max_frames:
        mv = mv[:opt.max_frames]
    H0, W0 = mv.shape[1:]
    mvp, (py, px) = pad_to(mv, img_size)
    Tn = mvp.shape[0]
    out = mvp.copy()                                          # first/last k copied through
    mvt = torch.from_numpy((mvp - mean) / std)

    centers = list(range(k, Tn - k))
    with torch.no_grad():
        for s in range(0, len(centers), opt.batch_size):
            batch_t = centers[s:s + opt.batch_size]
            ctx = []
            for t in batch_t:
                idx = list(range(t - k, t)) + list(range(t + 1, t + 1 + k))
                ctx.append(mvt[idx])
            ctx = torch.stack(ctx).unsqueeze(2).to(dev)       # (B,2k,1,H,W)
            pred = model(ctx).squeeze(1).cpu().numpy()        # (B,H,W) normalized
            for bi, t in enumerate(batch_t):
                out[t] = pred[bi] * std + mean
            if s % (opt.batch_size * 20) == 0:
                print(f"  {s}/{len(centers)}", flush=True)

    out = out[:, py:py + H0, px:px + W0]                      # crop back
    os.makedirs(os.path.dirname(opt.output_file), exist_ok=True)
    tifffile.imwrite(opt.output_file, out.astype(np.float32))
    print("saved", opt.output_file, out.shape)


if __name__ == "__main__":
    main()

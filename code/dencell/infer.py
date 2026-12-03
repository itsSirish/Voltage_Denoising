"""Denoise a full movie with a trained SUPPORTFormer: slide a T=2k+1 window, predict each
center frame, copy the first/last k frames through, denormalize, crop to 150x382, save."""
import argparse, os, sys
import numpy as np
import torch
import tifffile

sys.path.insert(0, os.path.dirname(__file__))
from model import SUPPORTFormer
from dataset import pad_to, window_frames


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data_file", required=True)
    ap.add_argument("--model_file", required=True)
    ap.add_argument("--norm", required=True)
    ap.add_argument("--output_file", required=True)
    ap.add_argument("--batch_size", type=int, default=16)
    ap.add_argument("--max_frames", type=int, default=0)
    ap.add_argument("--img_size", default="",
                    help="H,W override for the model geometry. A --crop-trained checkpoint stores "
                         "the CROP size in norm.npz (e.g. 128,128) but must be run on the full "
                         "frame. With --shared_query the only size-dependent tensors are the FIXED "
                         "sin-cos buffers pos_sp/dec_pos_sp, which the constructor regenerates at "
                         "the new size, so they are dropped from the checkpoint on load. Empty = "
                         "use norm.npz's img_size (every pre-2026-08-20 checkpoint).")
    opt = ap.parse_args()
    dev = "cuda" if torch.cuda.is_available() else "cpu"

    z = np.load(opt.norm, allow_pickle=True)
    mean, std, k = float(z["mean"]), float(z["std"]), int(z["k"])
    img_size = tuple(int(v) for v in z["img_size"])
    trained_img_size = img_size
    if opt.img_size:
        img_size = tuple(int(v) for v in opt.img_size.replace(",", " ").split())
    shared_query = bool(z["shared_query"]) if "shared_query" in z.files else False
    T = 2 * k + 1
    causal = bool(z["causal"]) if "causal" in z.files else False
    arch = str(z["arch"]) if "arch" in z.files else "v1"
    if arch == "v3c":
        from model_v3_convdec import SUPPORTFormerV3ConvDec
        model = SUPPORTFormerV3ConvDec(in_channels=T, img_size=img_size, patch=int(z["patch"]),
                                       dim=int(z["dim"]), depth=int(z["depth_tf"]), heads=int(z["heads"]),
                                       backbone=str(z["backbone"]) if "backbone" in z.files else "joint",
                                       use_spike=bool(z["spike_head"]) if "spike_head" in z.files else False,
                                       laine_ch=int(z["laine_ch"]),
                                       center_mode=str(z["center_mode"]) if "center_mode" in z.files else "blind",
                                       residual_scale=float(z["residual_scale"]) if "residual_scale" in z.files else 0.25).to(dev)
    elif arch == "v3":
        from model_v3 import SUPPORTFormerV3
        model = SUPPORTFormerV3(in_channels=T, img_size=img_size, patch=int(z["patch"]),
                                dim=int(z["dim"]), depth=int(z["depth_tf"]), heads=int(z["heads"]),
                                backbone=str(z["backbone"]) if "backbone" in z.files else "joint",
                                use_spike=bool(z["spike_head"]) if "spike_head" in z.files else False,
                                laine_ch=int(z["laine_ch"]),
                                center_mode=str(z["center_mode"]) if "center_mode" in z.files else "blind",
                                residual_scale=float(z["residual_scale"]) if "residual_scale" in z.files else 0.25,
                                bs_radius=int(z["bs_radius"]) if "bs_radius" in z.files else 2,
                                shared_query=shared_query,
                                no_pos_sp=bool(z["no_pos_sp"]) if "no_pos_sp" in z.files else False,
                                laine_k=int(z["laine_k"]) if "laine_k" in z.files else 3,
                                laine_k1=int(z["laine_k1"]) if "laine_k1" in z.files else 0).to(dev)
    elif arch == "v2":
        from model_v2 import SUPPORTFormerV2
        model = SUPPORTFormerV2(in_channels=T, img_size=img_size, patch=int(z["patch"]),
                                dim=int(z["dim"]), depth=int(z["depth_tf"]), heads=int(z["heads"]),
                                laine_ch=int(z["laine_ch"])).to(dev)
    else:
        model = SUPPORTFormer(in_channels=T, img_size=img_size, patch=int(z["patch"]),
                              dim=int(z["dim"]), depth_tf=int(z["depth_tf"]), heads=int(z["heads"]),
                              bs_size=int(z["bs_size"])).to(dev)
    sd = torch.load(opt.model_file, map_location=dev)
    own = model.state_dict()
    dropped = [k for k, v in sd.items() if k in own and tuple(own[k].shape) != tuple(v.shape)]
    if dropped:
        # Only the fixed sin-cos position BUFFERS may differ; anything learned differing is a bug.
        learned = [k for k in dropped if k not in ("pos_sp", "dec_pos_sp", "pos_tp", "dec_pos_tp")]
        if learned:
            raise ValueError(f"checkpoint has LEARNED tensors of the wrong shape for img_size="
                             f"{img_size}: {learned}. Trained at {trained_img_size}; a non-shared "
                             f"query cannot be resized -- retrain with --shared_query or infer at "
                             f"the training size.")
        print(f"[infer] img_size {trained_img_size} -> {img_size}; regenerated sin-cos buffers "
              f"{sorted(dropped)}", flush=True)
        sd = {k: v for k, v in sd.items() if k not in dropped}
    missing, unexpected = model.load_state_dict(sd, strict=False)
    if unexpected:
        raise ValueError(f"unexpected keys in checkpoint: {sorted(unexpected)}")
    model.eval()

    with tifffile.TiffFile(opt.data_file) as tf:
        n = len(tf.pages)
        mv = (tf.asarray(key=range(n)) if n > 1 else tf.asarray()).astype(np.float32)
    if opt.max_frames:
        mv = mv[:opt.max_frames]
    H0, W0 = mv.shape[1:]
    mvp, (py, px) = pad_to(mv, img_size)
    Tn = mvp.shape[0]
    out = mvp.copy()                                  # first/last k (causal: first 2k) copied through
    mvt = torch.from_numpy((mvp - mean) / std)

    centers = list(range(2 * k, Tn)) if causal else list(range(k, Tn - k))
    if causal:
        print(f"[infer] CAUSAL model: frame t from t-{2 * k}..t-1 and t", flush=True)
    with torch.no_grad():
        for s in range(0, len(centers), opt.batch_size):
            bt = centers[s:s + opt.batch_size]
            win = torch.stack([mvt[window_frames(t, k, causal)] for t in bt]).to(dev)    # (B,T,H,W)
            pred = model(win).squeeze(1).cpu().numpy()                       # (B,H,W) normalized
            for bi, t in enumerate(bt):
                out[t] = pred[bi] * std + mean
            if s % (opt.batch_size * 20) == 0:
                print(f"  {s}/{len(centers)}", flush=True)

    out = out[:, py:py + H0, px:px + W0]
    os.makedirs(os.path.dirname(opt.output_file), exist_ok=True)
    tifffile.imwrite(opt.output_file, out.astype(np.float32))
    print("saved", opt.output_file, out.shape)


if __name__ == "__main__":
    main()

"""
Windowed dataset for the MAE-ST center-frame denoiser.

Each sample = (context, target):
  context: (T=2k, 1, H, W)  the frames {t-k..t-1, t+1..t+k}  (center EXCLUDED)
  target : (1, H, W)        the noisy center frame t

LAZY loading: frames are read on demand with tifffile (per-worker handle cache),
so training on all ~72 trials does NOT hold ~40GB of movies in RAM. Movies are
normalized with a single global mean/std (estimated from a frame subsample,
stored so inference can invert it). Frames are padded from 150x382 to a
patch-divisible size (default 160x384) and cropped back at inference.

Reads from the main acquisition dir, filtered by acquisition number + stage:
  splatted             -> *<acq>_splatted.tif
  splatted_aligned     -> *<acq>_splatted_aligned.tif
  aligned_to_session   -> *<acq>_splatted_aligned_to_session.tif
"""
import glob, os
import numpy as np
import torch
import tifffile
from torch.utils.data import Dataset

DATA_ROOT = "/scratch/sd5963/voltage_denoising_2026/data"
STAGE_SUFFIX = {
    "splatted": "_splatted.tif",
    "splatted_aligned": "_splatted_aligned.tif",
    "aligned_to_session": "_splatted_aligned_to_session.tif",
}


def pad_to(a, hw):
    """pad (...,H,W) up to hw with edge padding; return padded + (py,px) offsets."""
    H, W = a.shape[-2:]; Ht, Wt = hw
    py, px = (Ht - H), (Wt - W)
    top, left = py // 2, px // 2
    pad = [(0, 0)] * (a.ndim - 2) + [(top, py - top), (left, px - left)]
    return np.pad(a, pad, mode="edge"), (top, left)


def _list_files(stage, acqs):
    # exact-suffix glob so 'splatted' doesn't also grab 'splatted_aligned'/'_to_session'
    suf = STAGE_SUFFIX[stage]
    files = [f for f in sorted(glob.glob(os.path.join(DATA_ROOT, "*" + suf)))
             if os.path.basename(f).endswith(suf) and os.path.getsize(f) > 1e5]
    if acqs:
        acqset = {f"{int(a):05d}" if str(a).isdigit() else str(a) for a in acqs}
        files = [f for f in files
                 if any(f"_{a}_" in os.path.basename(f) for a in acqset)]
    return files


# spatial blind-spot donor offsets: Chebyshev distance in [2,4]. EXCLUDES the 1px
# ring because the noise gate found spatial noise is 1px-correlated -> a 1px donor
# would leak the masked pixel's own noise (~25%) and the loss would reward noise-copying.
_DONOR_OFFSETS = np.array([(dy, dx) for dy in range(-4, 5) for dx in range(-4, 5)
                           if 2 <= max(abs(dy), abs(dx)) <= 4], dtype=np.int64)


class VoltageWindowDataset(Dataset):
    def __init__(self, stage="aligned_to_session", k=4, img_size=(160, 384),
                 acqs=None, max_frames=0, stat_stride=50,
                 multitask=False, mask_frac=0.015):
        self.k = k; self.T = 2 * k; self.img_size = img_size
        self.stage = stage; self.max_frames = max_frames
        self.multitask = multitask; self.mask_frac = mask_frac
        self.files = _list_files(stage, acqs)
        assert self.files, f"no tifs for stage={stage} acqs={acqs} under {DATA_ROOT}"

        self.nframes, self.index = [], []
        samp = []
        for fi, f in enumerate(self.files):
            with tifffile.TiffFile(f) as tf:
                n = len(tf.pages)
                if max_frames:
                    n = min(n, max_frames)
                self.nframes.append(n)
                # subsample frames for global mean/std
                keys = list(range(0, n, stat_stride))
                arr = tf.asarray(key=keys).astype(np.float32)
            samp.append(arr.ravel())
            for t in range(k, n - k):
                self.index.append((fi, t))
        self.offsets = [pad_to(np.zeros((1, 150, 382), np.float32), img_size)[1]] * len(self.files)
        cat = np.concatenate(samp)
        self.mean = float(cat.mean()); self.std = float(cat.std() + 1e-6)
        self._tf = {}   # per-worker lazy handle cache (empty at fork)
        print(f"[dataset] {stage}: {len(self.files)} movies, {len(self.index)} samples, "
              f"mean={self.mean:.2f} std={self.std:.2f}, img={img_size}, T={self.T}", flush=True)

    def _handle(self, fi):
        tf = self._tf.get(fi)
        if tf is None:
            tf = tifffile.TiffFile(self.files[fi])
            self._tf[fi] = tf
        return tf

    def __len__(self):
        return len(self.index)

    def __getitem__(self, i):
        fi, t = self.index[i]
        k = self.k
        tf = self._handle(fi)
        block = tf.asarray(key=list(range(t - k, t + k + 1))).astype(np.float32)  # (2k+1,150,382)
        block, (py, px) = pad_to(block, self.img_size)                            # (2k+1,H,W)
        block = (block - self.mean) / self.std
        ctx = np.concatenate([block[:k], block[k + 1:]], axis=0)                  # drop center
        tgt = block[k]
        if not self.multitask:
            return torch.from_numpy(ctx).unsqueeze(1), torch.from_numpy(tgt).unsqueeze(0)

        # MULTI-TASK spatial regime: build a blind-spotted copy of the center frame.
        # A random subset of pixels (in the unpadded 150x382 region) is replaced by a
        # donor pixel >=2px away, and `smask` flags them. The model sees `center_in`
        # (true value hidden at masked pixels) and the spatial loss is scored ONLY at
        # `smask` -> it must infer those pixels from spatial+temporal context (spikes).
        H, W = tgt.shape
        center_in = tgt.copy()
        smask = np.zeros((H, W), dtype=bool)
        rng = np.random.default_rng((i * 2654435761) & 0xFFFFFFFF)
        M = max(1, int(self.mask_frac * 150 * 382))
        ys = rng.integers(py, py + 150, size=M)
        xs = rng.integers(px, px + 382, size=M)
        off = _DONOR_OFFSETS[rng.integers(0, len(_DONOR_OFFSETS), size=M)]
        yd = np.clip(ys + off[:, 0], 0, H - 1)
        xd = np.clip(xs + off[:, 1], 0, W - 1)
        center_in[ys, xs] = tgt[yd, xd]
        smask[ys, xs] = True
        return (torch.from_numpy(ctx).unsqueeze(1), torch.from_numpy(tgt).unsqueeze(0),
                torch.from_numpy(center_in).unsqueeze(0), torch.from_numpy(smask).unsqueeze(0))

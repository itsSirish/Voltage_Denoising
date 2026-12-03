"""Windowed dataset for SUPPORTFormer. Each sample = a T=2k+1 frame window (center incl.).
The model splits it internally (neighbors -> transformer, center -> hole-conv blind spot);
the training target is the (noisy) center frame itself, which is unbiased because the
prediction can't see it. Lazy per-worker tif handles -> low RAM over many movies.
Global mean/std from a strided frame subsample, saved for inference."""
import glob, os
import numpy as np
import torch
import tifffile
from torch.utils.data import Dataset

# sd5963 share is gone; data was copied into the project. Override with VD_DATA_ROOT.
DATA_ROOT = os.environ.get("VD_DATA_ROOT", "/scratch/vsp7230/Voltage_Denoising/data")
STAGE_SUFFIX = {
    "splatted": "_splatted.tif",
    "splatted_aligned": "_splatted_aligned.tif",
    "aligned_to_session": "_splatted_aligned_to_session.tif",
    # alternate recon kernels (per-acq stacks symlinked into DATA_ROOT as
    # recon_<acq>_<kernel>.tif by recon/jobs/sf_recon_train.sbatch) for the recon x model sweep
    "kriging": "_kriging.tif",
    "idw": "_idw.tif",
    "nearest": "_nearest.tif",
    # notch (60/120/180 Hz mains) + de-cardio (0.8-8 Hz common-mode) cleaned kriging recon
    "kriging_clean": "_kriging_clean.tif",
    "adaptive": "_adaptive.tif",
    "adaptive_sharp": "_adaptive_sharp.tif",
    # adaptive_yfloor recon (vertical bandwidth floor, hymin=0.65) + sy4 EOD gain — the run12 banding fix
    "adaptive_yfloor": "_adaptive_yfloor.tif",
    "adaptive_sharp_mc": "_adaptive_sharp_mc.tif",
    "adaptive_sharp_mc_dt440_med5": "_adaptive_sharp_mc_dt440_med5.tif",
}


def pad_to(a, hw):
    H, W = a.shape[-2:]; Ht, Wt = hw
    py, px = (Ht - H), (Wt - W)
    top, left = py // 2, px // 2
    pad = [(0, 0)] * (a.ndim - 2) + [(top, py - top), (left, px - left)]
    return np.pad(a, pad, mode="edge"), (top, left)


def _ceil_mult(v, m=16):
    return int(np.ceil(v / m) * m)


def window_frames(t, k, causal=False):
    """Frame indices of the window for centre frame t, in MODEL SLOT order (target at slot k).

    symmetric (default, every run before 2026-11-01): t-k .. t+k.
    causal: the 2k frames BEFORE t, no future frame. Slots 0..k-1 hold t-2k..t-k-1, slot k holds
    t, slots k+1..2k hold t-k..t-1. The model drops slot k from its context, so the temporal branch
    sees t-2k..t-1 in time order with the same T, positional codes and compute as the symmetric
    model; only the meaning of the context changes (past only = can run as frames arrive)."""
    if not causal:
        return list(range(t - k, t + k + 1))
    past = list(range(t - 2 * k, t))
    return past[:k] + [t] + past[k:]


def slot_lags(k, causal=False):
    """|time offset| of each window slot from the target frame (slot k -> 0)."""
    if not causal:
        return [abs(j - k) for j in range(2 * k + 1)]
    return [2 * k - j if j < k else (0 if j == k else 2 * k - j + 1) for j in range(2 * k + 1)]


def _list_files(stage, acqs):
    suf = STAGE_SUFFIX[stage]
    files = [f for f in sorted(glob.glob(os.path.join(DATA_ROOT, "*" + suf)))
             if os.path.basename(f).endswith(suf) and os.path.getsize(f) > 1e5]
    if acqs:
        acqset = {f"{int(a):05d}" if str(a).isdigit() else str(a) for a in acqs}
        files = [f for f in files if any(f"_{a}_" in os.path.basename(f) for a in acqset)]
    return files


class VoltageWindowDataset(Dataset):
    """Set `crop` and/or `augment` to train on random square patches with D4 augmentation.

    WHY (measured 2026-08-19, archive/docs/reports/POSITION_AND_MASK_AUDIT_20260819.md).  With the
    default (crop=None, augment=False) every sample is the WHOLE padded frame, so the model
    sees one identical spatial layout 8,784 times per epoch while carrying a learned
    per-absolute-position decoder query.  Roll the input 4 px, denoise, roll back and the
    TimeSformer branch's output changes by 63% relative RMS (the convolutional branch: 1.3%).
    Patch-ALIGNED shifts are WORSE than unaligned ones, so it is position memorisation, not
    patch-grid aliasing.  It is also why n_sp is 240/384/360/492 across our four FOVs and a
    checkpoint cannot even LOAD on a different one.

    `crop=128` takes a random 128x128 window whose origin is uniform over the CONTENT region,
    so no padding is ever included and the whole crop is valid -- which is why train.py can set
    vy=vx=slice(None) in patch mode.  `augment=True` applies one of the 8 dihedral (D4)
    transforms to the whole (T,H,W) block, identically across time so nothing temporal moves.
    Crops must be SQUARE for the rot90 elements to preserve shape.

    Upstream SUPPORT trains on random 128x128 patches with flips and rotations and runs 500
    epochs without overfitting; we have never done any spatial augmentation at all.

    __getitem__ returns the bare (T,H,W) tensor in the legacy path, and (block, meta) in patch
    mode, where meta = [y0, x0, k_rot, flip] in CONTENT coordinates so the caller can apply the
    identical crop+transform to a mask.
    """

    def __init__(self, stage="splatted_aligned", k=4, img_size=None,
                 acqs=None, max_frames=0, stat_stride=50, crop=None, augment=False, causal=False):
        self.k = k; self.T = 2 * k + 1
        self.causal = bool(causal)              # see window_frames
        self.crop = int(crop) if crop else None
        self.augment = bool(augment)
        self.files = _list_files(stage, acqs)
        assert self.files, f"no tifs for stage={stage} acqs={acqs} under {DATA_ROOT}"
        # content (native frame) size from the data; img_size = next multiple of 16
        # (so old 150x382 -> 160x384 exactly, new 210x546 -> 224x560). Auto-derive
        # unless an explicit img_size is passed.
        with tifffile.TiffFile(self.files[0]) as tf0:
            ch, cw = tf0.pages[0].shape[-2:]
        self.content_hw = (int(ch), int(cw))
        self.img_size = img_size if img_size is not None else (_ceil_mult(ch), _ceil_mult(cw))
        img_size = self.img_size
        self.nframes, self.index = [], []
        samp = []
        for fi, f in enumerate(self.files):
            with tifffile.TiffFile(f) as tf:
                n = len(tf.pages)
                if max_frames:
                    n = min(n, max_frames)
                self.nframes.append(n)
                arr = tf.asarray(key=list(range(0, n, stat_stride))).astype(np.float32)
            samp.append(arr.ravel())
            for t in (range(2 * k, n) if self.causal else range(k, n - k)):
                self.index.append((fi, t))
        self.offsets = pad_to(np.zeros((1, self.content_hw[0], self.content_hw[1]), np.float32), img_size)[1]
        cat = np.concatenate(samp)
        self.mean = float(cat.mean()); self.std = float(cat.std() + 1e-6)
        self._tf = {}
        if self.crop:
            ch, cw = self.content_hw
            if self.crop > min(ch, cw):
                raise ValueError(f"crop={self.crop} does not fit content {self.content_hw}")
        print(f"[dataset] {stage}: {len(self.files)} movies, {len(self.index)} samples, "
              f"mean={self.mean:.2f} std={self.std:.2f}, img={img_size}, T={self.T}"
              + (f", crop={self.crop}x{self.crop}" if self.crop else "")
              + (", D4 augment" if self.augment else "")
              + (", CAUSAL (past 2k frames only)" if self.causal else ""), flush=True)

    def _handle(self, fi):
        tf = self._tf.get(fi)
        if tf is None:
            tf = tifffile.TiffFile(self.files[fi]); self._tf[fi] = tf
        return tf

    def __len__(self):
        return len(self.index)

    def __getitem__(self, i):
        fi, t = self.index[i]; k = self.k
        block = self._handle(fi).asarray(key=window_frames(t, k, self.causal)).astype(np.float32)
        if self.crop is None:
            block, _ = pad_to(block, self.img_size)
            block = (block - self.mean) / self.std
            return torch.from_numpy(block)        # (T, H, W); center = block[k]

        # ---- patch mode: crop from the CONTENT, never from the padding ----------
        c = self.crop
        ch, cw = self.content_hw
        y0 = int(np.random.randint(0, ch - c + 1))
        x0 = int(np.random.randint(0, cw - c + 1))
        block = block[:, y0:y0 + c, x0:x0 + c]
        kr, fl = 0, 0
        if self.augment:
            kr = int(np.random.randint(0, 4))
            fl = int(np.random.randint(0, 2))
            if kr:
                block = np.rot90(block, kr, axes=(1, 2))
            if fl:
                block = block[:, :, ::-1]
        block = (np.ascontiguousarray(block) - self.mean) / self.std
        meta = np.array([y0, x0, kr, fl], np.int64)
        return torch.from_numpy(block), torch.from_numpy(meta)


def apply_d4(a, kr: int, fl: int):
    """The SAME transform __getitem__ applied, for a mask. a: (..., H, W) torch tensor."""
    if kr:
        a = torch.rot90(a, kr, dims=(-2, -1))
    if fl:
        a = torch.flip(a, dims=(-1,))
    return a


def invert_d4(a, kr: int, fl: int):
    """Undo apply_d4, so a prediction made on a transformed input can be compared in place."""
    if fl:
        a = torch.flip(a, dims=(-1,))
    if kr:
        a = torch.rot90(a, -kr, dims=(-2, -1))
    return a

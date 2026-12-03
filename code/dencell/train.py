"""Self-supervised training for SUPPORTFormer. Predict the (noisy) center frame from its
window; the blind spot makes the noisy center an unbiased target. Loss = 0.5*L1 + 0.5*L2 on
the valid (unpadded) region. AdamW + cosine + AMP + grad-clip + non-finite-step skip +
resumable last.ckpt (survives SLURM preemption)."""
import argparse, os, sys, time
import numpy as np
import torch
import torch.nn.functional as F
import torch.distributed as dist
import tifffile
from torch.utils.data import DataLoader
from torch.utils.data.distributed import DistributedSampler
from torch.nn.parallel import DistributedDataParallel as DDP

sys.path.insert(0, os.path.dirname(__file__))
from model import SUPPORTFormer
from dataset import VoltageWindowDataset, slot_lags

# median(|N(0,1)|).  Converting a MEDIAN of a half-normal magnitude into a sigma is
# the whole content of the --saliency_k fix; see that flag's help text.
HALF_NORMAL_MEDIAN = 0.6744897501960817


def _init_distributed():
    """Init torch.distributed if launched under torchrun. No-op single-GPU path
    (LOCAL_RANK unset) -> returns (0, 1, 0, True) without touching dist."""
    lr = os.environ.get("LOCAL_RANK")
    if lr is None:
        return 0, 1, 0, True
    local_rank = int(lr)
    global_rank = int(os.environ.get("RANK", "0"))
    world = int(os.environ.get("WORLD_SIZE", "1"))
    if torch.cuda.is_available():
        torch.cuda.set_device(local_rank)
    if not dist.is_initialized():
        from datetime import timedelta
        backend = "nccl" if torch.cuda.is_available() else "gloo"
        dist.init_process_group(backend=backend, timeout=timedelta(minutes=30))
    return local_rank, world, global_rank, (global_rank == 0)


class _CoverBalancedSampler(torch.utils.data.Sampler):
    """[2026-11-13] Each consecutive group of batch_size indices holds round(frac*batch_size) spike windows and the rest quiet
    windows. Both pools are walked through shuffled permutations WITHOUT replacement; a pool is reshuffled only when used up, and
    the position carries over between epochs, so every quiet window is seen before any is repeated. The DataLoader batches
    consecutive sampler indices (no drop_last needed: the length is a multiple of batch_size)."""
    def __init__(self, flags, frac, batch_size):
        self.ev, self.q = np.flatnonzero(flags), np.flatnonzero(~np.asarray(flags, bool))
        if len(self.ev) == 0 or len(self.q) == 0:
            raise ValueError("cover sampler needs spike and quiet windows")
        self.bs = int(batch_size); self.ns = max(1, min(self.bs - 1, int(round(frac * self.bs))))
        self.n = (len(flags) // self.bs) * self.bs; self.rng = np.random.default_rng()
        self.pool = {"e": [self.rng.permutation(self.ev), 0], "q": [self.rng.permutation(self.q), 0]}

    def _take(self, key, k):
        src = self.ev if key == "e" else self.q; out = []
        while k > 0:
            perm, c = self.pool[key]
            if c >= len(perm):
                perm, c = self.rng.permutation(src), 0
            m = min(k, len(perm) - c); out.extend(perm[c:c + m].tolist()); self.pool[key] = [perm, c + m]; k -= m
        return out

    def __iter__(self):
        for _ in range(self.n // self.bs):
            b = self._take("e", self.ns) + self._take("q", self.bs - self.ns)
            self.rng.shuffle(b)
            yield from b

    def __len__(self):
        return self.n


def _unwrap(m):
    return m.module if isinstance(m, DDP) else m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", default="splatted_aligned")
    ap.add_argument("--acqs", default="", help="comma-sep acqs to TRAIN on; empty=all")
    ap.add_argument("--k", type=int, default=4)
    ap.add_argument("--epochs", type=int, default=12)
    ap.add_argument("--batch_size", type=int, default=8)
    ap.add_argument("--lr", type=float, default=2e-4)
    ap.add_argument("--patch", type=int, default=16)
    ap.add_argument("--dim", type=int, default=256)
    ap.add_argument("--depth_tf", type=int, default=4)
    ap.add_argument("--heads", type=int, default=8)
    ap.add_argument("--bs_size", type=int, default=3, help="v1 blind-spot size (>=3: noise is ~1px-correlated)")
    ap.add_argument("--arch", default="v1", choices=["v1", "v2", "v3", "v3c"],
                    help="v1=hole-conv+small tf; v2=Laine+ViT-Base (fused, jittery); "
                         "v3=ViT-style temporal query-decoder, smooth output (spatial spike head optional/gated); "
                         "v3c=v3 with a CONV DECODER (dense, grid-free output -> kills patch-seam jitter)")
    ap.add_argument("--spike_head", action="store_true",
                    help="v3: enable the gated Laine spike residual (default off = smooth first)")
    ap.add_argument("--backbone", default="joint", choices=["joint", "factorized", "unet"],
                    help="v3 encoder: joint=ViT (T*N attention); factorized=TimeSformer (divided space-time)")
    ap.add_argument("--pretrained", action="store_true", help="v2: warm-start Stream A from VideoMAE")
    ap.add_argument("--center_mode", default="blind",
                    choices=["blind", "residual", "gated", "adaptive_window", "spatial_blind"],
                    help="v3 center-frame fusion; non-blind modes use sparse center corruption")
    ap.add_argument("--bs_radius", type=int, default=2,
                    help="spatial_blind exclusion radius; 2 excludes the measured lag-1 noise ring")
    ap.add_argument("--center_mask_prob", type=float, default=0.0,
                    help="probability of replacing a center pixel from a nearby pixel during training")
    ap.add_argument("--center_event_mask_boost", type=float, default=0.0,
                    help="add up to this much masking probability on spatially coherent positive "
                         "event pixels; keeps surrounding same-frame pixels visible")
    ap.add_argument("--event_roistack", default="",
                    help="ROI masks for event-balanced window sampling")
    ap.add_argument("--event_source", choices=("roi", "fullframe"), default="roi",
                    help="event-balanced sampler source. fullframe uses no masks: it ranks "
                         "5x5-coherent center-vs-context deviations independently per movie")
    ap.add_argument("--event_fraction", type=float, default=0.0,
                    help="fraction of sampled windows near ROI-coherent events; 0 disables balancing")
    ap.add_argument("--event_threshold", type=float, default=4.5)
    ap.add_argument("--event_repeat", type=int, default=0,
                    help="instead of the 50/50 draw: every window once per epoch plus each spike window N extra times "
                         "(needs --event_fraction > 0 to build the spike flags; the fraction itself is then unused)")
    ap.add_argument("--event_cover", type=float, default=0.0,
                    help="[2026-11-13] >0: every batch is exactly this fraction spike windows AND every quiet window is used once "
                         "before any repeats (shuffled, no replacement, continuing across epochs; spike windows cycled the same way). "
                         "Epoch length = number of windows, i.e. the same steps as the 50/50 draw. Needs --event_fraction > 0 to build "
                         "the spike flags; overrides --event_repeat. 0 = off (every earlier run).")
    ap.add_argument("--saliency_time", type=int, default=0,
                    help="[2026-11-13, prof: weight the spike score in time too] J > 0: the 5x5 spike saliency of the target frame t "
                         "becomes max over |j| <= J of 0.5^|j| x saliency of frame t+j (frame t+j vs the mean of the other context "
                         "frames), so frames just before/after a spike (rise, trough) are also up-weighted in L_pix and in the cell "
                         "terms' event weights. Symmetric windows only. 0 = off (every earlier run).")
    ap.add_argument("--event_radius", type=int, default=2)
    ap.add_argument("--event_top_fraction", type=float, default=0.01,
                    help="fullframe sampler: top fraction of coherent-transient frames per movie")
    ap.add_argument("--event_topk", type=int, default=128,
                    help="fullframe sampler: number of strongest 5x5-coherent pixels in frame score")
    ap.add_argument("--roi_trace_w", type=float, default=0.0,
                    help="weight for matching low-noise ROI-mean center traces")
    ap.add_argument("--roi_amp_w", type=float, default=0.0,
                    help="weight for matching ROI event amplitude relative to temporal context")
    ap.add_argument("--split_cell_terms", type=float, default=0.0,
                    help="[2026-11-11] cell-level blind spot for the ROI trace/amp terms. Fraction of samples in which every "
                         "ROI is split by a random-phase checkerboard of --split_tile px tiles: half A (inside the ROIs, dilated "
                         "--split_guard px) is replaced in the CENTER frame by the mean of the context frames, and the ROI terms "
                         "of that sample are computed on half A only. The prediction for half A still sees half B (spike evidence) "
                         "but none of half A's own frame-t noise, so the cell-average target cannot be fitted by copying noise. "
                         "Samples not selected get no ROI terms. 0 = off (every earlier run).")
    ap.add_argument("--split_two_pass", type=int, default=0,
                    help="[2026-11-11] 1 = leave the main input untouched (pixel loss as before) and compute the split-half ROI "
                         "terms on a SECOND forward pass of the selected samples with half A hidden (no train/test input shift).")
    ap.add_argument("--split_tile", type=int, default=16)
    ap.add_argument("--split_guard", type=int, default=4)
    ap.add_argument("--roi_event_boost", type=float, default=8.0,
                    help="extra ROI-trace weight on spatially coherent event samples")
    ap.add_argument("--roi_weightstack", default="",
                    help="(n_roi,H,W) per-pixel weights for the ROI trace/amp terms in place of "
                         "the uniform mask average (e.g. lab correlation weights from "
                         "archive/experiments/1_final_model/2026-10-28_v1_frame_rates/scripts/score/fit_lab_weights.py). Masked by the ROI and "
                         "renormalised per ROI; the event sampler still uses the binary masks.")
    ap.add_argument("--pseudo_trace_w", type=float, default=0.0,
                    help="ROI-free trace loss using detached image-derived saliency as a soft mask")
    ap.add_argument("--pseudo_amp_w", type=float, default=0.0,
                    help="ROI-free event-amplitude loss relative to the temporal-context baseline")
    ap.add_argument("--pseudo_trace_topk", type=int, default=128,
                    help="number of salient pixels used to confidence-weight each pseudo trace")
    ap.add_argument("--context_dropout", type=float, default=0.0,
                    help="probability of replacing each context frame by the context mean")
    ap.add_argument("--causal", action="store_true",
                    help="PAST-ONLY window: the target frame t is predicted from t-2k..t-1 (no "
                         "future frame), so the model can run as frames are acquired. Same T, "
                         "positional codes and compute as the symmetric window; see "
                         "dataset.window_frames. Off = every run before 2026-11-01.")
    ap.add_argument("--variable_context", action="store_true",
                    help="randomly retain a symmetric context radius between 1 and k")
    ap.add_argument("--residual_scale", type=float, default=0.25,
                    help="maximum normalized center-branch correction")
    ap.add_argument("--spatial_pen", type=float, default=0.0,
                    help="penalise the MEAN SQUARE of the spatial_blind branch's contribution "
                         "to the output (0 = off = the behaviour every run before 2026-08-13). "
                         "The measured failure mode of this architecture is that training moves "
                         "the whole DC-gain budget out of the 8-frame temporal branch -- the only "
                         "part that can average independent noise -- and into the same-frame "
                         "spatial branch, which cannot. bg sigma then doubles while the training "
                         "loss keeps falling (corr -0.95 over 36 epochs). This term gives that "
                         "transfer a price. It is signal-safe in the sense that the temporal "
                         "branch is free to carry anything it can predict; only the same-frame "
                         "shortcut is taxed.")
    ap.add_argument("--spatial_pen_norm", choices=("l2", "l1"), default="l2",
                    help="norm used by --spatial_pen. l2 (default, = every run up to "
                         "2026-08-17) shrinks the spatial branch's contribution everywhere; "
                         "l1 is a sparsity prior -- it drives the contribution to EXACTLY zero "
                         "on background while leaving it free at events, which is the actual "
                         "goal (the branch is the only path that can carry a 1-frame spike, and "
                         "the only thing wrong with it is that it also injects same-frame noise "
                         "into the background). Coefficients are NOT comparable across the two.")
    ap.add_argument("--spatial_pen_event", type=float, default=-1.0,
                    help="if >=0, replace uniform spatial penalty by saliency-gated coefficients: "
                         "--spatial_pen on quiet pixels and this weaker value on coherent events")
    ap.add_argument("--freeze_temporal_epochs", type=int, default=0,
                    help="spatial_blind single-GPU runs: freeze the pretrained temporal branch for "
                         "the first N epochs so the fresh blind spatial/fusion path learns first")
    ap.add_argument("--stripe_w", type=float, default=0.0,
                    help="penalize coherent horizontal row bias in the predicted frame "
                         "(0 = off; useful for adaptive_sharp banding)")
    ap.add_argument("--stripe_kernel", type=int, default=15,
                    help="odd row-smoothing kernel for --stripe_w high-pass penalty")
    ap.add_argument("--laine_ch", type=int, default=48, help="v2: Laine blind-spot channels")
    ap.add_argument("--laine_k", type=int, default=3, help="[2026-12-02] v3 spatial branch: kernel size of every conv layer (3 = all runs before)")
    ap.add_argument("--laine_k1", type=int, default=0, help="[2026-12-02] v3 spatial branch: kernel size of layer 1 only (0 = same as --laine_k)")
    ap.add_argument("--spike_w", type=float, default=0.0,
                    help="event-weighting: upweight spatially-coherent transients (spikes) up to "
                         "(1+spike_w)x so the sealed blind spot must RECOVER them, not smooth them. "
                         "0 + l1_frac=0.5 == plain 0.5L1+0.5L2.")
    ap.add_argument("--saliency_k", type=float, default=-1.0,
                    help="THE CALIBRATION FIX. <=0 keeps the legacy behaviour: both event maps "
                         "threshold at 3 x the frame MEDIAN of their own magnitude. Measured on "
                         "run12 00017 (probe_saliency_calibration.py): for a half-normal the "
                         "median is 0.6745 sigma, so '3 x median' is a 2.09 SIGMA gate -- it "
                         "flags 5.5%% of pixels in 100%% of frames at enrichment 2.13x, while the "
                         "median true spike is 3.8 sigma. Set this to a positive k and the "
                         "threshold becomes k*sigma with sigma = median/0.6745, ramping to full "
                         "weight at 2k. Measured enrichment: k=3 -> 2.63x (1.06%% of pixels), "
                         "k=4 -> 3.06x (0.22%%), k=5 -> 3.53x (0.048%%). "
                         "This ALSO repairs the second, worse defect: the centre-masking map "
                         "took the median of a quantity already clamped at zero, and 54.2%% of "
                         "its values ARE zero, so the median was exactly 0.0, the scale "
                         "collapsed to 1e-6 and the map saturated -- 45.8%% of pixels flagged at "
                         "enrichment 1.009, i.e. CHANCE, pushing the centre-mask probability "
                         "from a nominal 0.15 to a mean of 0.31. With saliency_k > 0 the scale "
                         "is taken from the UNCLAMPED magnitude.")
    ap.add_argument("--crop", type=int, default=0,
                    help="train on random SQUARE crops of this size instead of the whole frame. "
                         "0 = legacy whole-frame. 128 is upstream SUPPORT's patch size. The crop "
                         "origin is uniform over the CONTENT region so no padding is ever seen, "
                         "and n_sp becomes (crop/patch)^2 -- the SAME number on every FOV, which "
                         "is what makes one checkpoint loadable on oldFOV/run11/run12/run16. "
                         "Requires --shared_query to be inferable at full frame size.")
    ap.add_argument("--augment", action="store_true",
                    help="random D4 (rot90 x flip) on each crop, applied identically across the "
                         "whole time window so nothing temporal moves. Off by default = every run "
                         "before 2026-08-20, none of which had ANY spatial augmentation.")
    ap.add_argument("--shared_query", action="store_true",
                    help="collapse the decoder's learned per-absolute-position query "
                         "(1, n_sp, dec_dim) to ONE vector broadcast everywhere. Position is then "
                         "carried only by the FIXED sin-cos dec_pos_sp, so the decoder is "
                         "translation-equivariant by construction and size-independent. This is "
                         "the only learned per-position parameter in the model and the measured "
                         "home of the 63%%-at-4px position memorisation.")
    ap.add_argument("--no_pos_sp", action="store_true",
                    help="drop the ABSOLUTE spatial sin-cos position codes from the encoder and "
                         "decoder, keeping the temporal ones. Makes the transformer branch "
                         "translation-equivariant by construction. See model_v3.py.")
    ap.add_argument("--gain_w", type=float, default=0.0,
                    help="SCALE-equivariance (FAST's L_SC), the anti-flattening constraint: "
                         "f(m + a*(x-m)) must equal m + a*(f(x)-m). A flattener maps EVERY event "
                         "amplitude to the same baseline, so it violates this maximally. Unlike "
                         "roi_amp this constrains the FUNCTION, not the sample weighting, so it "
                         "cannot be drowned out by the 86.7%-of-loss recon term. Costs one extra "
                         "forward pass. Note --selfcon_w is a different thing (D4 ROTATION "
                         "consistency); this is gain.")
    ap.add_argument("--gain_lo", type=float, default=0.5,
                    help="low end of the log-uniform gain draw for --gain_w")
    ap.add_argument("--gain_hi", type=float, default=2.0,
                    help="high end of the log-uniform gain draw for --gain_w")
    ap.add_argument("--gain_every", type=int, default=1,
                    help="apply --gain_w every N steps (>1 amortises the extra forward pass)")
    ap.add_argument("--selfcon_w", type=float, default=0.0,
                    help="SELF-CONSTRAINT / equivariance penalty, after SN2N (Qu et al., Nat "
                         "Methods 21:1895, 2024), whose ablation credits their version with "
                         "+7.1 dB PSNR / +0.19 SSIM. Denoise the sample, denoise a D4-transformed "
                         "copy of the SAME sample, un-transform, and penalise the disagreement in "
                         "units of the per-sample noise floor. Two views for free from --augment, "
                         "no masks, no second dataset. It penalises exactly the quantity the "
                         "shift-equivariance probe measures. Costs one extra forward pass. "
                         "Requires --crop (the input must be square to rotate).")
    ap.add_argument("--roi_subset", default="",
                    help="comma-separated ROI indices (0-based) to keep in the SAMPLER and the "
                         "roi_trace/roi_amp losses. Empty = all. The MEMORISATION DIAGNOSTIC: "
                         "train on half the ROIs and measure amplitude on the half the loss "
                         "never saw. --flicker_w deliberately keeps the FULL roistack, so the "
                         "background definition does not change with the subset and the only "
                         "variable is which cells the loss knows about.")
    ap.add_argument("--l1_frac", type=float, default=0.5,
                    help="recon loss = l1_frac*L1 + (1-l1_frac)*L2 (higher = more spike-preserving)")
    ap.add_argument("--roi_recon_w", type=float, default=1.0,
                    help="multiplier on the RECON weight for pixels inside the ROI union "
                         "(1.0 = every run before 2026-08-28). 0.0 removes the recon term "
                         "inside cells entirely: [[flattening-is-the-l2-optimum]] says the "
                         "per-pixel recon term IS what drives a centre-blind model to "
                         "E[x|context] = baseline, so deleting it where the spikes are "
                         "leaves amplitude to the spatial_blind branch and spends the loss "
                         "on background only. Requires --event_roistack.")
    ap.add_argument("--roi_recon_dilate", type=int, default=0,
                    help="dilate the ROI union by this many px before applying --roi_recon_w")
    ap.add_argument("--halo_pen", type=float, default=0.0,
                    help="[2026-11-23] anti-flash: extra L2 price on the spatial (y-hat HF) contribution in a ring "
                         "OUTSIDE the event_roistack footprints (dilate by --halo_outer minus dilate by --halo_inner). "
                         "Targets the NMF 'flash' (spike brightness painted around the cell). Full frames only.")
    ap.add_argument("--halo_inner", type=int, default=2, help="ring starts this many px outside the footprint union")
    ap.add_argument("--halo_outer", type=int, default=12, help="ring ends this many px outside the footprint union")
    ap.add_argument("--flicker_w", type=float, default=0.0,
                    help="penalty on spatially COHERENT deviation of the prediction from its own "
                         "temporal baseline, BACKGROUND pixels only. Targets the failure measured "
                         "2026-08-18: with training the model builds frame-to-frame structure "
                         "correlated out to 16-24 px, where raw sensor noise dies by 3 px. "
                         "Background has no events, so any coherent deviation there is invented. "
                         "Expressed in units of the per-sample noise floor, so it is O(1) like the "
                         "other weights. 0 = off (every run before 2026-08-18).")
    ap.add_argument("--flicker_blur", type=int, default=17,
                    help="box kernel for --flicker_w. Must be well ABOVE the 2-3 px range where "
                         "real sensor noise is correlated, or the term just re-penalises shot noise.")
    ap.add_argument("--flicker_dilate", type=int, default=8,
                    help="ROI dilation (px) defining background for --flicker_w; 8 matches the "
                         "bg_sigma estimator in eval/score_reference_free.py")
    ap.add_argument("--ckpt_every_steps", type=int, default=0,
                    help="also checkpoint every N optimizer steps as model_s<step>.pth. The two-branch "
                         "optimum sits INSIDE the first epoch (8784 steps on run11), so per-epoch "
                         "checkpoints sample the trajectory far too coarsely to find it. 0 = off.")
    ap.add_argument("--eval_every", type=int, default=0,
                    help="run held-out spike-vs-SNR frontier eval every N epochs (0=off)")
    ap.add_argument("--eval_acq", default="00050", help="held-out acq for per-epoch frontier eval")
    ap.add_argument("--grad_clip", type=float, default=1.0)
    ap.add_argument("--amp", action="store_true")
    ap.add_argument("--max_frames", type=int, default=0)
    ap.add_argument("--results_dir", default="/scratch/vsp7230/Voltage_Denoising/models")
    ap.add_argument("--exp", default="sf_splatted_aligned")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--init_from", default="", help="warm-start model weights from this .pth "
                    "(fresh optim+cosine; ignored if a last.ckpt already exists for resume)")
    ap.add_argument(
        "--init_factorized_as_joint",
        action="store_true",
        help="for a joint ViT backbone, initialize its attention/MLP blocks from "
             "the spatial-attention half of a factorized checkpoint",
    )
    ap.add_argument("--norm_from", default="",
                    help="reuse mean/std from an existing norm.npz when fine-tuning a checkpoint")
    ap.add_argument("--patience", type=int, default=0,
                    help="early-stop after N epochs without mean_loss improvement > min_delta (0=off)")
    ap.add_argument("--min_delta", type=float, default=1e-4,
                    help="minimum mean_loss decrease to count as an improvement for early stopping")
    opt = ap.parse_args()

    # ---- DDP init (no-op if not under torchrun -> single-GPU path unchanged) ----
    local_rank, world_size, global_rank, is_main = _init_distributed()
    is_ddp = world_size > 1
    dev = torch.device(f"cuda:{local_rank}" if torch.cuda.is_available() else "cpu")
    if is_ddp:
        print(f"[DDP] rank={global_rank}/{world_size} local_rank={local_rank} "
              f"backend={dist.get_backend()}", flush=True)
    if is_main:
        os.makedirs(f"{opt.results_dir}/{opt.exp}", exist_ok=True)
        print(f"device={dev} opt={vars(opt)}", flush=True)
    if is_ddp:
        dist.barrier()  # ensure results dir exists before any rank writes

    acqs = [a for a in opt.acqs.split(",") if a] or None
    ds = VoltageWindowDataset(stage=opt.stage, k=opt.k, max_frames=opt.max_frames, acqs=acqs,
                              crop=opt.crop or None, augment=opt.augment, causal=opt.causal)
    if opt.causal and opt.eval_every:
        raise ValueError("--eval_every (FrontierEval) builds symmetric windows; not supported with --causal")
    if opt.causal and opt.event_source != "roi":
        raise ValueError("--causal is only wired for the ROI event sampler (maskfree_event assumes t-k..t+k)")
    PATCH = ds.crop is not None
    if PATCH:
        from dataset import apply_d4, invert_d4
        if not opt.shared_query and is_main:
            print("[patch] WARNING --crop without --shared_query: self.query is sized to the "
                  "CROP's n_sp, so this checkpoint cannot be inferred at full frame size.",
                  flush=True)
        if opt.roi_trace_w > 0 or opt.roi_amp_w > 0:
            raise ValueError(
                "--crop is incompatible with --roi_trace_w/--roi_amp_w: those losses matmul a "
                "(n_roi, H*W) weight matrix against the whole frame. They are 1.2%% of the "
                "gradient (key_results, eval_loss_terms.py) -- set both to 0.")
    if opt.roi_recon_w != 1.0 and PATCH:
        raise ValueError("--roi_recon_w is whole-frame only: under --crop the mask would have "
                         "to follow the crop offset and D4 element per sample (see the flicker "
                         "term). Run it without --crop.")
    if opt.selfcon_w > 0 and not PATCH:
        raise ValueError("--selfcon_w requires --crop (the input must be square to rotate)")
    if opt.norm_from:
        nz = np.load(opt.norm_from, allow_pickle=True)
        src_size = tuple(int(v) for v in nz["img_size"])
        if src_size != tuple(ds.img_size):
            raise ValueError(f"--norm_from img_size={src_size} but dataset img_size={ds.img_size}")
        ds.mean, ds.std = float(nz["mean"]), float(nz["std"])
        if is_main:
            print(f"[norm_from] {opt.norm_from}: mean={ds.mean:.3f} std={ds.std:.3f}", flush=True)
    if opt.event_fraction > 0 and is_ddp:
        raise ValueError("--event_fraction currently supports single-GPU training only")
    if opt.freeze_temporal_epochs > 0 and is_ddp:
        raise ValueError("--freeze_temporal_epochs currently supports single-GPU training only")
    if opt.freeze_temporal_epochs > 0 and opt.center_mode != "spatial_blind":
        raise ValueError("--freeze_temporal_epochs requires --center_mode spatial_blind")
    if (opt.pseudo_trace_w > 0 or opt.pseudo_amp_w > 0) and opt.center_mode != "spatial_blind":
        raise ValueError("ROI-free pseudo trace losses require --center_mode spatial_blind")
    if opt.spatial_pen_event >= 0 and opt.spatial_pen <= 0:
        raise ValueError("--spatial_pen_event requires a positive quiet --spatial_pen")
    # --roi_subset: write a reduced roistack to the results dir and point the SAMPLER and the
    # ROI losses at it.  --flicker_w keeps the original file (see the flag help).
    sampler_roistack = opt.event_roistack
    if opt.roi_subset and opt.event_roistack:
        # Accept comma OR dot separated: `sbatch --export=ALL,VD_ROI_SUBSET=0,2,4` splits on the
        # commas and silently turns "2" and "4" into empty env vars, so the dotted form is the
        # only one that survives the scheduler.
        import re as _re
        keep = sorted({int(x) for x in _re.split(r"[^0-9]+", opt.roi_subset) if x != ""})
        _full = tifffile.imread(opt.event_roistack)
        bad = [i for i in keep if i < 0 or i >= _full.shape[0]]
        if bad:
            raise ValueError(f"--roi_subset out of range for a {_full.shape[0]}-ROI stack: {bad}")
        sampler_roistack = f"{opt.results_dir}/{opt.exp}/roistack_subset.tif"
        if is_main:
            os.makedirs(f"{opt.results_dir}/{opt.exp}", exist_ok=True)
            tifffile.imwrite(sampler_roistack, _full[keep])
            held = [i for i in range(_full.shape[0]) if i not in keep]
            print(f"[roi_subset] sampler+losses see {len(keep)} of {_full.shape[0]} ROIs: {keep}",
                  flush=True)
            print(f"[roi_subset] HELD OUT of the loss entirely: {held}", flush=True)
            import json as _json
            _json.dump({"kept": keep, "held_out": held,
                        "source": opt.event_roistack, "subset_file": sampler_roistack},
                       open(f"{opt.results_dir}/{opt.exp}/roi_subset.json", "w"), indent=1)
        if is_ddp:
            dist.barrier()

    if opt.event_fraction > 0:
        from constrained_event import _balanced_sampler
        if opt.event_source == "roi":
            if not opt.event_roistack:
                raise ValueError("ROI --event_fraction requires --event_roistack")
            from constrained_event import _event_flags
            cache = f"{opt.results_dir}/{opt.exp}/event_flags_roi.npz"
            flags = _event_flags(
                ds, sampler_roistack, opt.event_threshold, opt.event_radius, cache)
        else:
            if opt.event_roistack:
                raise ValueError("fullframe event sampling forbids --event_roistack")
            from maskfree_event import _fullframe_event_flags
            cache = f"{opt.results_dir}/{opt.exp}/event_flags_fullframe.npz"
            flags = _fullframe_event_flags(
                ds, opt.event_top_fraction, opt.event_radius,
                opt.event_topk, opt.event_threshold, cache)
        if opt.event_cover > 0:
            train_sampler = _CoverBalancedSampler(flags, opt.event_cover, opt.batch_size)
            print(f"[event-sampler] cover mode: {train_sampler.ns}/{opt.batch_size} spike windows per batch, "
                  f"{len(train_sampler.ev)} spike / {len(train_sampler.q)} quiet windows, quiet used without replacement", flush=True)
        elif opt.event_repeat > 0:
            # Every window once per epoch (none skipped), plus each spike window event_repeat extra times.
            _idx = np.concatenate([np.arange(len(flags)), np.repeat(np.flatnonzero(flags), opt.event_repeat)])
            train_sampler = torch.utils.data.SubsetRandomSampler(torch.from_numpy(_idx))
        else:
            train_sampler = _balanced_sampler(flags, opt.event_fraction)
    else:
        train_sampler = (DistributedSampler(ds, shuffle=True, drop_last=True) if is_ddp else None)
    roi_weights = None
    if opt.roi_trace_w > 0 or opt.roi_amp_w > 0:
        if not opt.event_roistack:
            raise ValueError("ROI trace losses require --event_roistack")
        rm = tifffile.imread(sampler_roistack) > 0
        if tuple(rm.shape[1:]) != tuple(ds.content_hw):
            raise ValueError(f"roistack shape={rm.shape} but content={ds.content_hw}")
        rw = rm.reshape(rm.shape[0], -1).astype(np.float32)
        if opt.roi_weightstack:
            # Per-pixel cell weights (P, Y, B and e_c all use them) instead of the uniform mask
            # average. Same ROI order as --event_roistack; --roi_subset picks the same rows.
            ws = tifffile.imread(opt.roi_weightstack).astype(np.float32)
            if opt.roi_subset:
                ws = ws[keep]
            if ws.shape != rm.shape or (ws < 0).any():
                raise ValueError(f"--roi_weightstack shape={ws.shape} (needs {rm.shape}, >=0)")
            rw = rw * ws.reshape(rw.shape)                       # zero outside each ROI
            if (rw.sum(1) <= 0).any():
                raise ValueError("--roi_weightstack: an ROI has zero total weight inside its mask")
            rw /= rw.sum(1, keepdims=True)
        else:
            rw /= np.maximum(rw.sum(1, keepdims=True), 1)
        roi_weights = torch.from_numpy(rw).to(dev)
    roi_union = None
    if opt.split_cell_terms > 0:
        if roi_weights is None:
            raise ValueError("--split_cell_terms needs the ROI trace/amp terms (--roi_trace_w/--roi_amp_w > 0)")
        roi_union = (roi_weights > 0).any(0).view(*ds.content_hw)
    bg_mask = None
    if opt.flicker_w > 0:
        if not opt.event_roistack:
            raise ValueError("--flicker_w requires --event_roistack (it needs the background)")
        from scipy.ndimage import binary_dilation
        _rm = tifffile.imread(opt.event_roistack) > 0
        if tuple(_rm.shape[1:]) != tuple(ds.content_hw):
            raise ValueError(f"roistack shape={_rm.shape} but content={ds.content_hw}")
        _bg = ~binary_dilation(_rm.any(0), iterations=opt.flicker_dilate)
        bg_mask = torch.from_numpy(_bg.astype(np.float32))[None, None].to(dev)
        print(f"[flicker] w={opt.flicker_w} blur={opt.flicker_blur} "
              f"bg={int(_bg.sum())}/{_bg.size} px ({100*_bg.mean():.1f}%)", flush=True)
    roi_recon_map = None
    if opt.roi_recon_w != 1.0:
        if not opt.event_roistack:
            raise ValueError("--roi_recon_w requires --event_roistack (it needs the ROI union)")
        from scipy.ndimage import binary_dilation as _bd
        _rr = tifffile.imread(opt.event_roistack) > 0
        if tuple(_rr.shape[1:]) != tuple(ds.content_hw):
            raise ValueError(f"roistack shape={_rr.shape} but content={ds.content_hw}")
        _in = _rr.any(0)
        if opt.roi_recon_dilate > 0:
            _in = _bd(_in, iterations=opt.roi_recon_dilate)
        _map = np.where(_in, np.float32(opt.roi_recon_w), np.float32(1.0))
        roi_recon_map = torch.from_numpy(_map)[None, None].to(dev)
        if is_main:
            print(f"[roi_recon] w={opt.roi_recon_w} dilate={opt.roi_recon_dilate} "
                  f"inside={int(_in.sum())}/{_in.size} px ({100*_in.mean():.1f}%) "
                  f"-> recon gradient mass inside cells x{opt.roi_recon_w}", flush=True)
    halo_map = None
    if opt.halo_pen > 0:
        if not opt.event_roistack:
            raise ValueError("--halo_pen requires --event_roistack (the footprints)")
        if PATCH:
            raise ValueError("--halo_pen is implemented for full frames only (no --crop)")
        if opt.center_mode != "spatial_blind":
            raise ValueError("--halo_pen prices the spatial contribution: needs --center_mode spatial_blind")
        from scipy.ndimage import binary_dilation as _bdh
        _uh = (tifffile.imread(opt.event_roistack) > 0).any(0)
        if tuple(_uh.shape) != tuple(ds.content_hw):
            raise ValueError(f"roistack shape={_uh.shape} but content={ds.content_hw}")
        _ring = _bdh(_uh, iterations=opt.halo_outer) & ~_bdh(_uh, iterations=opt.halo_inner)
        halo_map = torch.from_numpy(_ring.astype(np.float32))[None, None].to(dev)
        if is_main:
            print(f"[halo] pen={opt.halo_pen} ring {opt.halo_inner}-{opt.halo_outer} px outside footprints: "
                  f"{int(_ring.sum())}/{_ring.size} px ({100*_ring.mean():.1f}%)", flush=True)
    dl = DataLoader(ds, batch_size=opt.batch_size, shuffle=(train_sampler is None),
                    sampler=train_sampler, num_workers=opt.workers,
                    pin_memory=True, drop_last=True, persistent_workers=opt.workers > 0)
    if is_main:
        np.savez(f"{opt.results_dir}/{opt.exp}/norm.npz", mean=ds.mean, std=ds.std, k=opt.k,
                 img_size=ds.img_size, patch=opt.patch, dim=opt.dim, depth_tf=opt.depth_tf,
                 heads=opt.heads, bs_size=opt.bs_size, arch=opt.arch, laine_ch=opt.laine_ch,
                 spike_head=opt.spike_head, backbone=opt.backbone)
        # Re-open and append new fields without changing compatibility with old norms.
        zpath = f"{opt.results_dir}/{opt.exp}/norm.npz"
        z = dict(np.load(zpath, allow_pickle=True))
        z.update(center_mode=opt.center_mode, residual_scale=opt.residual_scale,
                 stripe_w=opt.stripe_w, stripe_kernel=opt.stripe_kernel,
                 bs_radius=opt.bs_radius, event_source=opt.event_source,
                 event_fraction=opt.event_fraction,
                 event_top_fraction=opt.event_top_fraction,
                 event_topk=opt.event_topk,
                 pseudo_trace_w=opt.pseudo_trace_w,
                 pseudo_amp_w=opt.pseudo_amp_w,
                 spatial_pen=opt.spatial_pen,
                 spatial_pen_event=opt.spatial_pen_event,
                 saliency_k=opt.saliency_k,
                 roi_recon_w=opt.roi_recon_w, roi_recon_dilate=opt.roi_recon_dilate,
                 crop=opt.crop, augment=opt.augment,
                 shared_query=opt.shared_query, selfcon_w=opt.selfcon_w,
                 no_pos_sp=opt.no_pos_sp,
                 roi_subset=opt.roi_subset,
                 flicker_w=opt.flicker_w,
                 spatial_pen_norm=opt.spatial_pen_norm,
                 freeze_temporal_epochs=opt.freeze_temporal_epochs,
                 causal=opt.causal, laine_k=opt.laine_k, laine_k1=opt.laine_k1)
        np.savez(zpath, **z)

    T = 2 * opt.k + 1
    if opt.arch == "v3c":
        from model_v3_convdec import SUPPORTFormerV3ConvDec
        model = SUPPORTFormerV3ConvDec(in_channels=T, img_size=ds.img_size, patch=opt.patch, dim=opt.dim,
                                       depth=opt.depth_tf, heads=opt.heads, backbone=opt.backbone,
                                       use_spike=opt.spike_head, laine_ch=opt.laine_ch,
                                       pretrained=opt.pretrained, center_mode=opt.center_mode,
                                       residual_scale=opt.residual_scale).to(dev)
    elif opt.arch == "v3":
        from model_v3 import SUPPORTFormerV3
        model = SUPPORTFormerV3(in_channels=T, img_size=(ds.crop, ds.crop) if ds.crop else ds.img_size,
                                patch=opt.patch, dim=opt.dim,
                                depth=opt.depth_tf, heads=opt.heads, backbone=opt.backbone,
                                use_spike=opt.spike_head, laine_ch=opt.laine_ch,
                                pretrained=opt.pretrained, center_mode=opt.center_mode,
                                residual_scale=opt.residual_scale,
                                bs_radius=opt.bs_radius,
                                shared_query=opt.shared_query,
                                no_pos_sp=opt.no_pos_sp,
                                laine_k=opt.laine_k, laine_k1=opt.laine_k1).to(dev)
    elif opt.arch == "v2":
        from model_v2 import SUPPORTFormerV2
        model = SUPPORTFormerV2(in_channels=T, img_size=ds.img_size, patch=opt.patch, dim=opt.dim,
                                depth=opt.depth_tf, heads=opt.heads, laine_ch=opt.laine_ch,
                                pretrained=opt.pretrained).to(dev)
    else:
        model = SUPPORTFormer(in_channels=T, img_size=ds.img_size, patch=opt.patch, dim=opt.dim,
                              depth_tf=opt.depth_tf, heads=opt.heads, bs_size=opt.bs_size).to(dev)
    if is_main:
        print("params(M):", sum(p.numel() for p in model.parameters()) / 1e6, flush=True)

    ckpt_path = f"{opt.results_dir}/{opt.exp}/last.ckpt"
    # warm-start weights into the RAW model before DDP-wrapping (all ranks load the
    # same file -> identical params, which DDP requires). Skipped if resuming.
    if opt.init_from and not os.path.exists(ckpt_path):
        sd = torch.load(opt.init_from, map_location=dev)
        sd = sd.get("model", sd) if isinstance(sd, dict) and "model" in sd else sd
        # non-strict: a BLIND checkpoint has no center_net/center_gate keys, so warm-starting
        # a gated model from the proven blind trunk must leave those freshly initialized
        # (center_gate starts as a ~no-op, so the model begins as the blind model).
        if opt.init_factorized_as_joint:
            if opt.backbone != "joint":
                raise ValueError("--init_factorized_as_joint requires --backbone joint")
            converted = {k: v for k, v in sd.items() if not k.startswith("encoder.")}
            block_map = {"sn": "norm1", "sattn": "attn", "mn": "norm2", "mlp": "mlp"}
            mapped = 0
            for index in range(opt.depth_tf):
                for source_name, target_name in block_map.items():
                    prefix = f"encoder.{index}.{source_name}."
                    for key, value in sd.items():
                        if key.startswith(prefix):
                            converted[
                                f"encoder.{index}.{target_name}.{key[len(prefix):]}"
                            ] = value
                            mapped += 1
            if mapped == 0:
                raise ValueError("factorized-to-joint initialization mapped zero tensors")
            sd = converted
            if is_main:
                print(f"[init_from] factorized -> joint ViT: mapped {mapped} "
                      "spatial-attention/MLP tensors", flush=True)
        # Drop tensors whose shape does not match this model. strict=False forgives a
        # MISSING key but still raises on a SHAPE MISMATCH, so without this a warm start
        # across a different context length (--k 8 changes pos_tp from n_ctx=8 to 16, and
        # dec_pos_tp with it) dies at load instead of reusing the 121 M weights that do
        # transfer. Only the position buffers actually differ; every attention/MLP tensor
        # is context-length independent.
        own = model.state_dict()
        skipped = [k for k, v in sd.items()
                   if k in own and tuple(own[k].shape) != tuple(v.shape)]
        if skipped:
            sd = {k: v for k, v in sd.items() if k not in skipped}
        missing, unexpected = model.load_state_dict(sd, strict=False)
        if is_main:
            print(f"[init_from] warm-started weights from {opt.init_from} "
                  f"(fresh optim+cosine over {opt.epochs} epochs)", flush=True)
            if skipped:
                print(f"[init_from] SHAPE MISMATCH, left at fresh init: {sorted(skipped)}",
                      flush=True)
            if missing:
                print(f"[init_from] freshly initialized (not in ckpt): {sorted(missing)}", flush=True)
            if unexpected:
                print(f"[init_from] IGNORED keys from ckpt: {sorted(unexpected)}", flush=True)

    if is_ddp:
        model = DDP(model, device_ids=[local_rank], output_device=local_rank,
                    find_unused_parameters=False)

    optim = torch.optim.AdamW(model.parameters(), lr=opt.lr, weight_decay=0.05)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(optim, opt.epochs * len(dl))
    scaler = torch.amp.GradScaler("cuda", enabled=opt.amp)
    (py, px) = ds.offsets
    H, W = ds.img_size
    if PATCH:
        # the crop is taken from inside the content, so every pixel of it is valid
        vy = vx = slice(None)
    else:
        vy = slice(py, py + ds.content_hw[0]); vx = slice(px, px + ds.content_hw[1])

    start_ep = 0
    if os.path.exists(ckpt_path):
        ck = torch.load(ckpt_path, map_location=dev)
        _unwrap(model).load_state_dict(ck["model"]); optim.load_state_dict(ck["opt"])
        scaler.load_state_dict(ck["scaler"]); sched.load_state_dict(ck["sched"])
        start_ep = ck["epoch"] + 1
        if is_main:
            print(f"[resume] {ckpt_path}: from epoch {start_ep}", flush=True)

    FE = None
    if opt.eval_every and is_main:
        try:
            from eval_frontier import FrontierEval
            FE = FrontierEval(acq=opt.eval_acq, stage=opt.stage, k=opt.k, img_size=ds.img_size)
            print(f"[frontier] held-out {opt.eval_acq}: ref sigma={FE.ref['sigma']:.4f} "
                  f"spk_amp={FE.ref['spike_amp']:.4f} anchor={FE.anchor_corr:.2f} "
                  f"({int(FE.spikes.sum())} GT spikes)", flush=True)
        except Exception as e:
            print(f"[frontier] init FAILED ({type(e).__name__}: {e}); per-epoch eval OFF", flush=True)
            FE = None

    n_skip = 0
    best_loss = float("inf"); bad_epochs = 0
    for ep in range(start_ep, opt.epochs):
        if train_sampler is not None and hasattr(train_sampler, "set_epoch"):
            train_sampler.set_epoch(ep)             # reshuffle shards each epoch
        if opt.freeze_temporal_epochs > 0:
            freeze_temporal = ep < opt.freeze_temporal_epochs
            trainable = 0
            for name, param in _unwrap(model).named_parameters():
                is_spatial = name.startswith("spatial_bs.") or name.startswith("spatial_fuse.")
                param.requires_grad_(is_spatial or not freeze_temporal)
                if param.requires_grad:
                    trainable += param.numel()
            if is_main:
                state = "FROZEN" if freeze_temporal else "UNFROZEN"
                print(f"[freeze-temporal] ep={ep} temporal={state} "
                      f"trainable={trainable / 1e6:.3f}M", flush=True)
        model.train(); t0 = time.time(); run = 0.0
        for bi, batch in enumerate(dl):
            meta = None
            if isinstance(batch, (list, tuple)):
                win, meta = batch                            # patch mode: meta = [y0,x0,kr,fl]
                meta = meta.numpy()
            else:
                win = batch
            win = win.to(dev, non_blocking=True)            # (B,T,H,W)
            tgt = win[:, opt.k:opt.k + 1]                   # noisy center frame
            model_win = win
            if opt.variable_context:
                # Keep a random symmetric radius; replace distant frames by the
                # neighbor mean so tensor shape/positional embeddings stay fixed.
                # Causal: keep the same NUMBER of frames (2*radius), i.e. the nearest past ones.
                radius = int(torch.randint(1, opt.k + 1, (1,), device=win.device).item())
                model_win = win.clone()
                base = torch.cat([win[:, :opt.k], win[:, opt.k + 1:]], 1).mean(1, keepdim=True)
                lags = slot_lags(opt.k, opt.causal)
                keep_lag = 2 * radius if opt.causal else radius
                for j in range(2 * opt.k + 1):
                    if j != opt.k and lags[j] > keep_lag:
                        model_win[:, j:j + 1] = base
            if opt.context_dropout > 0:
                if model_win is win:
                    model_win = win.clone()
                base = torch.cat([win[:, :opt.k], win[:, opt.k + 1:]], 1).mean(1, keepdim=True)
                drop = torch.rand(win.shape[0], 2 * opt.k + 1, 1, 1, device=win.device) < opt.context_dropout
                drop[:, opt.k] = False
                model_win = torch.where(drop, base.expand_as(model_win), model_win)
            center_mask = None
            center_mask_prob_map = None
            if opt.center_mode != "blind" and opt.center_mask_prob > 0:
                if model_win is win:
                    model_win = win.clone()
                center_mask_prob_map = torch.full_like(tgt, opt.center_mask_prob)
                if opt.center_event_mask_boost > 0:
                    mask_ctx = torch.cat([win[:, :opt.k], win[:, opt.k + 1:]], dim=1)
                    _mraw = F.avg_pool2d(tgt - mask_ctx.mean(1, keepdim=True), 5, 1, 2)
                    mask_dev = _mraw.clamp_min(0)
                    if opt.saliency_k > 0:
                        # Scale from the UNCLAMPED magnitude. The legacy branch below takes the
                        # median of mask_dev, which is clamped at zero -- 54.2% of its values are
                        # exactly 0 on run12, so that median is 0.0, the scale collapses to 1e-6
                        # and the map saturates on every positive pixel (45.8% of the frame at
                        # enrichment 1.009 = chance). Measured: probe_saliency_calibration.py.
                        _mv = _mraw.abs()[..., vy, vx]
                        _msig = (_mv.reshape(_mv.shape[0], -1).float().median(1).values
                                 .view(-1, 1, 1, 1) / HALF_NORMAL_MEDIAN + 1e-6)
                        mask_thr = opt.saliency_k * _msig
                    else:
                        mask_valid = mask_dev[..., vy, vx]
                        mask_thr = 3.0 * (mask_valid.reshape(mask_valid.shape[0], -1).float()
                                          .median(1).values.view(-1, 1, 1, 1) + 1e-6)
                    mask_sal = torch.clamp((mask_dev - mask_thr) / mask_thr, 0.0, 1.0)
                    center_mask_prob_map = torch.clamp(
                        center_mask_prob_map + opt.center_event_mask_boost * mask_sal,
                        max=0.75)
                center_mask = torch.rand_like(tgt) < center_mask_prob_map
                # Nearby-pixel replacement preserves local intensity statistics but
                # hides the target pixel, avoiding the identity shortcut.
                replacement = torch.roll(tgt, shifts=(1, 1), dims=(-2, -1))
                model_win[:, opt.k:opt.k + 1] = torch.where(center_mask, replacement, tgt)
            split_A = split_sel = split_win_h = None
            if roi_union is not None:
                _B = tgt.shape[0]; _Hc, _Wc = ds.content_hw; _ts = opt.split_tile
                split_sel = torch.rand(_B, device=dev) < opt.split_cell_terms
                if bool(split_sel.any()):
                    _oy = torch.randint(0, _ts, (_B, 1, 1), device=dev); _ox = torch.randint(0, _ts, (_B, 1, 1), device=dev)
                    _par = torch.randint(0, 2, (_B, 1, 1), device=dev)
                    _yy = torch.arange(_Hc, device=dev).view(1, _Hc, 1); _xx = torch.arange(_Wc, device=dev).view(1, 1, _Wc)
                    _tile = ((((_yy + _oy) // _ts) + ((_xx + _ox) // _ts)) % 2) == _par
                    _A = _tile & roi_union.unsqueeze(0) & split_sel.view(-1, 1, 1)                 # (B,Hc,Wc) content coords
                    _g = opt.split_guard
                    _hide = F.max_pool2d(_A.float().unsqueeze(1), 2 * _g + 1, 1, _g) > 0           # half A + guard band
                    _hide_full = torch.zeros(tgt.shape, dtype=torch.bool, device=dev)
                    _hide_full[..., vy, vx] = _hide
                    _base = torch.cat([win[:, :opt.k], win[:, opt.k + 1:]], 1).mean(1, keepdim=True)
                    if opt.split_two_pass:
                        split_win_h = model_win.clone()
                        split_win_h[:, opt.k:opt.k + 1] = torch.where(_hide_full, _base, split_win_h[:, opt.k:opt.k + 1])
                    else:
                        if model_win is win:
                            model_win = win.clone()
                        model_win[:, opt.k:opt.k + 1] = torch.where(_hide_full, _base, model_win[:, opt.k:opt.k + 1])
                    split_A = _A.flatten(1).float()                                                 # (B, Hc*Wc)
            _pseudo_trace = None
            _pseudo_amp = None
            _pen = None
            with torch.amp.autocast("cuda", enabled=opt.amp):
                pred = model(model_win)
                # ---- event-weighted recon ----
                # A spike is a spatially-COHERENT deflection of the center frame above its temporal
                # baseline; per-pixel noise is not. 5x5 averaging keeps the former, kills the latter.
                # Upweight only pixels whose coherent deviation exceeds ~6x the per-sample noise floor
                # (median), so the sealed blind spot is forced to RECOVER spikes (via Stream B) instead
                # of regressing to the smooth mean. spike_w=0 -> w==1 -> plain (l1_frac*L1+(1-l1)*L2).
                ctx = torch.cat([win[:, :opt.k], win[:, opt.k + 1:]], dim=1)        # neighbors (B,2k,H,W)
                cdev = tgt - ctx.mean(1, keepdim=True)                              # center vs temporal baseline
                sal = F.avg_pool2d(cdev, 5, 1, 2).abs()                             # 5x5 coherence magnitude
                if opt.saliency_time > 0:
                    if opt.causal:
                        raise ValueError("--saliency_time supports symmetric windows only")
                    for _j in range(1, min(opt.saliency_time, opt.k - 1) + 1):
                        for _s in (opt.k - _j, opt.k + _j):
                            _idx = [_i for _i in range(win.shape[1]) if _i not in (_s, opt.k)]   # baseline: other context frames
                            _dev = win[:, _s:_s + 1] - win[:, _idx].mean(1, keepdim=True)
                            sal = torch.maximum(sal, (0.5 ** _j) * F.avg_pool2d(_dev, 5, 1, 2).abs())
                need_saliency = (
                    opt.spike_w > 0 or roi_weights is not None or opt.flicker_w > 0
                    or opt.pseudo_trace_w > 0 or opt.pseudo_amp_w > 0
                    or opt.spatial_pen_event >= 0 or opt.selfcon_w > 0 or opt.gain_w > 0
                )
                if need_saliency:
                    sv = sal[..., vy, vx]
                    sc = sv.reshape(sv.shape[0], -1).float().median(dim=1).values.view(-1, 1, 1, 1) + 1e-6
                    # sc is a MEDIAN of a half-normal magnitude, so sc = 0.6745*sigma. The legacy
                    # "3*sc" is therefore a 2.09-sigma gate, not 3 sigma (measured on run12 00017),
                    # while the median true spike is 3.8 sigma. saliency_k > 0 gates at k*sigma.
                    thr = (opt.saliency_k * (sc / HALF_NORMAL_MEDIAN)) if opt.saliency_k > 0 else (3.0 * sc)
                    saln = torch.clamp((sal - thr) / thr, 0.0, 1.0)                 # ~0 noise, ->1 spikes
                    # `sc` is still the per-sample noise floor used to normalise the flicker term.
                if opt.spike_w > 0:
                    w = 1.0 + opt.spike_w * saln
                else:
                    w = torch.ones_like(sal)
                p = pred[..., vy, vx].float(); g = tgt[..., vy, vx].float(); ww = w[..., vy, vx].float()
                if center_mask is not None:
                    # Concentrate supervision on pixels hidden from the center branch;
                    # retain a small full-frame term to stabilize the temporal baseline.
                    mm = center_mask[..., vy, vx].float()
                    pp = center_mask_prob_map[..., vy, vx].float().clamp_min(1e-6)
                    ww = ww * (0.1 + 0.9 * mm / pp)
                if roi_recon_map is not None:
                    # Anatomical re-weighting of the per-pixel recon term. This is the ONLY
                    # place it is applied: the ROI trace/amp terms below keep their own
                    # weights, so --roi_recon_w 0 does not silently delete them too.
                    # roi_recon_map is in CONTENT coords (like bg_mask), and ww has already
                    # been sliced by [..., vy, vx] -- so it multiplies directly, no slicing.
                    ww = ww * roi_recon_map
                err = opt.l1_frac * (p - g).abs() + (1.0 - opt.l1_frac) * (p - g) ** 2
                loss = (ww * err).sum() / (ww.sum() + 1e-9)
                if roi_weights is not None and roi_union is not None:
                    # [2026-11-11] split-half cell terms: half-A averages only, in the selected samples only.
                    ctx_native = ctx.mean(1, keepdim=True)[..., vy, vx].float()
                    evpix = saln[..., vy, vx].float()
                    if split_A is None:
                        roi_trace = roi_amp = p.sum() * 0.0
                    else:
                        _pu, _gu, _cu, _eu, _Au, _su = p, g, ctx_native, evpix, split_A, split_sel
                        if split_win_h is not None:                                                 # two-pass: hidden copy, selected samples
                            _ix = split_sel.nonzero(as_tuple=True)[0]
                            _keep = getattr(_unwrap(model), "last_spatial_contribution", None)
                            _pu = model(split_win_h[_ix])[..., vy, vx].float()
                            _unwrap(model).last_spatial_contribution = _keep                        # spatial_pen stays on the main pass
                            _gu, _cu, _eu, _Au, _su = g[_ix], ctx_native[_ix], evpix[_ix], split_A[_ix], split_sel[_ix]
                        _wA = roi_weights.unsqueeze(0) * _Au.unsqueeze(1)                           # (B,R,P)
                        _den = _wA.sum(-1)
                        _ok = ((_den > 0.05) & _su.view(-1, 1)).float()                            # >=5% of the ROI weight in half A
                        _wA = _wA / _den.clamp_min(1e-9).unsqueeze(-1)
                        _proj = lambda img: torch.einsum("bp,brp->br", img.flatten(1), _wA)
                        pr, gr, br, evr = _proj(_pu), _proj(_gu), _proj(_cu), _proj(_eu)
                        rweight = (1.0 + opt.roi_event_boost * evr) * _ok
                        roi_trace = (rweight * F.smooth_l1_loss(pr, gr, reduction="none")).sum() / (rweight.sum() + 1e-9)
                        roi_amp = ((evr * _ok) * F.smooth_l1_loss(pr - br, gr - br, reduction="none")).sum() / ((evr * _ok).sum() + 1e-9)
                    loss = loss + opt.roi_trace_w * roi_trace + opt.roi_amp_w * roi_amp
                elif roi_weights is not None:
                    # A cell-average trace has far less shot noise than individual pixels,
                    # but retains the exact frame-by-frame event shape (including doublets).
                    # Matching it prevents two nearby maxima from collapsing into one hump.
                    pr = p.flatten(1) @ roi_weights.T
                    gr = g.flatten(1) @ roi_weights.T
                    ctx_native = ctx.mean(1, keepdim=True)[..., vy, vx].float()
                    br = ctx_native.flatten(1) @ roi_weights.T
                    evpix = saln[..., vy, vx].float()
                    evr = evpix.flatten(1) @ roi_weights.T
                    rweight = 1.0 + opt.roi_event_boost * evr
                    roi_trace = (
                        rweight * F.smooth_l1_loss(pr, gr, reduction="none")
                    ).sum() / (rweight.sum() + 1e-9)
                    roi_amp = (
                        evr * F.smooth_l1_loss(pr - br, gr - br, reduction="none")
                    ).sum() / (evr.sum() + 1e-9)
                    loss = loss + opt.roi_trace_w * roi_trace + opt.roi_amp_w * roi_amp
                if opt.pseudo_trace_w > 0 or opt.pseudo_amp_w > 0:
                    # Mask-free analogue of the ROI trace terms.  The soft region is
                    # derived anew from the current target/context pair and detached;
                    # no anatomical mask or static pixel location enters the model.
                    # Squaring concentrates the average on spatially coherent events,
                    # while averaging ~topk pixels suppresses independent shot noise.
                    evpix = saln[..., vy, vx].float().detach()
                    soft = evpix.square()
                    mass = soft.flatten(1).sum(1).clamp_min(1e-6)
                    pr_soft = (p * soft).flatten(1).sum(1) / mass
                    gr_soft = (g * soft).flatten(1).sum(1) / mass
                    ctx_native = ctx.mean(1, keepdim=True)[..., vy, vx].float()
                    br_soft = (ctx_native * soft).flatten(1).sum(1) / mass
                    kk = min(max(1, opt.pseudo_trace_topk), evpix.shape[-2] * evpix.shape[-1])
                    confidence = evpix.flatten(1).topk(kk, dim=1).values.mean(1).detach()
                    confidence = confidence.clamp_min(1e-3)
                    _pseudo_trace = (
                        confidence * F.smooth_l1_loss(
                            pr_soft, gr_soft, reduction="none")
                    ).sum() / confidence.sum()
                    _pseudo_amp = (
                        confidence * F.smooth_l1_loss(
                            pr_soft - br_soft, gr_soft - br_soft, reduction="none")
                    ).sum() / confidence.sum()
                    loss = (loss + opt.pseudo_trace_w * _pseudo_trace
                            + opt.pseudo_amp_w * _pseudo_amp)
                if opt.spatial_pen > 0:
                    contribution = getattr(_unwrap(model), "last_spatial_contribution", None)
                    if contribution is None:
                        raise ValueError("--spatial_pen requires --center_mode spatial_blind")
                    _c = contribution[..., vy, vx].float()
                    # L2 shrinks the branch UNIFORMLY everywhere. What we actually want is a
                    # branch that is OFF on background and full-amplitude at spikes -- that is
                    # a sparsity prior, not a shrinkage prior. L1 gives exact zeros. Note the
                    # coefficient does NOT transfer between the two: for |c| << 1, |c| >> c^2,
                    # so an L1 run needs a smaller --spatial_pen than the L2 value it replaces.
                    _point_pen = _c.abs() if opt.spatial_pen_norm == "l1" else (_c ** 2)
                    if opt.spatial_pen_event >= 0:
                        event_gate = saln[..., vy, vx].float().detach()
                        coeff = (opt.spatial_pen * (1.0 - event_gate)
                                 + opt.spatial_pen_event * event_gate)
                        _pen = (coeff * _point_pen).mean()
                        loss = loss + _pen
                    else:
                        _pen = _point_pen.mean()
                        loss = loss + opt.spatial_pen * _pen
                if halo_map is not None:
                    # [2026-11-23] anti-flash ring price (content coords; full frames only)
                    _hc = getattr(_unwrap(model), "last_spatial_contribution", None)[..., vy, vx].float()
                    _hpen = (halo_map * _hc ** 2).sum() / (halo_map.sum() * _hc.shape[0] + 1e-9)
                    loss = loss + opt.halo_pen * _hpen
                _flick = None
                if opt.flicker_w > 0 and bg_mask is not None:
                    # MEASURED 2026-08-18 (memory why-training-adds-invented-texture): with
                    # training this family builds frame-to-frame structure that is spatially
                    # correlated out to 16-24 px, while the raw sensor noise it is supposed to
                    # be removing dies by 3 px.  A training acq degrades exactly as much as a
                    # held-out one, so it is the objective's own optimum, not overfitting --
                    # which means the only fix is to change the objective.
                    #
                    # Background carries no events, so ANY spatially coherent deviation of the
                    # prediction from its own temporal baseline there is invented.  Blurring at
                    # 17 px leaves ~1/kb^2 of white-noise variance, so this term is nearly blind
                    # to real shot noise and sees the invented structure instead.  L1, not L2:
                    # we want the background branch OFF, not shrunk -- the same sparsity-vs-
                    # shrinkage argument that made L1 beat L2 for --spatial_pen on run11.
                    kb = max(3, int(opt.flicker_blur) | 1)
                    pdev = (pred - ctx.mean(1, keepdim=True))[..., vy, vx].float()
                    coh = F.avg_pool2d(pdev, kb, stride=1, padding=kb // 2)
                    if PATCH and meta is not None:
                        # the mask has to follow the crop AND the D4 element, per sample
                        _c = ds.crop
                        bgm = torch.cat([
                            apply_d4(bg_mask[..., int(meta[b, 0]):int(meta[b, 0]) + _c,
                                             int(meta[b, 1]):int(meta[b, 1]) + _c],
                                     int(meta[b, 2]), int(meta[b, 3]))
                            for b in range(meta.shape[0])], 0)          # (B,1,c,c)
                        _flick = ((coh.abs() / sc) * bgm).sum() / (bgm.sum() + 1e-9)
                    else:
                        _flick = ((coh.abs() / sc) * bg_mask).sum() / (bg_mask.sum() * coh.shape[0] + 1e-9)
                    loss = loss + opt.flicker_w * _flick
                _gain = None
                if opt.gain_w > 0 and (bi % max(1, opt.gain_every) == 0):
                    # Scale the FLUCTUATION about the window's own per-pixel temporal mean, not
                    # the raw level: our frames carry a large DC baseline (F0 ~534 ADU) and
                    # scaling that would just push the input out of distribution. What we want to
                    # assert is "an event twice as big must come out twice as big".
                    with torch.no_grad():
                        _a = torch.exp(torch.empty(model_win.shape[0], 1, 1, 1,
                                                   device=model_win.device).uniform_(
                            float(np.log(opt.gain_lo)), float(np.log(opt.gain_hi))))
                        _m = model_win.mean(dim=1, keepdim=True)
                    _pred_g = model(_m + _a * (model_win - _m))
                    _expect = _m + _a * (pred - _m)
                    # normalise by the per-sample noise floor so the term is scale-free and
                    # comparable in magnitude to the other O(0.1) terms
                    _gain = ((_pred_g - _expect).abs()[..., vy, vx].float() / sc).mean()
                    loss = loss + opt.gain_w * _gain
                _selfcon = None
                if opt.selfcon_w > 0:
                    # SN2N's self-constraint, repurposed as an EQUIVARIANCE penalty. Denoise a
                    # D4-transformed copy of the SAME corrupted window, un-transform, and require
                    # the two predictions to agree. Normalised by the per-sample noise floor `sc`
                    # so the term is O(1) like flicker -- the loss decomposition says recon is
                    # 86.7% of the objective and moves ~1% across all of training, so a new term
                    # only competes if it is O(0.1) weighted.
                    # A NON-IDENTITY element is drawn every step; identity would make it 0.
                    _kr = int(torch.randint(0, 4, (1,)).item())
                    _fl = int(torch.randint(0, 2, (1,)).item())
                    if _kr == 0 and _fl == 0:
                        _kr = 1
                    _pred_t = model(apply_d4(model_win, _kr, _fl))
                    _pred_back = invert_d4(_pred_t, _kr, _fl)
                    _selfcon = ((pred - _pred_back).abs()[..., vy, vx].float() / sc).mean()
                    loss = loss + opt.selfcon_w * _selfcon
                if opt.stripe_w > 0:
                    krow = max(3, int(opt.stripe_kernel) | 1)
                    row_mean = pred[..., vy, vx].float().mean(-1)       # (B,1,H)
                    row_smooth = F.avg_pool1d(
                        F.pad(row_mean, (krow // 2, krow // 2), mode="replicate"),
                        kernel_size=krow, stride=1)
                    row_hp = row_mean - row_smooth
                    loss = loss + opt.stripe_w * (row_hp ** 2).mean()
            optim.zero_grad(set_to_none=True)
            scaler.scale(loss).backward()
            if opt.grad_clip > 0:
                scaler.unscale_(optim)
                torch.nn.utils.clip_grad_norm_(model.parameters(), opt.grad_clip)
            if torch.isfinite(loss):
                scaler.step(optim)
            else:
                n_skip += 1
            scaler.update(); sched.step()
            run += float(loss.item())
            gstep = ep * len(dl) + bi + 1
            if opt.ckpt_every_steps and is_main and gstep % opt.ckpt_every_steps == 0:
                _sd = _unwrap(model).state_dict()
                torch.save(_sd, f"{opt.results_dir}/{opt.exp}/model_s{gstep}.pth")
                print(f"  [ckpt] step {gstep} -> model_s{gstep}.pth", flush=True)
            if bi % 100 == 0 and is_main:
                _fx = f" flick={float(_flick.detach()):.5f}(x{opt.flicker_w}={opt.flicker_w*float(_flick.detach()):.5f})" \
                      if _flick is not None else ""
                _ps = (f" pseudo_trace={float(_pseudo_trace.detach()):.5f}"
                       f" pseudo_amp={float(_pseudo_amp.detach()):.5f}") \
                      if _pseudo_trace is not None else ""
                _sp = (f" spatial_pen_term={float(_pen.detach()):.5f}"
                       if _pen is not None else "")
                _gx = (f" gain={float(_gain.detach()):.5f}" if _gain is not None else "")
                _sx = (f" selfcon={float(_selfcon.detach()):.5f}"
                       f"(x{opt.selfcon_w}={opt.selfcon_w*float(_selfcon.detach()):.5f})"
                       if _selfcon is not None else "")
                print(f"  ep{ep} b{bi}/{len(dl)} loss={loss.item():.4f} "
                      f"lr={sched.get_last_lr()[0]:.2e} skip={n_skip}{_fx}{_ps}{_sp}{_gx}{_sx}", flush=True)
        # all-reduce mean_loss so every rank agrees on the early-stop decision and breaks
        # in lockstep (a per-rank divergence would deadlock at the next collective).
        mean_loss = run / len(dl)
        if is_ddp:
            t = torch.tensor([mean_loss], device=dev)
            dist.all_reduce(t, op=dist.ReduceOp.SUM)
            mean_loss = float(t.item()) / world_size
        improved = mean_loss < best_loss - opt.min_delta
        if improved:
            best_loss = mean_loss; bad_epochs = 0
        else:
            bad_epochs += 1
        if is_main:                                  # only rank 0 writes checkpoints
            sd = _unwrap(model).state_dict()
            torch.save(sd, f"{opt.results_dir}/{opt.exp}/model_{ep}.pth")
            torch.save(dict(model=sd, opt=optim.state_dict(), scaler=scaler.state_dict(),
                            sched=sched.state_dict(), epoch=ep), ckpt_path)
            if improved:
                torch.save(sd, f"{opt.results_dir}/{opt.exp}/model_best.pth")
            print(f"[ep {ep}] mean_loss={mean_loss:.4f} best={best_loss:.4f} bad={bad_epochs} "
                  f"skip={n_skip} {time.time() - t0:.0f}s -> model_{ep}.pth", flush=True)
            if FE is not None and (ep % opt.eval_every == 0 or ep == opt.epochs - 1):
                try:
                    r = FE(_unwrap(model), ds.mean, ds.std, batch_size=opt.batch_size, device=dev)
                    print(f"[frontier ep {ep}] noise_red={r['noise_red']:.2f}x  "
                          f"spk_keep%={r['spk_keep']:.1f}  spk_SNR={r['spk_snr']:.2f}  "
                          f"detect%={100 * r['detect']:.1f}", flush=True)
                except Exception as e:
                    print(f"[frontier ep {ep}] eval FAILED: {type(e).__name__}: {e}", flush=True)
                model.train()
        if is_ddp:
            dist.barrier()                           # resync after rank-0-only work
        if opt.patience and bad_epochs >= opt.patience:
            if is_main:
                print(f"[early-stop] no mean_loss improvement (>{opt.min_delta}) in {bad_epochs} "
                      f"epochs; stopping at ep{ep} (best={best_loss:.4f}, model_best.pth)", flush=True)
            break
    if is_main:
        print("DONE", flush=True)
    if is_ddp and dist.is_initialized():
        dist.barrier()
        dist.destroy_process_group()


if __name__ == "__main__":
    main()

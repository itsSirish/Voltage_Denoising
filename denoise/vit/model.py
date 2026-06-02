"""
MAE-ST center-frame denoiser (Track B contribution).

Design (decided 2026-05-30, grounded in denoise/noise_gate.py):
  Predict the noisy CENTER frame t from a temporal context window
  {t-k..t-1, t+1..t+k} -- the center frame is NEVER fed to the network
  (whole-center-frame blind region, temporal thickness = 1). Because the noise
  gate showed per-pixel TEMPORAL noise is white, the center frame's noise is
  independent of every context frame, so the network's optimal output is
  E[signal_t | context] = the denoised center frame, and the irreducible loss
  is exactly the center's unpredictable independent noise. ZERO spatial leak
  (no frame-t pixel is ever visible), so the 1px spatial noise correlation that
  forces SUPPORT to use bs_size=3 is irrelevant here.

  PROPERTY (documented, not a bug): this recovers the slow SUBTHRESHOLD Vm but
  is structurally SPIKE-BLIND -- a 1-3ms spike (~0.5-1.3 frames at 440Hz) sits
  in frame t but not its temporal neighbors, so it cannot be predicted from
  context. Spike recovery needs same-frame SPATIAL neighbors (Track A / SUPPORT).
  Tracks A and B are therefore complementary.

Architecture: per-frame Conv2d patch embed (tubelet temporal=1) -> separable
spatial+temporal positional embeddings -> ViT encoder over the T*N context
tokens -> a set of N learnable center-frame query tokens cross through a shallow
decoder -> linear head -> unpatchify -> predicted center frame.

hidden_size=768 / depth=12 / heads=12 matches ViT-Base so the encoder blocks can
optionally be warm-started from a pretrained VideoMAE encoder (ablation flag;
patch-embed & pos-embeds are always fresh). Pretrained transfer is the
lowest-confidence part of the plan -- treat as ablation, do not bank on it.
"""
import math
import torch
import torch.nn as nn


class Block(nn.Module):
    """Standard pre-norm transformer block (matches ViT/VideoMAE layout)."""
    def __init__(self, dim, heads, mlp_ratio=4.0, drop=0.0):
        super().__init__()
        self.norm1 = nn.LayerNorm(dim)
        self.attn = nn.MultiheadAttention(dim, heads, dropout=drop, batch_first=True)
        self.norm2 = nn.LayerNorm(dim)
        h = int(dim * mlp_ratio)
        self.mlp = nn.Sequential(nn.Linear(dim, h), nn.GELU(), nn.Linear(h, dim))

    def forward(self, x):
        y = self.norm1(x)
        x = x + self.attn(y, y, y, need_weights=False)[0]
        x = x + self.mlp(self.norm2(x))
        return x


def _sincos_1d(n, dim):
    """Standard 1D sin-cos positional table (n, dim)."""
    pos = torch.arange(n).float()[:, None]
    omega = torch.arange(dim // 2).float() / (dim // 2)
    omega = 1.0 / (10000 ** omega)
    out = pos * omega[None, :]
    return torch.cat([torch.sin(out), torch.cos(out)], dim=1)


class MAEST_Denoiser(nn.Module):
    def __init__(self, img_size=(160, 384), patch=16, in_ch=1, n_context=8,
                 dim=768, depth=12, heads=12,
                 dec_dim=384, dec_depth=4, dec_heads=6):
        super().__init__()
        self.img_size = img_size
        self.patch = patch
        self.in_ch = in_ch
        self.n_context = n_context
        self.gh, self.gw = img_size[0] // patch, img_size[1] // patch
        self.n_spatial = self.gh * self.gw
        self.patch_dim = in_ch * patch * patch
        self.dim = dim

        # per-frame patch embedding (tubelet temporal = 1)
        self.patch_embed = nn.Conv2d(in_ch, dim, kernel_size=patch, stride=patch)

        # separable positional embeddings (fixed sin-cos, registered buffers)
        self.register_buffer("pos_spatial", _sincos_1d(self.n_spatial, dim)[None])  # (1,N,dim)
        self.register_buffer("pos_temporal", _sincos_1d(n_context, dim)[None])       # (1,T,dim)

        self.encoder = nn.ModuleList([Block(dim, heads) for _ in range(depth)])
        self.enc_norm = nn.LayerNorm(dim)

        # decoder: project encoder tokens, plus N learnable center-frame queries
        self.enc_to_dec = nn.Linear(dim, dec_dim)
        self.query = nn.Parameter(torch.zeros(1, self.n_spatial, dec_dim))
        nn.init.normal_(self.query, std=0.02)
        self.register_buffer("dec_pos_spatial", _sincos_1d(self.n_spatial, dec_dim)[None])
        self.register_buffer("dec_pos_temporal", _sincos_1d(n_context, dec_dim)[None])
        # MULTI-TASK spatial blind-spot: an extra temporal position for the (optionally)
        # fed blind-spotted CENTER frame. Non-persistent so old temporal-only checkpoints
        # (which lack these keys) still load strict=True. Row n_context = "the frame just
        # after the neighbors", distinct from every neighbor position.
        self.register_buffer("pos_temporal_center",
                             _sincos_1d(n_context + 1, dim)[n_context][None, None], persistent=False)      # (1,1,dim)
        self.register_buffer("dec_pos_temporal_center",
                             _sincos_1d(n_context + 1, dec_dim)[n_context][None, None], persistent=False)  # (1,1,dec_dim)
        self.decoder = nn.ModuleList([Block(dec_dim, dec_heads) for _ in range(dec_depth)])
        self.dec_norm = nn.LayerNorm(dec_dim)
        self.head = nn.Linear(dec_dim, self.patch_dim)

        self.apply(self._init)

    @staticmethod
    def _init(m):
        if isinstance(m, nn.Linear):
            nn.init.xavier_uniform_(m.weight)
            if m.bias is not None:
                nn.init.zeros_(m.bias)
        elif isinstance(m, nn.LayerNorm):
            nn.init.ones_(m.weight)
            nn.init.zeros_(m.bias)

    def unpatchify(self, patches):
        """(B, N, patch_dim) -> (B, in_ch, H, W)."""
        B = patches.shape[0]
        p, c = self.patch, self.in_ch
        x = patches.reshape(B, self.gh, self.gw, c, p, p)
        x = x.permute(0, 3, 1, 4, 2, 5).reshape(B, c, self.gh * p, self.gw * p)
        return x

    def forward(self, context, center=None):
        """context: (B, T, in_ch, H, W) -- the neighbour frames (center EXCLUDED).
        center : optional (B, in_ch, H, W) -- the BLIND-SPOTTED center frame, fed only
                 in the MULTI-TASK spatial regime so the model can use same-frame spatial
                 neighbours to recover spikes (SUPPORT-style). When None, behaviour is
                 byte-identical to the temporal-only model (subthreshold regime).
        returns predicted center frame (B, in_ch, H, W)."""
        B, T = context.shape[:2]
        assert T == self.n_context, f"expected {self.n_context} context frames, got {T}"
        x = context.reshape(B * T, self.in_ch, *self.img_size)
        x = self.patch_embed(x)                              # (B*T, dim, gh, gw)
        x = x.flatten(2).transpose(1, 2)                     # (B*T, N, dim)
        x = x.reshape(B, T, self.n_spatial, self.dim)
        x = x + self.pos_spatial[:, None] + self.pos_temporal[:, :, None]
        if center is not None:
            c = self.patch_embed(center).flatten(2).transpose(1, 2)   # (B, N, dim)
            c = c.reshape(B, 1, self.n_spatial, self.dim)
            c = c + self.pos_spatial[:, None] + self.pos_temporal_center[:, :, None]
            x = torch.cat([x, c], dim=1)                     # (B, T+1, N, dim)
        F = x.shape[1]
        x = x.reshape(B, F * self.n_spatial, self.dim)

        for blk in self.encoder:
            x = blk(x)
        x = self.enc_norm(x)

        # decoder: context memory + center-frame queries, jointly self-attended
        mem = self.enc_to_dec(x)                             # (B, F*N, dec_dim)
        mem = mem.reshape(B, F, self.n_spatial, -1)
        tpos = self.dec_pos_temporal                         # (1, T, dec_dim)
        if center is not None:
            tpos = torch.cat([tpos, self.dec_pos_temporal_center], dim=1)  # (1, T+1, dec_dim)
        mem = mem + self.dec_pos_spatial[:, None] + tpos[:, :, None]
        mem = mem.reshape(B, F * self.n_spatial, -1)
        q = self.query.expand(B, -1, -1) + self.dec_pos_spatial  # center queries (no temporal -> "the held-out frame")
        d = torch.cat([mem, q], dim=1)
        for blk in self.decoder:
            d = blk(d)
        d = self.dec_norm(d[:, -self.n_spatial:])            # take the query outputs
        pred = self.head(d)                                  # (B, N, patch_dim)
        return self.unpatchify(pred)


def load_pretrained_encoder(model, hf_name="MCG-NJU/videomae-base"):
    """ABLATION: best-effort warm-start encoder blocks from a pretrained VideoMAE
    encoder. Only shape-matching tensors load; patch-embed/pos/decoder stay fresh.
    Returns (#loaded, #total). Lowest-confidence part of the plan."""
    from transformers import VideoMAEModel
    src = VideoMAEModel.from_pretrained(hf_name).state_dict()
    tgt = model.state_dict()
    loaded = 0
    # map HF encoder.layer.{i}.* -> our encoder.{i}.* by matching shapes positionally
    import re
    hf_layers = {}
    for k, v in src.items():
        m = re.match(r"encoder\.layer\.(\d+)\.(.*)", k)
        if m:
            hf_layers.setdefault(int(m.group(1)), {})[m.group(2)] = v
    # crude name bridge: attention q/k/v packed differently; only load LN + MLP-ish
    # that match by shape to stay robust across versions.
    for i, blk in enumerate(model.encoder):
        if i not in hf_layers:
            continue
        for name, p in blk.named_parameters():
            full = f"encoder.{i}.{name}"
            for hv in hf_layers[i].values():
                if hv.shape == p.shape:
                    with torch.no_grad():
                        p.copy_(hv)
                    loaded += 1
                    break
    return loaded, sum(1 for _ in model.parameters())


if __name__ == "__main__":
    m = MAEST_Denoiser(n_context=8)
    x = torch.randn(2, 8, 1, 160, 384)
    y = m(x)
    print("ctx", x.shape, "-> pred center", y.shape)
    print("params (M):", sum(p.numel() for p in m.parameters()) / 1e6)

"""SUPPORTFormer v3 — smooth-first redesign (2026-06-04).

WHY (diagnosed line-by-line vs sd5963's multitask ViT, which is SMOOTH at flicker 9.1 while
our v2 was jittery at flicker 16):
  * multitask ViT: the deployed denoised frame is a PURE TEMPORAL prediction -- predict the
    center frame from its temporal neighbours via an ENCODER + center-query DECODER; the
    center's own pixels never enter. Its spatial blind-spot is a TRAINING-ONLY auxiliary task
    (center=blind-spotted, scored only at masked pixels) and is NEVER fused into the image.
  * SUPPORTFormer v2: ALWAYS fused the spatial Laine stream into every output pixel
    (readout(concat(ctx,bs))) -> the center frame's per-pixel noise rode into the output =>
    jitter. It also pooled the temporal context with a crude .mean(1) instead of a decoder.

v3 = port the ViT's exact temporal backbone so the OUTPUT is the smooth temporal prediction.
An OPTIONAL Laine spike head can be enabled LATER (use_spike=True) and is added back as a
GATED residual (gate init ~0 so it starts as a no-op) -> "smooth first, spikes later".

forward: (B, T, H, W) window -> (B, 1, H, W) denoised center. center index = T//2 is NEVER
seen by the temporal path (whole-center-frame temporal blind spot, like the ViT).
"""
import torch
import torch.nn as nn


class Block(nn.Module):
    """pre-norm transformer block (ViT/VideoMAE layout)."""
    def __init__(self, dim, heads, mlp_ratio=4.0):
        super().__init__()
        self.norm1 = nn.LayerNorm(dim)
        self.attn = nn.MultiheadAttention(dim, heads, batch_first=True)
        self.norm2 = nn.LayerNorm(dim)
        h = int(dim * mlp_ratio)
        self.mlp = nn.Sequential(nn.Linear(dim, h), nn.GELU(), nn.Linear(h, dim))

    def forward(self, x):
        y = self.norm1(x)
        x = x + self.attn(y, y, y, need_weights=False)[0]
        x = x + self.mlp(self.norm2(x))
        return x


class FactorizedBlock(nn.Module):
    """TimeSformer/ViViT divided space-time attention: TEMPORAL attention (over frames, per
    spatial location) then SPATIAL attention (over patches, per frame), then MLP. Operates on
    (B, T, N, dim). Cheaper than joint T*N attention and video-native."""
    def __init__(self, dim, heads, mlp_ratio=4.0):
        super().__init__()
        self.tn = nn.LayerNorm(dim); self.tattn = nn.MultiheadAttention(dim, heads, batch_first=True)
        self.sn = nn.LayerNorm(dim); self.sattn = nn.MultiheadAttention(dim, heads, batch_first=True)
        self.mn = nn.LayerNorm(dim)
        h = int(dim * mlp_ratio)
        self.mlp = nn.Sequential(nn.Linear(dim, h), nn.GELU(), nn.Linear(h, dim))

    def forward(self, x):                            # (B, T, N, dim)
        B, T, N, D = x.shape
        y = self.tn(x).permute(0, 2, 1, 3).reshape(B * N, T, D)         # temporal
        y = self.tattn(y, y, y, need_weights=False)[0].reshape(B, N, T, D).permute(0, 2, 1, 3)
        x = x + y
        y = self.sn(x).reshape(B * T, N, D)                            # spatial
        y = self.sattn(y, y, y, need_weights=False)[0].reshape(B, T, N, D)
        x = x + y
        return x + self.mlp(self.mn(x))


def _sincos_1d(n, dim):
    pos = torch.arange(n).float()[:, None]
    omega = 1.0 / (10000 ** (torch.arange(dim // 2).float() / (dim // 2)))
    out = pos * omega[None, :]
    return torch.cat([torch.sin(out), torch.cos(out)], dim=1)


class TemporalUNet(nn.Module):
    """[2026-11-17] SUPPORT-style temporal branch: a 2D U-Net that takes the context frames as input channels (frame t excluded) and
    predicts frame t. Same role as the transformer (y-hat_LF); used to test 'DenCell with a U-Net instead of the transformer'.
    Widths 64-128-256-512 (~7.8 M parameters, about the tiny transformer's 7.7 M)."""
    def __init__(self, cin, widths=(64, 128, 256, 512)):
        super().__init__()
        def block(i, o): return nn.Sequential(nn.Conv2d(i, o, 3, padding=1), nn.ReLU(inplace=True), nn.Conv2d(o, o, 3, padding=1), nn.ReLU(inplace=True))
        self.enc = nn.ModuleList(); c = cin
        for w in widths: self.enc.append(block(c, w)); c = w
        self.dec = nn.ModuleList([block(widths[i + 1] + widths[i], widths[i]) for i in range(len(widths) - 2, -1, -1)])
        self.out = nn.Conv2d(widths[0], 1, 1)
    def forward(self, x):
        skips = []
        for i, e in enumerate(self.enc):
            x = e(x)
            if i < len(self.enc) - 1: skips.append(x); x = nn.functional.max_pool2d(x, 2)
        for d in self.dec:
            s = skips.pop(); x = nn.functional.interpolate(x, size=s.shape[-2:], mode="bilinear", align_corners=False); x = d(torch.cat([x, s], 1))
        return self.out(x)


class SUPPORTFormerV3(nn.Module):
    def __init__(self, in_channels, img_size=(160, 384), patch=16,
                 dim=768, depth=12, heads=12,
                 dec_dim=384, dec_depth=4, dec_heads=6, backbone="joint",
                 use_spike=False, laine_ch=48, laine_out=32, pretrained=False,
                 center_mode="blind", residual_scale=0.25, bs_radius=2,
                 temporal_center_visible=False, shared_query=False, no_pos_sp=False,
                 laine_k=3, laine_k1=0):
        super().__init__()
        self.in_channels = in_channels
        self.center = in_channels // 2
        self.temporal_center_visible = bool(temporal_center_visible)
        self.n_ctx = (
            in_channels
            if self.temporal_center_visible
            else in_channels - 1
        )
        self.patch = patch; self.dim = dim
        H, W = img_size; self.img_size = img_size
        self.gh, self.gw = H // patch, W // patch
        self.n_sp = self.gh * self.gw
        self.patch_dim = patch * patch              # in_ch=1
        self.center_mode = center_mode
        self.residual_scale = float(residual_scale)

        # ---- temporal backbone (== sd5963 MAEST_Denoiser) ----
        self.patch_embed = nn.Conv2d(1, dim, patch, patch)
        self.register_buffer("pos_sp", _sincos_1d(self.n_sp, dim)[None])      # (1,N,dim)
        self.register_buffer("pos_tp", _sincos_1d(self.n_ctx, dim)[None])     # (1,T,dim)
        self.backbone = backbone                     # "joint" (ViT) or "factorized" (TimeSformer) or "unet" (2026-11-17, SUPPORT-style)
        if backbone == "unet":
            self.unet = TemporalUNet(self.n_ctx)
        Blk = FactorizedBlock if backbone == "factorized" else Block
        self.encoder = nn.ModuleList([Blk(dim, heads) for _ in range(depth)])
        self.enc_norm = nn.LayerNorm(dim)
        self.enc_to_dec = nn.Linear(dim, dec_dim)
        # THE POSITION-MEMORISATION PARAMETER.  Every other position code in this model is a
        # FIXED sin-cos buffer; this is the only LEARNED per-absolute-position tensor, and it is
        # where the layout gets memorised (measured: 4 px roll -> 63% relRMS on this branch,
        # 1.3% on the conv branch; patch-ALIGNED shifts are worse, so it is not aliasing).
        # It is also why n_sp = 240/384/360/492 makes checkpoints unloadable across FOVs.
        # shared_query=True collapses it to ONE vector broadcast to every position -- position is
        # then carried only by dec_pos_sp, which is fixed sin-cos -- making the decoder
        # translation-equivariant by construction AND size-independent.
        # THE REMAINING HALF OF THE POSITION PROBLEM.  shared_query removes the only LEARNED
        # per-absolute-position parameter, but pos_sp / dec_pos_sp are fixed sin-cos codes of the
        # ABSOLUTE patch index, and a transformer that adds absolute position codes is not
        # translation-equivariant whether or not they are learned.  Measured on run12: with
        # shared_query + patch training the 16 px shift improves 0.805 -> 0.380 but the 4 px shift
        # gets WORSE (0.423 -> 0.489).  no_pos_sp drops the SPATIAL codes entirely (keeping the
        # TEMPORAL ones, which carry the axis the signal actually lives on), making the encoder a
        # set-of-patches operation and hence translation-equivariant by construction.
        self.no_pos_sp = bool(no_pos_sp)
        self.shared_query = bool(shared_query)
        q_n = 1 if self.shared_query else self.n_sp
        self.query = nn.Parameter(torch.zeros(1, q_n, dec_dim)); nn.init.normal_(self.query, std=0.02)
        self.register_buffer("dec_pos_sp", _sincos_1d(self.n_sp, dec_dim)[None])
        self.register_buffer("dec_pos_tp", _sincos_1d(self.n_ctx, dec_dim)[None])
        self.decoder = nn.ModuleList([Block(dec_dim, dec_heads) for _ in range(dec_depth)])
        self.dec_norm = nn.LayerNorm(dec_dim)
        self.head = nn.Linear(dec_dim, self.patch_dim)

        # Leakage-safe center-frame branch. LaineBlindSpot excludes the target pixel and
        # its correlated spatial ring. All subsequent mixing is 1x1, so neighboring
        # features cannot route the target value back into its own prediction.
        if center_mode == "spatial_blind":
            from laine import LaineBlindSpot
            self.spatial_bs = LaineBlindSpot(
                cin=1, ch=laine_ch, out_ch=laine_out, bs_radius=bs_radius,
                k=int(laine_k), k1=(int(laine_k1) or None))
            self.spatial_fuse = nn.Sequential(
                nn.Conv2d(laine_out + 1, 64, 1), nn.GELU(),
                nn.Conv2d(64, 32, 1), nn.GELU(),
                nn.Conv2d(32, 1, 1))

        # Center-visible variants.  The branch is deliberately small and local: the
        # transformer estimates the temporally predictable baseline while this branch
        # can retain same-frame, spatially coherent events.  Training corrupts sparse
        # center pixels (see train.py), preventing a trivial pixel-copy solution.
        if center_mode not in {"blind", "spatial_blind"}:
            self.center_net = nn.Sequential(
                nn.Conv2d(2, 32, 3, padding=1), nn.GELU(),
                nn.Conv2d(32, 32, 3, padding=1), nn.GELU(),
                nn.Conv2d(32, 1, 3, padding=1))
            if center_mode in {"gated", "adaptive_window"}:
                self.center_gate = nn.Sequential(
                    nn.Conv2d(2, 16, 5, padding=2), nn.GELU(),
                    nn.Conv2d(16, 1, 1))

        # ---- OPTIONAL gated spike head (off by default = smooth first) ----
        self.use_spike = use_spike
        if use_spike:
            from laine import LaineBlindSpot
            self.bs = LaineBlindSpot(cin=1, ch=laine_ch, out_ch=laine_out)
            self.spike_head = nn.Sequential(nn.Conv2d(laine_out, 32, 1), nn.ReLU(), nn.Conv2d(32, 1, 1))
            self.gate = nn.Parameter(torch.tensor(-4.0))     # sigmoid(-4)=0.018 -> starts ~no-op
        self.apply(self._init)
        if center_mode == "spatial_blind":
            # A blind checkpoint warm-start begins exactly at its temporal prediction.
            nn.init.zeros_(self.spatial_fuse[-1].weight)
            nn.init.zeros_(self.spatial_fuse[-1].bias)
        if pretrained and backbone == "joint":
            try:
                from model_v2 import load_videomae_encoder
                n = load_videomae_encoder(self.encoder)
                print(f"[pretrained] VideoMAE warm-started {n} tensors", flush=True)
            except Exception as e:
                print(f"[pretrained] skip ({type(e).__name__}: {e})", flush=True)
        elif pretrained:
            print("[pretrained] skip: VideoMAE warm-start only supports the joint backbone", flush=True)

    @staticmethod
    def _init(m):
        if isinstance(m, nn.Linear):
            nn.init.xavier_uniform_(m.weight)
            if m.bias is not None: nn.init.zeros_(m.bias)
        elif isinstance(m, nn.LayerNorm):
            nn.init.ones_(m.weight); nn.init.zeros_(m.bias)

    def _unpatchify(self, p):                        # (B,N,patch_dim) -> (B,1,H,W)
        B = p.shape[0]
        x = p.reshape(B, self.gh, self.gw, 1, self.patch, self.patch)
        return x.permute(0, 3, 1, 4, 2, 5).reshape(B, 1, self.gh * self.patch, self.gw * self.patch)

    def forward_temporal(self, ctx):                 # ctx: (B, n_ctx, H, W) neighbours only
        if self.backbone == "unet":
            return self.unet(ctx)
        B, T, H, W = ctx.shape
        xe = self.patch_embed(ctx.reshape(B * T, 1, H, W)).flatten(2).transpose(1, 2)
        xe = xe.reshape(B, T, self.n_sp, self.dim) + self.pos_tp[:, :, None]
        if not self.no_pos_sp:
            xe = xe + self.pos_sp[:, None]
        if self.backbone == "factorized":
            for blk in self.encoder:                 # divided space-time on (B,T,N,dim)
                xe = blk(xe)
            xe = xe.reshape(B, T * self.n_sp, self.dim)
        else:
            xe = xe.reshape(B, T * self.n_sp, self.dim)
            for blk in self.encoder:                 # joint attention on (B, T*N, dim)
                xe = blk(xe)
        xe = self.enc_norm(xe)
        mem = self.enc_to_dec(xe).reshape(B, T, self.n_sp, -1)
        mem = mem + self.dec_pos_tp[:, :, None]
        if not self.no_pos_sp:
            mem = mem + self.dec_pos_sp[:, None]
        mem = mem.reshape(B, T * self.n_sp, -1)
        q = self.query.expand(B, self.n_sp, -1)                      # center queries (no temporal pos)
        if not self.no_pos_sp:
            q = q + self.dec_pos_sp
        d = torch.cat([mem, q], dim=1)
        for blk in self.decoder:
            d = blk(d)
        d = self.dec_norm(d[:, -self.n_sp:])
        return self._unpatchify(self.head(d))        # (B,1,H,W) smooth temporal prediction

    def forward(self, x):                            # x: (B, T, H, W)
        if self.temporal_center_visible:
            ctx = x
        else:
            ctx = torch.cat(
                [x[:, :self.center], x[:, self.center + 1:]], dim=1
            )
        out = self.forward_temporal(ctx)
        self.last_spatial_contribution = None
        if self.center_mode == "spatial_blind":
            center = x[:, self.center:self.center + 1]
            spatial = self.spatial_bs(center)
            contribution = self.spatial_fuse(torch.cat([out, spatial], dim=1))
            # Exposed so the trainer can price the spatial branch. Measured 2026-08-13:
            # over 36 epochs this branch's DC gain climbs 0.63 -> 1.30 while the temporal
            # branch's falls 0.367 -> 0.191, i.e. training switches off the only path that
            # can average independent frames. Nothing here changes the forward result;
            # --spatial_pen in train.py is what makes it cost something.
            self.last_spatial_contribution = contribution
            out = out + contribution
        elif self.center_mode != "blind":
            center = x[:, self.center:self.center + 1]
            correction = torch.tanh(self.center_net(torch.cat([center, out], dim=1)))
            if self.center_mode == "residual":
                out = out + self.residual_scale * correction
            else:
                # Initialize near the temporal estimate, then learn where same-frame
                # evidence is needed. adaptive_window uses the same fusion but is trained
                # with variable context masks and stronger context dropout.
                gate = torch.sigmoid(self.center_gate(torch.cat([center, out], dim=1)) - 2.0)
                out = out + gate * self.residual_scale * correction
        if self.use_spike:                           # gated spike residual (starts ~0)
            bs_out = self.bs(x[:, self.center:self.center + 1])
            out = out + torch.sigmoid(self.gate) * self.spike_head(bs_out)
        return out


if __name__ == "__main__":
    torch.manual_seed(0)
    T = 9
    m = SUPPORTFormerV3(in_channels=T, dim=768, depth=12, heads=12, use_spike=False).eval()
    print("params(M):", round(sum(p.numel() for p in m.parameters()) / 1e6, 1))
    x = torch.randn(2, T, 160, 384)
    with torch.no_grad():
        y0 = m(x); print("output:", tuple(y0.shape))
        # temporal blind spot: perturbing the CENTER frame must NOT change the output
        x2 = x.clone(); x2[:, T // 2] += 1000.0
        dc = (m(x2) - y0).abs().max().item()
        # perturbing a NEIGHBOUR frame SHOULD change it
        x3 = x.clone(); x3[:, 0] += 1000.0
        dn = (m(x3) - y0).abs().max().item()
        print(f"|dout| center-perturb={dc:.3e} (must be ~0)  neighbour-perturb={dn:.3e} (must be >0)")
        assert dc < 1e-3 and dn > 1e-3, "temporal blind spot broken!"
        print("OK: whole-center-frame temporal blind spot holds (smooth, spike-blind by design).")

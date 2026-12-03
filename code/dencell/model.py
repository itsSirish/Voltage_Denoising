"""SUPPORTFormer — SUPPORT's spatial blind-spot denoiser with the temporal-context U-Net
REPLACED by a transformer encoder.

Two streams (exactly SUPPORT's design):
  * TEMPORAL CONTEXT (neighbor frames, center EXCLUDED): a ViT-style transformer encoder
    -> per-pixel feature map. Global receptive field + attention over space&time.
    (This is the part we innovate: SUPPORT used a local U-Net here.)
  * SPATIAL BLIND-SPOT (center frame only): SUPPORT's hole-conv stack (ConvHole2D), kept
    byte-faithful. Each pixel predicted from its spatial neighbors, NEVER its own value.

The two fuse and read out the denoised center frame. Blind-spot guarantee is preserved:
the prediction for pixel (y,x,t) sees neither frame t (transformer drops it) nor pixel
(y,x)'s own value (hole) -> training against the noisy center frame is statistically
unbiased (Noise2Self / SUPPORT). Set bs_size>=3 because the noise here is ~1px-correlated.
"""
import torch
import torch.nn as nn

from convhole import ConvHole2D


class SUPPORTFormer(nn.Module):
    def __init__(self, in_channels, img_size=(160, 384), patch=16,
                 dim=256, depth_tf=4, heads=8, dec_dim_mult=4,
                 blind_conv_channels=64, one_by_one_channels=(32, 16),
                 depth=5, last_layer_channels=(64, 32, 16), bs_size=(3, 3)):
        super().__init__()
        self.in_channels = in_channels            # T = 2k+1 (window incl. center)
        self.center = in_channels // 2            # center frame index
        self.n_ctx = in_channels - 1              # neighbor frames (transformer input)
        self.out_channels = 1
        self.one_by_one_channels = list(one_by_one_channels)
        self.depth3x3 = depth
        self.depth5x5 = depth - 2
        self.blind_conv_channels = blind_conv_channels
        self.last_layer_channels = list(last_layer_channels)
        self.bs_size = [bs_size, bs_size] if isinstance(bs_size, int) else list(bs_size)
        self.relu = nn.ReLU()

        self.Cf = self.one_by_one_channels[-1]    # transformer feature-map channels (=unet_out role)
        self.patch = patch
        self.dim = dim
        H, W = img_size
        self.h, self.w = H // patch, W // patch
        self.n_sp = self.h * self.w
        self._gen_tformer(depth_tf, heads, dec_dim_mult)
        self._gen_bsnet()

        last_layers = []
        for idx, c in enumerate(self.last_layer_channels):
            c_in = 2 * self.one_by_one_channels[-1] if idx == 0 else self.last_layer_channels[idx - 1]
            last_layers.append(nn.Conv2d(c_in, c, kernel_size=1))
        last_layers.append(nn.Conv2d(self.last_layer_channels[-1], self.out_channels, kernel_size=1))
        self.last_layers = nn.ModuleList(last_layers)

    # ---------------- transformer temporal-context encoder ----------------
    def _gen_tformer(self, depth_tf, heads, dec_dim_mult):
        self.patch_embed = nn.Conv2d(1, self.dim, self.patch, self.patch)
        self.pos_sp = nn.Parameter(torch.randn(self.n_sp, self.dim) * 0.02)
        self.pos_tp = nn.Parameter(torch.randn(self.n_ctx, self.dim) * 0.02)
        enc = nn.TransformerEncoderLayer(self.dim, heads, self.dim * dec_dim_mult,
                                         batch_first=True, activation="gelu", norm_first=True)
        self.encoder = nn.TransformerEncoder(enc, depth_tf)
        self.enc_norm = nn.LayerNorm(self.dim)
        self.dec_head = nn.Linear(self.dim, self.Cf * self.patch * self.patch)

    def forward_tformer(self, x):                 # x: (B, n_ctx, H, W) neighbor frames
        B, Tn, H, W = x.shape
        xe = self.patch_embed(x.reshape(B * Tn, 1, H, W))      # (B*Tn, dim, h, w)
        xe = xe.flatten(2).transpose(1, 2).reshape(B, Tn, self.n_sp, self.dim)
        xe = xe + self.pos_sp[None, None] + self.pos_tp[None, :, None]
        xe = self.encoder(xe.reshape(B, Tn * self.n_sp, self.dim))
        xe = self.enc_norm(xe).reshape(B, Tn, self.n_sp, self.dim).mean(1)   # pool over frames
        dec = self.dec_head(xe).reshape(B, self.h, self.w, self.Cf, self.patch, self.patch)
        return dec.permute(0, 3, 1, 4, 2, 5).reshape(B, self.Cf, H, W)       # (B, Cf, H, W)

    # ---------------- SUPPORT hole-conv blind-spot stream (faithful) ----------------
    def _gen_bsnet(self):
        self.scalars_3x3 = nn.ParameterList(
            [nn.Parameter(torch.ones(1 if d == 0 else self.blind_conv_channels))
             for d in range(self.depth3x3 - 1)])
        self.scalars_5x5 = nn.ParameterList(
            [nn.Parameter(torch.ones(1 if d == 0 else self.blind_conv_channels))
             for d in range(self.depth5x5 - 1)])
        self.conv3x3 = nn.ModuleList(
            [nn.Conv2d(self.one_by_one_channels[-1], self.blind_conv_channels, 3, padding=1), self.relu])
        self.conv5x5 = nn.ModuleList(
            [nn.Conv2d(self.one_by_one_channels[-1], self.blind_conv_channels, 5, padding=2), self.relu])

        b3 = []
        for d in range(self.depth3x3):
            c_in = 1 if d == 0 else self.blind_conv_channels
            pd = [pow(2, d), pow(2, d)]
            if d == self.depth3x3 - 1:
                pd[0] += self.bs_size[0] // 2; pd[1] += self.bs_size[1] // 2
            b3 += [ConvHole2D(c_in, self.blind_conv_channels, 3, padding=pd, dilation=pd), self.relu]
        self.blind_convs3x3 = nn.ModuleList(b3)

        b5 = []
        for d in range(self.depth5x5):
            c_in = 1 if d == 0 else self.blind_conv_channels
            pd = [pow(3, d), pow(3, d)]
            if d == self.depth5x5 - 1:
                pd[0] += self.bs_size[0] // 2; pd[1] += self.bs_size[1] // 2
            b5 += [ConvHole2D(c_in, self.blind_conv_channels, 5,
                              padding=[pd[0] * 2, pd[1] * 2], dilation=pd), self.relu]
        self.blind_convs5x5 = nn.ModuleList(b5)

        out_convs = []
        for idx, c in enumerate(self.one_by_one_channels):
            c_in = self.blind_conv_channels * 2 if idx == 0 else self.one_by_one_channels[idx - 1]
            out_convs += [nn.Conv2d(c_in, c, 1), self.relu]
        self.out_convs = nn.ModuleList(out_convs)

    def forward_bsnet(self, x, ctx_out):          # x: center frame (B,1,H,W); ctx_out: (B,Cf,H,W)
        hc = []
        ctx1 = self.conv3x3[1](self.conv3x3[0](ctx_out))
        for c in range(self.depth3x3):
            x1 = x if c == 0 else x1 + (self.scalars_3x3[c - 1] * x.permute(0, 2, 3, 1)).permute(0, 3, 1, 2)
            x1 = self.blind_convs3x3[2 * c + 1](self.blind_convs3x3[2 * c](x1))
            if c == 0:
                x1 = x1 + ctx1
            if c == self.depth3x3 - 1:
                hc.append(x1)
        ctx2 = self.conv5x5[1](self.conv5x5[0](ctx_out))
        for c in range(self.depth5x5):
            x2 = x if c == 0 else x2 + (self.scalars_5x5[c - 1] * x.permute(0, 2, 3, 1)).permute(0, 3, 1, 2)
            x2 = self.blind_convs5x5[2 * c + 1](self.blind_convs5x5[2 * c](x2))
            if c == 0:
                x2 = x2 + ctx2
            if c == self.depth5x5 - 1:
                hc.append(x2)
        x = torch.cat(hc, dim=1)
        for o_m in self.out_convs:
            x = o_m(x)
        return x

    def forward(self, x):                         # x: (B, T, H, W)
        ctx_in = torch.cat([x[:, :self.center], x[:, self.center + 1:]], dim=1)  # neighbor frames
        bs_in = x[:, self.center:self.center + 1]                                # center frame
        ctx_out = self.forward_tformer(ctx_in)                                   # (B,Cf,H,W) no frame t
        bsnet_out = self.forward_bsnet(bs_in, ctx_out)                           # (B,Cf,H,W) no own pixel
        x = torch.cat([ctx_out, bsnet_out], dim=1)
        for idx, layer in enumerate(self.last_layers):
            x = self.relu(layer(x)) if idx != len(self.last_layers) - 1 else layer(x)
        return x


if __name__ == "__main__":
    # correctness: shapes + the blind-spot must hold (output at center pixel of center
    # frame is INVARIANT to that pixel's value -> self-supervision is unbiased).
    torch.manual_seed(0)
    T = 9
    m = SUPPORTFormer(in_channels=T, img_size=(160, 384), dim=64, depth_tf=2, heads=4,
                      blind_conv_channels=16).eval()
    x = torch.randn(2, T, 160, 384)
    with torch.no_grad():
        y0 = m(x)
        print("output shape:", tuple(y0.shape))
        x2 = x.clone(); x2[:, T // 2, 80, 190] += 1000.0      # perturb center pixel of center frame
        y1 = m(x2)
        d_at = (y1 - y0)[:, 0, 80, 190].abs().max().item()
        d_else = (y1 - y0)[:, 0, 70, 150].abs().max().item()
        print(f"blind-spot check: |dout| at perturbed pixel = {d_at:.3e} (must be ~0); "
              f"at a neighbor = {d_else:.3e}")
        assert d_at < 1e-3, "BLIND SPOT LEAKS — center pixel influences its own prediction!"
        print("OK: blind spot holds.")
        print("params(M):", sum(p.numel() for p in m.parameters()) / 1e6)

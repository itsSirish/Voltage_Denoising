"""Laine et al. 2019 ("High-Quality Self-Supervised Deep Image Denoising") rotated
half-plane blind-spot — a stronger, still-provably-blind replacement for SUPPORT's dilated
hole-convs.

Idea: build a stack whose receptive field for output row r is STRICTLY the rows ABOVE r
(never r or below). Achieve it with 'shifted' convolutions: a normal same-conv sees rows
[r-K, r+K] (K = dilation*(k//2)); shifting the result DOWN by K+1 makes output(r) depend
only on rows <= r-1. Stacking such convs only ever looks further up, so the whole stack is
strictly-above. Run that stack on the input rotated by 0/90/180/270 deg and de-rotate: the
four branches cover the four half-planes around each pixel, ALL excluding the pixel itself.
Concatenate + 1x1 mix -> a feature that sees every neighbor but never the center pixel.
More expressive than dilated hole-convs (full half-plane context, learned per direction),
and the blind spot is exact (verified below)."""
import torch
import torch.nn as nn
import torch.nn.functional as F


def shift_down(x, n):
    if n == 0:
        return x
    H = x.shape[2]
    return F.pad(x, (0, 0, n, 0))[:, :, :H, :]      # pad n rows on top, drop n at bottom


class CausalUpConv(nn.Module):
    """conv whose RF is the CURRENT row and rows ABOVE (never below), via asymmetric
    top-padding. Crucially the boundary does NOT recede when stacked (current row is always
    included), so a stack stays a clean half-plane instead of a growing gap."""
    def __init__(self, cin, cout, k=3, d=1):
        super().__init__()
        self.k, self.d = k, d
        self.conv = nn.Conv2d(cin, cout, k, padding=0, dilation=d)

    def forward(self, x):
        d, k = self.d, self.k
        x = F.pad(x, (d * (k // 2), d * (k // 2), d * (k - 1), 0))   # L, R, TOP only, B=0
        return self.conv(x)


class UpNet(nn.Module):
    """strictly-above receptive field: `bs_radius` input pre-shift rows + a stack of causal
    current-and-above convs. Dilation grows the field.

    bs_radius = how many rows above the center are ALSO excluded. The Noise2Self/Laine
    guarantee (center excluded) is only unbiased for PIXEL-INDEPENDENT noise. This data's
    noise is correlated with the 1-px ring (lag-1 autocorr ~0.22-0.27, dead by lag-2 ~0,
    from the ~1px splat kernel), so excluding only the center (bs_radius=1) lets the model
    rebuild the center's noise from its adjacent pixels -> grainy output + falsely-low loss.
    bs_radius=2 makes the nearest visible pixel lag-2 (corr ~0) -> the whole 1-px ring is
    blind across the 4 rotations, so the loss can no longer cheat. (Costs the immediate
    neighbors as signal context, but cells are spatially coherent so lag>=2 still carries it.)"""
    def __init__(self, cin, ch=32, dilations=(1, 2, 4, 8, 16), bs_radius=2, k=3, k1=None):
        super().__init__()
        self.bs_radius = bs_radius
        # [2026-12-02] k = kernel size of every layer (default 3, as in every run before this date);
        # k1 = kernel size of layer 1 only (None = k). Blindness does not depend on k: each layer still
        # sees only the current row and rows above, and shift_down(bs_radius) does the exclusion.
        layers, c = [], cin
        for i, d in enumerate(dilations):
            kk = (k1 if (i == 0 and k1) else k)
            layers += [CausalUpConv(c, ch, kk, d), nn.ReLU()]
            c = ch
        self.net = nn.Sequential(*layers)

    def forward(self, x):
        return self.net(shift_down(x, self.bs_radius))   # RF = rows <= r-bs_radius (ring-blind)


class LaineBlindSpot(nn.Module):
    """4-rotation half-plane blind-spot feature extractor over a single frame."""
    def __init__(self, cin=1, ch=32, out_ch=32, dilations=(1, 2, 4, 8, 16), bs_radius=2, k=3, k1=None):
        super().__init__()
        self.up = UpNet(cin, ch, dilations, bs_radius, k=k, k1=k1)
        self.mix = nn.Sequential(
            nn.Conv2d(ch * 4, out_ch * 2, 1), nn.ReLU(),
            nn.Conv2d(out_ch * 2, out_ch, 1), nn.ReLU())

    def forward(self, x):                            # x: (B, cin, H, W) center frame
        feats = []
        for kr in range(4):
            xr = torch.rot90(x, kr, dims=(2, 3))
            yr = self.up(xr)
            feats.append(torch.rot90(yr, -kr, dims=(2, 3)))
        return self.mix(torch.cat(feats, dim=1))     # (B, out_ch, H, W)


if __name__ == "__main__":
    torch.manual_seed(0)
    m = LaineBlindSpot(cin=1, ch=16, out_ch=16, bs_radius=2).eval()
    x = torch.randn(2, 1, 160, 384)
    cy, cx = 80, 190
    with torch.no_grad():
        y0 = m(x)
        x2 = x.clone(); x2[:, 0, cy, cx] += 1000.0
        y1 = m(x2)
        d = (y1 - y0).abs()
        at = lambda dy, dx: d[:, :, cy + dy, cx + dx].max().item()
        # bs_radius=2 => center AND the full lag-1 ring (8 neighbors) must be blind;
        # lag-2 (2 px away) is where the model is first allowed to look.
        ring1 = {(dy, dx): at(dy, dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1)}
        lag2 = max(at(-2, 0), at(2, 0), at(0, -2), at(0, 2))
        print(f"output {tuple(y0.shape)}")
        print("lag-1 ring |dout| (ALL must be ~0):")
        for (dy, dx), v in ring1.items():
            print(f"   ({dy:+d},{dx:+d}) = {v:.3e}")
        print(f"lag-2 (first allowed) max |dout| = {lag2:.3e} (must be > 0)")
        assert max(ring1.values()) < 1e-3, "RING LEAKS — correlated noise can flow back in!"
        assert lag2 > 1e-6, "lag-2 neighbors should inform the prediction"
        print("OK: blind spot now excludes the FULL 1-px correlation ring (lag-1); sees lag-2+.")

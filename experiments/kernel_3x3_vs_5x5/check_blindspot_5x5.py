"""2026-12-02: before training the kernel-size ablation, prove the blind spot still holds with 5x5 kernels."""
import sys, torch
sys.path.insert(0, '/scratch/vsp7230/Voltage_Denoising/code/dencell')
from model_v3 import SUPPORTFormerV3
torch.manual_seed(0)
for k, k1 in ((3, 0), (3, 5), (5, 0)):
    for bs in (2, 5):
        m = SUPPORTFormerV3(in_channels=9, img_size=(192, 480), patch=16, dim=96, depth=2, heads=4, backbone='factorized',
                            laine_ch=48, center_mode='spatial_blind', bs_radius=bs, laine_k=k, laine_k1=k1).eval()
        torch.nn.init.normal_(m.spatial_fuse[-1].weight, std=0.1)          # fusion starts at 0; make it pass signal for the test
        x = torch.randn(1, 9, 192, 480); cy, cx = 96, 240
        with torch.no_grad():
            y0 = m(x); x2 = x.clone(); x2[0, 4, cy, cx] += 1000.0; d = (m(x2) - y0)[0, 0].abs()
        r = bs - 1                                                          # blind half-width
        inside = d[cy - r:cy + r + 1, cx - r:cx + r + 1].max().item(); edge = max(d[cy - r - 1, cx].item(), d[cy + r + 1, cx].item(), d[cy, cx - r - 1].item(), d[cy, cx + r + 1].item())
        w1 = tuple(m.spatial_bs.up.net[0].conv.weight.shape); w2 = tuple(m.spatial_bs.up.net[2].conv.weight.shape)
        n = sum(p.numel() for n_, p in m.named_parameters() if n_.startswith('spatial_bs.up'))
        print(f'k={k} k1={k1 or k} bs_radius={bs}: layer1 {w1} layer2 {w2} conv params {n:,} | max|dout| inside blind {2*r+1}x{2*r+1} = {inside:.2e} ; first visible ring = {edge:.2e}', flush=True)
        assert inside < 1e-4, 'BLIND SPOT LEAKS'
        assert edge > 1e-6, 'first visible ring should matter'
print('BLINDSPOT_OK')

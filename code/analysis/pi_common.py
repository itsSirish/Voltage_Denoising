"""2026-12-02 shared helpers for the PI-question analyses (Shy's 2026-11-27 email).
Model = DenCell v3 (factorized tiny transformer = temporal branch, Laine blind-spot CNN = spatial branch,
1x1 'spatial_fuse' = fusion).  Data = run12 held-out acquisition 00017 (never trained on)."""
import sys, os, json, numpy as np, torch, tifffile
R = '/scratch/vsp7230/Voltage_Denoising/'
sys.path.insert(0, R + 'code/dencell')
from dataset import pad_to, window_frames  # noqa: E402
from model_v3 import SUPPORTFormerV3  # noqa: E402

O = R + 'experiments/pi_questions/'
os.makedirs(O, exist_ok=True)
dev = 'cuda' if torch.cuda.is_available() else 'cpu'
if dev == 'cpu':
    torch.set_num_threads(int(os.environ.get('OMP_NUM_THREADS', '16')))
D = R + 'data/run12/recon/recon_00017_adaptive_yfloor.tif'
MAIN = ('run12/hand_masks/tiny_B_20261101', 'model_2.pth')      # model shown at the 2026-11 meeting (A -> A2 -> B hand19)


def load_data():
    m = np.asarray(tifffile.memmap(D, mode='r'), np.float32)
    hand = tifffile.imread(R + 'data/run12/masks/hand_masks.tif') > 0
    ev = json.load(open(R + 'data/reference_events/oneruler_00017.json'))['events_per_roi']
    return m, hand, ev


def build(exp, ck, load=True):
    z = np.load(f'{R}models/{exp}/norm.npz', allow_pickle=True)
    g = lambda key, d: (z[key].item() if key in z.files else d)
    k = int(z['k']); img = tuple(int(v) for v in z['img_size'])
    m = SUPPORTFormerV3(in_channels=2 * k + 1, img_size=img, patch=int(z['patch']), dim=int(z['dim']), depth=int(z['depth_tf']),
                        heads=int(z['heads']), backbone=str(z['backbone']), laine_ch=int(z['laine_ch']),
                        center_mode=str(z['center_mode']), bs_radius=int(z['bs_radius']),
                        shared_query=bool(g('shared_query', False)), no_pos_sp=bool(g('no_pos_sp', False))).to(dev)
    if load:
        sd = torch.load(f'{R}models/{exp}/{ck}', map_location=dev)
        if isinstance(sd, dict) and 'model' in sd and not any(kk.startswith('patch_embed') for kk in sd):
            sd = sd['model']
        _, unex = m.load_state_dict(sd, strict=False)
        assert not unex, unex
    return m.eval(), dict(k=k, img=img, mean=float(z['mean']), std=float(z['std']), causal=bool(g('causal', False)),
                          bs_radius=int(z['bs_radius']))


def padded_norm(m17, info):
    p, (py, px) = pad_to(m17, info['img'])
    return torch.from_numpy((p - info['mean']) / info['std']), py, px


def windows(P, ts, info):
    return torch.stack([P[window_frames(t, info['k'], info['causal'])] for t in ts]).to(dev)


@torch.no_grad()
def decompose(m, W, k):
    """W: (B, 2k+1, H, W) normalised window. Returns centre y, temporal T, spatial features F, fusion contribution C."""
    ctx = torch.cat([W[:, :k], W[:, k + 1:]], 1)
    Tm = m.forward_temporal(ctx)
    y = W[:, k:k + 1]
    F = m.spatial_bs(y)
    C = m.spatial_fuse(torch.cat([Tm, F], 1))
    return y, Tm, F, C


def centroid(mask):
    yy, xx = np.nonzero(mask)
    return int(round(yy.mean())), int(round(xx.mean()))


def ring_kernel(r_in, r_out):
    """Chebyshev annulus r_in <= max(|dy|,|dx|) <= r_out (blind square inside), normalised to sum 1."""
    s = 2 * r_out + 1
    yy, xx = np.mgrid[-r_out:r_out + 1, -r_out:r_out + 1]
    d = np.maximum(np.abs(yy), np.abs(xx))
    K = ((d >= r_in) & (d <= r_out)).astype(np.float32)
    return torch.from_numpy(K / K.sum())[None, None].to(dev), r_out


def plt_setup():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['Helvetica', 'Arial', 'Liberation Sans', 'DejaVu Sans'],
                         'font.size': 10.5, 'axes.spines.top': False, 'axes.spines.right': False,
                         'savefig.facecolor': 'white', 'svg.fonttype': 'none'})
    return plt

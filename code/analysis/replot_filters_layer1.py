"""Re-plot filters_layer1.png with non-overlapping panels (numbers unchanged: read from filters.json; weights from the checkpoint)."""
import json, numpy as np
from pi_common import O, MAIN, build, plt_setup
plt = plt_setup(); F = json.load(open(O + 'filters.json')); SH = F['shape']; labB = 'stage B hand19 (meeting model)'
m, _ = build(*MAIN); conv = m.spatial_bs.up.net[0].conv
W1 = conv.weight.detach().cpu().numpy()[:, 0].reshape(-1, 9); b1 = conv.bias.detach().cpu().numpy()
dc = np.array(SH[labB]['dc_frac_layer1']); order = np.argsort(-dc)
fig = plt.figure(figsize=(20, 8.6)); gs = fig.add_gridspec(4, 18, wspace=0.12, hspace=0.42, width_ratios=[1] * 12 + [0.5] + [1] * 5)
vm = np.abs(W1).max()
for n, i in enumerate(order):
    ax = fig.add_subplot(gs[n // 12, n % 12]); ax.imshow(W1[i].reshape(3, 3), cmap='RdBu_r', vmin=-vm, vmax=vm); ax.set_xticks([]); ax.set_yticks([])
    ax.set_title(f'DC {dc[i]:.2f} · b {b1[i]:+.2f}', fontsize=7.5)
ax = fig.add_subplot(gs[0:2, 13:18])
names = {'init (untrained)': ('untrained', '#bbbbbb'), 'stage A2 (before B)': ('after stage A2', '#9ecae1'), labB: ('after stage B (hand masks)', '#08519c'), 'stage B all-data best': ('after stage B (all-data NMF)', '#e6550d')}
for k, (lab, col) in names.items():
    if k in SH: ax.plot(range(1, 10), np.cumsum(SH[k]['svd_energy_layer1']), 'o-', color=col, label=f"{lab} (eff. rank {SH[k]['participation_ratio_layer1']:.1f} of 9)")
ax.set_xlabel('number of shape components'); ax.set_ylabel('share of filter energy'); ax.legend(frameon=False, fontsize=8.5); ax.set_ylim(0, 1.02)
ax.set_title('How many distinct shapes the 48 filters use', fontsize=10.5, loc='left')
ax = fig.add_subplot(gs[2:4, 13:18])
ax.hist(SH['init (untrained)']['dc_frac_layer1'], bins=np.linspace(0, 1, 21), color='#bbbbbb', alpha=0.8, label='untrained')
ax.hist(dc, bins=np.linspace(0, 1, 21), color='#08519c', alpha=0.7, label='trained (stage B)')
ax.set_xlabel('share of energy in the plain average (1 = moving average)'); ax.set_ylabel('# filters'); ax.legend(frameon=False, fontsize=8.5)
ax.set_title('Are they moving averages?', fontsize=10.5, loc='left')
fig.suptitle('Spatial branch, layer 1: all 48 learned 3×3 filters (sorted by plain-average share; b = bias)', x=0.01, ha='left', fontsize=13)
fig.savefig(O + 'filters_layer1.png', dpi=150, bbox_inches='tight'); print('REPLOT_DONE')

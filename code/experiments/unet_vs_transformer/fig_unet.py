"""2026-11-17 transformer vs SUPPORT-style U-Net inside DenCell, stage by stage (Run12 held-out acq 17, one run each)."""
import json, numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
plt.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['Helvetica', 'Arial', 'Liberation Sans', 'DejaVu Sans'], 'font.size': 11,
                     'axes.spines.top': False, 'axes.spines.right': False, 'savefig.facecolor': 'white', 'svg.fonttype': 'none'})
O = '/scratch/vsp7230/Voltage_Denoising/experiments/new_runs/unet_vs_transformer/'
rows = {r['name']: r for r in json.load(open(O + 'oneruler_stages.json'))['rows']}; ex = json.load(open(O + 'extra_stages.json'))
ST = ['A\ntemporal net only', 'A2\n+ CNN, pixel loss', 'B\n+ cell terms']
T = ['transformer_A', 'transformer_A2', 'transformer_B_hand']; U = ['unet_A', 'unet_A2', 'unet_B_hand']
fig, axs = plt.subplots(1, 4, figsize=(19, 4.9), gridspec_kw=dict(width_ratios=[1, 1, 1, 1.15])); x = np.arange(3); w = 0.36
for ax, key, ttl, f in ((axs[0], 'amp', 'spike height kept', '{:.2f}'), (axs[1], 'bg_sigma', 'background σ (log, lower = better)', '{:.0f}'),
                        (axs[2], 'kept', 'spikes kept (of 33)', '{:.0f}')):
    for i, (names, col, lab) in enumerate(((T, '#1b7837', 'DenCell, transformer (9 frames)'), (U, '#6a51a3', 'DenCell, U-Net (9 frames)'))):
        v = [ex[n]['spikes_kept'] if key == 'kept' else rows[n][key] for n in names]
        b = ax.bar(x + (i - 0.5) * w, v, w, color=col, label=lab)
        for bb, vv in zip(b, v): ax.text(bb.get_x() + bb.get_width() / 2, vv * (1.08 if key == 'bg_sigma' else 1.01), f.format(vv), ha='center', va='bottom', fontsize=9)
    k30 = ex['unet_k30_hand_B']['spikes_kept'] if key == 'kept' else rows['unet_k30_hand_B'][key]
    ax.plot([2 + 0.5 * w + 0.12], [k30], 'D', color='#c51b7d', ms=7, label='U-Net, 61 frames (stage B)')
    if key == 'bg_sigma':
        ax.set_yscale('log'); ax.axhline(552, color='#999', ls=':', lw=1); ax.text(-0.45, 600, 'raw 552', fontsize=8, color='#777')
        ax.axhline(382, color='#6a51a3', ls='--', lw=1); ax.text(-0.45, 300, 'SUPPORT retrained 382', fontsize=8, color='#6a51a3')
    if key == 'amp': ax.axhline(0.66, color='#6a51a3', ls='--', lw=1); ax.text(-0.45, 0.62, 'SUPPORT retrained 0.66', fontsize=8, color='#6a51a3'); ax.set_ylim(0, 1.1)
    if key == 'kept': ax.axhline(23, color='#6a51a3', ls='--', lw=1); ax.set_ylim(0, 35)
    ax.set_xticks(x); ax.set_xticklabels(ST, fontsize=9); ax.set_title(ttl, loc='left')
axs[0].legend(frameon=False, fontsize=8.5, loc='upper left')
ax = axs[3]   # training loss per epoch (logs)
L = {'transformer A2': [0.6784, 0.6390, 0.6341], 'U-Net A2': [0.6645, 0.6361, 0.6310], 'transformer B': [0.8040, 0.7950, 0.7931], 'U-Net B': [0.8048, 0.7943, 0.7916], 'U-Net 61 fr B': [0.8121, 0.8024, 0.7997]}
for n, v in L.items():
    ax.plot(np.arange(1, 4) + (3 if 'B' in n else 0), v, 'o-', color='#1b7837' if 'transformer' in n else ('#c51b7d' if '61' in n else '#6a51a3'), ls='-' if 'B' in n else '--', label=n)
ax.set_xticks(range(1, 7)); ax.set_xticklabels(['A2 e1', 'e2', 'e3', 'B e1', 'e2', 'e3']); ax.set_title('training loss (noisy target) per epoch', loc='left'); ax.legend(frameon=False, fontsize=8)
ax.text(0.05, 0.45, 'nearly identical training loss —\nthe difference only shows on held-out data', transform=ax.transAxes, fontsize=9)
fig.tight_layout(); fig.savefig(O + 'transformer_vs_unet.png', dpi=170, bbox_inches='tight'); fig.savefig(O + 'transformer_vs_unet.svg', bbox_inches='tight'); print('FIG_DONE')

import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
plt.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['Helvetica', 'Arial', 'Liberation Sans', 'DejaVu Sans'], 'font.size': 11,
                     'axes.spines.top': False, 'axes.spines.right': False, 'savefig.facecolor': 'white'})
# Run12 held-out acq 17, one-ruler (experiments/new_runs/baselines_compare/{oneruler,oneruler_all,oneruler_dv_cm,extra*}.json)
R = [('raw', 1.00, 33, 552.4, '#bdbdbd'), ('SUPPORT\n3 px hole', 0.55, 21, 212.3, '#6a51a3'), ('SUPPORT\n5 px hole', 0.18, 18, 60.8, '#9e9ac8'),
     ('DeepVID', 0.87, 30, 475.4, '#8c6d31'), ('CellMincer', 0.82, 29, 426.5, '#c7a252'),
     ('DenCell\nhand masks', 0.90, 30, 10.4, '#1b7837'), ('DenCell\nNMF, no masks', 0.88, 29, 12.2, '#5aae61')]
fig, axs = plt.subplots(1, 3, figsize=(16, 5.2)); x = np.arange(len(R))
for ax, (j, t, f) in zip(axs, [(1, 'spike height kept', '{:.2f}'), (2, 'spikes kept (of 33)', '{:.0f}'), (3, 'background σ (log, lower = better)', '{:.0f}')]):
    v = [r[j] for r in R]; b = ax.bar(x, v, color=[r[4] for r in R], width=0.72)
    for bb, vv in zip(b, v): ax.text(bb.get_x() + bb.get_width() / 2, vv * (1.06 if j == 3 else 1) + (0 if j == 3 else max(v) * 0.01), f.format(vv), ha='center', va='bottom', fontsize=10)
    ax.set_xticks(x); ax.set_xticklabels([r[0] for r in R], fontsize=9.5); ax.set_title(t, loc='left', fontsize=12)
    if j == 3: ax.set_yscale('log'); ax.set_ylim(5, 1500)
    else: ax.set_ylim(0, max(v) * 1.15)
fig.tight_layout(); fig.savefig('/scratch/vsp7230/Voltage_Denoising/experiments/baselines/baselines_graph.png', dpi=200, bbox_inches='tight'); print('GRAPH_DONE')

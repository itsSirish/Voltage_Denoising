#!/bin/bash
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --time=04:00:00
#SBATCH --cpus-per-task=2
#SBATCH --mem=32GB
# run12 all-methods dashboard (680 MB, too big for a browser) -> 4 self-contained dashboards, one per experiment.
# Then put single self-contained HTML files (not folders) in the shared Drive folder.
set -uo pipefail
R=/scratch/vsp7230/Voltage_Denoising; D=$R/presentation/dashboard; S=$R/presentation/dropbox_share/dashboards
PY=/scratch/vsp7230/miniconda3/envs/torch121/bin/python; RC=/share/apps/rclone/1.72.1/bin/rclone
$PY -u $R/code/dashboard/split_dashboard.py $D/run12_acq17_all_methods.html $D \
 'run12_acq17_masks:dencell_none,dencell_hand,dencell_nmf,cellpose_big;run12_acq17_causal:dencell_nmf,dencell_past_nmf,dencell_hand,dencell_past_hand;run12_acq17_architecture:dencell_hand,dencell_5x5,dencell_nmf,dencell_unet_hand,dencell_unet_nmf;run12_acq17_baselines:dencell_nmf,support,deepvid,cellmincer' || exit 1
# folder versions made earlier today: not wanted (single files only)
for n in $(ls $D/*.html | xargs -n1 basename | sed 's/\.html$//'); do rm -rf $D/$n $S/$n; $RC purge gdrive:dashboards/$n 2>/dev/null || true; done
rm -f $S/run12_acq17_all_methods.html             # too big to open; file kept in presentation/dashboard
$RC deletefile gdrive:dashboards/run12_acq17_all_methods.html 2>/dev/null || true
for f in $D/*.html; do [ "$(basename $f)" = run12_acq17_all_methods.html ] || ln -f $f $S/; done
ls -la $S
$RC copy $R/presentation/dropbox_share gdrive: --transfers 2 --drive-chunk-size 16M --timeout 2m --contimeout 30s --low-level-retries 20 --retries 5 --stats 60s --stats-one-line -v
$RC check $R/presentation/dropbox_share gdrive: --one-way && echo UPLOAD_VERIFIED

#!/bin/bash
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --time=03:00:00
#SBATCH --cpus-per-task=2
#SBATCH --mem=32GB
# run12 baselines dashboard (300 MB) -> one file per baseline (raw + DenCell NMF + that baseline), then sync Drive.
set -uo pipefail
R=/scratch/vsp7230/Voltage_Denoising; D=$R/presentation/dashboard; S=$R/presentation/dropbox_share/dashboards
PY=/scratch/vsp7230/miniconda3/envs/torch121/bin/python; RC=/share/apps/rclone/1.72.1/bin/rclone
$PY -u $R/code/dashboard/split_dashboard.py $D/run12_acq17_all_methods.html $D \
 'run12_acq17_baseline_support:dencell_nmf,support;run12_acq17_baseline_deepvid:dencell_nmf,deepvid;run12_acq17_baseline_cellmincer:dencell_nmf,cellmincer' || exit 1
mkdir -p $R/archive/presentations/dashboards_run12_superseded && mv $D/run12_acq17_baselines.html $R/archive/presentations/dashboards_run12_superseded/
rm -f $S/run12_acq17_baselines.html; $RC deletefile gdrive:dashboards/run12_acq17_baselines.html 2>/dev/null || true
for f in $D/run12_acq17_baseline_*.html; do ln -f $f $S/; done
ls -la $S
$RC copy $R/presentation/dropbox_share gdrive: --transfers 2 --drive-chunk-size 16M --timeout 2m --contimeout 30s --low-level-retries 20 --retries 5 --stats 60s --stats-one-line -v
$RC check $R/presentation/dropbox_share gdrive: --one-way && echo UPLOAD_VERIFIED

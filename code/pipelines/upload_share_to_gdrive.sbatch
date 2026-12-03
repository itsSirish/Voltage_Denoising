#!/bin/bash
#SBATCH --output=/scratch/vsp7230/Voltage_Denoising/logs/%x.%j.out
#SBATCH --time=02:00:00
#SBATCH --cpus-per-task=2
#SBATCH --mem=4GB
# Copy presentation/dropbox_share/ (figure, dashboards, README, slides PDF if present) to the shared Google Drive folder.
# Remote "gdrive" = rclone config with root_folder_id of the shared folder (set up once by the user).
R=/share/apps/rclone/1.72.1/bin/rclone
SRC=/scratch/vsp7230/Voltage_Denoising/presentation/dropbox_share
$R copy "$SRC" gdrive: --transfers 1 --drive-chunk-size 16M --log-file /scratch/vsp7230/Voltage_Denoising/logs/vd_gdrive_debug.log -vv --timeout 2m --contimeout 30s --low-level-retries 20 --retries 5 --stats 60s --stats-one-line
$R check "$SRC" gdrive: --one-way && echo UPLOAD_VERIFIED

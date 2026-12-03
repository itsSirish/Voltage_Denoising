# code/experiments/

Experiment-specific scripts, one folder per `experiments/<name>/`. Shared jobs are in `../pipelines/`, mask builders in `../masks/`, reconstruction in `../recon/`. New outputs go to `experiments/new_runs/<something>`; inputs that exist only as historical outputs point into `archive/`. Moves are logged in `archive/cleanup_records/code_completeness_20261203/MOVES.tsv`, patched strings in `PATCHES.tsv` there.

Common training entry point for every run12 tiny ablation (hand / NMF / no masks, past-only, U-Net, ROI count, kernel, gen/gen2): `../pipelines/train_run12_ablation.sbatch` with `VD_NAME VD_MASK VD_ER VD_A VD_A2 VD_CAUSAL VD_BACKBONE(unet) VD_ARCHX VD_BX VD_BSTOP`.

| experiment | script | what it does |
|---|---|---|
| hand_vs_nmf_vs_no_masks | tiny_stageA_run12_smallT.sbatch | tiny stage A/A2/B chain that produced run12 `stage_A/tiny_A_20261030` |
| | nmf_footprints_run12.sbatch, unblurred_maps_run12.sbatch | NMF K30 footprints, unblurred maps (then `masks/dend_footprints.py`, `masks/merge_footprints.py`) |
| | cofire_footprints_run12.sbatch | co-firing merge/split of the merged dendrite footprints (`masks/cofire.py`) |
| | score_nmf_cofire_runs.sbatch, score_extra_final.py, score_leak_final.py, score_timing_final.py | extra scoring (spikes kept, spread, timing) of NMF co-fire runs |
| causal_past_only | causal_stageA_vs_symmetric.sbatch | past-only vs symmetric stage A on acq 17 |
| | bench_realtime.py / .sbatch | real-time speed benchmark per GPU and model size |
| in_domain_vs_out_of_domain | gen_plan_20261113.tsv, gen2_plan_20261120.tsv, submit_from_plan.sh | mask-generalisation plans (name, mask, ER, A2 init, extras) and the submitter |
| | mask_stats.py / .sbatch | statistics and figure over all gen/gen2 runs |
| | roicount_event_counts.py, roicount_perroi_noise.py, roicount_plot.py | ROI-count ablation: spike counts, per-ROI noise, curves |
| unet_vs_transformer | stages.sbatch, extra_stages.py, fig_unet.py / .sbatch | score A / A2 / B for both backbones, figure |
| kernel_3x3_vs_5x5 | check.sbatch, check_blindspot_5x5.py | blind-spot proof for 5x5; runs submitted by `../pipelines/submit_kernel_5x5.sh` |
| pi_questions | pi.sbatch, replot.sbatch | run `../analysis/pi_*.py` as Slurm jobs |
| cellpose_masks | infer_autobg.sbatch | inference of the auto-background Cellpose model (masks: `../masks/cellpose_masks.py`, training: `../pipelines/train_cellpose_big_model.sbatch`) |
| final_model_all_recordings | recipe11nov_{datasets.sh,footprints.sbatch,train.sbatch,submit.sh,submit_ablate.sh,summarize.py} | 11 Nov recipe on all recordings (VAR=hand gives the v1_440 hand model) |
| | maskfree_{datasets.sh,nmf_footprints_any_recording.sbatch,stageA_any_recording.sbatch} | tiny stage A for run11/14/16 and per-recording footprints |
| | v1_stageA_per_recording.sbatch | big per-recording stage A/B for V1 330/440/608/880 Hz |
| | v1_880_dendrites_{footprints,train,eval}.* | 880 Hz dendrite footprints, training, eval |
| baselines | support_retrain_{train.sbatch,submit.sh,train_vd.py,infer.py,score.sbatch,extra.py,collect.py,ids_*.txt} | SUPPORT retrain (3 blind-spot arms), inference, scoring |
| | deepvid_run12_{reference_pass1,reference_pass2,train_pass7_17,train_any,driver_pass7_17,infer_best} | DeepVID v2 on run12 (passes 1 to 17, inference of best checkpoint; upstream in `../baselines/DeepVIDv2`) |
| | cellmincer_run12_{train_infer.sbatch,*.yaml}, deepvid_cellmincer_continue.* | CellMincer run12 (preprocess, pooled 10 acqs, 80k steps) and continuation |
| | compare_* | one-ruler comparison: frame alignment (conv), extra metrics, leak, footprint cells, graph |
| cell_finding_caiman | cnmfe*, volpy*, caiman_fit.py, cnmf_V.py, union*, select_best.py, build_manifest.py, make_html.py, tasks_*.txt | CaImAn CNMF / CNMF-E / VolPy fits, sweeps, pooling, comparison page (both 13 Nov and 17 Nov folders) |

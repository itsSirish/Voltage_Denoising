# experiments/

One folder per question. Files are named `<what>_<recording>_acq<NN>_<method>`: `denoised_*.tif` = denoised movie, `scores_*.json` = the one-ruler scores (background σ, spike height kept, d′ on the frozen spike events).

- `hand_vs_nmf_vs_no_masks/` — Which cell masks should training use: hand-drawn, automatic NMF (co-firing) footprints, or none?
- `cellpose_masks/` — Does the earlier big model trained with automatic Cellpose masks work?
- `in_domain_vs_out_of_domain/` — Do masks on some cells help cells that have no mask (out of domain) as much as the cell's own mask (in domain)?
- `causal_past_only/` — Can DenCell run in real time, predicting frame t from past frames only (t−8 … t−1)?
- `kernel_3x3_vs_5x5/` — Is a 3 × 3 first-layer filter enough in the spatial branch?
- `unet_vs_transformer/` — Is the transformer temporal branch better than a SUPPORT-style U-Net?
- `baselines/` — How do published denoisers do on the same data and ruler?
- `cell_finding_caiman/` — Are more cells found after denoising, and how do off-the-shelf cell finders (CaImAn CNMF/CNMF-E/VolPy) compare with our NMF footprints?
- `final_model_all_recordings/` — DenCell with NMF co-firing masks on every recording.
- `pi_questions/` — The PI's questions (27 Nov): what each branch contributes, the fusion, the spatial filters, prediction error.
- `new_runs/` — created when a pipeline is re-run (not part of the results above).

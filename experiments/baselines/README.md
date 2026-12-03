# baselines

**Question.** How do published denoisers do on the same data and ruler?

**Result.** SUPPORT (retrained, best of 15) σ 200, height 0.55, d′ 2.12; DeepVID 475 / 0.87 / 1.34; CellMincer 426 / 0.82 / 1.40; DenCell (NMF) 9.1 / 0.95 / 76.8.

**How.** Denoised movies are frame-aligned to the input (frame_alignment.json). Baseline code: code/baselines/

## Files
- `baselines_graph.png`
- `denoised_run12_acq17_cellmincer.tif`
- `denoised_run12_acq17_deepvid.tif`
- `denoised_run12_acq17_support.tif`
- `frame_alignment.json`
- `scores_run12_acq17_deepvid_cellmincer_vs_dencell.json`
- `scores_run12_acq17_support_vs_dencell.json`
- `support_retrained_results.md`

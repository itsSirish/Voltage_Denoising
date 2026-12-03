# Denoising meeting (week of 16–20 Nov 2026): notes and action items

**Source.** No recording or transcript of this meeting exists on our side. These notes are rebuilt from
Shy's email of 27 Nov 2026 ("Denoising - meeting summary and next steps"). Corrections are welcome.
Status column updated 2 Dec 2026.

## Discussion points (from Shy's summary)

1. **What each branch computes.** The temporal branch computes a temporally low-pass prediction/estimate
   of the current frame. The spatial branch computes a spatially low-pass estimate. The fusion step
   compares the two and compensates for the mismatch, and it sits **outside** the spatial branch. The
   system overview diagram should be redrawn to show this.
2. **Spatial-branch filters.** It was unclear how the spatial branch uses its first-layer 3×3
   convolution filters (described in the meeting as 32; the trained model has **48** in layer 1 and
   32 output features). Many looked like simple moving averages. Open questions: are they degenerate,
   and is a 3×3 kernel big enough?
3. **Learning vs inference.** In the learning phase the current image is used to compute the error
   terms. In the inference phase the current image is not directly available.
4. **Prediction error.** The two uses of the term differ:
   - *Statistics* (Sirish): prediction minus ground truth.
   - *Engineering / neuroscience* (Shy): current prediction minus current measurement. This is
     essentially what the fusion step computes and then corrects.

## Requests

- Auto-generated meeting notes for future meetings. Our meetings are not recorded or transcribed
  yet; we will turn on Zoom AI notes or recording next time.
- Access to the products of the collaboration. Shy has only a 9-second video so far.
- A shared folder (Dropbox or Google Drive) for co-sketching a paper outline and sharing
  presentations and media.

## Action items

| # | Item | Owner | Status (2 Dec) |
|---|------|-------|----------------|
| 1 | Redraw the system overview: T (temporal) and S (spatial) estimates, with fusion as a separate stage | Sirish | **Done.** `figures/system_overview_v2.png` |
| 2 | Show the branch mismatch for a spike, an inter-burst dip and a plateau | Sirish | **Done.** `figures/pi_cases_traces.png`, `pi_cases_maps.png`, plus a causal-model version |
| 3 | Spatial filters: degenerate? Is 3×3 enough? | Sirish | **Done.** `figures/filters_*.png` (shape statistics, filter-replacement tests without retraining, receptive field). A retraining ablation with a larger first-layer kernel is proposed as next step |
| 4 | Explain learning vs inference | Sirish | **Done.** `figures/train_vs_infer.png`, `pi_blindspot.png` |
| 5 | Reconcile the two definitions of prediction error | Sirish | **Done.** `figures/prediction_error_defs.png`, `pi_prederr.png`, `pi_transfer.png` |
| 6 | Share code | Sirish | GitHub repo (link in README); a zip copy is also in this folder |
| 7 | Shared folder with deck, media and artifacts | Sirish | This folder |
| 8 | Paper outline (co-sketch) | all | Open. Start a doc in this folder |
| 9 | Meeting notes going forward | Sirish | Turn on Zoom recording / AI notes at the next meeting |

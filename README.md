# DenCell — self-supervised denoising for two-photon voltage imaging

DenCell denoises voltage-imaging movies without clean ground truth. One two-branch network:

- **Temporal branch**: a small space-time transformer predicts frame *t* from frames *t−4…t+4* **without ever seeing frame t** → estimate **T**.
- **Spatial branch**: a blind-spot CNN looks at frame *t* only; each pixel sees its surroundings but **never its own 9×9 square** (48 learned 3×3 filters in layer 1, five dilated layers, applied in four rotations) → 32 features.
- **Fusion**: a per-pixel network turns T and the 32 features into a correction **C**; output = **T + C**.

Training compares the output with the noisy measured frame (valid because a pixel never sees itself), plus cell terms that use masks
(hand-drawn, automatic NMF footprints, or Cellpose). Masks are used only in training. Inference is the same forward pass with no loss and no masks.

## Where things are

| folder | what is in it |
|---|---|
| `data/` | one folder per recording: `raw/`, `recon/` (what the model reads), `masks/` (hand, NMF, Cellpose), `session/`; plus public datasets and the frozen scoring events |
| `code/` | `dencell/` (model) · `recon/` (scan → movie) · `masks/` (NMF masks) · `pipelines/` (Slurm jobs) · `eval/` (ruler) · `dashboard/` · `baselines/` · `analysis/` |
| `experiments/` | one folder per question (hand vs NMF vs no masks, Cellpose, in vs out of domain, causal, kernel, U-Net, baselines, cell finding, final model, PI questions) with explicitly named movies and scores |
| `models/` | checkpoints: `models/<recording>/<mask type>/<size>_<stage>_<date>` (see `models/README.md`) |
| `presentation/` | the explainer film, the deck, the main figure, the dashboards |
| `papers/` | literature (PDFs) |
| `docs/` | `TRIED_LEDGER.md` (everything tried; read before proposing a method), `EXPERIMENTS_ARCHIVE.md`, catalogs, meeting notes |
| `notes/` | shared working memory for Claude/Codex sessions |
| `logs/` | Slurm job logs |
| `archive/` | everything superseded, kept out of the way (old code, docs, models, results, cleanup records) |

`PROJECT_MAP.md` lists every folder in one line. `PATHS.md` translates paths used in old notes and logs.

## Main entry points

- Model: `code/dencell/model_v3.py` (`SUPPORTFormerV3`, the DenCell class), `code/dencell/laine.py` (spatial branch)
- Train: `code/dencell/train.py`; run12 pipeline (stages A → A2 → B + scoring): `code/pipelines/train_run12_ablation.sbatch`; all recordings: `code/pipelines/train_all_recordings.sbatch`
- Denoise a movie: `code/dencell/infer.py --data_file <movie.tif> --model_file models/<…>/model_2.pth --norm models/<…>/norm.npz --output_file <out.tif>`
- Score: `code/eval/score_one_ruler.py` with `data/reference_events/oneruler_00017.json`

Paths in scripts are absolute for the NYU Torch HPC cluster (`/scratch/vsp7230/Voltage_Denoising`). Jobs run through Slurm.

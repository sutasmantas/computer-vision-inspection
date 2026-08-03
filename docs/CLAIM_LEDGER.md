# Gauge cover-letter claim ledger

Date: 2026-08-01

Use only claims in the safe table. The measured results belong to the fixed
public fixture split and must not be generalized to client production images.

## Safe, referenceable claims

| Claim | Evidence | Reproduction |
| --- | --- | --- |
| Built a CPU industrial image-inspection workflow from preprocessing through human disposition | `gauge/engine.py`, `gauge/reviews.py`, `gauge/api.py`; color fixture returns `REJECT`, uncertain scratch returns `HOLD`, review resolves idempotently | `python scripts/smoke.py` |
| Adapted an existing GitHub OpenCV defect-detection foundation instead of starting blank | upstream baseline `a4f9a3b`; direct imports of `src/preprocess.py` and `src/feature_extract.py`; comparison in `docs/PROJECT_START.md` | `git log --oneline --reverse` and `python -m unittest tests.test_engine -v` |
| Implemented real OpenCV feature extraction and classical defect candidate localization | foreground focus, CLAHE, threshold/morphology, contour/shape, color, grayscale statistics, HOG, black-hat/local/color residuals | `python -m unittest tests.test_engine.InspectionEngineTests.test_rejected_color_fixture_has_localized_candidate -v` |
| Added conservative three-way automation rather than forcing every image into pass/fail | training-derived PASS/HOLD/REJECT policy in `artifacts/heldout_evaluation.json`; 33 of 47 held for review | `python -m gauge.training` |
| On the fixed held-out split, auto-dispositioned 29.8% with 100% observed auto-action accuracy | 14 of 47 auto actions, zero observed auto-action errors; thresholds selected from out-of-fold training predictions | inspect `artifacts/heldout_evaluation.json`; do not omit “fixed held-out public-fixture split” |
| Exposed a bounded image inference API with deterministic provenance | fixture/base64 inputs, size limits, no arbitrary path input, SHA-256 source and overlay digests | `python -m unittest tests.test_api -v` |
| Implemented model failure, retry, and human handoff behavior | retriable `MODEL_UNAVAILABLE` 503, browser retry, persisted HOLD item, idempotent resolution | `python scripts/browser_verify.py` and `python scripts/smoke.py` |
| Delivered a responsive, task-specific inspection station distinct from the other portfolio shells | circular optical stage, infeed rail, calibration scale, signal tower, disposition console | `docs/screenshots/gauge-station-{1440,1024,390}.png` and `docs/DESIGN_DIVERGENCE_GATE.md` |

## Measured artifacts

- training set: 288 images — 220 good, 68 defective;
- held-out set: 47 images — 22 good, 25 defective;
- auto PASS boundary: defect probability at or below `0.04694322`;
- auto REJECT boundary: defect probability at or above `0.85916816`;
- held-out decisions: 2 PASS, 33 HOLD, 12 REJECT;
- observed auto-action coverage: `0.297872`;
- observed auto-action accuracy: `1.0` (14 auto actions, not all 47 images);
- review rate: `0.702128`;
- error artifact: `artifacts/error_analysis.json` contains every held-out case,
  including reviewed uncertainty rather than only successful examples.

## Claims that are not supported

Do not claim any of the following:

- “100% defect-detection accuracy” — 100% applies only to the 14 auto actions
  under a conservative selective policy, not all 47 images;
- production readiness or transfer to a client camera, lighting, pose, lens,
  line speed, surface finish, or defect taxonomy;
- pixel-accurate segmentation — Gauge produces classical candidate boxes and
  masks without ground-truth mask evaluation;
- unknown-defect recall, calibrated business cost, drift monitoring, or a live
  camera integration;
- a live PatchCore/anomalib, GPU, hosted provider, deployment, or throughput run;
- that the public fixture split is large or representative of a client's line.

## Cover-letter phrasing

Safe short form:

> I built a CPU visual-inspection slice that adapts an OpenCV/HOG foundation,
> returns localized candidate regions through an inference API, and routes the
> model's uncertain band into an idempotent human-review queue. On its fixed
> 47-image public fixture split, the conservative policy auto-dispositioned
> 29.8% with no observed auto-action errors; client-camera transfer remains a
> separate calibration task.

# Gauge controlled benchmark design

Date: 2026-08-05

## Evidence-reuse result

External evidence closes the broad questions that normal-only memory banks,
low-latency student/teacher models, zero/few-shot foundation models, supervised
segmentation, and multimodal inspection are genuinely different operating
profiles. It also closes that old MVTec AD/VisA headline rankings do not select
a production method, that pixel AUROC alone is insufficient, and that
validation/test leakage invalidates threshold claims.

External evidence does **not** close which profile works on Gauge's exact
preprocessing/API contract, the target CPU/GPU, the current metal-nut fixtures,
MVTec AD 2 lighting shifts, or a client's false-accept/review budget. Those are
the only reasons for the local queue below. This dossier runs none of it.

## Shared protocol

Every later run must freeze a machine-readable manifest before execution:

| Field | Frozen requirement |
| --- | --- |
| Hypothesis | one observable failure or routing boundary, not “best model” |
| Baselines | current Gauge SVM and the relevant lower-cost native-supervision control |
| Candidates | repository/release, commit, model/backbone, weights digest, resolution, crop/tiling, precision, and seed |
| Data | owner version/digest, category, sample/part/view identity, train/dev/test split, mask convention, contamination check, and perturbation seed |
| Supervision | counts of normal images, labelled defect images, boxes/masks, auxiliary anomaly datasets, and prompts |
| Thresholds | selected on development data only; test scores and masks unavailable until the policy is frozen |
| Quality | image AUROC/AP; pixel AP; AUPRO at 1% and 30% FPR; region F1/IoU; logical/structural and per-category results |
| Action policy | false accepts, false rejects, HOLD/review rate, automatic coverage, coverage-risk curve, cost under predeclared ratios, and binomial intervals |
| Stability | at least three seeds for learned/stochastic methods; five where ranking intervals overlap; per-seed raw output retained |
| Shift | clean plus camera-relevant lighting, blur, rotation, scale, crop/border, compression, background, and exposure groups; never pool away worst-group results |
| Resources | cold/warm latency, median/p95/p99, throughput at batch 1, peak RSS/VRAM, model and memory-bank bytes, install/start time, and failure/OOM count |
| Hardware | exact CPU/GPU/NPU, RAM/VRAM, OS, driver, thread count, power mode, and date |
| Result | aggregate plus category/case rows, uncertainty, failed runs, and artifact hashes |
| Decision | core, specialised, experimental, dominated, or inconclusive; include routing and fallback |

Image resize, crop, colour conversion, normalization, score normalization,
anomaly-map interpolation, connected-component logic, and timing boundaries
must be identical where the method permits. Native required differences must be
declared rather than silently normalized away. An algorithm comparison and a
supervision-budget comparison are separate analyses.

Default screening budget, subject to the execution checkpoint:

- one fixed Windows/Python environment per framework and an offline dependency
  lock;
- maximum 80 GB dataset/cache storage and 25 GB weights/artifacts;
- maximum 8 GPU-hours per candidate for a first screen and three seeds;
- batch size 1 for line-latency evidence, with 100 warm timed images after 20
  warm-ups and a separate cold-start measurement;
- terminate a profile after two reproducible correctness/export failures or an
  out-of-budget run, retaining the failure evidence;
- no held-out test access until configuration and thresholds are frozen.

## Frozen workload plan

The planned corpus is deliberately heterogeneous:

1. **Gauge metal-nut fixture:** preserve the exact 288 train/47 held-out files,
   path digests, current SVM artifact, 47 case scores, and API smoke outputs.
   It tests regression and composition, not generalization.
2. **MVTec AD compatibility subset:** `metal_nut` plus one texture, one
   small-defect object, one multi-component object, and one object prone to
   logical/global failure. Use owner masks and category-level splits.
3. **VisA cross-dataset subset:** at least one PCB, one multi-instance class,
   and one roughly aligned single object.
4. **MVTec LOCO AD:** at least two categories with separately reported
   structural and logical anomalies.
5. **MVTec AD 2:** public validation/test data across small defects, border
   defects, transparent/overlapping objects, and changed illumination; submit
   the final locked configuration once to the private evaluation server if the
   experiment reaches that stage.
6. **Controlled perturbations:** deterministic transformations applied after
   split assignment. Transform labels/masks geometrically and record severity.
   Synthetic perturbations diagnose sensitivity; they do not substitute for
   real shift evidence.

Real-IAD and MVTec 3D-AD are not in the first download budget. They enter only
after a buyer or experiment needs multi-view/sample-level or geometric evidence.

## G0 — baseline, manifest, and scorer reconciliation

- **Hypothesis:** Gauge's current result can be frozen as a reliable software
  control without treating its 47-image result as technique-selection evidence.
- **Baseline:** commit `1578581`, `gauge_svm_mre_v1`, current artifacts and API.
- **Candidates:** none.
- **Data:** existing 288/47 metal-nut fixture only; file digests and part/defect
  grouping recorded before any split change.
- **Metrics:** exact score/decision/map/overlay digest replay, 14 focused tests,
  smoke contract, decision counts, automated coverage and errors.
- **Budget:** CPU only, 30 minutes, no downloads.
- **Decision:** `PASS` only if source/artifact hashes and all case-level results
  reconcile and the train/dev/test lineage is explicit; otherwise repair the
  oracle before any neural comparison.
- **Routing/reuse:** every later profile must preserve the API and review
  contract or explicitly version it.

## G1 — native-supervision profile screen

- **Hypothesis:** normal-only PatchCore or EfficientAD can add a useful
  cold-start/localization region without losing the current classical labelled
  CPU control.
- **Baseline:** current labelled RBF SVM. Add a one-class SVM over the same
  frozen features as the equal-supervision classical control.
- **Candidates:** Anomalib `lib/v2.6.0` PatchCore and EfficientAD-S, pinned
  default backbone/config with centre crop disabled when border defects exist.
- **Data:** identical category test sets and masks; two training analyses:
  (A) each method's native supervision, with label counts exposed; (B) normal-
  only training for one-class SVM, PatchCore, and EfficientAD. Do not claim the
  labelled SVM difference in A is an architecture win.
- **Metrics:** shared image/localization/action/resource metrics; per-category
  and per-defect size; three seeds.
- **Budget:** 8 GPU-hours/candidate, 16 GB VRAM target ceiling, 12 GB RAM/runtime
  ceiling, plus CPU inference.
- **Decision:** retain PatchCore as `normal-only-memory-bank` only if it improves
  the predeclared localization/action region over the normal-only control.
  Retain EfficientAD-S as `low-latency-neural` only if it is non-dominated in
  accuracy-latency-memory space. A candidate can remain specialised rather than
  winning the mean.
- **Routing/reuse:** normal-only cold starts use the retained anomaly profile;
  labelled stable known-defect workloads may keep the SVM.

## G2 — localization and selective-policy calibration

- **Hypothesis:** region/precision-recall metrics and a frozen asymmetric-cost
  policy will reverse at least some rankings implied by image/pixel AUROC.
- **Baseline/candidates:** every non-dominated G1 profile.
- **Data:** owner pixel masks; development masks may select thresholds, test
  masks may only evaluate; stratify by defect area and border contact.
- **Metrics:** pixel AP, AUPRO@1%, AUPRO@30%, region recall/F1, boundary/IoU
  diagnostics, false accepts/rejects, review rate, coverage-risk curve, and
  Wilson intervals for automatic-action error.
- **Budget:** post-processing sweep on development data only; one locked test
  evaluation per policy/cost ratio.
- **Decision:** keep separate image-action and localization thresholds. Reject
  any profile whose map cannot support the promised operator evidence even if
  its image AUROC is high.
- **Routing/reuse:** box/mask jobs require a localization-qualified profile;
  image-only triage may use a cheaper classifier.

## G3 — lighting, camera, and domain-shift robustness

- **Hypothesis:** clean-benchmark ranking does not reliably predict worst-group
  performance after illumination and acquisition changes.
- **Baseline/candidates:** retained G1/G2 profiles with frozen clean thresholds.
- **Data:** MVTec AD 2 illumination conditions plus deterministic lighting,
  exposure, blur, rotation, scale, compression, crop/border, and background
  groups on other held-out data. Perturbations never enter training unless a
  separately named adaptation arm is run.
- **Metrics:** absolute and relative per-shift degradation, worst-group false
  accept/reject, review growth, calibration error/Brier score where a
  probability claim is made, and map stability under label-preserving changes.
- **Budget:** five severities where meaningful; no more than 2,000 transformed
  images/category; same inference resource protocol.
- **Decision:** no automatic PASS/REJECT expansion unless every acceptance
  shift group meets its error bound. Otherwise route shifted inputs to HOLD,
  acquisition correction, or per-camera calibration.
- **Routing/reuse:** client camera/lighting validation is mandatory even when
  public shift evidence is strong.

## G4 — zero/few-shot commissioning

- **Hypothesis:** WinCLIP adds a useful no-target-training commissioning profile
  before enough normal images exist, but should yield to a line-specific model
  after normal examples accumulate.
- **Baseline:** zero-shot WinCLIP; compare 1/5/10/25-normal-shot WinCLIP+ or the
  maintained equivalent with PatchCore at matched normal-shot counts.
- **Challenger:** official AnomalyCLIP only after an isolated pinned one-image
  and one-failure reproduction; auxiliary anomaly training must be disclosed.
- **Data:** unseen categories across MVTec AD/VisA/AD2; prompts frozen before
  test; no category-name or prompt sweep on test labels.
- **Metrics:** full quality/action/resource suite, prompt sensitivity, support-
  set seed variance, and time/images-to-calibrated-profile.
- **Budget:** 4 GPU-hours/configuration; three support seeds; no unbounded prompt
  search.
- **Decision:** retain zero-shot only if it provides a useful early
  commissioning region. It may not auto-reject until target-line validation.
- **Routing/reuse:** use for screening and data collection, not as an implied
  production guarantee.

## G5 — labelled detector/segmenter value

- **Hypothesis:** representative defect masks and a stable taxonomy can buy a
  better known-defect operating region than normal-only anomaly maps, but only
  at a measurable annotation/maintenance cost.
- **Baseline:** best localization-qualified anomaly profile.
- **Candidate:** a pinned lightweight Ultralytics segmentation model through a
  separate optional adapter; no custom architecture.
- **Data:** stratified part-level split with real masks, unseen-defect holdout,
  annotator agreement sample, and label-hours ledger.
- **Metrics:** class AP, mask AP/IoU, unknown-defect recall, false accepts,
  review/coverage, annotation hours, retraining time, latency and model size.
- **Budget:** enter only with at least the pre-registered minimum per defect
  class and a held-out unseen-defect group; otherwise mark insufficient data.
- **Decision:** retain `supervised-labelled` only when named-defect or mask
  performance adds a non-dominated buyer-relevant region. Pair with an anomaly
  fallback if unseen defects matter.
- **Routing/reuse:** known stable defect taxonomy selects supervised; open-set
  quality control preserves anomaly detection and review.

## G6 — export and target-hardware deployment

- **Hypothesis:** exported CPU inference can change profile dominance and may
  perturb small-defect maps or thresholds.
- **Baseline/candidates:** Gauge SVM plus retained neural profiles in native
  Torch and Anomalib OpenVINO; ONNX is an interchange check, not a performance
  conclusion by itself.
- **Data:** fixed clean/shift parity set including tiny and border defects.
- **Metrics:** score/map maximum and percentile difference, decision parity,
  median/p95/p99 latency, cold start, throughput batch 1, RSS/VRAM, model bytes,
  precision, failure/OOM, and 60-minute soak stability.
- **Budget:** target CPU first; GPU only if the client line supplies it; one
  FP32 baseline then FP16/INT8 only when supported.
- **Decision:** export passes only when quality/action parity stays inside
  predeclared tolerances and the runtime meets line cycle time with headroom.
  Quantization that changes the accepted operating region is a different
  profile, not a free optimization.
- **Routing/reuse:** deploy the smallest non-dominated target-hardware profile;
  preserve classical fallback and explicit MODEL_UNAVAILABLE behavior.

## Exact next controlled action

The first later action is **G0 only**: create a manifest and reconcile the
existing Gauge source, model, 288/47 split, 47 case results, tests, and API smoke
without downloading or training anything. G1 is blocked until G0 is `PASS` and
the execution checkpoint authorizes model/data downloads and hardware budget.

## Current baseline reproduction only

These commands were run for the dossier baseline; they are not a neural
experiment:

```powershell
python -m ruff check gauge tests scripts
python -m unittest discover -s tests -v
python scripts\smoke.py
node --check web\app.js
```

Observed on 2026-08-05: lint and JavaScript syntax passed, 14 tests passed, and
smoke returned the pinned colour fixture as REJECT with two regions, the scratch
fixture as HOLD then human PASS, and the injected model fault as retriable 503.

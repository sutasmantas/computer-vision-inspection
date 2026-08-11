# Gauge technique taxonomy

Date: 2026-08-05

## Decision boundary

This dossier asks which industrial image-inspection profiles Gauge should be
able to route to, not which paper has the highest headline score. It covers
image-level anomaly detection, pixel/region localization, thresholded
PASS/HOLD/REJECT decisions, camera/domain shift, and deployable inference. It
does not authorize a model download, training run, benchmark, live camera,
implementation change, or production claim.

Conclusions use four labels:

- **established** — authoritative or independently convergent evidence closes
  the stated question for this scope;
- **provisional** — credible enough to enter a controlled experiment, but not
  enough to select a Gauge profile;
- **contested** — published results or protocols conflict materially;
- **unknown** — no applicable evidence currently closes the question.

## Problem decomposition

| Decision | Required output | Independent variables that must not be collapsed |
| --- | --- | --- |
| Inspection contract | anomaly score, defect class, box, mask, or all four | normal-only, labelled-defect, few-shot, and zero-shot supervision |
| Image acquisition | stable comparable pixels | camera/lens, pose, illumination, exposure, resolution, background, view count, and line speed |
| Object conditioning | aligned object or unconstrained scene | object crop, registration, multi-instance layout, border defects, and missing components |
| Representation | features that preserve relevant deviation | handcrafted, pretrained CNN/ViT, vision-language, reconstruction, flow, and multimodal features |
| Normality/defect model | score that separates actionable states | supervised boundary, memory bank/density, student-teacher discrepancy, reconstruction, synthetic anomaly discrimination, and prompts |
| Localization | pixel/region evidence | anomaly map resolution, post-processing, threshold source, component merging, and border handling |
| Logical anomaly handling | long-range or count/placement evidence | local surface defects versus missing, extra, misplaced, or wrongly combined parts |
| Calibration and policy | PASS/HOLD/REJECT operating point | false-accept cost, false-reject cost, review capacity, validation-only thresholding, and drift |
| Evaluation | comparable quality and resource evidence | image, pixel, region, sample/multi-view, per-category, shift, latency, RAM/VRAM, and failure metrics |
| Deployment | repeatable target-hardware inference | preprocessing parity, export, tiling, precision, warm-up, batching, model provenance, and fallback |
| Human control | auditable uncertain-case resolution | review queue, idempotency, operator evidence, overrides, and feedback eligibility |

The decomposition prevents three category errors: treating segmentation quality
as image classification quality, treating a threshold-free AUROC as an
operating policy, and comparing methods that used different supervision budgets
as if only architecture changed.

## Current Gauge inventory

Gauge currently has an **established local software baseline**, not an
established industrial model:

- OpenCV object focus, CLAHE, threshold/morphology stages, contour/shape,
  grayscale, colour, and HOG features;
- an RBF SVM trained with both good and defective metal-nut images;
- classical residual candidate boxes/masks that have no pixel-ground-truth
  evaluation;
- PASS/HOLD/REJECT bounds derived from five-fold out-of-fold training scores;
- a fixed 47-image held-out fixture result: 14 automatic actions, no observed
  automatic-action errors, and 33 reviews;
- a bounded inference API, retriable model failure, deterministic provenance,
  and idempotent review disposition.

The current profile remains valuable as a small labelled CPU control. Its
29.8% automatic coverage is not a production transfer result, and its SVM
cannot answer the normal-only cold-start problem that motivates industrial
anomaly detection.

## Technique families and dispositions

### 1. Classical supervised and classical one-class

Handcrafted colour, shape, texture, and HOG features with an SVM remain a
transparent, small CPU baseline when labelled defects resemble deployment
defects. A classical one-class SVM or isolation model over the same frozen
features is a useful equal-supervision control when only good images may train
the model. These methods are cheap and debuggable, but feature engineering and
camera transfer are fragile. **Disposition:** retain the current SVM as
`classical-labelled-cpu`; add a one-class classical control only inside a
normal-only comparison. **Status:** established baseline, unknown transfer.

### 2. Pretrained-feature distribution and memory banks

PaDiM estimates patch-feature distributions; PatchCore stores a coreset of
nominal patch embeddings and scores nearest-neighbour distance. They directly
serve the common normal-only cold start and produce anomaly maps. PatchCore has
strong original and maintained-framework evidence, including good few-normal
behaviour, but memory bank size, nearest-neighbour latency, feature resolution,
crop policy, and local receptive field must be measured. Local features can
miss logical anomalies such as an absent component. **Disposition:** PatchCore
is the first `normal-only-memory-bank` candidate; PaDiM is a simpler fallback,
not a second immediate experiment. **Status:** established family,
provisional Gauge profile.

### 3. Student-teacher, reverse-distillation, and reconstruction hybrids

EfficientAD combines a lightweight student-teacher path for local defects with
a global autoencoder path and was designed for low latency. Reverse
distillation variants offer another learned discrepancy route without a
nearest-neighbour memory bank. Pure reconstruction can over-reconstruct
anomalies; discrepancy systems can generalize incorrectly or require synthetic
outliers. **Disposition:** EfficientAD-S is the first `low-latency-neural`
candidate. RD++ remains the non-memory fallback if EfficientAD fails on a
category or export target. **Status:** established family, provisional Gauge
profile.

### 4. Synthetic-anomaly discriminative methods

DRAEM trains reconstruction and segmentation using simulated anomalies;
SimpleNet injects synthetic feature-space anomalies. This family can learn a
direct localization objective without real defect masks, but performance can
depend on whether synthetic corruption exposes the real failure manifold.
**Disposition:** represented in the taxonomy and benchmark evidence; do not
add an immediate Gauge candidate because EfficientAD already covers learned
normal-only neural inference and the first experiment must stay small. Reopen
only if memory-bank and student-teacher profiles share a localization failure.
**Status:** established family, provisional routing.

### 5. Normalizing-flow and likelihood methods

Flow methods estimate feature likelihood and now include single-view and
multi-view variants. They are a distinct density-estimation mechanism, but
likelihood is not automatically calibrated defect probability and current
Gauge has no multi-camera sample contract. **Disposition:** no immediate
candidate; reopen for a multi-view line or if the retained families fail on
multi-modal normal variation. **Status:** established family, unknown Gauge
advantage.

### 6. Foundation-feature and vision-language zero/few-shot

WinCLIP uses windowed CLIP features and prompts; AnomalyCLIP learns
object-agnostic normal/abnormal prompts using auxiliary anomaly data. Newer
CLIP/DINO/foundation variants improve multi-category reuse, but “zero-shot” can
still mean training or prompt learning on other anomaly datasets. Their target
advantage is commissioning before enough line-specific normal images exist,
not automatic replacement of a calibrated per-line model. **Disposition:**
WinCLIP through the shared Anomalib surface is the first `zero-shot` control;
AnomalyCLIP is a challenger only after its separate environment reproduces a
pinned case. Never market auxiliary-data-trained methods as training-free.
**Status:** established capability, contested ranking, provisional Gauge
profile.

### 7. Fully supervised detection and segmentation

When representative defect boxes or masks and a stable defect taxonomy exist,
a supervised detector/segmenter can directly optimize known defects and class
labels. It pays a labelling and taxonomy-maintenance cost and may miss unseen
defect types. **Disposition:** conditional `supervised-labelled` profile using
a maintained framework, not custom heads. Admit only when a client needs named
defects or mask geometry and has a frozen labelled split. **Status:**
established contract, unknown Gauge benefit.

### 8. Multi-view, 3D, and multimodal sensing

Real-IAD, MVTec 3D-AD, M3DM, and newer multi-view benchmarks show that one RGB
view cannot reveal every geometric or occluded defect. This is an acquisition
decision before it is a model decision. **Disposition:** out of the current 2D
Gauge experiment queue; route here when the acceptance defect is not visible in
the available image. **Status:** established limitation, not applicable to the
current fixture.

### 9. Localization, thresholding, and selective action

Image AUROC cannot establish box/mask usefulness or a safe operating point.
Pixel AUROC is distorted by severe class imbalance; region-weighted AUPRO and
precision-recall metrics expose different failures. AUPRO at 30% false-positive
rate may still be too permissive for an industrial surface, so the design also
uses AUPRO at 1%, region F1, false accepts/rejects, and coverage-risk curves.
Thresholds must be chosen on a development set, never tuned on the held-out
test. **Disposition:** preserve PASS/HOLD/REJECT, but re-calibrate separately
for every retained model and report automated coverage with its error bounds.
**Status:** established protocol; client costs remain unknown.

### 10. Deployment and lifecycle

Training-time preprocessing, post-processing, and thresholds must remain in
the exported inference contract. Anomalib provides Torch, ONNX, and OpenVINO
paths plus exportable post-processing; this is preferable to custom deployment
code. Quantization, tiling, and input resolution can alter small-defect signal
and therefore require accuracy checks on the target device. **Disposition:**
measure native Torch and OpenVINO CPU for admitted neural candidates; retain
Gauge's SVM as failure-safe control until a neural export passes parity and
latency gates. **Status:** established implementation route, unmeasured locally.

## Public benchmark coverage

| Workload | What it exposes | Known boundary | Dossier use |
| --- | --- | --- | --- |
| Current metal-nut fixtures | exact current API, selective policy, colour/bent/flip/scratch cases | 47-image held-out split; no pixel masks or camera shift | baseline reconciliation only |
| MVTec AD | 15 object/texture categories, normal-only training, pixel masks | saturated headline results; controlled acquisition | compatibility and historical comparison |
| VisA | 10,821 images, 12 objects, complex/multi-instance scenes, pixel masks | protocol differences include whether normal pixels/images enter localization metrics | cross-dataset localization |
| MVTec LOCO AD | 3,644 images, five categories, structural and logical anomalies | narrow category count | logical-versus-structural routing |
| MVTec AD 2 | >8,000 high-resolution images, eight harder scenarios, private test half, lighting shifts | evaluation-server dependency; benchmark still not a client line | primary hard/shift benchmark |
| VAD | subtle real production defects and unseen-defect split | one product class | contrary real-line evidence |
| Real-IAD | about 150k high-resolution multi-view images, 30 objects | roughly 53 GB even at 1024 resolution; multi-view protocol differs | later sample-level/multi-view escalation |
| MVTec 3D-AD / SiM3D | RGB plus 3D geometry and multimodal/multi-view evaluation | different sensor and output contract | acquisition routing, not current experiment |

Benchmark limitations that must appear in any result are saturation on MVTec
AD/VisA, inconsistent resolution and crop settings, test-set early stopping or
threshold selection, contamination of “normal” training data, artificial
defect distributions, per-category tuning, seed variance, class imbalance,
and absence of the target camera/process distribution. MVTec AD 2 explicitly
reports less than 60% average AU-PRO for evaluated methods and was created
because older benchmarks no longer separate methods reliably.

## Search protocol

- **Search date:** 2026-08-05.
- **Sites/databases:** CVF Open Access, arXiv, MVTec dataset/benchmark pages,
  official project pages, GitHub repositories, Anomalib documentation, and
  OpenVINO documentation.
- **Time window:** taxonomy anchors from 2020 onward; current surveys,
  benchmark critiques, repositories, releases, and issues checked through the
  search date. Older work was retained only where it defines a live baseline.
- **Included:** industrial RGB anomaly detection/localization; logical,
  multi-class, zero/few-shot, supervised, multi-view/3D, evaluation, shift,
  and deployment work with a paper, official dataset, maintained repository,
  or reproducible benchmark protocol.
- **Excluded:** medical/video-only methods without an industrial routing
  lesson, leaderboard claims without inspectable protocol, duplicate wrappers,
  and methods without a runnable implementation when implementation was the
  question. License was deliberately not searched, filtered, compared, or
  ranked; these are private working projects.
- **Queries, first pass:** “industrial visual anomaly detection survey
  benchmark 2024”; “MVTec AD 2”; “VisA official”; “anomalib PatchCore
  EfficientAD WinCLIP export”; method-name searches for PatchCore, EfficientAD,
  WinCLIP, AnomalyCLIP, DRAEM, PaDiM, RD++, and SimpleNet.
- **Contrary-evidence pass:** “industrial anomaly benchmark critique AUROC
  AUPRO threshold”; “test leakage center crop contamination”; “real-world
  visual industrial anomaly detection”; MVTec AD 2 and VIAD benchmark reports.
- **Expansion 1:** 2025–2026 diffusion, foundation-model, normalizing-flow,
  multi-class, and multi-view work. This added implementation variants but no
  new top-level decision family.
- **Expansion 2:** supervised/weakly supervised segmentation, 3D/multimodal,
  synthetic anomaly, and reverse-distillation work. This added sensor and
  labelling routes already present in the decomposition, but no new top-level
  family.
- **Saturation result:** `PASS`. Two consecutive query/reference expansions
  added no decision-relevant family. Candidate counts were not used as the
  stopping rule.

## Survey and benchmark anchors

- *A Survey on Visual Anomaly Detection: Challenge, Approach, and Prospect*
  (2024), https://arxiv.org/abs/2401.16402
- *A Survey on RGB, 3D, and Multimodal Approaches for Unsupervised Industrial
  Anomaly Detection* (2024), https://arxiv.org/abs/2410.21982
- *A Comprehensive Library for Benchmarking Multi-class Visual Anomaly
  Detection* / ADer, https://arxiv.org/abs/2406.03262
- *Beyond Academic Benchmarks: Critical Analysis and Best Practices for Visual
  Industrial Anomaly Detection* (2025),
  https://arxiv.org/abs/2503.23451
- MVTec AD 2 paper and benchmark,
  https://arxiv.org/abs/2503.21622 and
  https://www.mvtec.com/research-teaching/datasets/mvtec-ad-2
- *On Pixel-level Performance Assessment in Anomaly Detection*,
  https://arxiv.org/abs/2310.16435

## Portfolio fit

Gauge uniquely supplies image acquisition, classical/neural defect scoring,
pixel/region evidence, asymmetric physical disposition, and camera-transfer
reasoning. The dossier does not duplicate Atlas/Relay agent work, Ledger Lens
document extraction, Printline generation, or SignalRoom decision modelling.
Its buyer-facing decision is concrete: choose the inspection profile from
available evidence and visible defect physics, then prove the operating point
on the intended camera and hardware.

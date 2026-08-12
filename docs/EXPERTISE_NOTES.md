# Gauge expertise notes

**Verification:** [claim-to-artifact map and rerun commands](https://sutasmantas.github.io/evidence/#gauge) · [machine-readable receipt](https://sutasmantas.github.io/evidence/receipt.json)

Date: 2026-08-05

These notes separate externally established evidence, engineering judgment, and
client-specific unknowns. No neural experiment was run for this dossier.

## Choose the inspection profile from the evidence the line can supply

### Client trigger

- Job wording or deliverable that makes this relevant: defect detection,
  visual quality control, anomaly detection, few examples, known defect
  classes, or zero-shot commissioning.
- How often it appeared in the measured corpus or proposal log: not separately
  counted as a technique term; it is the core scoping question behind the
  portfolio's visual-inspection category.
- Existing project/component that can be reused: Gauge's bounded inference API,
  classical SVM, selective policy, and review store.

### Failure symptom or unanswered choice

A buyer asks for “defect detection” without saying whether they have only good
images, representative defective examples, pixel masks, or no target-line data.
Choosing a model before resolving that evidence contract can make the project
untrainable or falsely narrow it to known defects.

### Competing options

| Option | Why it is plausible | Main cost or failure risk |
| --- | --- | --- |
| Labelled classical/supervised | directly learns known defect decisions and classes | requires representative defects; weak on unseen classes |
| Normal-only anomaly model | fits high-yield lines where good images are plentiful | score/threshold and camera shift still need validation |
| Zero/few-shot foundation model | can screen a new category before target data accumulates | prompts/auxiliary training can be misunderstood; weaker calibration |

### Controlled comparison

- Evidence-reuse level: triangulated external answer; local G1/G4 comparison is
  needed only for the target operating region.
- External sources and applicability checks, when they close all or part of the
  decision: MVTec AD establishes normal-only training; PatchCore and EfficientAD
  establish reproducible candidates; WinCLIP establishes zero/few-shot; Gauge
  establishes the current labelled CPU control.
- Contrary evidence, benchmark limitations, or unresolved disagreement: old
  MVTec rankings are saturated; “zero-shot” may still use auxiliary anomaly
  training; methods have different supervision budgets.
- Representative cases or fixtures: current metal-nut split plus MVTec AD 2,
  VisA, and LOCO categories in G1–G4.
- Frozen development/held-out split, when relevant: part/category split and
  supervision counts must be frozen; thresholds use development data only.
- Metrics and decision thresholds chosen before the run: quality, action,
  shift, latency, memory, label count/hours, and review coverage.
- Runtime, hardware, model/provider version, cost assumptions, and date:
  Anomalib `lib/v2.6.0` pinned on 2026-08-05; target hardware remains unknown.
- What is deliberately outside the comparison: client production guarantees,
  live camera integration, and invisible 3D defects.

### Result

External evidence establishes three non-interchangeable supervision profiles;
it does not name a universal winner. The Gauge SVM remains the labelled CPU
control. PatchCore, EfficientAD-S, and WinCLIP enter bounded later experiments
for normal-only, low-latency, and commissioning routes respectively.

### Decision rule

Use labelled models when defect examples and taxonomy are representative. Use
normal-only anomaly detection when good images dominate and unexpected defects
matter. Use zero/few-shot only to commission/screen while collecting target
evidence. Re-test when label availability, defect visibility, or line cycle
time changes.

### Delivery control

Put normal/defect/mask counts, category definitions, camera conditions, and the
intended automatic actions in the acceptance manifest before selecting the
model profile.

### Reuse boundary

- Reusable without client data: scoping tree, adapter contract, public-data
  benchmark design, and review workflow.
- Requires client data, credentials, environment, or acceptance criteria:
  target thresholds, model selection, camera transfer, and auto-action coverage.
- Unsupported claim that must not appear in a proposal: that one named anomaly
  model is automatically best or needs no target-line validation.

### Proposal-safe insight

I choose the inspection route from the evidence the line can actually supply:
known-defect labels, normal-only images, or a zero/few-shot commissioning phase.
That prevents a “defect detection” request from silently becoming the wrong
training contract.

### Evidence

- Code: `gauge/training.py`, `gauge/engine.py`.
- Tests: `tests/test_engine.py`, `tests/test_api.py`.
- Raw comparison artifacts: `EVIDENCE_MATRIX.csv`; G1/G4 are unexecuted.
- Human review, if used: none for this research conclusion.
- Reproduction command: no new run; current control uses
  `python -m unittest discover -s tests -v`.

### Interview follow-up

- Likely technical question: Why not start with PatchCore for every line?
- Short answer: because supervision, unseen-defect risk, target latency, and
  label availability define different operating regions.
- Deeper evidence to open if challenged: taxonomy sections 1–7 and G1/G4 in
  `BENCHMARK_DESIGN.md`.

### Central index disposition

- Added or updated card in `UPWORK_EXPERTISE_INDEX.md`: added.
- Card heading, if indexed: `Choose visual-inspection models from the evidence available`.
- If not indexed, exact reason: not applicable.

## Compare memory-bank and low-latency neural profiles on target hardware

### Client trigger

- Job wording or deliverable that makes this relevant: edge inspection,
  real-time inference, CPU deployment, small normal dataset, or line cycle time.
- How often it appeared in the measured corpus or proposal log: not separately
  counted; target latency is a recurring delivery constraint rather than a
  stable job-title phrase.
- Existing project/component that can be reused: Gauge's CPU service boundary
  and explicit MODEL_UNAVAILABLE/fallback behavior.

### Failure symptom or unanswered choice

A memory-bank method can be accurate with few normal examples but pay in bank
size and nearest-neighbour latency. A student/teacher model can be fast but pay
in training, pretrained assets, or category-specific failures. Published GPU
latency cannot select a client's CPU profile.

### Competing options

| Option | Why it is plausible | Main cost or failure risk |
| --- | --- | --- |
| PatchCore | strong few-normal patch memory and localization | memory/search cost; local-context failure |
| EfficientAD-S | designed for fast local/global discrepancy | training/assets and target export parity |
| Current SVM | tiny known CPU stack and safe fallback | labelled defects and handcrafted transfer |

### Controlled comparison

- Evidence-reuse level: triangulated external answer plus required portfolio
  comparison G1/G6.
- External sources and applicability checks, when they close all or part of the
  decision: PatchCore and EfficientAD papers establish plausible distinct
  quality/resource profiles; Anomalib supplies both behind one framework.
- Contrary evidence, benchmark limitations, or unresolved disagreement:
  rankings change with dataset, resolution, context, hardware, and export;
  EfficientAD paper latency is not a Gauge CPU result.
- Representative cases or fixtures: small and border defects, logical defects,
  metal-nut control, and MVTec AD 2.
- Frozen development/held-out split, when relevant: G1 shared split, native and
  matched normal-only supervision analyses.
- Metrics and decision thresholds chosen before the run: image/localization
  quality, false actions/review, median/p95/p99, RSS/VRAM, bank/model bytes.
- Runtime, hardware, model/provider version, cost assumptions, and date:
  framework pinned 2026-08-05; exact target device frozen only at execution.
- What is deliberately outside the comparison: batch-throughput marketing and
  unmeasured production line guarantees.

### Result

No local result exists. Both candidates are admitted because external evidence
shows different non-dominated routes. A single Anomalib adapter is selected so
the comparison measures models rather than two integration stacks.

### Decision rule

Retain PatchCore if few-normal/localization quality justifies its memory and
search cost. Retain EfficientAD-S if it owns a useful latency-memory-quality
region. Keep both when workload features route reliably; keep the SVM fallback
until export parity and soak tests pass.

### Delivery control

Benchmark batch 1 on the target device with identical timing boundaries,
frozen preprocessing, cold/warm measurements, and a hard line-cycle headroom
gate. Treat quantized export as a separate measured profile.

### Reuse boundary

- Reusable without client data: shared framework decision and resource harness.
- Requires client data, credentials, environment, or acceptance criteria:
  target hardware, cycle time, small-defect tolerance, and normal-image count.
- Unsupported claim that must not appear in a proposal: that published
  millisecond GPU latency proves real-time client CPU performance.

### Proposal-safe insight

For edge inspection I compare a few-normal memory-bank route with a compact
student/teacher route on the target device, including tail latency and memory.
The fastest paper number is not a deployment result.

### Evidence

- Code: future thin adapter only; none implemented.
- Tests: G1/G6 specified in `BENCHMARK_DESIGN.md`, unexecuted.
- Raw comparison artifacts: none yet.
- Human review, if used: none.
- Reproduction command: none until a later checkpoint authorizes G1.

### Interview follow-up

- Likely technical question: What would make PatchCore lose?
- Short answer: memory/search cost, local-context failure, or worse exported
  latency/quality on the target device.
- Deeper evidence to open if challenged: `GITHUB_IMPLEMENTATION_AUDIT.md` and
  G1/G6.

### Central index disposition

- Added or updated card in `UPWORK_EXPERTISE_INDEX.md`: not indexed.
- Card heading, if indexed: none.
- If not indexed, exact reason: too narrow for job retrieval; it is the hardware
  refinement of the broader evidence-profile card.

## Evaluate defect localization and action instead of AUROC alone

### Client trigger

- Job wording or deliverable that makes this relevant: defect heatmaps, masks,
  boxes, automatic reject, false-positive reduction, or model benchmarking.
- How often it appeared in the measured corpus or proposal log: not separately
  counted; it applies whenever a visual-inspection deliverable promises a
  location or physical action.
- Existing project/component that can be reused: Gauge anomaly overlays,
  candidate regions, selective policy, and case-level error artifact.

### Failure symptom or unanswered choice

A model can score high on image or pixel AUROC while producing unusable regions
or an unsafe threshold. Pixel imbalance can hide false-positive area, and a
threshold-free curve cannot show false accepts, review load, or line cost.

### Competing options

| Option | Why it is plausible | Main cost or failure risk |
| --- | --- | --- |
| Image/pixel AUROC only | common and threshold-independent | hides imbalance, region utility, and operating point |
| AP plus AUPRO | better precision/region sensitivity | still does not define an action threshold |
| Region plus selective-action suite | directly matches operator and line outcome | requires masks, costs, development split, and case evidence |

### Controlled comparison

- Evidence-reuse level: established/triangulated external answer; G2 calibrates
  the local operating point.
- External sources and applicability checks, when they close all or part of the
  decision: pixel-performance study favours precision-recall under imbalance;
  MVTec defines PRO; practical benchmarks warn that 30% FPR can be permissive.
- Contrary evidence, benchmark limitations, or unresolved disagreement: metric
  conventions differ, including whether normal images enter localization.
- Representative cases or fixtures: tiny, large, border, multiple-region, and
  normal images with owner masks.
- Frozen development/held-out split, when relevant: thresholds and component
  rules frozen on development only.
- Metrics and decision thresholds chosen before the run: image AP/AUROC, pixel
  AP, AUPRO@1/@30, region F1/IoU, false accept/reject, review, coverage-risk.
- Runtime, hardware, model/provider version, cost assumptions, and date:
  metric design dated 2026-08-05; implementation parity checked later.
- What is deliberately outside the comparison: treating a heatmap as a
  pixel-accurate mask without ground truth.

### Result

External evidence closes the metric design. Gauge's current localization
remains explicitly unevaluated. No model can earn a localization or automated
action claim until G2 reports region and action outcomes at a frozen threshold.

### Decision rule

Use AUROC/AP to screen score ranking; require pixel AP and region-weighted
metrics for localization; select separate image-action and map thresholds on
development data; choose the production profile from false-action/review cost
and worst-category evidence.

### Delivery control

Put mask convention, threshold source, cost ratio, review capacity, and maximum
false accept/reject into acceptance criteria. Retain raw per-case maps and
decisions so aggregate success cannot hide a dangerous class.

### Reuse boundary

- Reusable without client data: metric suite and leakage controls.
- Requires client data, credentials, environment, or acceptance criteria:
  action costs, acceptable false-positive area, and calibrated threshold.
- Unsupported claim that must not appear in a proposal: pixel-accurate
  segmentation or production-safe rejection based on Gauge's current boxes.

### Proposal-safe insight

I evaluate inspection models at the level the buyer uses: region evidence,
false accepts/rejects, and review coverage. AUROC is a useful diagnostic, not an
acceptance policy.

### Evidence

- Code: current `gauge/vision.py` is only a heuristic control.
- Tests: current localization smoke; G2 unexecuted.
- Raw comparison artifacts: `artifacts/error_analysis.json` for current cases.
- Human review, if used: current HOLD flow, not metric annotation.
- Reproduction command: `python scripts\smoke.py` for the current contract only.

### Interview follow-up

- Likely technical question: Why AUPRO at both 1% and 30%?
- Short answer: 30% preserves historical comparability; 1% tests a stricter
  false-positive region closer to industrial use.
- Deeper evidence to open if challenged: taxonomy section 9 and G2.

### Central index disposition

- Added or updated card in `UPWORK_EXPERTISE_INDEX.md`: added.
- Card heading, if indexed: `Evaluate visual inspection at the operating point`.
- If not indexed, exact reason: not applicable.

## Validate camera and lighting shift before increasing automatic action

### Client trigger

- Job wording or deliverable that makes this relevant: new camera, production
  line deployment, changing lighting, multiple stations, drift, or fewer manual
  reviews.
- How often it appeared in the measured corpus or proposal log: not separately
  quantified; camera transfer is already an explicit unsupported Gauge claim.
- Existing project/component that can be reused: Gauge preprocessing,
  PASS/HOLD/REJECT layer, and review fallback.

### Failure symptom or unanswered choice

A model works on controlled public images but changes scores when exposure,
lighting, pose, crop, resolution, surface finish, or background changes. Raising
automatic coverage on clean data can silently raise false accepts elsewhere.

### Competing options

| Option | Why it is plausible | Main cost or failure risk |
| --- | --- | --- |
| Accept clean benchmark | cheap and common | no evidence for the target acquisition distribution |
| Synthetic perturbations | controlled diagnosis and severity sweep | cannot reproduce every real camera/process shift |
| Public real shift plus client camera groups | strongest routing evidence | requires data collection and per-group acceptance |

### Controlled comparison

- Evidence-reuse level: triangulated external answer plus target-specific G3.
- External sources and applicability checks, when they close all or part of the
  decision: MVTec AD 2 includes changed illumination; VIAD benchmarks practical
  distribution shift and protocol effects.
- Contrary evidence, benchmark limitations, or unresolved disagreement:
  public shifts are not the client's lens, material, or process; higher input
  resolution can help tiny defects but hurt large/logical ones.
- Representative cases or fixtures: real lighting groups plus deterministic
  exposure, blur, rotation, scale, crop, compression, and background groups.
- Frozen development/held-out split, when relevant: clean thresholds stay
  frozen while shift degradation is evaluated.
- Metrics and decision thresholds chosen before the run: worst-group false
  actions, review growth, relative quality loss, calibration and map stability.
- Runtime, hardware, model/provider version, cost assumptions, and date:
  design dated 2026-08-05; client camera/hardware unknown.
- What is deliberately outside the comparison: claiming synthetic robustness
  equals production transfer.

### Result

External evidence establishes shift as a separate gate. Gauge has no client-
camera evidence. G3 therefore blocks any future statement that a higher clean
coverage safely reduces production review.

### Decision rule

Increase automatic PASS/REJECT only when every acceptance camera/lighting group
meets the false-action bound. Otherwise correct acquisition, calibrate a routed
profile, or send the shifted group to HOLD.

### Delivery control

Version camera/lens/exposure/lighting and preprocessing with each result; add
drift/unknown-acquisition detection and default it to review rather than using
the nearest clean threshold.

### Reuse boundary

- Reusable without client data: perturbation harness and public shift protocol.
- Requires client data, credentials, environment, or acceptance criteria:
  actual camera groups, process changes, and false-action bounds.
- Unsupported claim that must not appear in a proposal: transfer to a client
  line from MVTec or Gauge fixtures alone.

### Proposal-safe insight

Before reducing manual review, I test the locked decision policy across the
camera and lighting groups the line will actually see. Shifted groups fail safe
to review instead of inheriting a clean-benchmark threshold.

### Evidence

- Code: current `src/preprocess.py`; no shift adapter implemented.
- Tests: G3 is specified and unexecuted.
- Raw comparison artifacts: none yet.
- Human review, if used: HOLD is the planned fallback.
- Reproduction command: none until G3 authorization.

### Interview follow-up

- Likely technical question: Why not solve shift with augmentation?
- Short answer: augmentation is a diagnosis/adaptation arm; it does not prove
  coverage of the real target distribution and can harm other defect scales.
- Deeper evidence to open if challenged: MVTec AD 2/VIAD rows and G3.

### Central index disposition

- Added or updated card in `UPWORK_EXPERTISE_INDEX.md`: added.
- Card heading, if indexed: `Gate visual-inspection automation on camera shift`.
- If not indexed, exact reason: not applicable.

## Pay for defect masks only when they buy a distinct operating region

### Client trigger

- Job wording or deliverable that makes this relevant: named defect classes,
  pixel masks, precise repair area, supervised detection, or annotation budget.
- How often it appeared in the measured corpus or proposal log: not separately
  counted.
- Existing project/component that can be reused: Gauge image/API/review
  contract; future optional supervised adapter.

### Failure symptom or unanswered choice

Dense mask annotation can be expensive and inconsistent. It is wasted if a
normal-only anomaly map already meets the action/localization contract, but it
can be necessary for named known defects or precise geometry.

### Competing options

| Option | Why it is plausible | Main cost or failure risk |
| --- | --- | --- |
| Normal-only anomaly map | no defect masks required; open-set intent | weaker class semantics or boundaries |
| Boxes/weak masks | cheaper spatial supervision | noisy pseudo-masks can miss sparse defects or include background |
| Full supervised masks | directly optimizes known class/shape | annotation cost, taxonomy drift, unseen-defect blind spot |

### Controlled comparison

- Evidence-reuse level: established external contract; client-specific G5.
- External sources and applicability checks, when they close all or part of the
  decision: maintained segmentation frameworks establish the route; recent
  weak-supervision work shows pseudo-mask noise remains a real failure.
- Contrary evidence, benchmark limitations, or unresolved disagreement: public
  mask gains do not price client annotation or unseen defects.
- Representative cases or fixtures: stratified known defects plus a deliberately
  unseen-defect holdout.
- Frozen development/held-out split, when relevant: part-level split and class
  taxonomy frozen before annotation/training.
- Metrics and decision thresholds chosen before the run: class/mask AP/IoU,
  unknown-defect recall, action/review, label hours, retraining and latency.
- Runtime, hardware, model/provider version, cost assumptions, and date:
  Ultralytics route pinned 2026-08-05; no model selected or run.
- What is deliberately outside the comparison: using automatic pseudo-masks as
  unquestioned ground truth.

### Result

Supervised segmentation remains conditional. It enters only when the buyer's
named-defect/mask outcome can justify annotation and a held-out unseen-defect
test. No current Gauge evidence shows it is better.

### Decision rule

Start with normal-only evidence when unexpected defects matter and masks are
scarce. Pay for masks when class or geometry accuracy creates a measurable
operating region. Pair the supervised route with anomaly review/fallback when
unseen defects remain material.

### Delivery control

Run an annotation pilot with written mask rules and agreement checks; freeze a
part-level held-out set before scaling annotation; record label hours and
taxonomy changes as delivery cost.

### Reuse boundary

- Reusable without client data: annotation pilot and comparison design.
- Requires client data, credentials, environment, or acceptance criteria:
  defect taxonomy, masks, label quality, and geometry tolerance.
- Unsupported claim that must not appear in a proposal: that supervised masks
  automatically solve unknown-defect detection.

### Proposal-safe insight

I treat defect masks as an investment with an acceptance target, not a default
prerequisite. If labels do not improve the known-defect operating region after
annotation cost and unseen-defect risk are counted, the normal-only route stays.

### Evidence

- Code: none; future optional adapter only.
- Tests: G5 specified and unexecuted.
- Raw comparison artifacts: none.
- Human review, if used: planned annotation agreement sample.
- Reproduction command: none until labelled-profile entry criteria pass.

### Interview follow-up

- Likely technical question: Why use both supervised and anomaly models?
- Short answer: supervised models optimize stable known classes; anomaly
  detection and review preserve an open-set safety path.
- Deeper evidence to open if challenged: taxonomy section 7 and G5.

### Central index disposition

- Added or updated card in `UPWORK_EXPERTISE_INDEX.md`: not indexed.
- Card heading, if indexed: none.
- If not indexed, exact reason: duplicate insight; the broader evidence-
  availability card already retrieves labelled-versus-normal-only jobs.

## Preserve review and report the coverage-error tradeoff

### Client trigger

- Job wording or deliverable that makes this relevant: automated pass/reject,
  human-in-the-loop QA, false-accept control, or review reduction.
- How often it appeared in the measured corpus or proposal log: existing Gauge
  card already indexes this recurring buyer decision.
- Existing project/component that can be reused: Gauge's training-derived
  PASS/HOLD/REJECT bounds and idempotent JSON review store.

### Failure symptom or unanswered choice

A single threshold forces uncertain images into an action. Headline accuracy
can then hide which cases were automated, how many were reviewed, and whether
false accepts have a different cost from false rejects.

### Competing options

| Option | Why it is plausible | Main cost or failure risk |
| --- | --- | --- |
| Single binary threshold | simple throughput story | forces uncertainty into a physical action |
| Wide HOLD region | protects automatic actions | can create unsustainable review load |
| Cost/coverage-calibrated selective policy | exposes tradeoff and routes uncertainty | needs representative development data and review capacity |

### Controlled comparison

- Evidence-reuse level: current local measured result plus externally
  established selective-policy design; G2/G3 must recalibrate new models.
- External sources and applicability checks, when they close all or part of the
  decision: metric/benchmark evidence requires operating-point reporting;
  Gauge already implements the three-way contract.
- Contrary evidence, benchmark limitations, or unresolved disagreement: zero
  observed errors among 14 actions gives a very wide uncertainty interval and
  does not prove safe client coverage.
- Representative cases or fixtures: all 47 current held-out cases, including
  33 HOLD cases; later per-camera groups.
- Frozen development/held-out split, when relevant: current thresholds came
  from five-fold out-of-fold training scores; new thresholds use development
  data only.
- Metrics and decision thresholds chosen before the run: false accepts/rejects,
  action coverage, review rate, coverage-risk and confidence intervals.
- Runtime, hardware, model/provider version, cost assumptions, and date:
  current `gauge_svm_mre_v1`; observed result retained from 2026-08-01.
- What is deliberately outside the comparison: claiming 100% detection
  accuracy or production-calibrated costs.

### Result

On Gauge's fixed 47-image public-fixture split, 2 PASS and 12 REJECT actions had
no observed errors; 33 images were held. This is 29.8% automatic coverage and
70.2% review. It proves the software behavior and honest reporting pattern, not
production safety or a neural-model result.

### Decision rule

Retain HOLD whenever an automatic action cannot meet its error bound. Expand
coverage only from representative development data and verify every camera/
shift group. If review capacity is exceeded, improve acquisition or the model;
do not silently narrow HOLD on the test set.

### Delivery control

Persist score, thresholds, model/data provenance, candidate region, and human
disposition for every HOLD. Report coverage and action errors together.

### Reuse boundary

- Reusable without client data: API/review contract and coverage-risk reporting.
- Requires client data, credentials, environment, or acceptance criteria:
  safe action bounds, cost ratios, review capacity, and camera groups.
- Unsupported claim that must not appear in a proposal: “100% defect-detection
  accuracy” or a production-safe 29.8% coverage rate.

### Proposal-safe insight

Gauge demonstrates a conservative inspection pattern: uncertain images become
auditable review work, while automatic coverage and automatic-action errors are
reported separately. The observed 29.8% coverage belongs only to its fixed
47-image fixture split.

### Evidence

- Code: `gauge/training.py`, `gauge/engine.py`, `gauge/reviews.py`.
- Tests: `tests/test_engine.py`, `tests/test_api.py`.
- Raw comparison artifacts: `artifacts/heldout_evaluation.json` and
  `artifacts/error_analysis.json`.
- Human review, if used: deterministic smoke review resolution.
- Reproduction command: `python -m gauge.training` rebuilds the current
  artifacts, but was not run during this dossier.

### Interview follow-up

- Likely technical question: Does zero observed error mean the threshold is safe?
- Short answer: no; there were only 14 automatic actions, no client camera
  transfer, and the uncertainty interval is wide.
- Deeper evidence to open if challenged: current held-out/error artifacts and
  G2/G3.

### Central index disposition

- Added or updated card in `UPWORK_EXPERTISE_INDEX.md`: updated.
- Card heading, if indexed: `Allow review instead of forcing every image into pass/fail`.
- If not indexed, exact reason: not applicable.

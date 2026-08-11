# Gauge research decision

Date: 2026-08-05

## Decision

Gauge should remain a routed inspection toolbox, not be replaced by one neural
model:

1. retain the current RBF SVM as `classical-labelled-cpu`, an established
   software control for small stable labelled tasks;
2. admit PatchCore through Anomalib `lib/v2.6.0` as the first
   `normal-only-memory-bank` experiment candidate;
3. admit EfficientAD-S through the same framework as the first
   `low-latency-neural` candidate;
4. admit WinCLIP through the same framework as a `zero-shot-commissioning`
   control, never as automatic production acceptance without target data;
5. admit a maintained supervised segmenter only after representative masks and
   a stable named-defect taxonomy exist;
6. route invisible geometric/occluded defects to an acquisition redesign and a
   later multi-view/3D profile rather than forcing a 2D model comparison;
7. preserve PASS/HOLD/REJECT, but calibrate each profile on development data
   and report coverage, false accepts/rejects, region evidence, shift, and
   target-hardware cost—not a single AUROC.

No experiment, model download, data download, implementation, UI change, merge,
or production claim is authorized by this decision.

## Consequential external answers

| Question | External answer | Confidence and consequence |
| --- | --- | --- |
| Is normal-only training a real profile? | MVTec AD, PatchCore, EfficientAD, and multiple maintained implementations establish it | **Established:** compare it because the current SVM requires defects |
| Does old MVTec AD ranking select a deployment? | MVTec AD 2 and VIAD report saturation, protocol leakage, shift, resolution/crop, contamination, and practical-compute failures | **Established:** old leaderboard scores are screening evidence only |
| Is PatchCore the universal default? | It is a strong small-normal memory baseline, but local receptive field, bank size, nearest-neighbour cost, and logical anomalies create a distinct failure profile | **Established limitation:** retain only if its operating region is non-dominated |
| Does EfficientAD close low latency? | Its paper and maintained implementation establish plausibility, not Gauge CPU latency or export parity | **Provisional:** measure on target hardware |
| Is zero-shot training-free and production-ready? | WinCLIP requires pretrained models/prompts; AnomalyCLIP learns prompts on auxiliary anomaly data; target thresholds still need validation | **Established boundary, contested ranking:** commissioning profile only |
| Is pixel AUROC enough? | metric studies and industrial benchmark critiques show class-imbalance and operating-threshold blind spots | **Established:** require pixel AP, AUPRO, region and action metrics |
| Can thresholds use the test set? | no; MVTec AD 2 and VIAD identify test tuning/early stopping as invalid practice | **Established:** freeze development-only policy |
| Do labelled masks make supervised segmentation preferable? | they enable a different known-defect contract but add annotation/taxonomy cost and unknown-defect risk | **Established contract, unknown local value:** conditional G5 only |
| Can one RGB view solve every industrial defect? | multi-view/3D benchmarks demonstrate defects visible only through geometry or other views | **Established limitation:** acquisition routing before model escalation |

## Candidate and duplicate disposition

| Family/candidate | Disposition | Why |
| --- | --- | --- |
| Current SVM | retain core control | already referenceable, tiny CPU stack, labelled/stable operating region |
| Classical one-class SVM | add only as G1 equal-supervision baseline | tests whether pretrained neural features earn their complexity |
| PatchCore | first memory-bank candidate | strongest mature normal-only/few-normal route with shared adapter support |
| PaDiM | fallback, not immediate | same broad normal-only feature-distribution region; simpler if PatchCore integration/resource cost dominates |
| EfficientAD-S | first low-latency neural candidate | distinct learned discrepancy and global-context route without a nearest-neighbour bank |
| RD++ | fallback, not immediate | distinct non-memory distillation, but duplicates the immediate low-latency question |
| DRAEM/SimpleNet | research reserve | synthetic anomaly family is real; reopen only for shared localization failures |
| FastFlow/other flows | research reserve | density-estimation variant has no proven Gauge-specific operating region yet |
| WinCLIP | first zero/few-shot control | shared Anomalib surface and genuine commissioning question |
| AnomalyCLIP | isolated challenger | strong official evidence but separate environment and auxiliary anomaly training |
| Ultralytics segmentation | conditional specialist | only when masks/taxonomy justify a second framework |
| M3DM/3D methods | exclude from current 2D queue | different sensor and output contract |
| ADer | benchmark evidence only | valuable unified configs/metrics but a second GPU-first framework |
| VIAD benchmark | protocol evidence only | strong contrary evidence; vendored runtime would duplicate Anomalib |

Higher cost alone did not reject a method. Immediate candidates were limited
where another maintained candidate answered the same routing question with a
smaller integration surface. A fallback remains documented when its failure
profile could become useful.

## GitHub reuse decision

The primary future implementation seam is Anomalib release `lib/v2.6.0` at
`3759687e76395c4d6d239552d3bf6d72e003da78`. It supplies the admitted anomaly
models, dataset modules, metrics, prediction objects, post-processing, and
Torch/ONNX/OpenVINO paths. Official PatchCore, dataset-owner, ADer, and VIAD
repositories remain pinned evidence/reproduction oracles; they are not copied
as additional runtimes. Ultralytics is conditional and isolated behind the
same Gauge result contract if labelled segmentation later passes its entry
gate.

Custom work is restricted to a thin adapter, manifest/provenance, the existing
selective-action/review layer, and client-specific calibration. Model,
dataset, metric, export, quantization, and inference-runtime logic must be
adopted from maintained GitHub components. License was not researched or used
as a decision signal.

## External-answer versus experiment queue

| Item | Reuse level | Local work required? |
| --- | --- | --- |
| Field taxonomy and serious families | adopt/triangulate surveys, ADer, and maintained frameworks | no |
| Old benchmark saturation and leakage risk | triangulate MVTec AD 2 and VIAD | no |
| Pixel/region metric choice | triangulate metric study, MVTec, and industrial benchmark practice | implementation parity check later, no comparative rerun |
| PatchCore versus EfficientAD on Gauge routes | applicable external evidence conflicts across categories, shifts, and hardware | yes, controlled G1–G3 after authorization |
| Zero-shot commissioning value | external evidence establishes plausibility but not Gauge target thresholds | yes, bounded G4 after normal-only profiles |
| Supervised mask value | client label quality/taxonomy changes the result | conditional G5 only |
| 3D/multi-view value | external evidence closes the visibility limitation | no 2D experiment; acquire the right sensor first |
| OpenVINO deployment route | adopt maintained export/inference | narrow parity/target-hardware G6 only |

## Exact first controlled experiment

The exact next experiment is not a neural benchmark. It is G0 baseline
reconciliation from `BENCHMARK_DESIGN.md`: freeze file and artifact hashes,
train/dev/test lineage, all 47 current case outputs, lint, 14 tests, and API
smoke at Gauge commit `1578581`. Only a `PASS` G0 may authorize G1 in a later
depth checkpoint. The dossier itself stops before G0.

## Expertise disposition

`docs/EXPERTISE_NOTES.md` records six consequential decisions:

1. select supervision from available evidence, not fashion;
2. compare normal-only memory and low-latency learned profiles on the target;
3. evaluate localization and action rather than AUROC alone;
4. validate camera/lighting shift before increasing automatic action;
5. pay for supervised masks only when they buy a distinct operating region;
6. preserve review for uncertainty and report the coverage/error tradeoff.

The central index receives three new buyer-retrieval cards and one update to
the existing Gauge review card. The hardware comparison and supervised-mask
notes explicitly remain unindexed because they refine the broader supervision
and deployment decisions rather than add distinct job-retrieval triggers.

## Known limitations and claim boundary

- No PatchCore, EfficientAD, WinCLIP, AnomalyCLIP, RD++, supervised segmenter,
  OpenVINO, MVTec AD 2, VisA, LOCO, Real-IAD, or 3D run occurred.
- Published numbers use different datasets, resolution, crops, seeds,
  supervision, thresholds, hardware, and metric conventions; they are not
  compared to Gauge's local SVM number as if measured together.
- The current masks/boxes remain heuristic and unevaluated against pixel truth.
- Gauge's existing 29.8% automatic coverage and zero observed errors describe
  14 actions on one fixed 47-image public-fixture split.
- Client camera transfer, line speed, defect taxonomy, false-accept cost,
  review capacity, sensor visibility, target hardware, drift, and maintenance
  remain client-specific unknowns.
- A research-dossier `PASS` approves only a later controlled queue. It is not
  evidence that any new profile works.

## Systematic gate result

| Gate | Evidence | Status |
| --- | --- | --- |
| Problem decomposition | eleven independent decisions in `TECHNIQUE_TAXONOMY.md` | PASS |
| Search protocol | dated sources, time window, rules, queries, and iterations recorded | PASS |
| Survey coverage | recent general, industrial multimodal, foundation, ADer, and practical benchmark anchors followed | PASS |
| Benchmark coverage | MVTec AD/AD2/LOCO/3D, VisA, VAD, Real-IAD, shifts, metrics, saturation, and leakage recorded | PASS |
| Existing-answer search | each major question receives an external-answer/experiment disposition | PASS |
| Technique-family saturation | two consecutive expansions added variants but no decision-relevant family | PASS |
| Candidate comparison | quality, supervision, compute, latency, integration, maintenance, and failure routes compared | PASS |
| Contrary evidence | saturation, real-production regression, test tuning, contamination, crop/resolution, logical failure, and metric imbalance included | PASS |
| Implementation evidence | ten repositories pinned and inspected; commands, dependencies, activity, issues, download/export hazards, and reuse seams recorded | PASS |
| Portfolio fit | Gauge's distinct image/localization/camera/action evidence and non-duplication recorded | PASS |
| Review status | every conclusion/candidate labelled established, provisional, contested, or unknown; exact experiment queue and claim boundary explicit | PASS |

**Dossier result:** `PASS`. Gauge is ready only for the later G0 reconciliation
specified above. This commit does not authorize it.

# Gauge GitHub implementation audit

Date: 2026-08-05

## Audit boundary

Repository reuse was checked before designing any substantial custom logic.
The audit compares component contracts, runnable seams, maintenance, compute,
and known integration hazards. It deliberately does not research or use
license as a filter. No repository was cloned into Gauge, no package or weight
was installed, and no model was run during this dossier.

Gauge's current upstream foundation remains
`malganisridhargoud/Defect-Detection-OpenCV` at
`a4f9a3b141ceb79352dc97bad94c1a2654037b90`. It provides real preprocessing,
features, fixtures, and an SVM seam. The question here is which maintained
components should supply future anomaly models, evaluation, and deployment.

## Component comparison

Repository heads were resolved with `git ls-remote <url> HEAD` on 2026-08-05.
Activity fields were read from the GitHub repository API on the same date.

| Repository and pin | Reusable component | Runnable/maintenance evidence inspected | Integration cost and known hazard | Decision |
| --- | --- | --- | --- | --- |
| `open-edge-platform/anomalib` release `lib/v2.6.0` at `3759687e76395c4d6d239552d3bf6d72e003da78`; main `661103a835e664298b4d739dba2e27e15fc57b4e` | PatchCore, PaDiM, EfficientAD, RD, DRAEM, WinCLIP and other models; MVTec/VisA/LOCO/AD2/Real-IAD data modules; metrics; Torch/ONNX/OpenVINO inference/export; graph-carried post-processing | release published 2026-07-25; main pushed 2026-08-04; Python >=3.10; CPU/GPU extras; documented CLI/API train and predict commands; active issue/release traffic | heavy optional Torch stack; candidate-specific weights; current manifest pins safe Torch >=2.6 and constrains `open-clip-torch`; recent releases include model/export fixes; integration must freeze extras and prohibit implicit downloads | **Adopt as the single future anomaly adapter surface** |
| `amazon-science/patchcore-inspection` `fcaa92f124fb1ad74a7acf56726decd4b27cbcad` | original PatchCore training/evaluation, coreset, nearest-neighbour scorer, published model recipe | official paper implementation with complete MVTec commands; pushed 2024-07-10 | separate older environment and GPU-oriented scripts; duplicates Anomalib's deployable PatchCore path | **Triangulation/reproduction oracle; do not integrate as second runtime** |
| `zqhang/AnomalyCLIP` `3911738c0867544f545a076ad78f3f11d9ecbfdf` | object-agnostic prompt learner, pretrained zero-shot checkpoint, industrial dataset adapters | official ICLR implementation; pushed 2025-07-08; repo documents a 2025 local-feature bug fix and RTX 3090 experiments | separate PyTorch/CLIP environment; “zero-shot” checkpoint learned prompts on auxiliary anomaly data; not available through the same stable adapter | **Experimental challenger only after isolated reproduction** |
| `zhangzjn/ADer` `902937a7ed7fa7689674a4ac9b8fe9a72a40c402` | 15-method, nine-metric multi-class benchmark, reproduced configs/logs, ADEval | official benchmark code; pushed 2025-01-29; explicit single/multi-GPU commands and configurable offline weights | GPU-first second harness; automatically downloads weights unless disabled; adding its trainer/model abstractions would duplicate Anomalib | **Use external results/configs as comparison evidence; no Gauge runtime integration** |
| `abc-125/viad-benchmark` `d527c76da55add141f1e8be620fb80410fa025e6` | practical evaluation experiments for resolution, shift, contamination, supervision, and validation | official CVPR 2025 workshop code; pushed 2025-08-16; built on a vendored Anomalib and exposes `python run.py` | repository says only its evaluation experiment is available; vendored framework would fork the chosen runtime | **Adopt protocol ideas and contrary evidence; do not copy the vendored stack** |
| `amazon-science/spot-diff` `2a692ab575001cbde74d402d897a7286086c6199` | official VisA data, splits, preparation, and metric code | dataset owner repository; fixed 1-class splits and pixel masks; pushed 2022-09-22 | dataset utility, not a maintained modelling framework; localization metric convention differs from some papers | **Pin as VisA data/protocol oracle; consume through Anomalib where parity is verified** |
| `Tencent/AnomalyDetection_Real-IAD` `98c28ffbe95b380d17a3777d77219152368c19e9` | official Real-IAD splits and multi-view/sample-level evaluation | official dataset implementation; pushed 2025-07-16; only one open issue at audit | about 53 GB at 1024 resolution and a different multi-view sample contract | **Defer to a multi-view acquisition profile** |
| `ultralytics/ultralytics` `20a080affe3b3cf5aacd8dc6f52328621ef9a854`; tagged `v8.3.99` commit `2fbf7015b9e89294b59e37d78e9b5266d94d7139` | maintained supervised detection/segmentation training, validation, prediction, and ONNX/OpenVINO export | main pushed 2026-08-05; documented custom segmentation and export commands | a second runtime and labelled-mask schema; does not solve unseen anomalies | **Conditional adapter only for the `supervised-labelled` profile** |
| `tientrandinh/Revisiting-Reverse-Distillation` `7f2ceb7c87e602617b8600e1a498f7ef7f5247d6` | official RD++ implementation and low-latency non-memory comparison | CVPR 2023 code; pushed 2023-12-28 | older separate environment; RD family already exists in Anomalib | **Fallback oracle; use Anomalib implementation first** |
| `nomewang/M3DM` `62b7f468aa006f6b348f09e02f85655f416c9d76` | official RGB plus point-cloud hybrid memory method | CVPR 2023 code; pushed 2023-09-08 | needs aligned 3D sensor data and changes Gauge's input/output contract | **Do not integrate into the current 2D profile** |

Repository popularity was recorded only as a weak maintenance signal and did
not decide adoption. The selected Anomalib release was chosen because it
consolidates the exact model, dataset, metric, and export seams Gauge otherwise
would have to integrate separately.

## Component-level reuse plan

| Needed capability | Adopt/refit/custom decision | Reason |
| --- | --- | --- |
| Normal-only dataset loading and masks | **Adopt** Anomalib data modules; validate against owner split files | avoids custom dataset parsers and keeps labels/masks comparable |
| PatchCore and EfficientAD implementations | **Adopt** Anomalib pinned models | one shared prediction contract and export path |
| Zero-shot control | **Adopt** Anomalib WinCLIP first; isolate AnomalyCLIP only as challenger | avoids two CLIP runtimes before evidence shows a useful difference |
| Anomaly metrics | **Adopt** Anomalib metric implementations; compare definitions with MVTec/VisA owner code | avoids subtle AU-PRO and normal-image convention errors |
| Practical perturbation protocol | **Refit** VIAD benchmark cases into the shared Gauge manifest | the questions are reusable; its vendored stack is not |
| PASS/HOLD/REJECT and review store | **Retain/refit** current Gauge policy layer | it is distinct product behavior, already tested, and not supplied by model frameworks |
| Model adapter | **Custom thin seam only**: normalized score/map/provenance/timing result | necessary composition glue; no algorithmic model logic |
| Threshold calibration | **Custom policy composition only**, using adopted metrics and frozen validation data | asymmetric client cost/review capacity is Gauge-specific |
| Supervised masks | **Adopt** Ultralytics only after a labelled-profile gate | prevents premature second-framework integration |
| Neural export/inference | **Adopt** Anomalib ONNX/OpenVINO path and exportable post-processing | avoids custom conversion and train/serve skew |
| 3D/multi-view | **Defer**, later adopt an official framework if acquisition demands it | sensor contract is absent; custom fusion would be speculative |

## Rejected custom logic

The dossier explicitly rejects writing any of the following from scratch:

- patch embedding memory banks, coreset sampling, nearest-neighbour search, or
  student-teacher/reconstruction networks;
- CLIP prompt encoders or zero-shot anomaly-map extraction;
- MVTec/VisA/LOCO/AD2/Real-IAD loaders and split logic;
- AUROC, average precision, PRO/AUPRO, connected-region, or calibration metric
  implementations;
- ONNX/OpenVINO exporters, quantization internals, tiling engines, or neural
  inference runtimes;
- a supervised segmentation framework or a 3D feature-fusion model.

Small Gauge-specific code remains justified only where the framework cannot
know the business contract: the adapter result schema, PASS/HOLD/REJECT policy,
review persistence, cost/coverage reporting, fixture manifest, and target-line
acceptance gates.

## Required later integration checks

Research admission is not implementation approval. For each admitted candidate
a later isolated experiment must prove:

1. pinned offline installation with explicit CPU/GPU extras and weight digests;
2. one normal success, one known defect, one relevant failure, and one corrupt
   or missing-artifact failure through the shared adapter;
3. image score, anomaly map, preprocessing, threshold, and provenance fields;
4. owner-code parity for dataset split and at least one metric fixture;
5. Torch-to-export score/map parity within a predeclared tolerance;
6. no implicit weight/data download during normal service startup;
7. target-hardware median/p95/p99 latency, RSS/VRAM, model bytes, and warm-up;
8. disable/fallback behavior that leaves the classical Gauge path usable.

## Maintenance and security boundary

Only trusted model artifacts may load. Anomalib's current documentation warns
that PyTorch checkpoint loading can execute code and recommends safer exported
formats for production. The pinned manifest also excludes vulnerable older
Torch releases and constrains an OpenCLIP version with a known ONNX export
problem. A later implementation must lock dependencies, hash weights, disable
remote-code execution and surprise downloads, and prefer ONNX/OpenVINO for the
delivery runtime. Open GitHub issues are triage evidence, not proof that a
candidate is unusable; each relevant issue must be rechecked at implementation
time.

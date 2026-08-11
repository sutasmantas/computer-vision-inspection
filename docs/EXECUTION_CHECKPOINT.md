# Gauge execution checkpoint

Updated: 2026-08-05

## Current restart state

- repository: `portfolio_demos/vision_inspection`
- assigned isolated worktree:
  `portfolio_demos/worktrees/gauge_technique_dossier`
- branch: `agent/gauge-technique-dossier`
- clean base: local `main` at
  `1578581d7c3dcd7ad043ea5f60f27ce6920c065e`
- systematic dossier commit: `88cae3e`
- checkpoint commit: this commit
- prior product/MRE checkpoint: retained in `docs/PROJECT_START.md`; verified MRE
  application/evidence commit `f37623e` was integrated into local `main`
- other repositories/worktrees: read-only; ContextSidecar is complete under
  another owner and was not inspected or changed

Never share this worktree or switch its branch.

## Completed slice

Gauge's pre-implementation systematic technique dossier is complete:

1. `TECHNIQUE_TAXONOMY.md`
2. `EVIDENCE_MATRIX.csv`
3. `GITHUB_IMPLEMENTATION_AUDIT.md`
4. `BENCHMARK_DESIGN.md`
5. `RESEARCH_DECISION.md`
6. `docs/EXPERTISE_NOTES.md`

The dossier decomposes the industrial inspection problem, records the dated
search protocol and two saturation expansions, covers public benchmarks and
their leakage/saturation/shift limitations, compares serious method families,
pins maintained GitHub implementations, chooses component-level reuse, defines
the later controlled queue, and maps every consequential decision to an
expertise-index disposition.

The GitHub-first implementation decision is to adopt Anomalib release
`lib/v2.6.0` at `3759687e76395c4d6d239552d3bf6d72e003da78` as the single future
surface for PatchCore, EfficientAD, WinCLIP, dataset modules, metrics, and
ONNX/OpenVINO deployment. Official model/benchmark repositories remain pinned
comparison oracles. No model, metric, export, quantization, or inference runtime
will be written from scratch. License was deliberately not researched or used
as a filter.

## Systematic gate

| Gate | Status |
| --- | --- |
| Problem decomposition | PASS |
| Search protocol | PASS |
| Survey coverage | PASS |
| Benchmark coverage | PASS |
| Existing-answer search | PASS |
| Technique-family saturation | PASS |
| Candidate comparison | PASS |
| Contrary evidence | PASS |
| Implementation evidence | PASS |
| Portfolio fit | PASS |
| Review status | PASS |

Evidence for every row is in the `Systematic gate result` table in
`RESEARCH_DECISION.md`. Dossier `PASS` admits only a later controlled queue; it
does not prove a new technique works.

## Baseline verification

Run from the assigned worktree on 2026-08-05:

```powershell
python -m ruff check gauge tests scripts
python -m unittest discover -s tests -v
python scripts\smoke.py
node --check web\app.js
```

Results:

- Ruff: `All checks passed!`
- unit/API tests: 14 passed in 1.999 seconds
- smoke: health ready; `defective-color_016` -> REJECT at `0.944794`, two
  regions, overlay SHA-256
  `c9dca4febc3289c4322fcd3b8ffd0dd13bba61b3c6e9ea84f902b3622f74e578`;
  scratch -> HOLD -> persisted review -> human PASS; injected model fault ->
  retriable 503
- JavaScript syntax: pass
- `EVIDENCE_MATRIX.csv`: 30 rows, all required ID/status/disposition fields
  populated
- `git diff --cached --check`: pass before dossier commit

No training/artifact rebuild was run. Existing artifacts were not modified.

## Retained profiles and experiment queue

- core control: current `classical-labelled-cpu` SVM
- G1 candidate: PatchCore `normal-only-memory-bank` through Anomalib
- G1 candidate: EfficientAD-S `low-latency-neural` through Anomalib
- G4 control: WinCLIP `zero-shot-commissioning` through Anomalib
- conditional: maintained supervised segmenter only with representative masks
  and a stable defect taxonomy
- deferred: 3D/multi-view until acquisition evidence shows a single RGB view
  cannot expose the acceptance defect

PaDiM, RD++, DRAEM/SimpleNet, flows, and AnomalyCLIP retain explicit fallback or
challenger dispositions; they are not silently discarded and are not immediate
duplicate integrations.

## Remaining limitations

- No G0–G6 experiment was run.
- No neural model, weights, dataset, framework, OpenVINO runtime, or supervised
  segmenter was downloaded, installed, trained, or inferred.
- Gauge's candidate regions remain classical heuristics without pixel-mask
  ground-truth evaluation.
- The 29.8% automatic coverage and zero observed automatic-action errors apply
  only to 14 actions on the fixed 47-image public-fixture split.
- Published candidate results are not locally comparable to the Gauge SVM and
  do not establish a winner.
- Client camera/lighting/pose transfer, line cycle time, defect taxonomy,
  false-action cost, review capacity, target hardware, sensor visibility,
  drift, export parity, latency, memory, and model size remain unmeasured.
- No depth, implementation, visual polish, merge, push, or new-project work was
  performed.

## Exact later Gauge action

When the portfolio returns to Gauge for depth, run **G0 only** from
`BENCHMARK_DESIGN.md`: freeze the manifest and reconcile source/artifact hashes,
the 288/47 split lineage, all 47 case outputs, lint, 14 tests, and API smoke.
Do not download or train a neural model until G0 is committed `PASS` and a later
checkpoint explicitly authorizes G1.

## Cross-portfolio handoff

The Gauge dossier slice is closed. Update the central expertise index and
restart controls in a separate portfolio checkpoint commit. The next research
order item is **SignalRoom systematic dossier**. Stop before starting it.

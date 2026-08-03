# Gauge project start record

Date: 2026-08-01

This record is the copied and completed form of
`portfolio_demos/NEW_PROJECT_FOUNDATION_AND_IDENTITY_TEMPLATE.md`. It is
committed before Gauge product code. Candidate selection is based on technical
fit only; licensing was deliberately not researched or used as a filter.

## 1. Restart boundary

- repository: `portfolio_demos/vision_inspection`
- baseline branch and commit: `main` at `a4f9a3b141ceb79352dc97bad94c1a2654037b90`
- implementation branch: `agent/vision-inspection-mre`
- assigned isolated worktree: `portfolio_demos/worktrees/vision_inspection_mre`
- owner/session: computer-vision inspection MRE stream
- repositories/worktrees that are read-only: every other portfolio repository;
  ContextSidecar and all of its assigned worktrees are explicitly out of scope
- exact next action: MRE gates are complete; integrate the verified candidate
  into local `main`, update the cross-portfolio checkpoint, and stop before
  decorative polish or extra model/provider work

Never share this active worktree or switch its branch.

## 2. Client outcome and non-duplication

- one client-purchased outcome this project proves: inspect a photographed
  industrial part, localize likely defects, and route uncertain cases for human
  disposition through an inference API
- existing portfolio evidence closest to it: Ledger Lens has a human review
  queue and SignalRoom has a scored decision threshold
- mechanism or deliverable that is genuinely new: real OpenCV image
  preprocessing and feature extraction, defect-region overlays, held-out visual
  error analysis, and image inference over a public industrial inspection task
- why this is better coverage than deepening an existing project: no existing
  repository proves computer-vision image handling, localization, or a
  camera-conditioned inspection contract

## 3. GitHub foundation comparison

These private working projects do not need a license-based selection. No
license research, comparison, or ranking was performed.

| Candidate | Repository | Activity/version checked | Central behavior reusable for this MRE | Adaptation cost/risk | Decision |
| --- | --- | --- | --- | --- | --- |
| Defect-Detection-OpenCV | `https://github.com/malganisridhargoud/Defect-Detection-OpenCV` | `main` pinned at `a4f9a3b141ceb79352dc97bad94c1a2654037b90`; pushed 2026-06-24 | OpenCV object focus and contrast normalization, threshold/morphology stages, fixed HOG + contour + color feature vector, SVM train/predict seams, and MVTec metal-nut train/test fixtures | The supplied supervised split is small and its documented held-out accuracy is only 76.6%; the MRE must expose that boundary, add a review band, and decouple the product UI from Streamlit | **Selected** |
| anomalib PatchCore | `https://github.com/open-edge-platform/anomalib` | current `main` checked 2026-08-01; v2.4.2 release checked | Mature MVTec data module, PatchCore patch memory bank, anomaly scoring and pixel localization, inference/export tooling | Stronger research stack, but CPU/GPU-specific Torch installation, model weights, and training make a credential-free clean reproduction too heavy for this bounded slice | Rejected for MRE; retained as a future measured adapter candidate |
| OpenCV glove surface detector | `https://github.com/avishkakavindu/defect-detection-opencv-python` | `master` pinned at `6434aefa7327b0bc91c046ecbd59d295623face5` | Threshold, erosion, Canny and contour localization over bundled surface images | Small and runnable, but hard-coded thresholds, interactive desktop windows, and no train/test or confidence contract create more adaptation risk than the selected base | Rejected |

Selected foundation:

- repository URL: `https://github.com/malganisridhargoud/Defect-Detection-OpenCV`
- pinned tag/commit: `a4f9a3b141ceb79352dc97bad94c1a2654037b90`
- exact code/package/contracts reused: `src/preprocess.py` image loading,
  foreground focus, CLAHE contrast normalization, resize, threshold, Sobel and
  morphology stages; `src/feature_extract.py` contour, grayscale, color and HOG
  features; the fixed `FEATURE_VECTOR_LENGTH`; the scikit-learn SVM bundle
  shape; and the repository's MVTec metal-nut fixtures
- upstream history/identity preservation: cloned from the upstream repository,
  retained it locally as `upstream`, preserved its shallow pinned commit as
  local `main`, and created the implementation in a separate linked worktree
  and branch; the user-owned public repository is a publication snapshot
- why this is faster/safer than starting blank: the adopted preprocessing and
  feature contracts already run on CPU, the train/test fixture layout already
  exists, and the input images exercise real metal-nut defect categories

The selected repository supplies central working behavior; it is not a scaffold
or styling source.

## 4. Distinct visual direction

The comparison uses real committed product screenshots where available and the
portfolio's committed rendered shell evidence for not-yet-screenshoted work.

| Existing project | Screenshot inspected | Spatial model | Navigation | Palette family | Typography character | Geometry/surface model | Dominant interaction | Candidate differences |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Atlas | `worktrees/atlas_main/docs/screenshots/atlas-library.png` and `atlas-answer.png` | editorial answer/library canvas | compact top navigation | warm neutral + violet/navy | editorial serif-led | quiet rounded cards and tables | ask, inspect sources, compare | Gauge has no page navigation or document canvas; it uses a circular optical stage, condensed technical type, physical station controls, and higher instrument density |
| Relay | `support_automation/docs/screenshots/relay-case-workspace.png` and workflow/run screenshots | dense queue + case + intelligence regions | dark left rail and route tabs | cool white + navy/teal state | operational sans | compact bordered work panels | select case, approve and execute actions | Gauge has no inbox, side rail, or three-column workspace; its dominant object is one image viewport and its actions physically disposition a part |
| Website Assistant | committed Website Assistant shell and MRE state reviewed | storefront content with floating chat | page header + chat launcher | warm storefront + cobalt/orange | approachable commercial sans | soft retail cards and floating bubble | ask from page context and hand off | Gauge is a full-screen machine station with no conversation surface, storefront, floating panel, or soft card stack |
| Printline | `generative_workflow/docs/screenshots/printline-workstation-1440.png` | square artboard + right recipe deck + bottom output strip | workstation header, no route shell | metallic gray/black + coral/violet/output color | sharp editorial/monospace | rectangular grid, artboard and instrument deck | configure and render an image | Gauge uses a circular inspection lens, top infeed rail and bottom disposition paddles; it does not use an artboard/deck split or output filmstrip |
| Ledger Lens | `document_extraction/docs/screenshots/document-review.png` | queue + source document + extracted fields | dark left rail and document routes | paper/warm gray + amber/navy | clerical/review sans | square paper and field panels | inspect, correct and approve a field | Gauge has no document/field split or text form; the reviewed evidence is a defect overlay inside the optical stage |
| SignalRoom | `retention_decisioning/docs/screenshots/signalroom-decision-room.png` | analytical comparison + chart + ranked table | compact top route bar | light analytical neutral + lime/navy | bold analytical sans | broad cards, chart and table | adjust policy threshold and rank accounts | Gauge avoids KPI cards, chart/table composition, and business navigation; threshold control modifies a live image mask and part disposition |
| Voice | `ui_design_previews/rendered/voice.png` and committed voice shell specification | immersive realtime session stage | session controls | dark graphite + cyan/speech amber | realtime technical | minimal dark panels and waveform | speak, interrupt and transfer | Gauge is high-key safety white/yellow, visually static until inspection, mechanically dense, and controlled by image modes/disposition rather than a transcript or audio state |

- comparison projects/screenshots reviewed: Atlas, Relay, Website Assistant,
  Printline, Ledger Lens, SignalRoom, and Voice as listed above
- product/audience metaphor: a factory optical inspection bay operated by a QA
  technician, not an analytics dashboard
- layout structure: one full-viewport station; black status lintel; horizontal
  infeed rail; large central circular optical lens with reticle and defect
  overlay; compact calibration ruler; and a full-width bottom disposition
  console with PASS, HOLD, and REJECT paddles
- palette: ceramic white and graphite hardware, safety yellow for active
  inspection, defect red for localized risk, and restrained steel gray; no
  gradient-led branding
- typography character: uppercase condensed industrial labels, tabular
  monospace readings, and plain sans-serif support copy
- primary interaction pattern: choose an infeed specimen, run inspection,
  switch ORIGINAL/HEAT/MASK optics, adjust the review threshold, then disposition
  the part or send uncertainty to the review pocket
- explicit patterns avoided because another project already uses them: no left
  navigation rail, top product tabs, chat bubble/transcript, central rectangular
  artboard plus side deck, document/field split, KPI-card row, chart/table
  dashboard, or inbox/case workspace
- 1440 px first-viewport evidence: required working-state screenshot; must show
  the entire optical stage, infeed rail, and disposition console without relying
  on product name or accent color for identity
- 1024 px responsive evidence: required working-state screenshot; infeed rail
  may scroll horizontally, but optical stage and all three dispositions remain
  reachable without document-level horizontal overflow
- 390 px responsive evidence: required working-state screenshot; circular lens
  stays dominant, optics controls wrap beneath it, and dispositions stack as a
  physical console rather than becoming generic cards
- closest visual neighbor and why this is not a reskin: Printline is the nearest
  because both are image tools, but Printline is a rectangular creation
  workstation with a parameter deck and output filmstrip; Gauge is a circular
  inspection station whose core action is evidence-based physical disposition

The identity gate remains open until the rendered working state passes all
three widths and a screenshot comparison.

## 5. Minimum referenceable evidence contract

| Gate | Observable acceptance evidence | Status |
| --- | --- | --- |
| Central similarity | `gauge/engine.py` exercises adopted `src/preprocess.py` and `src/feature_extract.py`; focused tests pass | PASS |
| Working vertical slice | smoke proof: color fixture -> score `0.944794` -> two candidate regions -> `REJECT`; uncertain scratch -> `HOLD` -> persisted review -> human PASS | PASS |
| No-key deterministic proof | repeated fixture test preserves score, inspection ID, and overlay digest `c9dca4fe...e578`; no provider credential exists | PASS |
| Invalid input and abuse behavior | unknown/path-like fixture, empty/invalid image, non-JSON body, bounded base64/JSON sizes, and invalid disposition have explicit refusals | PASS |
| Provider/tool failure and retry/refusal/handoff | missing/corrupt model and injected model fault return retriable 503; browser retry succeeds; HOLD queues review | PASS |
| Focused mechanism tests | 14 engine, localization, policy, API, error, review, and idempotency tests pass | PASS |
| Clean-checkout quickstart | detached `f37623e` checkout, fresh venv and pinned install: lint clean, 14 tests pass, smoke workflow passes, git state clean | PASS |
| Cover-letter claim ledger | `docs/CLAIM_LEDGER.md` maps every safe claim to code, artifact, test, or command | PASS |
| Honest unsupported-claim boundary | README, claim ledger, API state, and evaluation artifact reject client-camera, pixel-accuracy, throughput, deployment, and PatchCore claims | PASS |

Only all `PASS` closes the MRE. Decorative polish, heavyweight PatchCore, live
camera ingestion, extra datasets, and production deployment are outside this
slice.

## 6. Verification and handback

- static/type/lint command: `python -m ruff check gauge tests scripts` and
  `node --check web/app.js` — pass
- focused tests: `python -m unittest discover -s tests -v` — 14 pass
- integration/demo command: `python scripts/smoke.py` — health ready, REJECT
  with two regions and stable overlay digest, HOLD persisted/resolved, injected
  model fault returned retriable 503
- build/package command: `python -m gauge.training`; detached clean-checkout
  verification created a fresh venv and installed `requirements.txt`
- branch and verified application/evidence commit:
  `agent/vision-inspection-mre` at `f37623e0fb499880ede956eb18040c3f35060076`;
  this checkpoint update follows it
- clean state: assigned worktree clean at `f37623e`; detached clean checkout was
  also clean after lint, 14 tests, and smoke, then was removed
- known boundaries: public-fixture SVM is a portfolio baseline, not a calibrated
  production inspection model; camera transfer, line speed, false-reject cost,
  and client defect taxonomy remain unmeasured
- exact next portfolio action: merge this candidate to local `main`, update
  `RESUME_PORTFOLIO_HERE.md`, then stop. Reconcile the ContextSidecar handback
  before deciding whether the postponed voice receptionist is now the next
  reusable-contract project.

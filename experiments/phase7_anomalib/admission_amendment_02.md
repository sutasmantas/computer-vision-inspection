# Phase 7 admission amendment 02 — one shared normalisation reference

Date: 2026-08-07
Amends: `experiment_contract.yaml` SHA-256
`a8c548893c5b2a9630006cd3036ae25323307e3d5b45a55bf2195a5e502acd27`,
following `admission_amendment_01.md`. The frozen contract is not edited.

This is the second instrument correction in this phase. Both are recorded in
full, including the numbers they produced, because a harness that took three
attempts to become trustworthy is a fact about this experiment.

## 1. What broke

After amendment 01 replaced the saturating p-value with a robust z-score, the
candidate arm produced a new degenerate result: **coverage 1.0 with 22
auto-action errors** — every held-out image auto-`REJECT`ed, every normal one
wrong.

Two separate defects were behind it.

**Defect A — mixed units.** The final model's test scores were raw anomaly
distances (order 10–40), but the reference they were standardised against was a
list of *already normalised* out-of-fold values (order 0–1). The z-score was
therefore enormous for every image and the logistic pinned them all near 1.0.
A plain coding error, not a design choice.

**Defect B — mismatched references.** Fixing A exposed the real problem. The
thresholds and the decisions were being standardised against different *kinds*
of population:

| Side | Model | Reference | Reference is |
| --- | --- | --- | --- |
| out-of-fold thresholds | fold model | that fold's own training normals | **in-sample** |
| held-out decisions | final model | out-of-fold normals | **out-of-sample** |

The `scale_check` diagnostic, added specifically to keep this assumption
auditable, measured the gap: fold models scored held-out normals at a median of
**23.08**, while the final model scored its own training normals at **11.93** —
a ratio of **0.52**. The two arms of the transform were roughly a factor of two
apart, so the entire held-out set landed on the wrong side of the boundary.

Recorded intermediate results, kept rather than deleted:

| Attempt | Normalisation | Coverage | Errors | AUROC |
| --- | --- | --- | --- | --- |
| 1 (amendment 01) | empirical p-value | 1.0 | 25 (all PASS) | 0.9436 |
| 2 (defects A+B) | robust z, per-fold in-sample ref | 1.0 | 22 (all REJECT) | 0.9436 |
| 3 (this amendment) | robust z, one shared OOF ref | 0.5319 | 2 | 0.9436 |

AUROC is identical across all three, which is the tell: the model never
changed. Only the mapping from its scores to Gauge's policy did. A metric that
moved from "auto-pass everything" to "auto-reject everything" while the
underlying ranking stayed at 0.9436 was never measuring the model.

## 2. The correction

Out-of-fold scores and held-out scores are *already* structurally comparable —
both are scores of images the scoring model never fitted on. Nothing needs to
be reconciled between them; they only had to stop being normalised against
different references.

The harness now derives **one shared reference**: the raw out-of-fold scores of
the training normals. That single reference standardises both the out-of-fold
scores that set the thresholds and the held-out scores that produce decisions.

This keeps the contract's requirement intact — the reference is out-of-fold, and
no in-sample scores are used anywhere. The validator's `out-of-fold` check on
`score_normalisation.reference_for_final_model` still passes unchanged.

It also removed the per-fold reference scoring pass, cutting a candidate seed
from 285 s to 165 s.

## 3. The assumption, now measured instead of asserted

A shared reference is only valid if fold models and the final model place
out-of-sample normals on comparable raw scales. Measured on PaDiM seed 0:

| Quantity | Value |
| --- | --- |
| out-of-fold normal median | 23.08 |
| out-of-fold normal MAD | 2.64 |
| per-fold normal median, min | 22.06 |
| per-fold normal median, max | 24.62 |
| held-out normal median (final model) | 25.12 |
| held-out / out-of-fold median ratio | **1.088** |

Cross-fold drift spans about 2.6 units against a MAD of 2.64, and the final
model agrees with the out-of-fold reference to within 9 percent. The assumption
holds. `scale_check` is recorded for every arm and seed in the results file, so
if it stops holding on some future run that will be visible rather than silent.

## 4. Why this is not tuning toward an outcome

The same argument as amendment 01 applies, and it is the reason these fixes are
defensible rather than result-shopping:

- both defects produced **degenerate** policies — all-PASS or all-REJECT — which
  are recognisable as broken without knowing which arm they favour;
- AUROC, which no monotone mapping can change, stayed fixed at 0.9436
  throughout, so the model's measured quality was never in play;
- the corrected mapping has no free parameter that could be adjusted toward a
  preferred decision: decisions depend only on the ordering, and the ordering
  comes from the model.

The first defect flattered the candidate (coverage 1.0), the second destroyed it
(22 errors), and the corrected harness gives it neither — 0.5319 coverage with 2
auto-action errors, which is a **reject** under the predeclared rule.

## Deviation register

| Frozen statement | Actual | Reason |
| --- | --- | --- |
| per-fold reference for out-of-fold normalisation | one shared out-of-fold normal reference for both sides | per-fold in-sample references were on a different scale from the held-out reference by a factor of ~2 |
| `reference_for_final_model: out-of-fold` | unchanged, still out-of-fold | the correction preserves this requirement |

Unchanged: the locked held-out split, the oracle, the seeds, the zero-error
requirement, the resource ceilings, and every branch of the decision rule.

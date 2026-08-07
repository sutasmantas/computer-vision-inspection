# Phase 7 admission amendment 01 — score normalisation and run budget

Date: 2026-08-07
Amends: `experiment_contract.yaml` SHA-256
`a8c548893c5b2a9630006cd3036ae25323307e3d5b45a55bf2195a5e502acd27`
(the frozen file is not edited; this amendment is additive evidence).

## 1. The instrument was broken, and the run found it

The contract declared the candidate score mapping as an **empirical p-value**:
the fraction of reference normal scores strictly below each score. The first
PaDiM run exposed a fatal property of that choice.

Every score above the reference maximum maps to exactly `1.0`. On this fixture
essentially all validation defectives — and many validation normals — exceed
every training-normal score, so the out-of-fold distribution collapsed onto the
single value `1.0`. Gauge's `_select_policy` then produced:

```
pass_max = 1.0   reject_min = 1.0
```

and `_decision` auto-passed the entire held-out split.

Discarded run, recorded in full rather than deleted:

| Field | Value |
| --- | --- |
| arm | `padim_resnet18`, seed 0 |
| coverage | 1.0 |
| auto-action errors | **25** |
| decisions | PASS 47, HOLD 0, REJECT 0 |
| policy | `pass_max=1.0`, `reject_min=1.0` |
| raw-score AUROC | **0.9436** |

## 2. Why this is an instrument defect, not a candidate rejection

Reporting "candidate rejected — 25 auto-action errors" would have been the
convenient reading, and it would have been false. The evidence that the model
was fine and the mapping was broken is in the same run: **raw-score AUROC was
0.9436 against the baseline's 0.8891.** The ranking carried more signal than the
baseline; the transform threw that signal away by clipping.

A degenerate `pass_max == reject_min == 1.0` policy is also visible as broken
without knowing which arm produced it, so the defect was identifiable
independently of who it favoured.

## 3. The replacement, and why it cannot be tuned

`robust_normalise`: standardise against the fold's own normal population with a
median/MAD robust z-score, then squash through a tempered logistic into (0, 1).

- **Comparability** comes from the standardisation, so folds trained on
  different subsets land on one scale — the property the p-value was chosen for
  in the first place, retained.
- **Range** comes from the logistic, because Gauge's policy code clamps
  thresholds into [0, 1].
- **No saturation**: strictly increasing, and the tempering keeps realistic
  score magnitudes far from the asymptotes.

The important guarantee for honesty: **decisions depend only on the ordering
induced by the standardisation.** Applying any strictly increasing squash after
it yields identical decisions. There is therefore no free parameter in this
change that could be tuned toward a preferred result, which is what makes a
post-hoc instrument fix defensible here rather than p-hacking.

The out-of-fold reference rule from the original contract is unchanged: the
final model still normalises against out-of-fold normal scores, never in-sample
ones. The contract validator still enforces it.

## 4. Run budget

The original budget was 90 minutes total, 45 of it for runs. One PaDiM seed
measured at 267 s end to end (128 s of fitting across six model fits, the rest
scoring ~1200 images). Six candidate runs plus the forced re-run exceed that.

Amended: **runs may take up to 90 minutes**, total up to 150 minutes. Nothing
else is relaxed — the held-out split, the zero-error requirement, the seed
count, the resource ceilings, and the decision rule are untouched. If the
amended budget is exhausted the run stops and is recorded as budget-exhausted.

## 5. Environment constraint discovered during the build

`pip install "anomalib[cpu]==2.6.0"` fails on Windows inside the portfolio
checkout with `WinError 206: The filename or extension is too long`. The torch
wheel unpacks vendored third-party licence paths
(`torch-2.13.0.dist-info/licenses/third_party/kineto/libkineto/.../civetweb/examples/rest/cJSON`)
that exceed `MAX_PATH` when the environment sits under a deep worktree path.

Resolved by building the environment at a short path (`C:\p7v\venv`). This is
the same class of finding Phase 5 recorded for Atlas's parser stack, and it is
now confirmed to affect the torch stack too.

A related trap worth recording: the failing install was launched in a shell
where the reported exit status came from a trailing `echo`, so the step looked
successful. The failure was only visible in the captured output. Exit codes from
chained shell steps are not evidence that a step succeeded.

## Deviation register

| Frozen statement | Actual | Reason |
| --- | --- | --- |
| `score_normalisation.method` is the empirical p-value | robust z-score against the fold's normals, then tempered logistic | the p-value saturates at 1.0 and collapsed the policy to auto-pass everything |
| `budget.wall_time` 90 minutes total, 45 for runs | 150 total, 90 for runs | one forced re-run after the instrument defect; measured 267 s per candidate seed |
| environment built inside the checkout | built at `C:\p7v\venv` | Windows `MAX_PATH` failure unpacking the torch wheel |

Unchanged: the locked held-out split, the out-of-fold normalisation reference,
the oracle, the seed count, the zero-error requirement, the resource ceilings,
and every branch of the decision rule.

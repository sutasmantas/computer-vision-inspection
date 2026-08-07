# Phase 7 — does an Anomalib detector beat Gauge's shipped scorer?

**Answer: no, and the reason is more useful than a yes would have been.**

The candidate won on every aggregate metric and was still rejected, because on
one of three seeds it auto-`PASS`ed two genuinely defective parts. Gauge's
conservative policy exists to make that impossible.

| | Gauge SVM (shipped) | PaDiM resnet18 |
| --- | --- | --- |
| supervision | supervised, sees 68 labelled defects | unsupervised, normals only |
| auto-disposition coverage | 0.298 | 0.532 / 0.532 / 0.660 |
| auto-action errors | 0 | **2** / 0 / 0 |
| image AUROC | 0.889 | 0.944 / 0.942 / 0.998 |
| p95 CPU latency | 0.059 s | 0.180 s |

Coverage difference `+0.234`, 95% paired bootstrap `[+0.043, +0.426]`, which
excludes zero. It still loses.

## Why this is set up the way it is

**Both arms share one policy.** `_select_policy`, `_decision`, and `_evaluate`
are imported unchanged from `gauge.training`. The candidate cannot bring its own
operating rule, which is the easiest way for a comparison to become unfair
without anyone noticing.

**The baseline is re-run, not read.** `run_experiment.py` recomputes Gauge's
published result and aborts if it does not match exactly. Comparing against a
number you cannot reproduce on the machine in front of you is not a comparison.

**The metric has to be able to fail.** Before any candidate runs, a constant
scorer and a label permutation must both collapse it. If a scorer carrying no
information could reach the promotion gate, the gate means nothing.

**The contract is a gate, not a document.** `contract.py` refuses to run on a
contract with a missing oracle, a model opinion named as truth, held-out data in
tuning, divergent policies between arms, a blank promotion rule, or drifted
data. `tests/test_phase7_contract.py` proves it rejects each of those.

## Running it

```powershell
# The environment must live at a short path: the torch wheel exceeds Windows
# MAX_PATH when unpacked under a deep checkout.
python -m venv C:\p7v\venv
C:\p7v\venv\Scripts\python -m pip install -r requirements.txt
C:\p7v\venv\Scripts\python -m pip install "anomalib[cpu]==2.6.0" pyyaml

C:\p7v\venv\Scripts\python experiments\phase7_anomalib\run_experiment.py --seeds 0 1 2 --candidates padim_resnet18
C:\p7v\venv\Scripts\python experiments\phase7_anomalib\apply_decision_rule.py
```

`apply_decision_rule.py` re-reads the recorded measurements and re-applies the
rule without re-running a model, so the rule stays auditable against fixed
evidence.

## Files

| File | Role |
| --- | --- |
| `experiment_contract.yaml` | frozen before the first candidate run |
| `contract.py` | the gate that enforces it |
| `harness.py` | folds, normalisation, bootstrap, subgroups |
| `scorers.py` | baseline SVM and the constant control |
| `anomalib_scorers.py` | PaDiM and PatchCore |
| `run_experiment.py` | gates, runs, decides |
| `apply_decision_rule.py` | re-applies the rule to recorded results |
| `evidence/phase7_results.json` | the run |
| `admission_amendment_0*.md` | what went wrong and what changed |

## Honest limits

- **PatchCore was not run.** Coreset selection measured ~10 minutes per fit on
  CPU, projecting to 2.5–3 hours for three seeds against a 90-minute budget. It
  was stopped and recorded rather than shrunk to fit. Nothing here says anything
  about PatchCore.
- **The harness took three attempts to become trustworthy.** Two normalisation
  defects produced a degenerate all-`PASS` and then a degenerate all-`REJECT`
  result. AUROC sat at 0.9436 through both, which is how they were caught: the
  model never moved, so the harness was what was being measured. Both are
  written up in the amendments rather than quietly fixed.
- **n = 47.** The bootstrap interval is wide because the fixture is small. That
  is a fact about the fixture, not something to round away.
- **This is one metal-nut fixture split on one CPU.** It is not an MVTec
  benchmark result and says nothing about a client camera or line.

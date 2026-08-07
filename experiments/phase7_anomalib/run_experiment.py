"""Run the Phase 7 comparison and apply the predeclared decision rule.

Order is deliberate and enforced:

1. the contract validator must pass, or nothing runs;
2. the baseline is reproduced from source and must match the number Gauge
   already publishes, or the comparison is abandoned rather than reported
   against a baseline this machine cannot reproduce;
3. the evaluator mutations must collapse the metric, proving it is falsifiable;
4. only then are candidates fitted and the held-out split scored;
5. the decision rule is applied exactly as written, with no post-hoc edits.
"""

from __future__ import annotations

import argparse
import json
import platform
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for extra in (HERE, ROOT, ROOT / "src"):
    if str(extra) not in sys.path:
        sys.path.insert(0, str(extra))

from contract import load_contract, validate  # noqa: E402
from harness import (  # noqa: E402
    ArmResult,
    Split,
    load_split,
    paired_bootstrap_difference,
    run_arm,
    subgroup_recall,
)
from scorers import ConstantScorer, SvmScorer  # noqa: E402

RECORDED_BASELINE = {
    "auto_action_coverage": 0.297872,
    "auto_action_accuracy": 1.0,
    "auto_action_errors": 0,
    "decision_counts": {"PASS": 2, "HOLD": 33, "REJECT": 12},
}

SEEDS = (0, 1, 2)
LATENCY_P95_CEILING_SECONDS = 2.0
ENVIRONMENT_DISK_CEILING_MB = 6144


def arm_summary(result: ArmResult) -> dict[str, Any]:
    by_truth = result.evaluation["decision_by_truth"]
    return {
        "name": result.name,
        "seed": result.seed,
        "auto_action_coverage": result.coverage,
        "auto_action_accuracy": result.evaluation["auto_action_accuracy"],
        "auto_action_errors": result.errors,
        # Broken out because the contract treats them asymmetrically: a
        # defective part waved through is disqualifying on its own.
        "false_pass_count": int(by_truth["PASS"]["defective"]),
        "false_reject_count": int(by_truth["REJECT"]["good"]),
        "scale_check": result.scale_check,
        "review_rate": result.evaluation["review_rate"],
        "decision_counts": result.evaluation["decision_counts"],
        "decision_by_truth": result.evaluation["decision_by_truth"],
        "image_level_auroc": round(result.auroc, 6),
        "policy": result.policy,
        "latency_p50_seconds": round(result.latency(0.50), 4),
        "latency_p95_seconds": round(result.latency(0.95), 4),
        "fit_seconds": round(result.fit_seconds, 2),
        "per_defect_type": subgroup_recall(result.rows),
    }


def environment_disk_mb() -> float:
    """Size of the interpreter environment actually running this experiment.

    Measured from sys.prefix rather than a fixed path: on Windows the
    environment has to live at a short path, because the torch wheel contains
    vendored license paths that exceed MAX_PATH when unpacked under a deep
    checkout.
    """

    venv = Path(sys.prefix)
    if not venv.exists():
        return 0.0
    total = 0
    for path in venv.rglob("*"):
        if path.is_file():
            try:
                total += path.stat().st_size
            except OSError:
                continue
    return round(total / (1024 * 1024), 1)


def reproduce_baseline(train: Split, test: Split) -> ArmResult:
    result = run_arm("baseline_svm", SvmScorer, train, test, seed=0, normalise=False)
    observed = {
        "auto_action_coverage": round(result.coverage, 6),
        "auto_action_accuracy": result.evaluation["auto_action_accuracy"],
        "auto_action_errors": result.errors,
        "decision_counts": result.evaluation["decision_counts"],
    }
    if observed != RECORDED_BASELINE:
        raise SystemExit(
            "The baseline did not reproduce the published Gauge result on this "
            f"machine.\n  published: {RECORDED_BASELINE}\n  observed:  {observed}\n"
            "Refusing to compare against a baseline that cannot be reproduced."
        )
    return result


def run_mutations(train: Split, test: Split, baseline: ArmResult) -> dict[str, Any]:
    """The metric must be able to fail. Show that it does."""

    results: dict[str, Any] = {}

    # 1. Constant scorer: carries no information at all.
    constant = run_arm("constant", ConstantScorer, train, test, seed=0, normalise=False)
    results["constant_scorer"] = {
        "auto_action_coverage": constant.coverage,
        "auto_action_errors": constant.errors,
        "passes_promotion_gate": bool(
            constant.errors == 0 and constant.coverage > RECORDED_BASELINE["auto_action_coverage"]
        ),
    }

    # 2. Label permutation: same scores, scrambled truth.
    rng = np.random.default_rng(4242)
    permuted = test.labels[rng.permutation(len(test.labels))]
    from gauge.training import _evaluate  # local import keeps the harness single-source

    evaluation, _rows = _evaluate(
        permuted,
        baseline.test_scores,
        [str(path) for path in test.paths],
        baseline.policy,
    )
    results["label_permutation"] = {
        "auto_action_coverage": evaluation["auto_action_coverage"],
        "auto_action_accuracy": evaluation["auto_action_accuracy"],
        "auto_action_errors": evaluation["auto_action_errors"],
        "collapsed": bool(evaluation["auto_action_errors"] > 0),
    }
    return results


def decide(
    baseline_coverage: float,
    candidate: dict[str, Any],
    bootstrap: dict[str, float],
    disk_mb: float,
    all_seeds: list[dict[str, Any]],
) -> dict[str, Any]:
    """Apply the predeclared rule verbatim. No new criteria may appear here.

    The frozen contract's reject branch reads: "A false PASS on a defective part
    is disqualifying regardless of aggregate scores." That clause is not scoped
    to the median seed, so it is checked across every seed. An earlier version
    of this function only inspected the median seed, which was narrower than the
    contract it implements — corrected here to match the frozen text, not to
    change an outcome.
    """

    reasons: list[str] = []
    errors = candidate["auto_action_errors"]
    coverage = candidate["auto_action_coverage"]
    latency = candidate["latency_p95_seconds"]

    waved_through = [
        item for item in all_seeds if item.get("false_pass_count", 0) > 0
    ]
    if waved_through:
        detail = ", ".join(
            f"seed {item['seed']}: {item['false_pass_count']}" for item in waved_through
        )
        reasons.append(
            "a defective part was auto-PASSed, which the contract makes "
            f"disqualifying regardless of aggregate scores ({detail})"
        )
        return {"outcome": "reject", "reasons": reasons}

    if errors > 0:
        reasons.append(f"{errors} auto-action error(s); a false PASS or REJECT is disqualifying")
        return {"outcome": "reject", "reasons": reasons}
    if latency > LATENCY_P95_CEILING_SECONDS:
        reasons.append(f"p95 latency {latency}s exceeds the {LATENCY_P95_CEILING_SECONDS}s ceiling")
        return {"outcome": "reject", "reasons": reasons}
    if disk_mb > ENVIRONMENT_DISK_CEILING_MB:
        reasons.append(f"environment disk {disk_mb}MB exceeds the {ENVIRONMENT_DISK_CEILING_MB}MB ceiling")
        return {"outcome": "reject", "reasons": reasons}
    if coverage < baseline_coverage:
        reasons.append(f"coverage {coverage} is below the baseline {baseline_coverage}")
        return {"outcome": "reject", "reasons": reasons}
    if not bootstrap["excludes_zero"]:
        reasons.append(
            "the 95% bootstrap interval on the coverage difference "
            f"[{bootstrap['ci_low']:.4f}, {bootstrap['ci_high']:.4f}] includes zero"
        )
        return {"outcome": "inconclusive", "reasons": reasons}
    if coverage <= baseline_coverage:
        reasons.append("coverage does not exceed the baseline")
        return {"outcome": "inconclusive", "reasons": reasons}

    reasons.append(
        f"zero auto-action errors and no false PASS on any seed, coverage {coverage} > {baseline_coverage}, "
        f"interval [{bootstrap['ci_low']:.4f}, {bootstrap['ci_high']:.4f}] excludes zero, "
        f"p95 latency {latency}s within ceiling"
    )
    return {"outcome": "adopt", "reasons": reasons}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--contract", default=str(HERE / "experiment_contract.yaml"))
    parser.add_argument("--out", default=str(HERE / "evidence" / "phase7_results.json"))
    parser.add_argument("--seeds", type=int, nargs="*", default=list(SEEDS))
    parser.add_argument(
        "--candidates",
        nargs="*",
        default=None,
        help="Restrict to named candidates. Any omitted candidate is recorded as not run.",
    )
    args = parser.parse_args(argv)

    started = time.time()

    # 1. contract gate
    report = validate(path=Path(args.contract))
    contract = load_contract(Path(args.contract))
    print(f"contract ok ({len(report.checks_passed)} checks) sha256={report.contract_sha256}")

    train = load_split(ROOT / "data" / "train")
    test = load_split(ROOT / "data" / "test")
    print(f"train n={len(train)}  heldout n={len(test)}")

    # 2. baseline reproduction gate
    baseline = reproduce_baseline(train, test)
    print(f"baseline reproduced: coverage={baseline.coverage} errors={baseline.errors}")

    # 3. falsifiability gate
    mutations = run_mutations(train, test, baseline)
    if mutations["constant_scorer"]["passes_promotion_gate"]:
        raise SystemExit("A constant scorer reached the promotion gate; the metric is void.")
    if not mutations["label_permutation"]["collapsed"]:
        raise SystemExit("Permuted labels did not produce auto-action errors; the metric is void.")
    print("evaluator mutations collapsed the metric as required")

    # 4. candidates
    from anomalib_scorers import CANDIDATES  # imported late so gates run without torch

    selected = args.candidates or list(CANDIDATES)
    not_run = [name for name in CANDIDATES if name not in selected]

    arms: dict[str, list[dict[str, Any]]] = {}
    raw_results: dict[str, list[ArmResult]] = {}
    for name, factory in CANDIDATES.items():
        if name not in selected:
            continue
        arms[name] = []
        raw_results[name] = []
        for seed in args.seeds:
            print(f"running {name} seed={seed} ...", flush=True)
            result = run_arm(name, factory, train, test, seed=seed, normalise=True)
            arms[name].append(arm_summary(result))
            raw_results[name].append(result)
            print(
                f"  coverage={result.coverage:.4f} errors={result.errors} "
                f"auroc={result.auroc:.4f} p95={result.latency(0.95):.3f}s"
            )

    # 5. decision, on the median-coverage seed of each candidate
    disk_mb = environment_disk_mb()
    decisions: dict[str, Any] = {}
    for name, summaries in arms.items():
        ordered = sorted(range(len(summaries)), key=lambda i: summaries[i]["auto_action_coverage"])
        median_index = ordered[len(ordered) // 2]
        median = summaries[median_index]
        bootstrap = paired_bootstrap_difference(
            test.labels,
            baseline.test_scores,
            baseline.policy,
            raw_results[name][median_index].test_scores,
            raw_results[name][median_index].policy,
        )
        decisions[name] = {
            "median_seed": median["seed"],
            "bootstrap": bootstrap,
            "seed_coverages": [item["auto_action_coverage"] for item in summaries],
            "seed_errors": [item["auto_action_errors"] for item in summaries],
            "direction_consistent": len(
                {item["auto_action_coverage"] > baseline.coverage for item in summaries}
            )
            == 1,
            **decide(baseline.coverage, median, bootstrap, disk_mb, summaries),
        }
        if not decisions[name]["direction_consistent"] and decisions[name]["outcome"] == "adopt":
            decisions[name]["outcome"] = "inconclusive"
            decisions[name]["reasons"].append("seeds disagree on the direction of the difference")

    payload = {
        "experiment_id": contract["experiment_id"],
        "contract_sha256": report.contract_sha256,
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "environment_disk_mb": disk_mb,
        },
        "splits": {"train": len(train), "heldout": len(test)},
        "baseline": arm_summary(baseline),
        "baseline_reproduced_published_result": True,
        "mutations": mutations,
        "candidates": arms,
        "decisions": decisions,
        "candidates_not_run": not_run,
        "wall_time_seconds": round(time.time() - started, 1),
        "claim_boundary": contract["claim_boundary"],
    }

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, default=str) + "\n", encoding="utf-8")
    print(f"\nwrote {out}")
    for name, decision in decisions.items():
        print(f"  {name}: {decision['outcome'].upper()} — {decision['reasons'][0]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

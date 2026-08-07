"""Re-apply the decision rule to a saved results file.

Separating rule application from model execution matters here. The rule can be
corrected — as it was, to match the frozen contract's "a false PASS is
disqualifying regardless of aggregate scores" clause across all seeds rather
than only the median one — without re-running a single model. The measurements
are therefore fixed evidence, and the rule that reads them is auditable against
them.

Nothing in this module can change a measurement. It only reads the recorded
per-seed summaries and the recorded bootstrap, and applies `decide`.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from run_experiment import decide  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", nargs="?", default=str(HERE / "evidence" / "phase7_results.json"))
    args = parser.parse_args(argv)

    path = Path(args.results)
    payload = json.loads(path.read_text(encoding="utf-8"))
    baseline_coverage = payload["baseline"]["auto_action_coverage"]
    disk_mb = payload["environment"]["environment_disk_mb"]

    for name, summaries in payload["candidates"].items():
        previous = payload["decisions"][name]
        ordered = sorted(range(len(summaries)), key=lambda i: summaries[i]["auto_action_coverage"])
        median = summaries[ordered[len(ordered) // 2]]
        outcome = decide(baseline_coverage, median, previous["bootstrap"], disk_mb, summaries)
        payload["decisions"][name] = {
            **previous,
            **outcome,
            "median_seed": median["seed"],
            "seed_false_pass": [item["false_pass_count"] for item in summaries],
            "seed_false_reject": [item["false_reject_count"] for item in summaries],
            "rule_version": "contract-faithful: false PASS checked on every seed",
        }

    payload["decision_rule_note"] = (
        "Decisions were re-derived from the recorded measurements after the rule "
        "implementation was corrected to match the frozen contract clause 'a false "
        "PASS on a defective part is disqualifying regardless of aggregate scores', "
        "which is not scoped to the median seed. No measurement changed."
    )
    path.write_text(json.dumps(payload, indent=2, default=str) + "\n", encoding="utf-8")

    print(f"baseline coverage {baseline_coverage}")
    for name, decision in payload["decisions"].items():
        print(f"\n{name}: {decision['outcome'].upper()}")
        print(f"  seed coverages : {decision['seed_coverages']}")
        print(f"  seed errors    : {decision['seed_errors']}")
        print(f"  seed false PASS: {decision['seed_false_pass']}")
        boot = decision["bootstrap"]
        print(
            f"  bootstrap diff : {boot['observed']:+.4f} "
            f"[{boot['ci_low']:+.4f}, {boot['ci_high']:+.4f}] "
            f"excludes_zero={boot['excludes_zero']}"
        )
        for reason in decision["reasons"]:
            print(f"  reason         : {reason}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

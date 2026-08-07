"""Validation gate for the Phase 7 experiment contract.

The contract is not documentation. It is a precondition: the run refuses to
start unless the contract survives this validator, and the validator exists to
fail on the specific ways a comparison quietly becomes dishonest.

Named failure conditions, from the scientific-strength contract:

- the oracle is missing;
- a same-model opinion is named as truth;
- held-out data enters construction or tuning;
- candidate and baseline use different policies;
- the decision rule is blank.

Three further checks come from this experiment specifically: the data on disk
must still hash to what the contract froze, the final-model normalisation
reference must not be in-sample, and every promotion threshold must be a real
number rather than a placeholder.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

CONTRACT_PATH = Path(__file__).resolve().parent / "experiment_contract.yaml"
REPO_ROOT = Path(__file__).resolve().parents[2]

REQUIRED_TOP_LEVEL = (
    "experiment_id",
    "decision",
    "claim_class",
    "hypothesis",
    "baseline",
    "candidates",
    "data",
    "oracles",
    "metrics",
    "analysis",
    "repetitions",
    "budget",
    "decision_rule",
    "mutations",
    "reproduction",
)

VALID_CLAIM_CLASSES = frozenset(
    {
        "compatibility",
        "functional",
        "comparative",
        "routing",
        "robustness",
        "transfer",
        "operational",
    }
)

ALLOWED_ORACLES = frozenset(
    {
        "public_gold",
        "source_linked_gold",
        "execution",
        "real_history",
        "construction_known",
    }
)

#: An oracle that is itself a model opinion is not truth. Naming any of these as
#: an allowed oracle is a hard failure regardless of how it is described.
FORBIDDEN_ORACLE_TERMS = (
    "llm",
    "gpt",
    "model_judge",
    "self_judge",
    "same_model",
    "model_opinion",
    "ai_judge",
)

DECISION_RULE_KEYS = ("promote", "route", "reject", "inconclusive")

PLACEHOLDER = re.compile(r"^\s*(tbd|todo|n/?a|\?+|xxx+|<.*>)\s*$", re.IGNORECASE)


class ContractError(AssertionError):
    """Raised when the contract cannot be trusted to govern a run."""


@dataclass
class ValidationReport:
    contract_path: Path
    contract_sha256: str
    checks_passed: list[str] = field(default_factory=list)

    def record(self, name: str) -> None:
        self.checks_passed.append(name)


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ContractError(message)


def _text(value: Any) -> str:
    return value if isinstance(value, str) else ""


def _blank(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, str):
        return not value.strip() or bool(PLACEHOLDER.match(value))
    if isinstance(value, (list, dict)):
        return len(value) == 0
    return False


def load_contract(path: Path | None = None) -> dict[str, Any]:
    path = path or CONTRACT_PATH
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def data_manifest_hashes(root: Path) -> dict[str, str]:
    """Recompute the split hashes exactly as the contract froze them."""

    hashes: dict[str, str] = {}
    for split in ("train/good", "train/defective", "test/good", "test/defective"):
        directory = root / "data" / split
        digest = hashlib.sha256()
        for name in sorted(p.name for p in directory.iterdir() if p.suffix.lower() == ".png"):
            digest.update(name.encode())
            digest.update(hashlib.sha256((directory / name).read_bytes()).digest())
        hashes[split] = digest.hexdigest()
    return hashes


def validate(
    contract: dict[str, Any] | None = None,
    *,
    path: Path | None = None,
    repo_root: Path | None = None,
    check_data: bool = True,
) -> ValidationReport:
    path = path or CONTRACT_PATH
    repo_root = repo_root or REPO_ROOT
    contract = contract if contract is not None else load_contract(path)
    report = ValidationReport(
        contract_path=path,
        contract_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
    )

    _require(isinstance(contract, dict), "The contract must be a mapping.")

    missing = [key for key in REQUIRED_TOP_LEVEL if key not in contract]
    _require(not missing, f"The contract is missing required sections: {missing}")
    report.record("required_sections_present")

    _require(
        contract["claim_class"] in VALID_CLAIM_CLASSES,
        f"Unknown claim class {contract['claim_class']!r}.",
    )
    report.record("claim_class_recognised")

    # --- oracle ------------------------------------------------------
    oracles = contract["oracles"] or {}
    allowed = oracles.get("allowed") or []
    _require(bool(allowed), "The oracle is missing: oracles.allowed is empty.")
    unknown = [item for item in allowed if item not in ALLOWED_ORACLES]
    _require(not unknown, f"Unrecognised oracle types: {unknown}")
    _require(
        not _blank(oracles.get("mapping")),
        "The oracle mapping is missing: cases must be tied to a truth source.",
    )
    blob = " ".join(str(value).lower() for value in oracles.values())
    hit = [term for term in FORBIDDEN_ORACLE_TERMS if term in blob]
    _require(not hit, f"A model opinion is named as truth: {hit}")
    report.record("oracle_present_and_not_a_model_opinion")

    # --- split discipline --------------------------------------------
    data = contract["data"] or {}
    for key in ("construction_split", "tuning_split", "heldout_split", "content_hashes"):
        _require(not _blank(data.get(key)), f"data.{key} is missing.")

    heldout = _text(data.get("heldout_split")).lower()
    tuning = _text(data.get("tuning_split")).lower()
    construction = _text(data.get("construction_split")).lower()
    _require(
        "lock" in heldout,
        "The held-out split must be declared locked.",
    )
    # The tuning and construction splits must not name the held-out directory.
    for name, blob_text in (("tuning_split", tuning), ("construction_split", construction)):
        _require(
            "data/test" not in blob_text.replace("\\", "/"),
            f"Held-out data enters {name}: it references data/test.",
        )
    report.record("heldout_locked_and_absent_from_construction_and_tuning")

    # --- identical policy across arms --------------------------------
    aggregation = _text((contract["analysis"] or {}).get("aggregation")).lower()
    _require(
        "identical" in aggregation or "unchanged" in aggregation,
        "The analysis must state that both arms share the same policy and metric code.",
    )
    report.record("baseline_and_candidate_share_one_policy")

    # --- decision rule ------------------------------------------------
    rule = contract["decision_rule"] or {}
    for key in DECISION_RULE_KEYS:
        _require(key in rule, f"The decision rule is missing {key!r}.")
        _require(not _blank(rule.get(key)), f"The decision rule {key!r} is blank.")
    promote = _text(rule.get("promote"))
    _require(
        bool(re.search(r"\d", promote)),
        "The promotion rule states no numeric threshold, so it cannot be tested.",
    )
    report.record("decision_rule_complete_and_numeric")

    # --- normalisation hazard -----------------------------------------
    normalisation = contract.get("score_normalisation") or {}
    _require(
        not _blank(normalisation.get("reference_for_final_model")),
        "score_normalisation.reference_for_final_model is missing.",
    )
    final_reference = _text(normalisation["reference_for_final_model"]).lower()
    _require(
        "out-of-fold" in final_reference or "out of fold" in final_reference,
        "The final model must normalise against out-of-fold scores, not in-sample scores.",
    )
    report.record("normalisation_reference_is_out_of_fold")

    # --- budget and mutations ------------------------------------------
    budget = contract["budget"] or {}
    for key in ("wall_time", "compute", "external_cost"):
        _require(not _blank(budget.get(key)), f"budget.{key} is missing.")
    mutations = contract["mutations"] or {}
    _require(
        bool(mutations.get("evaluator")),
        "At least one evaluator mutation is required to show the metric is falsifiable.",
    )
    report.record("budget_and_evaluator_mutations_declared")

    # --- data still matches what was frozen ------------------------------
    if check_data:
        frozen = data["content_hashes"]
        actual = data_manifest_hashes(repo_root)
        drift = {
            split: {"frozen": frozen.get(split), "actual": value}
            for split, value in actual.items()
            if frozen.get(split) != value
        }
        _require(not drift, f"The data no longer matches the frozen manifest: {drift}")
        report.record("data_matches_frozen_manifest")

    return report


if __name__ == "__main__":
    result = validate()
    print(f"contract: {result.contract_path}")
    print(f"sha256:   {result.contract_sha256}")
    for check in result.checks_passed:
        print(f"  pass  {check}")

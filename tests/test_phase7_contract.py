"""The Phase 7 contract validator must actually reject dishonest contracts.

A validator that only ever passes is decoration. Each test here mutates the
frozen contract into one of the named failure modes and requires the gate to
refuse the run.
"""

from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENT = ROOT / "experiments" / "phase7_anomalib"
if str(EXPERIMENT) not in sys.path:
    sys.path.insert(0, str(EXPERIMENT))

from contract import ContractError, load_contract, validate  # noqa: E402


class ContractValidatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.frozen = load_contract()

    def mutated(self, **changes):
        contract = copy.deepcopy(self.frozen)
        for dotted, value in changes.items():
            keys = dotted.split("__")
            target = contract
            for key in keys[:-1]:
                target = target[key]
            if value is ...:
                target.pop(keys[-1], None)
            else:
                target[keys[-1]] = value
        return contract

    def assert_rejected(self, contract, fragment: str) -> None:
        with self.assertRaises(ContractError) as caught:
            validate(contract, check_data=False)
        self.assertIn(fragment.lower(), str(caught.exception).lower())

    # -- the frozen contract passes -------------------------------------

    def test_frozen_contract_is_valid_and_data_still_matches(self):
        report = validate()
        self.assertIn("data_matches_frozen_manifest", report.checks_passed)
        self.assertIn("oracle_present_and_not_a_model_opinion", report.checks_passed)
        self.assertEqual(len(report.contract_sha256), 64)

    # -- named failure conditions ---------------------------------------

    def test_missing_oracle_is_rejected(self):
        self.assert_rejected(self.mutated(oracles__allowed=[]), "oracle is missing")

    def test_missing_oracle_mapping_is_rejected(self):
        self.assert_rejected(self.mutated(oracles__mapping=""), "oracle mapping is missing")

    def test_model_opinion_as_truth_is_rejected(self):
        contract = copy.deepcopy(self.frozen)
        contract["oracles"]["mapping"] = "an LLM judges whether each part is defective"
        self.assert_rejected(contract, "model opinion is named as truth")

    def test_heldout_entering_tuning_is_rejected(self):
        self.assert_rejected(
            self.mutated(data__tuning_split="thresholds selected from data/test scores"),
            "held-out data enters tuning_split",
        )

    def test_heldout_entering_construction_is_rejected(self):
        self.assert_rejected(
            self.mutated(data__construction_split="data/train plus data/test images"),
            "held-out data enters construction_split",
        )

    def test_unlocked_heldout_is_rejected(self):
        self.assert_rejected(
            self.mutated(data__heldout_split="data/test, 47 images, used freely"),
            "must be declared locked",
        )

    def test_divergent_policy_between_arms_is_rejected(self):
        self.assert_rejected(
            self.mutated(
                analysis__aggregation="the candidate uses its own thresholding approach"
            ),
            "same policy and metric code",
        )

    def test_blank_decision_rule_is_rejected(self):
        self.assert_rejected(self.mutated(decision_rule__promote="TBD"), "is blank")

    def test_missing_decision_rule_branch_is_rejected(self):
        self.assert_rejected(
            self.mutated(decision_rule__inconclusive=...), "missing 'inconclusive'"
        )

    def test_promotion_rule_without_a_number_is_rejected(self):
        self.assert_rejected(
            self.mutated(decision_rule__promote="the candidate should generally do better"),
            "no numeric threshold",
        )

    # -- experiment-specific hazards --------------------------------------

    def test_in_sample_normalisation_reference_is_rejected(self):
        self.assert_rejected(
            self.mutated(
                score_normalisation__reference_for_final_model="in-sample training scores"
            ),
            "out-of-fold",
        )

    def test_contract_without_evaluator_mutation_is_rejected(self):
        self.assert_rejected(
            self.mutated(mutations__evaluator=[]), "evaluator mutation is required"
        )

    def test_unknown_claim_class_is_rejected(self):
        self.assert_rejected(self.mutated(claim_class="excellent"), "unknown claim class")

    def test_data_drift_is_detected(self):
        contract = copy.deepcopy(self.frozen)
        contract["data"]["content_hashes"]["test/good"] = "0" * 64
        with self.assertRaises(ContractError) as caught:
            validate(contract, check_data=True)
        self.assertIn("no longer matches the frozen manifest", str(caught.exception))


if __name__ == "__main__":
    unittest.main()

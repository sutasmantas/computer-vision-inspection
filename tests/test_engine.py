from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from gauge.engine import InspectionEngine, InvalidInspectionInput, ModelUnavailable
from gauge.reviews import ReviewStore


class InspectionEngineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.engine = InspectionEngine()

    def test_same_fixture_produces_same_score_and_overlay_digest(self) -> None:
        first = self.engine.inspect_fixture("defective-color_016")
        second = self.engine.inspect_fixture("defective-color_016")
        self.assertEqual(first["defect_probability"], second["defect_probability"])
        self.assertEqual(first["overlay_sha256"], second["overlay_sha256"])
        self.assertEqual(first["inspection_id"], second["inspection_id"])

    def test_conservative_policy_exposes_pass_hold_and_reject(self) -> None:
        self.assertEqual(self.engine.inspect_fixture("good-013")["decision"], "PASS")
        self.assertEqual(self.engine.inspect_fixture("defective-scratch_018")["decision"], "HOLD")
        self.assertEqual(self.engine.inspect_fixture("defective-color_016")["decision"], "REJECT")

    def test_rejected_color_fixture_has_localized_candidate(self) -> None:
        result = self.engine.inspect_fixture("defective-color_016")
        self.assertGreaterEqual(result["region_count"], 1)
        self.assertEqual(result["localization_mode"], "normal-calibrated residual")
        region = result["regions"][0]
        self.assertGreater(region["width"] * region["height"], 15)

    def test_unknown_fixture_is_rejected_without_path_access(self) -> None:
        with self.assertRaisesRegex(InvalidInspectionInput, "Unknown public fixture"):
            self.engine.inspect_fixture("../../secrets")

    def test_empty_upload_is_invalid(self) -> None:
        with self.assertRaisesRegex(InvalidInspectionInput, "empty"):
            self.engine.inspect_bytes(b"")

    def test_missing_model_is_retriable_unavailable_state(self) -> None:
        missing = InspectionEngine(Path("does-not-exist.joblib"))
        with self.assertRaisesRegex(ModelUnavailable, "Run `python -m gauge.training`"):
            missing.load()


class ReviewStoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.store = ReviewStore(Path(self.temporary.name) / "reviews.json")
        self.result = InspectionEngine().inspect_fixture("defective-scratch_018")

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def test_hold_is_enqueued_once_and_resolution_is_idempotent(self) -> None:
        first = self.store.enqueue(self.result)
        second = self.store.enqueue(self.result)
        self.assertEqual(first, second)
        self.assertEqual(len(self.store.list_items()), 1)

        resolved = self.store.resolve(
            self.result["inspection_id"],
            "REJECT",
            "Scratch confirmed",
            "review-key-1",
        )
        replay = self.store.resolve(
            self.result["inspection_id"],
            "REJECT",
            "Ignored replay text",
            "review-key-1",
        )
        self.assertEqual(resolved, replay)
        self.assertEqual(resolved["status"], "resolved")

    def test_invalid_disposition_is_rejected(self) -> None:
        self.store.enqueue(self.result)
        with self.assertRaisesRegex(InvalidInspectionInput, "PASS or REJECT"):
            self.store.resolve(self.result["inspection_id"], "HOLD", "", "bad-choice")

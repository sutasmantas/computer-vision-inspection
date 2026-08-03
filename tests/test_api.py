from __future__ import annotations

import json
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from gauge.api import ApiApplication, create_server
from gauge.reviews import ReviewStore


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.temporary = tempfile.TemporaryDirectory()
        app = ApiApplication(reviews=ReviewStore(Path(cls.temporary.name) / "reviews.json"))
        cls.server = create_server("127.0.0.1", 0, app=app)
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=3)
        cls.temporary.cleanup()

    def get_json(self, path: str) -> tuple[int, dict]:
        with urlopen(self.base + path, timeout=10) as response:
            return response.status, json.load(response)

    def post_json(self, path: str, payload: dict) -> tuple[int, dict]:
        request = Request(
            self.base + path,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(request, timeout=15) as response:
            return response.status, json.load(response)

    def error_json(self, request: Request) -> tuple[int, dict]:
        with self.assertRaises(HTTPError) as raised:
            urlopen(request, timeout=15)
        return raised.exception.code, json.load(raised.exception)

    def test_state_exposes_evaluation_policy_and_public_fixtures(self) -> None:
        status, payload = self.get_json("/api/state")
        self.assertEqual(status, 200)
        self.assertEqual(payload["product"], "Gauge")
        self.assertEqual(payload["evaluation"]["samples"], 47)
        self.assertGreater(len(payload["fixtures"]), 3)
        self.assertLess(payload["policy"]["pass_max"], payload["policy"]["reject_min"])

    def test_inspection_routes_uncertainty_to_review(self) -> None:
        status, payload = self.post_json(
            "/api/inspect",
            {"fixture_id": "defective-scratch_018"},
        )
        self.assertEqual(status, 200)
        self.assertEqual(payload["decision"], "HOLD")
        self.assertEqual(payload["review_item"]["status"], "pending")
        _, reviews = self.get_json("/api/reviews")
        self.assertTrue(any(item["inspection_id"] == payload["inspection_id"] for item in reviews["items"]))

    def test_injected_model_fault_is_503_and_retriable(self) -> None:
        request = Request(
            self.base + "/api/inspect",
            data=json.dumps({"fixture_id": "good-013", "simulate_failure": True}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        status, payload = self.error_json(request)
        self.assertEqual(status, 503)
        self.assertEqual(payload["error"]["code"], "MODEL_UNAVAILABLE")
        self.assertTrue(payload["error"]["retriable"])

    def test_invalid_fixture_returns_bounded_400(self) -> None:
        request = Request(
            self.base + "/api/inspect",
            data=json.dumps({"fixture_id": "../unknown"}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        status, payload = self.error_json(request)
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["code"], "INVALID_INPUT")

    def test_non_json_request_is_refused(self) -> None:
        request = Request(
            self.base + "/api/inspect",
            data=b"fixture_id=good-013",
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            method="POST",
        )
        status, payload = self.error_json(request)
        self.assertEqual(status, 415)
        self.assertEqual(payload["error"]["code"], "JSON_REQUIRED")

    def test_review_resolution_replays_by_idempotency_key(self) -> None:
        _, inspection = self.post_json("/api/inspect", {"fixture_id": "good-016"})
        body = {
            "inspection_id": inspection["inspection_id"],
            "disposition": "PASS",
            "note": "Operator checked",
            "idempotency_key": "api-review-key",
        }
        _, first = self.post_json("/api/reviews", body)
        _, second = self.post_json("/api/reviews", body)
        self.assertEqual(first, second)
        self.assertEqual(first["item"]["disposition"], "PASS")

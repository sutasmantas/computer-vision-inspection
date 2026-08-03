"""Run the referenceable Gauge API workflow without an external server."""

from __future__ import annotations

import json
import sys
import tempfile
import threading
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from gauge.api import ApiApplication, create_server  # noqa: E402
from gauge.reviews import ReviewStore  # noqa: E402


def request_json(base: str, path: str, payload: dict | None = None) -> tuple[int, dict]:
    request = Request(base + path)
    if payload is not None:
        request.method = "POST"
        request.add_header("Content-Type", "application/json")
        request.data = json.dumps(payload).encode("utf-8")
    try:
        with urlopen(request, timeout=20) as response:
            return response.status, json.load(response)
    except HTTPError as exc:
        return exc.code, json.load(exc)


def main() -> None:
    with tempfile.TemporaryDirectory() as temporary:
        app = ApiApplication(reviews=ReviewStore(Path(temporary) / "reviews.json"))
        server = create_server("127.0.0.1", 0, app=app)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f"http://127.0.0.1:{server.server_port}"
        try:
            health_status, health = request_json(base, "/api/health")
            reject_status, rejected = request_json(
                base,
                "/api/inspect",
                {"fixture_id": "defective-color_016"},
            )
            hold_status, held = request_json(
                base,
                "/api/inspect",
                {"fixture_id": "defective-scratch_018"},
            )
            review_status, review = request_json(
                base,
                "/api/reviews",
                {
                    "inspection_id": held["inspection_id"],
                    "disposition": "PASS",
                    "note": "Smoke-test human review",
                    "idempotency_key": "smoke-review-pass",
                },
            )
            fault_status, fault = request_json(
                base,
                "/api/inspect",
                {"fixture_id": "good-013", "simulate_failure": True},
            )
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=3)

    assert health_status == 200 and health["status"] == "ready"
    assert reject_status == 200 and rejected["decision"] == "REJECT"
    assert rejected["region_count"] >= 1 and len(rejected["overlay_sha256"]) == 64
    assert hold_status == 200 and held["decision"] == "HOLD"
    assert held["review_item"]["status"] == "pending"
    assert review_status == 200 and review["item"]["disposition"] == "PASS"
    assert fault_status == 503 and fault["error"]["retriable"] is True
    print(
        json.dumps(
            {
                "health": health,
                "reject": {
                    "decision": rejected["decision"],
                    "probability": rejected["defect_probability"],
                    "regions": rejected["region_count"],
                    "overlay_sha256": rejected["overlay_sha256"],
                },
                "hold": {
                    "decision": held["decision"],
                    "review_status": held["review_item"]["status"],
                    "human_disposition": review["item"]["disposition"],
                },
                "fault": fault,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()

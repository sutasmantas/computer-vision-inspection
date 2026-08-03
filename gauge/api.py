"""Dependency-light HTTP API and static server for the Gauge MRE."""

from __future__ import annotations

import argparse
import base64
import binascii
import json
import mimetypes
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

from gauge.engine import InspectionEngine, InvalidInspectionInput, ModelUnavailable
from gauge.reviews import ReviewStore
from gauge.training import EVALUATION_PATH, MODEL_PATH

ROOT = Path(__file__).resolve().parents[1]
WEB_ROOT = ROOT / "web"
RUNTIME_ROOT = ROOT / "runtime"
MAX_JSON_BODY = 6 * 1024 * 1024
MAX_IMAGE_BYTES = 4 * 1024 * 1024


class ApiApplication:
    def __init__(
        self,
        engine: InspectionEngine | None = None,
        reviews: ReviewStore | None = None,
    ):
        self.engine = engine or InspectionEngine(MODEL_PATH)
        self.reviews = reviews or ReviewStore(RUNTIME_ROOT / "reviews.json")

    def evaluation(self) -> dict[str, Any]:
        if not EVALUATION_PATH.exists():
            raise ModelUnavailable("Evaluation artifact is missing; rebuild the inspection artifacts")
        try:
            return json.loads(EVALUATION_PATH.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ModelUnavailable("Evaluation artifact is unreadable; rebuild and retry") from exc

    def state(self) -> dict[str, Any]:
        evaluation = self.evaluation()
        preferred = [
            "good-013",
            "good-016",
            "defective-bent_018",
            "defective-color_016",
            "defective-scratch_018",
            "defective-scratch_019",
        ]
        fixtures = [
            self.engine.fixtures[key].public_dict()
            for key in preferred
            if key in self.engine.fixtures
        ]
        pending = [item for item in self.reviews.list_items() if item["status"] == "pending"]
        return {
            "product": "Gauge",
            "station": "QA-04 / metal nut",
            "engine": "local OpenCV + HOG/shape/color SVM",
            "model_version": evaluation["model_version"],
            "fixtures": fixtures,
            "policy": evaluation["policy"],
            "evaluation": evaluation,
            "pending_reviews": len(pending),
            "review_items": pending[:8],
            "boundaries": [
                "Public MVTec-derived fixtures do not prove transfer to a client camera.",
                "HOLD is required whenever the training-derived policy cannot safely auto-disposition.",
            ],
        }

    def inspect(self, payload: dict[str, Any]) -> dict[str, Any]:
        if payload.get("simulate_failure") is True:
            raise ModelUnavailable("Injected model-load fault; clear the fault and retry the same inspection")
        fixture_id = payload.get("fixture_id")
        encoded_image = payload.get("image_base64")
        if bool(fixture_id) == bool(encoded_image):
            raise InvalidInspectionInput("Provide exactly one of fixture_id or image_base64")
        if fixture_id:
            if not isinstance(fixture_id, str) or len(fixture_id) > 100:
                raise InvalidInspectionInput("fixture_id must be a bounded string")
            result = self.engine.inspect_fixture(fixture_id)
        else:
            if not isinstance(encoded_image, str):
                raise InvalidInspectionInput("image_base64 must be a string")
            try:
                image_bytes = base64.b64decode(encoded_image, validate=True)
            except (binascii.Error, ValueError) as exc:
                raise InvalidInspectionInput("image_base64 is malformed") from exc
            if len(image_bytes) > MAX_IMAGE_BYTES:
                raise InvalidInspectionInput("Decoded image exceeds the 4 MiB inference limit")
            result = self.engine.inspect_bytes(image_bytes)
        queued = self.reviews.enqueue(result)
        result["review_item"] = queued
        return result

    def resolve_review(self, payload: dict[str, Any]) -> dict[str, Any]:
        required = ("inspection_id", "disposition", "idempotency_key")
        if any(not isinstance(payload.get(key), str) for key in required):
            raise InvalidInspectionInput(
                "inspection_id, disposition, and idempotency_key are required strings"
            )
        note = payload.get("note", "")
        if not isinstance(note, str):
            raise InvalidInspectionInput("note must be a string")
        return self.reviews.resolve(
            payload["inspection_id"],
            payload["disposition"],
            note,
            payload["idempotency_key"],
        )


class GaugeHandler(BaseHTTPRequestHandler):
    server_version = "Gauge/0.1"

    @property
    def app(self) -> ApiApplication:
        return self.server.app  # type: ignore[attr-defined]

    def log_message(self, format: str, *args: Any) -> None:
        return

    def _json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _error(self, status: int, code: str, message: str, retriable: bool = False) -> None:
        self._json(status, {"error": {"code": code, "message": message, "retriable": retriable}})

    def _read_json(self) -> dict[str, Any] | None:
        content_type = self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._error(HTTPStatus.BAD_REQUEST, "INVALID_LENGTH", "Content-Length must be numeric")
            return None
        if content_type != "application/json":
            if 0 < length <= MAX_JSON_BODY:
                self.rfile.read(length)
            self._error(
                HTTPStatus.UNSUPPORTED_MEDIA_TYPE,
                "JSON_REQUIRED",
                "Content-Type must be application/json",
            )
            return None
        if length <= 0:
            self._error(HTTPStatus.BAD_REQUEST, "EMPTY_BODY", "A JSON body is required")
            return None
        if length > MAX_JSON_BODY:
            self._error(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, "BODY_TOO_LARGE", "JSON body exceeds 6 MiB")
            return None
        try:
            payload = json.loads(self.rfile.read(length))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._error(HTTPStatus.BAD_REQUEST, "INVALID_JSON", "Request body is not valid JSON")
            return None
        if not isinstance(payload, dict):
            self._error(HTTPStatus.BAD_REQUEST, "OBJECT_REQUIRED", "JSON body must be an object")
            return None
        return payload

    def do_GET(self) -> None:  # noqa: N802
        path = unquote(urlparse(self.path).path)
        try:
            if path == "/api/health":
                self.app.engine.load()
                self._json(HTTPStatus.OK, {"status": "ready", "model": "ready"})
                return
            if path == "/api/state":
                self._json(HTTPStatus.OK, self.app.state())
                return
            if path == "/api/evaluation":
                self._json(HTTPStatus.OK, self.app.evaluation())
                return
            if path == "/api/reviews":
                self._json(HTTPStatus.OK, {"items": self.app.reviews.list_items()})
                return
            if path.startswith("/fixtures/") and path.endswith("/raw.png"):
                parts = path.strip("/").split("/")
                if len(parts) != 3:
                    raise InvalidInspectionInput("Invalid fixture image route")
                fixture_path = self.app.engine.fixture_path(parts[1])
                self._file(fixture_path, "image/png")
                return
            if path == "/":
                self._file(WEB_ROOT / "index.html", "text/html; charset=utf-8")
                return
            if path.startswith("/assets/"):
                relative = Path(path.removeprefix("/assets/"))
                target = (WEB_ROOT / relative).resolve()
                if WEB_ROOT.resolve() not in target.parents:
                    raise InvalidInspectionInput("Invalid asset path")
                self._file(target)
                return
            self._error(HTTPStatus.NOT_FOUND, "NOT_FOUND", "Route not found")
        except InvalidInspectionInput as exc:
            self._error(HTTPStatus.BAD_REQUEST, "INVALID_INPUT", str(exc))
        except ModelUnavailable as exc:
            self._error(HTTPStatus.SERVICE_UNAVAILABLE, "MODEL_UNAVAILABLE", str(exc), retriable=True)

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        payload = self._read_json()
        if payload is None:
            return
        try:
            if path == "/api/inspect":
                self._json(HTTPStatus.OK, self.app.inspect(payload))
                return
            if path == "/api/reviews":
                self._json(HTTPStatus.OK, {"item": self.app.resolve_review(payload)})
                return
            self._error(HTTPStatus.NOT_FOUND, "NOT_FOUND", "Route not found")
        except InvalidInspectionInput as exc:
            self._error(HTTPStatus.BAD_REQUEST, "INVALID_INPUT", str(exc))
        except ModelUnavailable as exc:
            self._error(HTTPStatus.SERVICE_UNAVAILABLE, "MODEL_UNAVAILABLE", str(exc), retriable=True)
        except RuntimeError as exc:
            self._error(HTTPStatus.SERVICE_UNAVAILABLE, "REVIEW_STORE_UNAVAILABLE", str(exc), retriable=False)

    def _file(self, path: Path, content_type: str | None = None) -> None:
        if not path.is_file():
            self._error(HTTPStatus.NOT_FOUND, "NOT_FOUND", "File not found")
            return
        body = path.read_bytes()
        self.send_response(HTTPStatus.OK)
        resolved_type = content_type or mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        self.send_header("Content-Type", resolved_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)


def create_server(
    host: str = "127.0.0.1",
    port: int = 8765,
    app: ApiApplication | None = None,
) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer((host, port), GaugeHandler)
    server.app = app or ApiApplication()  # type: ignore[attr-defined]
    return server


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Gauge inspection station")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    server = create_server(args.host, args.port)
    print(f"Gauge inspection station: http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()

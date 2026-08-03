"""Small durable review pocket with idempotent disposition writes."""

from __future__ import annotations

import json
import threading
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from gauge.engine import InvalidInspectionInput


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class ReviewStore:
    def __init__(self, path: Path):
        self.path = Path(path)
        self._lock = threading.RLock()

    def _read(self) -> dict[str, Any]:
        if not self.path.exists():
            return {"items": {}, "idempotency": {}}
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise RuntimeError("Review store is unreadable; preserve it and repair before retrying") from exc
        if not isinstance(data, dict) or not isinstance(data.get("items"), dict):
            raise RuntimeError("Review store has an invalid contract")
        data.setdefault("idempotency", {})
        return data

    def _write(self, data: dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(".tmp")
        temporary.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        temporary.replace(self.path)

    def enqueue(self, inspection: dict[str, Any]) -> dict[str, Any] | None:
        if not inspection.get("review_required"):
            return None
        inspection_id = str(inspection["inspection_id"])
        with self._lock:
            data = self._read()
            item = data["items"].get(inspection_id)
            if item is None:
                item = {
                    "inspection_id": inspection_id,
                    "source_id": inspection["source_id"],
                    "defect_probability": inspection["defect_probability"],
                    "overlay_sha256": inspection["overlay_sha256"],
                    "status": "pending",
                    "created_at": _now(),
                    "resolved_at": None,
                    "disposition": None,
                    "note": "",
                }
                data["items"][inspection_id] = item
                self._write(data)
            return deepcopy(item)

    def list_items(self) -> list[dict[str, Any]]:
        with self._lock:
            items = list(self._read()["items"].values())
            return sorted(
                (deepcopy(item) for item in items),
                key=lambda item: item["created_at"],
                reverse=True,
            )

    def resolve(
        self,
        inspection_id: str,
        disposition: str,
        note: str,
        idempotency_key: str,
    ) -> dict[str, Any]:
        if disposition not in {"PASS", "REJECT"}:
            raise InvalidInspectionInput("Review disposition must be PASS or REJECT")
        if not idempotency_key or len(idempotency_key) > 120:
            raise InvalidInspectionInput("A bounded idempotency_key is required")
        if len(note) > 500:
            raise InvalidInspectionInput("Review note must be 500 characters or fewer")

        with self._lock:
            data = self._read()
            prior_id = data["idempotency"].get(idempotency_key)
            if prior_id is not None:
                if prior_id != inspection_id:
                    raise InvalidInspectionInput("Idempotency key was already used for another inspection")
                return deepcopy(data["items"][inspection_id])
            item = data["items"].get(inspection_id)
            if item is None:
                raise InvalidInspectionInput("Inspection is not present in the review pocket")
            if item["status"] == "resolved":
                raise InvalidInspectionInput(
                    "Inspection was already resolved; reuse the original idempotency key"
                )
            item.update(
                {
                    "status": "resolved",
                    "resolved_at": _now(),
                    "disposition": disposition,
                    "note": note.strip(),
                }
            )
            data["idempotency"][idempotency_key] = inspection_id
            self._write(data)
            return deepcopy(item)

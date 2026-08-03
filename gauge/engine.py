"""Inspection, localization, and fixture registry for Gauge."""

# ruff: noqa: E402, I001

from __future__ import annotations

import base64
import hashlib
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import cv2
import joblib
import numpy as np

from gauge.training import MODEL_PATH, MODEL_VERSION
from gauge.vision import candidate_score_map

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from feature_extract import extract_all_features  # noqa: E402
from preprocess import (  # noqa: E402
    focus_on_object,
    full_pipeline,
    load_image,
    normalize_contrast,
    resize,
    to_grayscale,
)

class InvalidInspectionInput(ValueError):
    """The requested image or fixture is invalid."""


class ModelUnavailable(RuntimeError):
    """The local inspection artifact cannot currently be used."""


@dataclass(frozen=True)
class Fixture:
    fixture_id: str
    path: Path
    truth: str
    defect_type: str

    def public_dict(self) -> dict[str, str]:
        return {
            "id": self.fixture_id,
            "truth": self.truth,
            "defect_type": self.defect_type,
            "image_url": f"/fixtures/{self.fixture_id}/raw.png",
        }


def fixture_registry() -> dict[str, Fixture]:
    fixtures: dict[str, Fixture] = {}
    for truth in ("good", "defective"):
        folder = ROOT / "data" / "test" / truth
        for path in sorted(folder.glob("*.png")):
            defect_type = "good" if truth == "good" else path.stem.rsplit("_", 1)[0]
            fixture_id = f"{truth}-{path.stem}"
            fixtures[fixture_id] = Fixture(fixture_id, path, truth, defect_type)
    return fixtures


def _encode_png(image: np.ndarray) -> tuple[bytes, str]:
    ok, encoded = cv2.imencode(".png", image)
    if not ok:
        raise ModelUnavailable("OpenCV could not encode the inspection output")
    payload = encoded.tobytes()
    return payload, "data:image/png;base64," + base64.b64encode(payload).decode("ascii")


class InspectionEngine:
    def __init__(self, model_path: Path = MODEL_PATH):
        self.model_path = Path(model_path)
        self.fixtures = fixture_registry()
        self._bundle: dict[str, Any] | None = None

    def load(self, force: bool = False) -> dict[str, Any]:
        if self._bundle is not None and not force:
            return self._bundle
        if not self.model_path.exists():
            raise ModelUnavailable(
                "Inspection model is unavailable. Run `python -m gauge.training` and retry."
            )
        try:
            bundle = joblib.load(self.model_path)
        except Exception as exc:
            raise ModelUnavailable("Inspection model is corrupt or incompatible; rebuild and retry.") from exc
        required = {"version", "model", "policy", "reference_gray", "localization_threshold"}
        if not isinstance(bundle, dict) or not required.issubset(bundle):
            raise ModelUnavailable("Inspection model is missing required contracts; rebuild and retry.")
        if bundle["version"] != MODEL_VERSION:
            raise ModelUnavailable("Inspection model version is stale; rebuild and retry.")
        self._bundle = bundle
        return bundle

    def fixture_path(self, fixture_id: str) -> Path:
        fixture = self.fixtures.get(fixture_id)
        if fixture is None:
            raise InvalidInspectionInput(f"Unknown public fixture: {fixture_id}")
        return fixture.path

    def inspect_fixture(self, fixture_id: str) -> dict[str, Any]:
        fixture = self.fixtures.get(fixture_id)
        if fixture is None:
            raise InvalidInspectionInput(f"Unknown public fixture: {fixture_id}")
        result = self.inspect_path(fixture.path, source_id=fixture_id)
        result["fixture"] = fixture.public_dict()
        return result

    def inspect_bytes(self, payload: bytes, source_id: str = "upload") -> dict[str, Any]:
        if not payload:
            raise InvalidInspectionInput("Image payload is empty")
        array = np.frombuffer(payload, dtype=np.uint8)
        image = cv2.imdecode(array, cv2.IMREAD_COLOR)
        if image is None:
            raise InvalidInspectionInput("Image payload is not a decodable PNG or JPEG")
        return self._inspect(image, source_id)

    def inspect_path(self, path: Path, source_id: str) -> dict[str, Any]:
        try:
            image = load_image(str(path))
        except (FileNotFoundError, TypeError) as exc:
            raise InvalidInspectionInput(str(exc)) from exc
        return self._inspect(image, source_id)

    def _inspect(self, image: np.ndarray, source_id: str) -> dict[str, Any]:
        bundle = self.load()
        focused = focus_on_object(image)
        resized = resize(focused)
        gray = normalize_contrast(to_grayscale(resized))
        cleaned, stages = full_pipeline(focused, return_stages=True)
        features = extract_all_features(cleaned, gray, resized)
        probability = float(bundle["model"].predict_proba([features])[0][1])
        policy = bundle["policy"]
        if probability <= policy["pass_max"]:
            decision = "PASS"
        elif probability >= policy["reject_min"]:
            decision = "REJECT"
        else:
            decision = "HOLD"

        score_map, foreground = candidate_score_map(resized)
        threshold = float(bundle["localization_threshold"])
        mask = np.where(score_map >= threshold, 255, 0).astype(np.uint8)
        localization_mode = "normal-calibrated residual"
        if decision != "PASS" and cv2.countNonZero(mask) < 20:
            foreground_values = score_map[foreground > 0]
            if foreground_values.size:
                fallback = float(np.percentile(foreground_values, 97.5))
                mask = np.where(score_map >= fallback, 255, 0).astype(np.uint8)
                localization_mode = "relative-saliency fallback"
        kernel = np.ones((3, 3), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=2)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)

        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        regions = []
        overlay = resized.copy()
        for contour in sorted(contours, key=cv2.contourArea, reverse=True):
            area = float(cv2.contourArea(contour))
            x, y, width, height = cv2.boundingRect(contour)
            if width * height < 16:
                continue
            local_score = float(np.max(score_map[y : y + height, x : x + width])) / 255.0
            regions.append(
                {
                    "x": int(x),
                    "y": int(y),
                    "width": int(width),
                    "height": int(height),
                    "area_px": round(area, 1),
                    "local_score": round(local_score, 4),
                }
            )
            cv2.rectangle(overlay, (x, y), (x + width, y + height), (18, 27, 235), 2)
            if len(regions) == 8:
                break

        normalized = cv2.normalize(score_map, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
        heatmap = cv2.applyColorMap(normalized, cv2.COLORMAP_INFERNO)
        heat_overlay = cv2.addWeighted(resized, 0.55, heatmap, 0.45, 0)
        for region in regions:
            x, y, width, height = region["x"], region["y"], region["width"], region["height"]
            cv2.rectangle(heat_overlay, (x, y), (x + width, y + height), (0, 245, 255), 2)

        original_png, original_data = _encode_png(resized)
        overlay_png, overlay_data = _encode_png(overlay)
        _, heat_data = _encode_png(heat_overlay)
        _, mask_data = _encode_png(mask)
        source_digest = hashlib.sha256(original_png).hexdigest()
        output_digest = hashlib.sha256(overlay_png).hexdigest()
        inspection_id = hashlib.sha256(
            f"{MODEL_VERSION}:{source_digest}".encode("utf-8")
        ).hexdigest()[:16]

        return {
            "inspection_id": inspection_id,
            "source_id": source_id,
            "model_version": MODEL_VERSION,
            "decision": decision,
            "defect_probability": round(probability, 6),
            "policy": policy,
            "review_required": decision == "HOLD",
            "regions": regions,
            "region_count": len(regions),
            "localization_threshold": threshold,
            "localization_mode": localization_mode,
            "source_sha256": source_digest,
            "overlay_sha256": output_digest,
            "images": {
                "original": original_data,
                "overlay": overlay_data,
                "heat": heat_data,
                "mask": mask_data,
            },
            "stages": list(stages),
        }

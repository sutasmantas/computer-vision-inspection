"""Classical, camera-local visual residuals used for candidate localization."""

from __future__ import annotations

import cv2
import numpy as np


def object_mask(bgr: np.ndarray) -> np.ndarray:
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY) if bgr.ndim == 3 else bgr
    blurred = cv2.GaussianBlur(gray, (7, 7), 0)
    _, binary = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    mask = np.zeros_like(gray, dtype=np.uint8)
    if contours:
        cv2.drawContours(mask, [max(contours, key=cv2.contourArea)], -1, 255, -1)
    return cv2.erode(mask, np.ones((7, 7), np.uint8), iterations=1)


def candidate_score_map(bgr: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Return a local residual map and foreground mask.

    The map combines dark surface interruptions, local luminance residual, and
    unusual saturation. It is a transparent classical localization heuristic;
    it is not a learned pixel-segmentation model.
    """

    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    gray = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(gray)
    foreground = object_mask(bgr)
    blackhat = cv2.morphologyEx(gray, cv2.MORPH_BLACKHAT, np.ones((25, 25), np.uint8))
    local = cv2.absdiff(gray, cv2.GaussianBlur(gray, (0, 0), 5.0))
    saturation = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)[:, :, 1]

    values = saturation[foreground > 0]
    median_saturation = float(np.median(values)) if values.size else 0.0
    saturation_delta = np.clip(
        saturation.astype(np.float32) - median_saturation,
        0,
        255,
    )
    saturation_delta = np.clip(saturation_delta * 2.2, 0, 255).astype(np.uint8)
    score = np.maximum.reduce(
        [
            blackhat,
            np.clip(local.astype(np.float32) * 1.35, 0, 255).astype(np.uint8),
            saturation_delta,
        ]
    )
    score = cv2.GaussianBlur(score, (5, 5), 0)
    score[foreground == 0] = 0
    return score, foreground

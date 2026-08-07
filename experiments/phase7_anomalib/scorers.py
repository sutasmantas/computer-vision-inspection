"""Scorers for the Phase 7 arms.

Each scorer only has to fit and produce one number per image. Everything that
turns numbers into decisions lives in Gauge's own policy code, so a scorer
cannot smuggle in a different operating rule.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Sequence

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
for extra in (ROOT, ROOT / "src"):
    if str(extra) not in sys.path:
        sys.path.insert(0, str(extra))

from harness import Split  # noqa: E402

from train import build_pipeline, extract_features_from_image  # noqa: E402

# Feature extraction is the expensive part of the baseline and is deterministic
# per file, so it is computed once per image and reused across all five folds.
_FEATURE_CACHE: dict[str, np.ndarray] = {}


def features_for(paths: Sequence[Path]) -> np.ndarray:
    rows = []
    for path in paths:
        key = str(path)
        if key not in _FEATURE_CACHE:
            _FEATURE_CACHE[key] = extract_features_from_image(key)
        rows.append(_FEATURE_CACHE[key])
    return np.asarray(rows, dtype=np.float32)


class SvmScorer:
    """Gauge's shipped supervised scorer, unchanged.

    Supervised: it sees the 68 labelled defective training images that the
    unsupervised candidates are not allowed to use.
    """

    name = "gauge_svm_mre_v1"
    normalise = False

    def __init__(self, seed: int = 0) -> None:
        del seed  # the shipped pipeline pins random_state=42 internally
        self.pipeline = build_pipeline()

    def fit(self, split: Split) -> None:
        self.pipeline.fit(features_for(split.paths), split.labels)

    def score(self, paths: Sequence[Path]) -> np.ndarray:
        return self.pipeline.predict_proba(features_for(paths))[:, 1]


class ConstantScorer:
    """Degenerate control: every image gets the same score.

    Required by the contract's `constant_scorer` mutation. A scoring rule that
    carries no information must not be able to reach the promotion gate.
    """

    name = "constant"
    normalise = False

    def __init__(self, seed: int = 0, value: float = 0.5) -> None:
        del seed
        self.value = value

    def fit(self, split: Split) -> None:
        del split

    def score(self, paths: Sequence[Path]) -> np.ndarray:
        return np.full(len(paths), self.value, dtype=np.float64)

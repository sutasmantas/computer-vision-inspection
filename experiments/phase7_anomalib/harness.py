"""Shared evaluation harness for the Phase 7 comparison.

Both arms are scored by Gauge's own `_select_policy`, `_decision`, and
`_evaluate`, imported unchanged from `gauge.training`. Nothing about the policy
rule, the decision boundaries, or the metric definitions is reimplemented here,
so the two arms cannot drift apart in the one place where a comparison is
easiest to rig.

What does differ between arms is the score-to-[0,1] mapping, and it has to: the
baseline emits calibrated SVM probabilities while an anomaly detector emits an
unbounded distance. The candidate mapping is `robust_normalise`, which replaced
the contract's original empirical p-value after that one was found to saturate
(see `admission_amendment_01.md`). Because the mapping is monotone, AUROC is
reported alongside coverage as a transform-free cross-check — if a candidate's
advantage lived in the mapping rather than in the model, coverage and AUROC
would disagree.
"""

from __future__ import annotations

import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Protocol, Sequence

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
for extra in (ROOT, ROOT / "src"):
    if str(extra) not in sys.path:
        sys.path.insert(0, str(extra))

from sklearn.metrics import roc_auc_score  # noqa: E402
from sklearn.model_selection import StratifiedKFold  # noqa: E402

from gauge.training import _decision, _evaluate, _select_policy  # noqa: E402

IMAGE_SUFFIXES = (".png",)
FOLD_SEED = 42
N_SPLITS = 5


# ---------------------------------------------------------------------------
# data
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Split:
    paths: list[Path]
    labels: np.ndarray  # 0 good, 1 defective

    def __len__(self) -> int:
        return len(self.paths)

    @property
    def good_paths(self) -> list[Path]:
        return [path for path, label in zip(self.paths, self.labels, strict=True) if label == 0]


def load_split(root: Path) -> Split:
    """List images in Gauge's own order: good first, then defective, each sorted."""

    paths: list[Path] = []
    labels: list[int] = []
    for name, label in (("good", 0), ("defective", 1)):
        directory = root / name
        for path in sorted(p for p in directory.iterdir() if p.suffix.lower() in IMAGE_SUFFIXES):
            paths.append(path)
            labels.append(label)
    return Split(paths=paths, labels=np.asarray(labels, dtype=np.int32))


def folds(labels: np.ndarray) -> list[tuple[np.ndarray, np.ndarray]]:
    """The baseline's own fold assignment, reused verbatim by both arms."""

    minimum = int(np.min(np.bincount(labels)))
    n_splits = max(2, min(N_SPLITS, minimum))
    splitter = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=FOLD_SEED)
    return list(splitter.split(np.zeros(len(labels)), labels))


# ---------------------------------------------------------------------------
# scoring
# ---------------------------------------------------------------------------


class Scorer(Protocol):
    """Anything that can be fitted and then produce one score per image."""

    def fit(self, split: Split) -> None: ...

    def score(self, paths: Sequence[Path]) -> np.ndarray: ...


ScorerFactory = Callable[[int], Scorer]


def empirical_p_value(scores: np.ndarray, reference: np.ndarray) -> np.ndarray:
    """Fraction of reference normal scores strictly below each score.

    Retained only to document the discarded first attempt. It saturates: every
    score above the reference maximum maps to exactly 1.0, so the anomalous
    images become indistinguishable from each other and from the most unusual
    normals. See `robust_normalise` for the replacement and
    `admission_amendment_01.md` for why it was replaced.
    """

    reference = np.sort(np.asarray(reference, dtype=np.float64))
    scores = np.asarray(scores, dtype=np.float64)
    return np.searchsorted(reference, scores, side="left") / max(1, len(reference))


#: Tempering divisor for the logistic squash. Large enough that a very
#: anomalous image cannot reach float saturation at 1.0, which is the failure
#: the empirical p-value suffered.
LOGISTIC_TEMPERING = 8.0


def robust_normalise(scores: np.ndarray, reference: np.ndarray) -> np.ndarray:
    """Standardise against the normal population, then squash into (0, 1).

    Two jobs, deliberately separated:

    * **Comparability** comes from the robust z-score. Each fold's scores are
      centred and scaled by the median and MAD of that fold's own normal
      images, so folds trained on different subsets land on one scale.
    * **Range** comes from a tempered logistic, because Gauge's policy code
      clamps thresholds into [0, 1].

    The squash is strictly increasing and cannot reach its asymptotes at
    realistic score magnitudes. That matters for honesty as much as for
    correctness: because decisions depend only on the ordering induced by the
    standardisation, no choice of strictly increasing squash can move the
    result. There is no free parameter here to tune toward a preferred outcome.
    """

    reference = np.asarray(reference, dtype=np.float64)
    scores = np.asarray(scores, dtype=np.float64)
    median = float(np.median(reference))
    mad = float(np.median(np.abs(reference - median)))
    scale = 1.4826 * mad
    if scale <= 0:
        scale = float(np.std(reference)) or 1.0
    z = (scores - median) / scale
    return 1.0 / (1.0 + np.exp(-z / LOGISTIC_TEMPERING))


@dataclass
class ArmResult:
    name: str
    seed: int
    oof_scores: np.ndarray
    test_scores: np.ndarray
    policy: dict[str, Any]
    evaluation: dict[str, Any]
    rows: list[dict[str, Any]]
    auroc: float
    fit_seconds: float
    score_seconds_per_image: list[float] = field(default_factory=list)
    scale_check: dict[str, float] = field(default_factory=dict)

    @property
    def coverage(self) -> float:
        return float(self.evaluation["auto_action_coverage"])

    @property
    def errors(self) -> int:
        return int(self.evaluation["auto_action_errors"])

    def latency(self, quantile: float) -> float:
        if not self.score_seconds_per_image:
            return float("nan")
        return float(np.quantile(self.score_seconds_per_image, quantile))


def run_arm(
    name: str,
    factory: ScorerFactory,
    train: Split,
    test: Split,
    *,
    seed: int,
    normalise: bool,
) -> ArmResult:
    """Out-of-fold policy selection on train, then one locked pass over test.

    The held-out split is touched exactly once, after the policy is fixed.
    """

    oof_raw = np.zeros(len(train), dtype=np.float64)
    fold_good_medians: list[float] = []
    fit_seconds = 0.0

    for train_index, validate_index in folds(train.labels):
        fold_train = Split(
            paths=[train.paths[i] for i in train_index],
            labels=train.labels[train_index],
        )
        fold_validate_paths = [train.paths[i] for i in validate_index]

        scorer = factory(seed)
        started = time.perf_counter()
        scorer.fit(fold_train)
        fit_seconds += time.perf_counter() - started

        raw = scorer.score(fold_validate_paths)
        oof_raw[validate_index] = raw
        fold_labels = train.labels[validate_index]
        good = [float(v) for v, label in zip(raw, fold_labels, strict=True) if label == 0]
        if good:
            fold_good_medians.append(float(np.median(good)))

    # One shared reference for both sides of the comparison.
    #
    # The thresholds come from out-of-fold scores and the decisions come from
    # held-out scores, and both are out-of-sample scores of images their model
    # never fitted on. They are therefore already on the same footing, and the
    # only thing that can break the comparison is normalising them against
    # *different* references. An earlier version did exactly that — per-fold
    # in-sample references for the thresholds, an out-of-fold reference for the
    # test scores — and the two scales differed by roughly a factor of two, so
    # every held-out image fell below the PASS boundary.
    #
    # Using a single out-of-fold normal reference for everything removes the
    # mismatch, keeps the contract's out-of-fold requirement, and needs no
    # in-sample scores anywhere.
    reference = oof_raw[train.labels == 0]
    oof = robust_normalise(oof_raw, reference) if normalise else oof_raw

    policy = _select_policy(train.labels, oof)

    final = factory(seed)
    started = time.perf_counter()
    final.fit(train)
    fit_seconds += time.perf_counter() - started

    per_image: list[float] = []
    raw_test = np.zeros(len(test), dtype=np.float64)
    for index, path in enumerate(test.paths):
        began = time.perf_counter()
        raw_test[index] = float(final.score([path])[0])
        per_image.append(time.perf_counter() - began)

    test_scores = robust_normalise(raw_test, reference) if normalise else raw_test

    # The shared reference only works if the fold models and the final model
    # put out-of-sample normals on comparable raw scales. That is an assumption,
    # so it is measured rather than asserted: the spread of per-fold normal
    # medians shows cross-fold drift, and the held-out normal median shows
    # whether the final model agrees with them.
    scale_check: dict[str, float] = {}
    if normalise and len(reference):
        heldout_good = raw_test[test.labels == 0]
        scale_check = {
            "oof_good_raw_median": round(float(np.median(reference)), 4),
            "oof_good_raw_mad": round(
                float(np.median(np.abs(reference - np.median(reference)))), 4
            ),
            "fold_good_median_min": round(float(np.min(fold_good_medians)), 4),
            "fold_good_median_max": round(float(np.max(fold_good_medians)), 4),
            "heldout_good_raw_median": round(float(np.median(heldout_good)), 4),
        }
        scale_check["heldout_over_oof_median_ratio"] = round(
            scale_check["heldout_good_raw_median"]
            / max(1e-12, scale_check["oof_good_raw_median"]),
            4,
        )

    evaluation, rows = _evaluate(
        test.labels, test_scores, [str(path) for path in test.paths], policy
    )
    auroc = float(roc_auc_score(test.labels, raw_test))

    return ArmResult(
        name=name,
        seed=seed,
        oof_scores=oof,
        test_scores=test_scores,
        policy=policy,
        evaluation=evaluation,
        rows=rows,
        auroc=auroc,
        fit_seconds=fit_seconds,
        score_seconds_per_image=per_image,
        scale_check=scale_check,
    )


# ---------------------------------------------------------------------------
# analysis
# ---------------------------------------------------------------------------


def coverage_of(labels: np.ndarray, scores: np.ndarray, policy: dict[str, Any]) -> float:
    decisions = [_decision(float(value), policy) for value in scores]
    return float(np.mean([decision != "HOLD" for decision in decisions]))


def paired_bootstrap_difference(
    labels: np.ndarray,
    baseline_scores: np.ndarray,
    baseline_policy: dict[str, Any],
    candidate_scores: np.ndarray,
    candidate_policy: dict[str, Any],
    *,
    resamples: int = 10_000,
    seed: int = 20260807,
) -> dict[str, float]:
    """Paired bootstrap of the candidate-minus-baseline coverage difference.

    Paired, because both arms score the same 47 images: resampling the images
    jointly keeps the comparison on the same footing and removes the fixture's
    composition as a source of spurious difference.
    """

    rng = np.random.default_rng(seed)
    n = len(labels)
    base_auto = np.array(
        [_decision(float(v), baseline_policy) != "HOLD" for v in baseline_scores], dtype=float
    )
    cand_auto = np.array(
        [_decision(float(v), candidate_policy) != "HOLD" for v in candidate_scores], dtype=float
    )
    difference = cand_auto - base_auto

    draws = rng.integers(0, n, size=(resamples, n))
    samples = difference[draws].mean(axis=1)
    low, high = np.percentile(samples, [2.5, 97.5])
    return {
        "observed": float(difference.mean()),
        "ci_low": float(low),
        "ci_high": float(high),
        "excludes_zero": bool(low > 0 or high < 0),
        "resamples": resamples,
        "seed": seed,
    }


def subgroup_recall(rows: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Per-defect-type outcome, taken from the fixture filename prefix."""

    groups: dict[str, dict[str, Any]] = {}
    for row in rows:
        if row["truth"] != "defective":
            continue
        kind = Path(row["fixture"]).stem.rsplit("_", 1)[0]
        bucket = groups.setdefault(kind, {"n": 0, "REJECT": 0, "HOLD": 0, "PASS": 0})
        bucket["n"] += 1
        bucket[row["decision"]] += 1
    for bucket in groups.values():
        bucket["auto_reject_rate"] = round(bucket["REJECT"] / bucket["n"], 4)
    return dict(sorted(groups.items()))

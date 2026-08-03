"""Reproducible training and evaluation for the Gauge inspection baseline."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import joblib
import numpy as np
from sklearn.model_selection import cross_val_predict

from gauge.vision import candidate_score_map

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from preprocess import (  # noqa: E402
    focus_on_object,
    load_image,
    normalize_contrast,
    resize,
    to_grayscale,
)
from train import _cv_splitter, build_pipeline, load_dataset  # noqa: E402

MODEL_VERSION = "gauge_svm_mre_v1"
ARTIFACT_DIR = ROOT / "artifacts"
MODEL_PATH = ARTIFACT_DIR / "inspection_model.joblib"
EVALUATION_PATH = ARTIFACT_DIR / "heldout_evaluation.json"
ERRORS_PATH = ARTIFACT_DIR / "error_analysis.json"


def _model_gray(source: str | Path) -> np.ndarray:
    image = load_image(str(source))
    focused = focus_on_object(image)
    return normalize_contrast(to_grayscale(resize(focused)))


def _select_policy(labels: np.ndarray, probabilities: np.ndarray) -> dict:
    """Choose conservative auto-action bounds from out-of-fold predictions.

    PASS stops below the first observed defective training probability. REJECT
    starts above the highest observed good training probability. Everything in
    between is explicitly routed to human review.
    """

    defective = probabilities[labels == 1]
    good = probabilities[labels == 0]
    if not len(defective) or not len(good):
        raise ValueError("Policy selection requires both good and defective samples")

    pass_max = float(np.nextafter(np.min(defective), -np.inf))
    reject_min = float(np.nextafter(np.max(good), np.inf))
    if pass_max >= reject_min:
        midpoint = float((pass_max + reject_min) / 2)
        pass_max = min(pass_max, midpoint - 1e-6)
        reject_min = max(reject_min, midpoint + 1e-6)

    return {
        "pass_max": round(max(0.0, pass_max), 8),
        "reject_min": round(min(1.0, reject_min), 8),
        "source": "five-fold out-of-fold training probabilities",
        "rule": "PASS below first known defect; REJECT above last known good; HOLD otherwise",
    }


def _decision(probability: float, policy: dict) -> str:
    if probability <= policy["pass_max"]:
        return "PASS"
    if probability >= policy["reject_min"]:
        return "REJECT"
    return "HOLD"


def _reference_payload(good_paths: list[str]) -> dict:
    selected = good_paths[:: max(1, len(good_paths) // 48)][:48]
    images = [resize(focus_on_object(load_image(path))) for path in selected]
    grays = np.stack([_model_gray(path) for path in selected])
    reference = np.median(grays, axis=0).astype(np.uint8)
    calibrated_values = []
    for image in images:
        score, foreground = candidate_score_map(image)
        calibrated_values.append(score[foreground > 0])
    threshold = float(np.percentile(np.concatenate(calibrated_values), 99.7))
    return {
        "reference_gray": reference,
        "localization_threshold": max(24.0, round(threshold, 2)),
        "reference_count": len(selected),
        "reference_rule": "median normal reference plus normal-calibrated local residual threshold",
    }


def _evaluate(
    labels: np.ndarray,
    probabilities: np.ndarray,
    paths: list[str],
    policy: dict,
) -> tuple[dict, list[dict]]:
    rows: list[dict] = []
    auto_correct = 0
    auto_count = 0
    confusion = {
        "PASS": {"good": 0, "defective": 0},
        "HOLD": {"good": 0, "defective": 0},
        "REJECT": {"good": 0, "defective": 0},
    }

    for label, probability, path in zip(labels, probabilities, paths, strict=True):
        decision = _decision(float(probability), policy)
        truth = "defective" if int(label) else "good"
        confusion[decision][truth] += 1
        is_error = (decision == "PASS" and truth == "defective") or (
            decision == "REJECT" and truth == "good"
        )
        if decision != "HOLD":
            auto_count += 1
            auto_correct += int(not is_error)
        rows.append(
            {
                "fixture": Path(path).name,
                "truth": truth,
                "defect_probability": round(float(probability), 6),
                "decision": decision,
                "auto_action_error": is_error,
            }
        )

    total = len(labels)
    summary = {
        "dataset": "bundled MVTec metal-nut-derived public fixture split",
        "samples": total,
        "good": int(np.sum(labels == 0)),
        "defective": int(np.sum(labels == 1)),
        "policy": policy,
        "decision_counts": {key: sum(values.values()) for key, values in confusion.items()},
        "decision_by_truth": confusion,
        "auto_action_coverage": round(auto_count / total, 6),
        "auto_action_accuracy": round(auto_correct / auto_count, 6) if auto_count else None,
        "auto_action_errors": auto_count - auto_correct,
        "review_rate": round(sum(confusion["HOLD"].values()) / total, 6),
        "boundary": (
            "This held-out public-fixture result does not validate transfer "
            "to a client camera or line."
        ),
    }
    return summary, rows


def build_artifacts() -> dict:
    train_dir = ROOT / "data" / "train"
    test_dir = ROOT / "data" / "test"
    x_train, y_train, train_paths = load_dataset(str(train_dir))
    if len(np.unique(y_train)) != 2:
        raise ValueError("Training data must contain good and defective images")

    pipeline = build_pipeline()
    cv = _cv_splitter(y_train)
    out_of_fold = cross_val_predict(
        pipeline,
        x_train,
        y_train,
        cv=cv,
        method="predict_proba",
        n_jobs=-1,
    )[:, 1]
    policy = _select_policy(y_train, out_of_fold)
    pipeline.fit(x_train, y_train)

    good_paths = [path for path, label in zip(train_paths, y_train, strict=True) if int(label) == 0]
    reference = _reference_payload(good_paths)
    bundle = {
        "version": MODEL_VERSION,
        "model": pipeline,
        "feature_length": int(x_train.shape[1]),
        "policy": policy,
        "training_samples": int(len(y_train)),
        "training_good": int(np.sum(y_train == 0)),
        "training_defective": int(np.sum(y_train == 1)),
        **reference,
    }

    x_test, y_test, test_paths = load_dataset(str(test_dir))
    probabilities = pipeline.predict_proba(x_test)[:, 1]
    evaluation, rows = _evaluate(y_test, probabilities, test_paths, policy)
    evaluation.update(
        {
            "model_version": MODEL_VERSION,
            "training_samples": int(len(y_train)),
            "reference_count": reference["reference_count"],
            "localization_threshold": reference["localization_threshold"],
        }
    )
    errors = {
        "summary": {
            "auto_action_errors": evaluation["auto_action_errors"],
            "held_for_review": evaluation["decision_counts"]["HOLD"],
        },
        "cases": rows,
        "interpretation": [
            "HOLD is an intentional output, not a hidden model failure.",
            "False PASS is costlier than HOLD for this demonstration policy.",
            "Thresholds were selected from out-of-fold training predictions, not the held-out split.",
        ],
    }

    ARTIFACT_DIR.mkdir(exist_ok=True)
    joblib.dump(bundle, MODEL_PATH)
    EVALUATION_PATH.write_text(json.dumps(evaluation, indent=2) + "\n", encoding="utf-8")
    ERRORS_PATH.write_text(json.dumps(errors, indent=2) + "\n", encoding="utf-8")
    return evaluation


if __name__ == "__main__":
    print(json.dumps(build_artifacts(), indent=2))

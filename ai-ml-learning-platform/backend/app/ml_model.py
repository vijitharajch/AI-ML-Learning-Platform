"""Base scikit-learn model for Learner Mastery & Difficulty Prediction."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import cross_val_score, train_test_split

ARTIFACTS_DIR = Path(__file__).resolve().parent.parent / "ml" / "artifacts"
MODEL_PATH = ARTIFACTS_DIR / "mastery_model.joblib"
METRICS_PATH = ARTIFACTS_DIR / "metrics.json"
CLASSES = ["beginner", "intermediate", "advanced"]

_cached_bundle: Dict[str, Any] | None = None


def generate_learner_dataset(n_samples: int = 450, seed: int = 42):
    """Generate a reproducible synthetic learner performance dataset."""
    rng = np.random.default_rng(seed)
    X_rows: List[List[float]] = []
    y_labels: List[int] = []

    for _ in range(n_samples):
        tier = int(rng.integers(0, 3))
        if tier == 0:  # beginner
            avg_score = float(np.clip(rng.normal(38, 12), 0, 100))
            attempts = int(np.clip(rng.integers(1, 5), 0, 50))
            hours = float(np.clip(rng.normal(2.5, 1.2), 0.2, 40))
            accuracy = float(np.clip(avg_score / 100.0 + rng.normal(0, 0.06), 0.0, 1.0))
        elif tier == 1:  # intermediate
            avg_score = float(np.clip(rng.normal(66, 9), 0, 100))
            attempts = int(np.clip(rng.integers(3, 12), 0, 50))
            hours = float(np.clip(rng.normal(6.5, 2.0), 0.5, 40))
            accuracy = float(np.clip(avg_score / 100.0 + rng.normal(0, 0.05), 0.0, 1.0))
        else:  # advanced
            avg_score = float(np.clip(rng.normal(89, 6), 0, 100))
            attempts = int(np.clip(rng.integers(8, 25), 0, 50))
            hours = float(np.clip(rng.normal(12.0, 3.0), 1.0, 40))
            accuracy = float(np.clip(avg_score / 100.0 + rng.normal(0, 0.04), 0.0, 1.0))

        X_rows.append([avg_score, float(attempts), hours, accuracy])
        y_labels.append(tier)

    return np.array(X_rows, dtype=float), np.array(y_labels, dtype=int)


def train_and_evaluate(save_artifacts: bool = True) -> Dict[str, Any]:
    """Train the base RandomForestClassifier and compute evaluation metrics."""
    X, y = generate_learner_dataset()
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=42, stratify=y
    )

    clf = RandomForestClassifier(
        n_estimators=80,
        max_depth=6,
        random_state=42,
    )
    clf.fit(X_train, y_train)
    y_pred = clf.predict(X_test)
    cv_scores = cross_val_score(clf, X, y, cv=5)

    metrics = {
        "model_name": "LearnML Learner Mastery Classifier",
        "algorithm": "RandomForestClassifier (scikit-learn)",
        "features": ["avg_score", "attempts_count", "study_hours", "quiz_accuracy"],
        "classes": CLASSES,
        "train_samples": int(len(X_train)),
        "test_samples": int(len(X_test)),
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "precision_weighted": round(float(precision_score(y_test, y_pred, average="weighted")), 4),
        "recall_weighted": round(float(recall_score(y_test, y_pred, average="weighted")), 4),
        "f1_weighted": round(float(f1_score(y_test, y_pred, average="weighted")), 4),
        "cv_accuracy_mean": round(float(cv_scores.mean()), 4),
        "confusion_matrix": confusion_matrix(y_test, y_pred).tolist(),
    }

    if save_artifacts:
        ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
        joblib.dump(clf, MODEL_PATH)
        METRICS_PATH.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    return {"model": clf, "metrics": metrics}


def get_model_bundle() -> Dict[str, Any]:
    """Load cached or persisted model bundle, training on demand if needed."""
    global _cached_bundle
    if _cached_bundle is not None:
        return _cached_bundle

    if MODEL_PATH.exists() and METRICS_PATH.exists():
        try:
            clf = joblib.load(MODEL_PATH)
            metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
            _cached_bundle = {"model": clf, "metrics": metrics}
            return _cached_bundle
        except Exception:
            pass

    _cached_bundle = train_and_evaluate(save_artifacts=True)
    return _cached_bundle


def predict_mastery(
    avg_score: float,
    attempts_count: int,
    study_hours: float,
    quiz_accuracy: float | None = None,
) -> Dict[str, Any]:
    """Predict recommended difficulty tier and class probabilities."""
    bundle = get_model_bundle()
    clf = bundle["model"]
    acc = float(quiz_accuracy) if quiz_accuracy is not None else float(avg_score) / 100.0
    features = np.array([[float(avg_score), float(attempts_count), float(study_hours), acc]], dtype=float)
    probs = clf.predict_proba(features)[0]
    pred_idx = int(np.argmax(probs))

    return {
        "predicted_level": CLASSES[pred_idx],
        "confidence": round(float(probs[pred_idx]), 4),
        "probabilities": {
            CLASSES[i]: round(float(probs[i]), 4)
            for i in range(len(CLASSES))
        },
    }

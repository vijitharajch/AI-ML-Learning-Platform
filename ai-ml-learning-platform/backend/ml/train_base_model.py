"""Train the base Learner Mastery Classifier and log evaluation metrics."""

import json
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ml_model import MODEL_PATH, train_and_evaluate  # noqa: E402
from ml.mlflow_tracking import log_experiment  # noqa: E402


def main():
    bundle = train_and_evaluate(save_artifacts=True)
    metrics = bundle["metrics"]

    record = log_experiment(
        experiment_name="learnml-base-mastery-classifier",
        run_name="random-forest-v1",
        params={
            "algorithm": "RandomForestClassifier",
            "n_estimators": 80,
            "max_depth": 6,
            "train_samples": metrics["train_samples"],
            "test_samples": metrics["test_samples"],
        },
        metrics={
            "accuracy": metrics["accuracy"],
            "precision_weighted": metrics["precision_weighted"],
            "recall_weighted": metrics["recall_weighted"],
            "f1_weighted": metrics["f1_weighted"],
            "cv_accuracy_mean": metrics["cv_accuracy_mean"],
        },
        artifact_path=str(MODEL_PATH),
    )

    print("Base ML Model Training Complete:")
    print(json.dumps(metrics, indent=2))
    print(f"Logged experiment via: {record['backend']}")


if __name__ == "__main__":
    main()

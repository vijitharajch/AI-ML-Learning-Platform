"""MLflow experiment tracking helper with lightweight local fallback."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

MLRUNS_LOCAL_PATH = Path(__file__).resolve().parent / "mlruns_local" / "experiments.json"


def log_experiment(
    experiment_name: str,
    run_name: str,
    params: Dict[str, Any],
    metrics: Dict[str, float],
    artifact_path: str | None = None,
) -> Dict[str, Any]:
    """Log parameters, metrics, and optional artifact to MLflow if available, plus local JSON."""
    record = {
        "experiment_name": experiment_name,
        "run_name": run_name,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "params": params,
        "metrics": metrics,
        "artifact_path": artifact_path,
        "backend": "local_json",
    }

    try:
        import mlflow  # type: ignore

        mlflow.set_experiment(experiment_name)
        with mlflow.start_run(run_name=run_name):
            mlflow.log_params(params)
            mlflow.log_metrics(metrics)
            if artifact_path and Path(artifact_path).exists():
                mlflow.log_artifact(artifact_path)
        record["backend"] = "mlflow"
    except Exception:
        pass

    MLRUNS_LOCAL_PATH.parent.mkdir(parents=True, exist_ok=True)
    history = []
    if MLRUNS_LOCAL_PATH.exists():
        try:
            history = json.loads(MLRUNS_LOCAL_PATH.read_text(encoding="utf-8"))
        except Exception:
            history = []
    history.append(record)
    MLRUNS_LOCAL_PATH.write_text(json.dumps(history, indent=2), encoding="utf-8")
    return record

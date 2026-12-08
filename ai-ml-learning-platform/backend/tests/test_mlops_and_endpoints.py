"""Tests for diagram generation, audio script, ML model endpoints, and Prometheus metrics."""

def test_diagram_endpoint_and_sanitization(client):
    res = client.post(
        "/api/diagram",
        json={"topic": "Linear Regression", "level": "beginner"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["topic"] == "Linear Regression"
    assert body["level"] == "beginner"
    assert body["source"] == "fallback"
    assert body["mermaid"].startswith("flowchart TD")
    assert "<script" not in body["mermaid"].lower()


def test_audio_script_endpoint(client):
    res = client.post(
        "/api/audio-script",
        json={"topic": "Decision Trees", "level": "beginner"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["topic"] == "Decision Trees"
    assert body["level"] == "beginner"
    assert isinstance(body["script"], str)
    assert len(body["script"]) > 20


def test_ml_metrics_and_predict_endpoints(client):
    metrics_res = client.get("/api/ml/metrics")
    assert metrics_res.status_code == 200
    metrics = metrics_res.json()
    assert metrics["accuracy"] >= 0.8
    assert metrics["f1_weighted"] >= 0.8
    assert metrics["classes"] == ["beginner", "intermediate", "advanced"]

    pred_res = client.post(
        "/api/ml/predict",
        json={
            "avg_score": 92.0,
            "attempts_count": 12,
            "study_hours": 14.0,
            "quiz_accuracy": 0.92,
        },
    )
    assert pred_res.status_code == 200
    pred = pred_res.json()
    assert pred["predicted_level"] in ("beginner", "intermediate", "advanced")
    assert 0.0 <= pred["confidence"] <= 1.0
    assert abs(sum(pred["probabilities"].values()) - 1.0) < 0.02


def test_prometheus_metrics_endpoint(client):
    client.get("/api/health")
    res = client.get("/metrics")
    assert res.status_code == 200
    assert "learnml_http_requests_total" in res.text
    assert "learnml_ml_predictions_total" in res.text

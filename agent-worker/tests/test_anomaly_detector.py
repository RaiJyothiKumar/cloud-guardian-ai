"""
agent-worker/tests/test_anomaly_detector.py
Deterministic unit tests for IsolationForest telemetry anomaly detection & feature attribution.
"""

from anomaly_detector import TelemetryAnomalyDetector


def test_normal_window_stays_clean():
    detector = TelemetryAnomalyDetector(contamination=0.05, random_state=42).fit()
    normal_window = {
        "resource_id": "i-web-normal-01",
        "cpu": 31.5,
        "network_in": 138.0,
        "error_rate": 0.35,
        "latency_ms": 74.0,
    }
    res = detector.score_window(normal_window)
    assert res["is_anomaly"] is False
    assert res["severity"] == "LOW"
    assert 0.7 <= res["confidence"] <= 0.99


def test_injected_cpu_and_error_spike_detected_deterministically():
    detector = TelemetryAnomalyDetector(contamination=0.05, random_state=42).fit()
    windows = [
        {"resource_id": "i-healthy-1", "cpu": 34.0, "network_in": 145.0, "error_rate": 0.4, "latency_ms": 72.0},
        {"resource_id": "i-spike-cpu", "cpu": 97.5, "network_in": 152.0, "error_rate": 0.5, "latency_ms": 88.0},
        {"resource_id": "i-spike-err", "cpu": 38.0, "network_in": 140.0, "error_rate": 24.5, "latency_ms": 820.0},
    ]
    results = detector.detect_anomalies(windows)
    assert results[0]["is_anomaly"] is False

    cpu_res = results[1]
    assert cpu_res["is_anomaly"] is True
    assert cpu_res["top_contributor"] == "cpu"
    assert cpu_res["severity"] == "CRITICAL"
    assert cpu_res["confidence"] >= 0.65

    err_res = results[2]
    assert err_res["is_anomaly"] is True
    assert err_res["top_contributor"] in ("error_rate", "latency_ms")
    assert err_res["feature_attributions"]["error_rate"]["z_score"] > 10.0

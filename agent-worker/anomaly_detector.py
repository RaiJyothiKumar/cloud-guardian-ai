"""
agent-worker/anomaly_detector.py
scikit-learn IsolationForest telemetry anomaly detector with feature attribution.
Feature vector: [cpu, network_in, error_rate, latency_ms]
"""

from __future__ import annotations

from typing import Any, Dict, Iterable, List, Sequence, Union
import numpy as np
from sklearn.ensemble import IsolationForest

FEATURE_NAMES = ("cpu", "network_in", "error_rate", "latency_ms")


def generate_default_baseline(n_samples: int = 120, seed: int = 42) -> np.ndarray:
    """Generate realistic healthy CloudWatch baseline windows [cpu, network_in, error_rate, latency_ms]."""
    rng = np.random.default_rng(seed)
    cpu = rng.normal(loc=32.0, scale=7.0, size=n_samples).clip(5.0, 68.0)
    network_in = rng.normal(loc=140.0, scale=28.0, size=n_samples).clip(20.0, 260.0)
    error_rate = rng.normal(loc=0.4, scale=0.25, size=n_samples).clip(0.0, 1.8)
    latency_ms = rng.normal(loc=75.0, scale=16.0, size=n_samples).clip(15.0, 145.0)
    return np.column_stack([cpu, network_in, error_rate, latency_ms])


def extract_vector(window: Union[Dict[str, Any], Sequence[float]]) -> List[float]:
    if isinstance(window, dict):
        return [
            float(window.get("cpu", 0.0)),
            float(window.get("network_in", 0.0)),
            float(window.get("error_rate", 0.0)),
            float(window.get("latency_ms", 0.0)),
        ]
    vals = [float(x) for x in window]
    if len(vals) != len(FEATURE_NAMES):
        raise ValueError(f"Expected {len(FEATURE_NAMES)} telemetry features, got {len(vals)}")
    return vals


class TelemetryAnomalyDetector:
    """Deterministic IsolationForest detector with z-score feature attribution."""

    def __init__(self, contamination: float = 0.05, random_state: int = 42):
        self.contamination = contamination
        self.random_state = random_state
        self.model = IsolationForest(
            n_estimators=150,
            contamination=contamination,
            random_state=random_state,
        )
        self._means: np.ndarray | None = None
        self._stds: np.ndarray | None = None
        self._is_fitted = False

    def fit(self, baseline_windows: Iterable[Union[Dict[str, Any], Sequence[float]]] | None = None) -> "TelemetryAnomalyDetector":
        if baseline_windows is None:
            matrix = generate_default_baseline(seed=self.random_state)
        else:
            rows = [extract_vector(w) for w in baseline_windows]
            if not rows:
                raise ValueError("baseline_windows cannot be empty")
            matrix = np.array(rows, dtype=float)

        self._means = matrix.mean(axis=0)
        self._stds = np.where(matrix.std(axis=0) > 1e-6, matrix.std(axis=0), 1.0)
        self.model.fit(matrix)
        self._is_fitted = True
        return self

    def score_window(self, window: Union[Dict[str, Any], Sequence[float]]) -> Dict[str, Any]:
        if not self._is_fitted:
            self.fit()

        vec_list = extract_vector(window)
        vec = np.array([vec_list], dtype=float)
        pred = int(self.model.predict(vec)[0])
        raw_decision = float(self.model.decision_function(vec)[0])

        z_scores = np.abs((vec[0] - self._means) / self._stds)
        max_z = float(np.max(z_scores))
        sum_z = float(np.sum(z_scores)) or 1.0

        is_anomaly = bool(pred == -1 or max_z >= 4.0)
        attributions = {
            name: {
                "value": round(vec_list[idx], 3),
                "baseline_mean": round(float(self._means[idx]), 3),
                "z_score": round(float(z_scores[idx]), 2),
                "contribution_pct": round(float(z_scores[idx] / sum_z) * 100.0, 1),
            }
            for idx, name in enumerate(FEATURE_NAMES)
        }
        top_feature = max(FEATURE_NAMES, key=lambda n: attributions[n]["z_score"])

        # Deterministic confidence scaled from IsolationForest negative margin & max z-score
        margin = max(0.0, -raw_decision)
        if is_anomaly:
            confidence = round(min(0.99, max(0.65, 0.62 + margin * 1.4 + min(0.3, max_z * 0.02))), 3)
        else:
            confidence = round(min(0.99, max(0.70, 0.78 + max(0.0, raw_decision))), 3)

        if not is_anomaly:
            severity = "LOW"
        elif max_z >= 8.0 or vec_list[2] >= 10.0 or vec_list[0] >= 92.0:
            severity = "CRITICAL"
        elif max_z >= 5.0:
            severity = "HIGH"
        else:
            severity = "MEDIUM"

        reason = (
            f"Telemetry anomaly driven by {top_feature}={attributions[top_feature]['value']} "
            f"(z={attributions[top_feature]['z_score']}, baseline={attributions[top_feature]['baseline_mean']})"
            if is_anomaly
            else "Telemetry within expected CloudWatch baseline"
        )

        metadata = {}
        if isinstance(window, dict):
            for k in ("resource_id", "resource_type", "tenantId", "timestamp"):
                if k in window:
                    metadata[k] = window[k]

        return {
            **metadata,
            "is_anomaly": is_anomaly,
            "anomaly_score": round(raw_decision, 4),
            "confidence": confidence,
            "severity": severity,
            "top_contributor": top_feature,
            "feature_attributions": attributions,
            "vector": {name: vec_list[idx] for idx, name in enumerate(FEATURE_NAMES)},
            "reason": reason,
        }

    def detect_anomalies(
        self, windows: Iterable[Union[Dict[str, Any], Sequence[float]]]
    ) -> List[Dict[str, Any]]:
        if not self._is_fitted:
            self.fit()
        return [self.score_window(w) for w in windows]

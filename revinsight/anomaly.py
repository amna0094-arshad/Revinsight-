"""Anomaly detection over each metric's time series.

Two complementary methods:
- z-score: fast, interpretable, flags points far from the metric's own mean.
- Isolation Forest: model-based, catches multivariate/again shape anomalies.

A snapshot is flagged if either method fires. Only snapshots inside the current
reporting window are surfaced as anomalies, but detectors are fit on full history.
"""
import numpy as np
from sklearn.ensemble import IsolationForest
from . import db, config


def _severity(z: float) -> str:
    z = abs(z)
    if z >= 4:
        return "high"
    if z >= 3:
        return "medium"
    return "low"


def detect(snapshots: list[dict]) -> list[dict]:
    window_ids = {s["snapshot_id"] for s in snapshots}
    metric_ids = {s["metric_id"] for s in snapshots}
    anomalies = []

    for mid in metric_ids:
        hist = db.history_for_metric(mid)
        if len(hist) < 6:
            continue
        values = np.array([h["value"] for h in hist], dtype=float)
        mean, std = values.mean(), values.std(ddof=0)
        std = std or 1e-9

        z_scores = (values - mean) / std
        iso = IsolationForest(
            contamination=config.ISO_CONTAMINATION, random_state=42
        ).fit(values.reshape(-1, 1))
        iso_pred = iso.predict(values.reshape(-1, 1))  # -1 == outlier

        metric_name = next(s["metric_name"] for s in snapshots if s["metric_id"] == mid)
        for h, z, ip in zip(hist, z_scores, iso_pred):
            sid = h["snapshot_id"]
            if sid not in window_ids:
                continue
            z_hit = abs(z) >= config.ZSCORE_THRESHOLD
            iso_hit = ip == -1
            if not (z_hit or iso_hit):
                continue
            method = "zscore" if z_hit else "isolation_forest"
            direction = "above" if z > 0 else "below"
            anomalies.append({
                "snapshot_id": sid,
                "metric_id": mid,
                "metric_name": metric_name,
                "value": h["value"],
                "score": round(float(z), 3),
                "severity": _severity(z),
                "method": method,
                "is_planted_anomaly": h["is_planted_anomaly"],
                "description": (f"{metric_name} = {h['value']} is {abs(z):.1f}σ "
                                f"{direction} its historical mean ({mean:.1f})."),
            })
    return anomalies

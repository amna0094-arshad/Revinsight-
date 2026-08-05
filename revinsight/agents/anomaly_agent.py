"""Anomaly-Detector: flags outlier snapshots in the window."""
from ..anomaly import detect


def anomaly_node(state: dict) -> dict:
    anomalies = detect(state["snapshots"])
    return {
        "anomalies": anomalies,
        "log": state.get("log", []) + [f"anomaly: {len(anomalies)} flagged"],
    }

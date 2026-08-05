"""Evaluation harness.

Two measurements that make the project defensible:

1. Anomaly detection quality — precision / recall / F1 against the planted
   ground-truth anomalies in the synthetic dataset.
2. Verifier effectiveness — run a report with a deliberately injected wrong
   figure and confirm the verifier catches it, loops back, and lands at 100%
   groundedness.
"""
from datetime import date, timedelta
from . import db
from .anomaly import detect
from .graph import run_report


def eval_anomaly_detection(window_weeks: int = 8) -> dict:
    end = date.today().isoformat()
    start = (date.today() - timedelta(weeks=window_weeks)).isoformat()
    snaps = db.fetch_snapshots(start, end)

    actual = {s["snapshot_id"] for s in snaps if s["is_planted_anomaly"] == 1}
    predicted = {a["snapshot_id"] for a in detect(snaps)}

    tp = len(actual & predicted)
    fp = len(predicted - actual)
    fn = len(actual - predicted)
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    return {"tp": tp, "fp": fp, "fn": fn,
            "precision": round(precision, 3), "recall": round(recall, 3),
            "f1": round(f1, 3), "planted": len(actual), "flagged": len(predicted)}


def eval_verifier() -> dict:
    result = run_report(inject_error=True)
    return {
        "final_groundedness": result.get("groundedness"),
        "verifier_passed": result.get("verifier_passed"),
        "revisions_used": result.get("revision_count"),
        "caught_and_corrected": result.get("verifier_passed") and result.get("revision_count", 0) > 0,
    }


def run_all() -> dict:
    return {"anomaly_detection": eval_anomaly_detection(), "verifier": eval_verifier()}


if __name__ == "__main__":
    import json
    print(json.dumps(run_all(), indent=2))

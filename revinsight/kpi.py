"""Compute headline KPIs and period-over-period deltas from retrieved snapshots."""
from collections import defaultdict


def compute_kpis(snapshots: list[dict]) -> dict:
    """Return, per metric, the latest value + delta vs the prior period in-window."""
    by_metric = defaultdict(list)
    for s in snapshots:
        by_metric[s["metric_name"]].append(s)

    kpis = {}
    for name, rows in by_metric.items():
        rows = sorted(rows, key=lambda r: r["period_end"])
        latest = rows[-1]
        prev = rows[-2] if len(rows) > 1 else None
        delta_pct = None
        if prev and prev["value"]:
            delta_pct = round((latest["value"] - prev["value"]) / abs(prev["value"]) * 100, 2)
        kpis[name] = {
            "latest_value": latest["value"],
            "latest_snapshot_id": latest["snapshot_id"],
            "unit": latest["unit"],
            "category": latest["category"],
            "delta_pct_vs_prev": delta_pct,
        }
    return kpis

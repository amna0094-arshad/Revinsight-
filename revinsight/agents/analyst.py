"""Analyst: computes KPIs and period-over-period deltas."""
from ..kpi import compute_kpis


def analyst_node(state: dict) -> dict:
    kpis = compute_kpis(state["snapshots"])
    return {
        "kpis": kpis,
        "log": state.get("log", []) + [f"analyst: {len(kpis)} KPIs computed"],
    }

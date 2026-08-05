"""Retriever: tool-calls the data layer to pull snapshots for the window.

The DB access here stands in for the connector tools (HubSpot, Sheets, billing).
Swapping in a live connector means replacing db.fetch_snapshots with a real API
call that writes into metric_snapshot — the rest of the graph is unchanged.
"""
from .. import db


def retriever_node(state: dict) -> dict:
    snaps = db.fetch_snapshots(state["window_start"], state["window_end"])
    return {
        "snapshots": snaps,
        "log": state.get("log", []) + [f"retriever: {len(snaps)} snapshots"],
    }

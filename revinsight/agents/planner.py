"""Planner: decides the reporting window and scope for the run.

Kept deliberately simple/deterministic. In a real deployment this is where an
LLM would translate a natural-language ask ("summarize last month, focus on
retention") into a concrete scope.
"""
from datetime import date, timedelta


def planner_node(state: dict) -> dict:
    weeks = state.get("window_weeks", 8)
    end = state.get("window_end") or date.today().isoformat()
    start = state.get("window_start") or (
        date.fromisoformat(end) - timedelta(weeks=weeks)
    ).isoformat()
    return {
        "window_start": start,
        "window_end": end,
        "scope": state.get("scope", "all_metrics"),
        "log": state.get("log", []) + [f"planner: window {start} → {end}"],
    }

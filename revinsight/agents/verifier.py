"""Verifier: the grounding gate.

For every Claim in the draft, it re-fetches the referenced snapshot from the
source of truth and checks the asserted figure matches within tolerance. Any
mismatch fails the report and produces feedback that routes back to the writer.

This is intentionally code-based rather than LLM-based: checking numbers against
their source is exactly the kind of task that must be deterministic, and it is
the core reason a hiring manager can trust the output.
"""
from .. import db, config
from ..models import Report


def _true_value(snapshot_id: int):
    with db.cursor() as cur:
        cur.execute("SELECT value FROM metric_snapshot WHERE snapshot_id = ?", (snapshot_id,))
        row = cur.fetchone()
        return row["value"] if row else None


def verifier_node(state: dict) -> dict:
    report = Report(**state["report"])
    problems = []
    checked = 0
    for c in report.claims:
        truth = _true_value(c.snapshot_id)
        checked += 1
        if truth is None:
            problems.append(f"{c.metric_name}: snapshot #{c.snapshot_id} not found in source.")
            continue
        denom = abs(truth) or 1e-9
        if abs(c.value - truth) / denom > config.NUMERIC_TOLERANCE:
            problems.append(
                f"{c.metric_name}: report says {c.value} but source snapshot "
                f"#{c.snapshot_id} = {truth}."
            )

    passed = len(problems) == 0
    grounded = (checked - len(problems)) / checked if checked else 1.0
    revision = state.get("revision_count", 0) + (0 if passed else 1)
    return {
        "verifier_passed": passed,
        "verifier_feedback": None if passed else " ".join(problems),
        "groundedness": round(grounded, 3),
        "revision_count": revision,
        "log": state.get("log", []) + [
            f"verifier: {'PASS' if passed else 'FAIL'} "
            f"({checked - len(problems)}/{checked} grounded)"
        ],
    }

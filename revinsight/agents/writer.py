"""Report-Writer: composes a structured Report from KPIs and anomalies.

Every Claim is bound to the snapshot_id and value it is based on, so the
Verifier can check it. The headline text comes from the LLM (real or mock);
the *figures* always come from the analysis payload, never invented.

If the state carries `inject_error` (used to demonstrate the verifier), the
first draft deliberately corrupts one figure. On a revision triggered by
verifier feedback, the writer regenerates from ground truth, so the loop
converges.
"""
from ..models import Report, Claim, Recommendation
from ..llm import NarrativeLLM

_llm = NarrativeLLM()

_REC_TEMPLATES = {
    "churn_rate": ("Investigate the churn spike: pull cancellation reasons and "
                   "flag at-risk accounts for CS outreach.", "high"),
    "refunds": ("Review refunds this period with billing to rule out a pricing "
                "or fulfillment issue.", "high"),
    "new_leads": ("Check campaign/traffic sources for the lead drop before "
                  "reallocating spend.", "medium"),
    "pipeline_value": ("Audit stalled deals dragging pipeline value; confirm "
                       "forecast still holds.", "medium"),
    "activation_rate": ("Examine onboarding funnel for the activation dip.", "medium"),
}


def _rec_for(metric_name: str, snapshot_id: int) -> Recommendation:
    text, prio = _REC_TEMPLATES.get(
        metric_name,
        (f"Review {metric_name} against target and confirm the movement is expected.",
         "medium"),
    )
    return Recommendation(text=text, priority=prio, anomaly_snapshot_id=snapshot_id)


def writer_node(state: dict) -> dict:
    kpis = state["kpis"]
    anomalies = state.get("anomalies", [])
    feedback = state.get("verifier_feedback")
    revising = state.get("revision_count", 0) > 0
    inject = state.get("inject_error", False) and not revising

    headline = _llm.write_headline(kpis, anomalies, feedback)

    claims: list[Claim] = []
    for name, k in kpis.items():
        delta = k["delta_pct_vs_prev"]
        delta_txt = "" if delta is None else f" ({delta:+.1f}% vs prior period)"
        claims.append(Claim(
            metric_name=name,
            snapshot_id=k["latest_snapshot_id"],
            value=k["latest_value"],
            text=f"{name} is {k['latest_value']} {k['unit']}{delta_txt}.",
        ))

    # deliberately corrupt one figure on the first draft when demonstrating the verifier
    if inject and claims:
        bad = claims[0]
        claims[0] = Claim(metric_name=bad.metric_name, snapshot_id=bad.snapshot_id,
                          value=round(bad.value * 1.5 + 7, 2),
                          text=f"{bad.metric_name} is {round(bad.value * 1.5 + 7, 2)} "
                               f"{kpis[bad.metric_name]['unit']}.")

    recs = [_rec_for(a["metric_name"], a["snapshot_id"])
            for a in sorted(anomalies, key=lambda x: -abs(x["score"]))[:4]]

    report = Report(headline=headline, claims=claims, recommendations=recs)
    return {
        "report": report.model_dump(),
        "log": state.get("log", []) + [
            f"writer: draft with {len(claims)} claims"
            + (" (error injected)" if inject else "")
        ],
    }

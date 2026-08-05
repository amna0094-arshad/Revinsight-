"""Assemble the agents into a LangGraph state graph.

    planner → retriever → analyst → anomaly → writer → verifier
                                                  ▲          │
                                                  └──fail────┘   (until MAX_REVISIONS)
                                                             │ pass / exhausted
                                                             ▼
                                                          persist → END
"""
from datetime import datetime, timezone
from typing import TypedDict, Optional
from langgraph.graph import StateGraph, START, END

from . import db, config
from .models import Report
from .agents.planner import planner_node
from .agents.retriever import retriever_node
from .agents.analyst import analyst_node
from .agents.anomaly_agent import anomaly_node
from .agents.writer import writer_node
from .agents.verifier import verifier_node


class RunState(TypedDict, total=False):
    trigger_type: str
    window_weeks: int
    window_start: str
    window_end: str
    scope: str
    inject_error: bool
    snapshots: list
    kpis: dict
    anomalies: list
    report: dict
    verifier_passed: bool
    verifier_feedback: Optional[str]
    groundedness: float
    revision_count: int
    run_id: int
    report_id: int
    log: list


def _persist_node(state: dict) -> dict:
    now = datetime.now(timezone.utc).isoformat()
    report = Report(**state["report"])
    with db.cursor() as cur:
        cur.execute(
            """INSERT INTO agent_run(trigger_type,window_start,window_end,status,started_at,finished_at)
               VALUES (?,?,?,?,?,?)""",
            (state.get("trigger_type", "on_demand"), state["window_start"],
             state["window_end"], "completed", now, now),
        )
        run_id = cur.lastrowid
        cur.execute(
            "INSERT INTO report(run_id,summary_text,created_at) VALUES (?,?,?)",
            (run_id, report.summary_text(), now),
        )
        report_id = cur.lastrowid
        for a in state.get("anomalies", []):
            cur.execute(
                """INSERT INTO anomaly(snapshot_id,run_id,severity,method,score,description)
                   VALUES (?,?,?,?,?,?)""",
                (a["snapshot_id"], run_id, a["severity"], a["method"], a["score"], a["description"]),
            )
        for r in report.recommendations:
            cur.execute(
                "INSERT INTO recommendation(report_id,anomaly_id,text,priority) VALUES (?,?,?,?)",
                (report_id, None, r.text, r.priority),
            )
    return {"run_id": run_id, "report_id": report_id,
            "log": state.get("log", []) + [f"persist: run #{run_id}, report #{report_id}"]}


def _after_verifier(state: dict) -> str:
    if state.get("verifier_passed") or state.get("revision_count", 0) >= config.MAX_REVISIONS:
        return "persist"
    return "writer"


def build_graph():
    g = StateGraph(RunState)
    g.add_node("planner", planner_node)
    g.add_node("retriever", retriever_node)
    g.add_node("analyst", analyst_node)
    g.add_node("anomaly", anomaly_node)
    g.add_node("writer", writer_node)
    g.add_node("verifier", verifier_node)
    g.add_node("persist", _persist_node)

    g.add_edge(START, "planner")
    g.add_edge("planner", "retriever")
    g.add_edge("retriever", "analyst")
    g.add_edge("analyst", "anomaly")
    g.add_edge("anomaly", "writer")
    g.add_edge("writer", "verifier")
    g.add_conditional_edges("verifier", _after_verifier,
                            {"writer": "writer", "persist": "persist"})
    g.add_edge("persist", END)
    return g.compile()


def run_report(trigger_type="on_demand", window_weeks=8, inject_error=False) -> dict:
    graph = build_graph()
    init: RunState = {
        "trigger_type": trigger_type,
        "window_weeks": window_weeks,
        "inject_error": inject_error,
        "revision_count": 0,
        "log": [],
    }
    return graph.invoke(init)

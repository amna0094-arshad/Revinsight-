# RevInsight

**An autonomous multi-source RevOps reporting & anomaly-detection agent.**

RevInsight compiles revenue-operations briefs the way an analyst would: it pulls
metrics from multiple sources, computes KPIs, detects anomalies, writes a cited
narrative, and — critically — **verifies every figure against the source data
before the report is allowed out.** It is built as a [LangGraph](https://langchain-ai.github.io/langgraph/)
multi-agent graph.

Unlike a dashboard (which shows numbers) or a no-code pipeline (which moves
numbers), RevInsight *interprets* them and stands behind them with a grounding check.

---

## Why the design looks the way it does

Two choices are what make this an engineering project rather than a prompt:

1. **A code-based Verifier agent** re-fetches every claimed figure from the
   source of truth and fails the report on any mismatch, looping back to the
   writer. This is the standard objection to LLM reporting — fabricated numbers —
   answered directly and deterministically.
2. **An evaluation harness** measures anomaly-detection precision/recall against
   planted ground-truth anomalies, and proves the verifier catches an injected
   error.

It also runs **fully offline with no API keys** (deterministic mock writer), and
transparently upgrades to a real LLM when a key is present — so it is trivial to
grade and demo, and real when deployed.

---

## Architecture

```mermaid
flowchart LR
    T([Trigger]) --> P[Planner]
    P --> R[Retriever] --> A[Analyst] --> AN[Anomaly-Detector] --> W[Report-Writer] --> V{Verifier}
    V -- pass --> H[Human Review] --> D([Deliver])
    V -- fail: re-draft --> W
    R -.tool-calls.-> SRC[(CRM · Sheets · Analytics · Billing)]
```

Each agent has a single responsibility and passes state through the graph. The
Verifier is a conditional gate: unsupported figures route back to the writer
(up to `MAX_REVISIONS`) before the brief reaches a human.

The data model (see `revinsight/schema.sql`) mirrors the ERD in the project
proposal: `data_source`, `metric`, `metric_snapshot`, `agent_run`, `report`,
`anomaly`, `recommendation`.

---

## Quickstart

```bash
# 1. install
pip install -r requirements.txt

# 2. generate the synthetic RevOps dataset (with planted anomalies)
python run.py seed

# 3. run the agent graph and print the brief
python run.py report

# watch the verifier catch a deliberately wrong figure and self-correct:
python run.py report --inject

# 4. evaluation: anomaly precision/recall + verifier check
python run.py evaluate

# 5. review UI (human-in-the-loop approval)
streamlit run revinsight/app.py

# scheduled weekly runs
python -m revinsight.scheduler
```

No API keys are required for any of the above. To use a real model instead of
the offline writer, copy `.env.example` to `.env`, add `OPENAI_API_KEY` or
`ANTHROPIC_API_KEY`, and `pip install langchain-openai` (or `langchain-anthropic`).

---

## Results (offline mode, seed=42)

| Check | Result |
|---|---|
| Anomaly detection — precision | 1.00 |
| Anomaly detection — recall | 0.80 |
| Anomaly detection — F1 | 0.89 |
| Verifier catches injected error | ✅ (fails at 9/10, recovers to 10/10 after 1 revision) |
| Final report groundedness | 100% |

Recall is intentionally not gamed to 1.0 — a couple of milder planted shocks are
missed, which is the honest behaviour of the detector at these thresholds.

Run `python -m pytest` to reproduce (3 tests covering the pipeline, the verifier
loop, and detection quality).

---

## Project structure

```
revinsight/
├── run.py                     # CLI: seed | report | evaluate
├── requirements.txt
├── .env.example
├── revinsight/
│   ├── schema.sql             # ERD as DDL
│   ├── config.py              # tunables + env overrides
│   ├── db.py                  # SQLite access layer
│   ├── seed_data.py           # synthetic data + planted ground-truth anomalies
│   ├── models.py              # Pydantic Report / Claim / Recommendation
│   ├── llm.py                 # provider-agnostic LLM + offline fallback
│   ├── kpi.py                 # KPI + delta computation
│   ├── anomaly.py             # z-score + Isolation Forest
│   ├── graph.py               # LangGraph assembly + persistence
│   ├── evaluate.py            # precision/recall + verifier eval
│   ├── app.py                 # Streamlit review UI
│   ├── scheduler.py           # APScheduler stub
│   └── agents/                # planner, retriever, analyst, anomaly, writer, verifier
└── tests/
    └── test_pipeline.py
```

---

## Extending to live data

The Retriever agent calls `db.fetch_snapshots`, which stands in for connector
tools. To go live, write a connector that pulls from an API (Google Sheets is the
easiest first integration; HubSpot next) and inserts rows into `metric_snapshot`.
Nothing else in the graph changes — the Analyst, Anomaly-Detector, Writer, and
Verifier are all source-agnostic.

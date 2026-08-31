"""Streamlit review UI — the human-in-the-loop gate.

    streamlit run revinsight/app.py

Runs the agent graph on demand, shows the brief, the anomalies, and the agent
trace, and lets a reviewer approve (which stamps approved_by on the report).
"""
import os
import sys

# Make the project root importable regardless of where Streamlit launches from.
# `streamlit run` only puts the *script's* folder on sys.path, not the folder
# that contains the `revinsight` package, so we add it explicitly.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import datetime as dt

import pandas as pd
import streamlit as st

from revinsight.graph import run_report
from revinsight.models import Report
from revinsight.llm import provider_in_use
from revinsight import db
from revinsight.seed_data import seed


@st.cache_resource
def _ensure_seeded():
    """On a fresh environment (e.g. Streamlit Cloud) the DB doesn't exist yet.
    Build tables and seed synthetic data once per server start."""
    try:
        db.init_db(reset=False)
        with db.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS n FROM metric_snapshot")
            n = cur.fetchone()["n"]
        if n == 0:
            seed(reset=True)
    except Exception:
        seed(reset=True)
    return True


_ensure_seeded()

st.set_page_config(page_title="RevInsight", layout="wide")
st.title("RevInsight — RevOps Reporting Agent")
st.caption(f"LLM provider in use: **{provider_in_use()}** "
           "(set OPENAI_API_KEY or ANTHROPIC_API_KEY to switch from offline mode)")

with st.sidebar:
    st.header("Run a report")
    weeks = st.slider("Reporting window (weeks)", 4, 16, 8)
    inject = st.checkbox("Inject a wrong figure (verifier demo)", value=False)
    go = st.button("Generate brief", type="primary")

if go:
    with st.spinner("Running agent graph…"):
        st.session_state.result = run_report(window_weeks=weeks, inject_error=inject)

result = st.session_state.get("result")
if not result:
    st.info("Use the sidebar to generate a brief.")
    st.stop()

report = Report(**result["report"])

c1, c2, c3 = st.columns(3)
c1.metric("Groundedness", f"{result.get('groundedness', 0) * 100:.0f}%")
c2.metric("Verifier", "PASS" if result.get("verifier_passed") else "FAIL")
c3.metric("Revisions", result.get("revision_count", 0))

st.subheader(report.headline)

left, right = st.columns([3, 2])
with left:
    st.markdown("**Findings**")
    for claim in report.claims:
        st.write(f"- {claim.text}  \n  ↳ *grounded in snapshot #{claim.snapshot_id}*")
    st.markdown("**Recommended actions**")
    for r in report.recommendations:
        st.write(f"- `{r.priority}` {r.text}")

with right:
    st.markdown("**Anomalies flagged**")
    anoms = result.get("anomalies", [])
    if anoms:
        df = pd.DataFrame(anoms)[["metric_name", "value", "score", "severity", "method"]]
        st.dataframe(df, hide_index=True, use_container_width=True)
    else:
        st.write("None.")
    with st.expander("Agent trace"):
        for line in result["log"]:
            st.text(line)

st.divider()
reviewer = st.text_input("Reviewer name", value="")
if st.button("Approve & sign off", disabled=not reviewer):
    with db.cursor() as cur:
        cur.execute("UPDATE report SET approved_by=? WHERE report_id=?",
                    (reviewer, result["report_id"]))
    st.success(f"Report #{result['report_id']} approved by {reviewer} "
               f"at {dt.datetime.now():%H:%M}.")
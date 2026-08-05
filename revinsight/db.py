"""Thin SQLite access layer."""
import sqlite3
from contextlib import contextmanager
from . import config


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def cursor():
    conn = connect()
    try:
        yield conn.cursor()
        conn.commit()
    finally:
        conn.close()


def init_db(reset: bool = False) -> None:
    """Create tables. If reset, drop everything first."""
    schema = config.SCHEMA_PATH.read_text()
    with cursor() as cur:
        if reset:
            for tbl in ["recommendation", "anomaly", "report", "agent_run",
                        "metric_snapshot", "metric", "data_source"]:
                cur.execute(f"DROP TABLE IF EXISTS {tbl}")
        cur.executescript(schema)


def fetch_snapshots(window_start: str, window_end: str):
    """All snapshots whose period falls inside the reporting window, joined to metric/source."""
    with cursor() as cur:
        cur.execute(
            """
            SELECT s.snapshot_id, s.value, s.period_start, s.period_end, s.is_planted_anomaly,
                   m.metric_id, m.name AS metric_name, m.unit, m.category,
                   ds.source_id, ds.name AS source_name, ds.type AS source_type
            FROM metric_snapshot s
            JOIN metric m       ON m.metric_id = s.metric_id
            JOIN data_source ds ON ds.source_id = s.source_id
            WHERE s.period_end >= ? AND s.period_end <= ?
            ORDER BY m.name, s.period_end
            """,
            (window_start, window_end),
        )
        return [dict(r) for r in cur.fetchall()]


def history_for_metric(metric_id: int):
    """Full time series for one metric (used to fit anomaly detectors)."""
    with cursor() as cur:
        cur.execute(
            """
            SELECT snapshot_id, value, period_end, is_planted_anomaly
            FROM metric_snapshot WHERE metric_id = ? ORDER BY period_end
            """,
            (metric_id,),
        )
        return [dict(r) for r in cur.fetchall()]

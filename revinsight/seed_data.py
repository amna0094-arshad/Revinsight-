"""Generate a realistic synthetic RevOps dataset with planted anomalies.

The planted anomalies carry a ground-truth flag (is_planted_anomaly) so the
evaluation harness can measure detection precision / recall.
"""
import random
from datetime import date, timedelta
from . import db

random.seed(42)  # reproducible dataset

SOURCES = [
    (1, "HubSpot CRM",        "crm"),
    (2, "GA4 Product",        "analytics"),
    (3, "Finance Sheet",      "spreadsheet"),
    (4, "Stripe Billing",     "billing"),
]

# name, unit, category, baseline, weekly_noise, trend_per_week, source_id
METRICS = [
    ("new_leads",            "count",    "acquisition", 320,  22,   1.5, 1),
    ("mql_to_sql_rate",      "ratio",    "pipeline",    0.34, 0.02, 0.0, 1),
    ("pipeline_value",       "currency", "revenue",     185000, 9000, 1200, 1),
    ("won_deals",            "count",    "revenue",     28,   3,    0.2, 1),
    ("avg_deal_cycle_days",  "days",     "pipeline",    41,   2,   -0.1, 1),
    ("trial_signups",        "count",    "acquisition", 210,  18,   2.0, 2),
    ("activation_rate",      "ratio",    "retention",   0.52, 0.03, 0.0, 2),
    ("mrr",                  "currency", "revenue",     94000, 2500, 900, 4),
    ("churn_rate",           "ratio",    "retention",   0.031, 0.004, 0.0, 4),
    ("refunds",              "count",    "revenue",     9,    2,    0.0, 4),
]

WEEKS = 26  # ~6 months of weekly snapshots


def _clamp(v, lo=0.0):
    return max(lo, v)


def seed(reset: bool = True) -> dict:
    db.init_db(reset=reset)
    with db.cursor() as cur:
        for sid, name, typ in SOURCES:
            cur.execute(
                "INSERT INTO data_source(source_id,name,type,auth_ref) VALUES (?,?,?,?)",
                (sid, name, typ, f"cred::{typ}"),
            )
        for mid, (name, unit, category, *_rest, _src) in enumerate(METRICS, start=1):
            cur.execute(
                "INSERT INTO metric(metric_id,name,unit,category) VALUES (?,?,?,?)",
                (mid, name, unit, category),
            )

    start = date.today() - timedelta(weeks=WEEKS)
    planted = 0
    total = 0
    rows = []
    for mid, (name, unit, category, base, noise, trend, sid) in enumerate(METRICS, start=1):
        # decide up front which weeks (in the most recent third) get an injected anomaly
        anomaly_weeks = set(random.sample(range(WEEKS - 8, WEEKS), k=1))
        for w in range(WEEKS):
            ps = start + timedelta(weeks=w)
            pe = ps + timedelta(days=6)
            value = base + trend * w + random.gauss(0, noise)
            is_anom = 0
            if w in anomaly_weeks:
                # inject a directional shock (churn/refunds spike up, others often drop)
                direction = 1 if name in ("churn_rate", "refunds", "avg_deal_cycle_days") else -1
                shock = direction * random.uniform(3.5, 5.0) * noise
                value += shock
                is_anom = 1
                planted += 1
            value = round(_clamp(value), 4)
            rows.append((mid, sid, value, ps.isoformat(), pe.isoformat(),
                         date.today().isoformat(), is_anom))
            total += 1

    with db.cursor() as cur:
        cur.executemany(
            """INSERT INTO metric_snapshot
               (metric_id,source_id,value,period_start,period_end,captured_at,is_planted_anomaly)
               VALUES (?,?,?,?,?,?,?)""",
            rows,
        )
    return {"sources": len(SOURCES), "metrics": len(METRICS),
            "snapshots": total, "planted_anomalies": planted, "weeks": WEEKS}


if __name__ == "__main__":
    stats = seed()
    print("Seeded:", stats)

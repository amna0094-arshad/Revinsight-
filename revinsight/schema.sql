-- RevInsight schema — mirrors the ERD in the project proposal.

CREATE TABLE IF NOT EXISTS data_source (
    source_id   INTEGER PRIMARY KEY,
    name        TEXT NOT NULL,
    type        TEXT NOT NULL,          -- crm | analytics | spreadsheet | billing
    auth_ref    TEXT                    -- reference to a credential, never a raw secret
);

CREATE TABLE IF NOT EXISTS metric (
    metric_id   INTEGER PRIMARY KEY,
    name        TEXT NOT NULL UNIQUE,
    unit        TEXT NOT NULL,          -- count | ratio | currency | days
    category    TEXT NOT NULL           -- acquisition | pipeline | revenue | retention
);

CREATE TABLE IF NOT EXISTS metric_snapshot (
    snapshot_id   INTEGER PRIMARY KEY,
    metric_id     INTEGER NOT NULL REFERENCES metric(metric_id),
    source_id     INTEGER NOT NULL REFERENCES data_source(source_id),
    value         REAL NOT NULL,
    period_start  TEXT NOT NULL,        -- ISO date
    period_end    TEXT NOT NULL,        -- ISO date
    captured_at   TEXT NOT NULL,
    is_planted_anomaly INTEGER NOT NULL DEFAULT 0  -- ground truth for the eval harness
);

CREATE TABLE IF NOT EXISTS agent_run (
    run_id        INTEGER PRIMARY KEY,
    trigger_type  TEXT NOT NULL,        -- scheduled | on_demand
    window_start  TEXT NOT NULL,
    window_end    TEXT NOT NULL,
    status        TEXT NOT NULL,        -- running | completed | failed
    started_at    TEXT NOT NULL,
    finished_at   TEXT
);

CREATE TABLE IF NOT EXISTS report (
    report_id     INTEGER PRIMARY KEY,
    run_id        INTEGER NOT NULL REFERENCES agent_run(run_id),
    summary_text  TEXT NOT NULL,
    created_at    TEXT NOT NULL,
    approved_by   TEXT                  -- set on human approval
);

CREATE TABLE IF NOT EXISTS anomaly (
    anomaly_id    INTEGER PRIMARY KEY,
    snapshot_id   INTEGER NOT NULL REFERENCES metric_snapshot(snapshot_id),
    run_id        INTEGER NOT NULL REFERENCES agent_run(run_id),
    severity      TEXT NOT NULL,        -- low | medium | high
    method        TEXT NOT NULL,        -- zscore | isolation_forest
    score         REAL NOT NULL,
    description   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS recommendation (
    rec_id        INTEGER PRIMARY KEY,
    report_id     INTEGER NOT NULL REFERENCES report(report_id),
    anomaly_id    INTEGER REFERENCES anomaly(anomaly_id),  -- nullable: general recs allowed
    text          TEXT NOT NULL,
    priority      TEXT NOT NULL         -- low | medium | high
);

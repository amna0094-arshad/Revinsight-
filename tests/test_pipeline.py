"""End-to-end and component tests."""
import pytest
from revinsight.seed_data import seed
from revinsight.graph import run_report
from revinsight.evaluate import eval_anomaly_detection
from revinsight.models import Report


@pytest.fixture(scope="module", autouse=True)
def dataset():
    seed(reset=True)


def test_report_runs_and_is_grounded():
    result = run_report(window_weeks=8)
    assert result["verifier_passed"] is True
    assert result["groundedness"] == 1.0
    report = Report(**result["report"])
    assert len(report.claims) > 0
    # every claim must carry a real snapshot id
    assert all(c.snapshot_id > 0 for c in report.claims)


def test_verifier_catches_injected_error():
    result = run_report(window_weeks=8, inject_error=True)
    # it must have needed at least one revision, then recovered to fully grounded
    assert result["revision_count"] >= 1
    assert result["verifier_passed"] is True
    assert result["groundedness"] == 1.0


def test_anomaly_detection_recall():
    m = eval_anomaly_detection(window_weeks=8)
    # planted anomalies are strong shocks; we expect solid recall and no false alarms
    assert m["recall"] >= 0.7
    assert m["precision"] >= 0.8
    assert m["planted"] > 0

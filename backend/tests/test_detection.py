from datetime import datetime, timedelta

import numpy as np
import pytest
from scipy.sparse import csr_matrix

from app.models import LogEvent, ModelRun
from app.services.detection import run_detection, score_events
from app.services.features import build_feature_matrix
from app.services.ingestion import ingest_uploaded_file
from app.services.rules import rule_matches


def event(index, minutes, **overrides):
    data = {
        "id": index, "timestamp": datetime(2026, 3, 10, 12) + timedelta(minutes=minutes),
        "created_at": datetime(2026, 3, 10, 12), "event_type": "login_failure", "source": "ssh",
        "user": "alice", "hostname": "test-auth", "ip_address": "192.0.2.5", "message": "synthetic",
    }
    return LogEvent(**(data | overrides))


def test_feature_window_missing_identity_and_observed_novelty():
    values = [
        event(4, 31, ip_address=None, user=None, hostname=None),
        event(3, 31, ip_address="192.0.2.6"),
        event(2, 30),
        event(1, 0),
        event(5, 0, timestamp=None, timestamp_issue="missing"),
    ]
    _, contexts, features = build_feature_matrix(values)
    assert [item.id for item, _ in contexts] == [1, 2, 3, 4, 5]
    assert [row["failed_user_30m"] for _, row in contexts] == [1, 2, 2, 0, 0]
    assert [row["new_user_ip"] for _, row in contexts] == [0, 0, 1, 0, 0]
    assert "timestamp_problem" in features


@pytest.mark.parametrize("model", ["isolation_forest", "lof"])
def test_scoring_reproducibility_and_small_neighborhood(model):
    matrix = csr_matrix([[0.0], [1.0], [2.0], [100.0]])
    scores, outliers = score_events(matrix, model, 0.25)
    repeat, repeated_outliers = score_events(matrix, model, 0.25)
    np.testing.assert_array_equal(scores, repeat)
    np.testing.assert_array_equal(outliers, repeated_outliers)
    assert scores[-1] > scores[0]
    assert outliers.tolist() == [False, False, False, True]


def test_empty_and_constant_batch(db):
    result = run_detection(db)
    assert result["model_run_id"] is None
    ingest_uploaded_file(db, "flat.log", b"event_type=access message=synthetic\n" * 10)
    result = run_detection(db, threshold=0)
    assert result["ai_alerts_created"] == 0
    assert db.get(ModelRun, result["model_run_id"]).metrics["flagged_events"] == 0


def test_rule_windows_require_timestamps_and_matching_identity():
    events = [event(i, i) for i in range(1, 7)]
    events += [event(7, 7, ip_address=None), event(8, 8, timestamp=None)]
    assert [(item.id, name) for item, name, *_ in rule_matches(events)] == [
        (5, "failed_login_spike"), (6, "failed_login_spike")
    ]


def test_model_run_snapshot_gaps_and_alert_triage(client):
    names = [entry["name"] for entry in client.get("/api/demo/datasets").json()["datasets"]]
    assert len(names) == 6
    brute = next(name for name in names if name.startswith("brute"))
    assert client.post(f"/api/demo/load/{brute}").json()["parsed_events"] == 8
    first = client.post("/api/detection/run", json={}).json()
    assert first["model_run_id"] is None and first["rule_alerts_created"] == 10
    assert client.get("/api/analysis/missed-attacks").json()["model_run_id"] is None
    for name in names:
        assert client.post(f"/api/demo/load/{name}").status_code == 200
    assert client.get("/api/dashboard").json()["total_logs"] == 49

    run = client.post("/api/detection/run", json={}).json()
    repeat = client.post("/api/detection/run", json={}).json()
    assert repeat["reused"] and repeat["model_run_id"] == run["model_run_id"]
    assert repeat["ai_alerts_created"] == repeat["rule_alerts_created"] == 0
    gaps = client.get("/api/analysis/missed-attacks").json()
    assert gaps["model_run_id"] == run["model_run_id"] and gaps["results"]
    assert gaps["unscored_rule_events"] == 0

    result = client.post("/api/detection/run", json={"model_type": "lof", "mode": "ml"}).json()
    assert result["model_run_id"] != run["model_run_id"]
    summary = client.get("/api/detection/summary").json()["runs"]
    assert [item["model_type"] for item in summary] == ["lof", "isolation_forest"]
    assert all(item["metrics"]["flagged_events"] > 0 for item in summary)
    assert "event_scores" not in summary[0]["metrics"]
    assert client.get("/api/analysis/missed-attacks").json()["model_run_id"] == result["model_run_id"]

    alerts = client.get("/api/alerts", params={"alert_type": "rule", "user": "admin1"}).json()
    [alert] = alerts
    path = f"/api/alerts/{alert['id']}"
    updated = client.patch(path, json={"status": "false_positive", "notes": "Planned maintenance", "analyst_note": "Reviewed source"}).json()
    assert updated["status"] == "false_positive"
    detail = client.get(path).json()
    assert detail["notes"] == "Planned maintenance" and detail["analyst_notes"][0]["note"] == "Reviewed source"
    assert detail["event"]["raw_log"].startswith("2026-03-10")
    timeline = client.get(f"{path}/timeline?window_minutes=30").json()
    assert len(timeline["events"]) == 10
    assert timeline["events"][-1]["id"] == detail["event_id"]
    assert {item["user"] for item in timeline["events"]} == {"admin1"}
    assert client.get("/api/alerts/9999/timeline").status_code == 404
    assert client.get(f"{path}/timeline?window_minutes=0").status_code == 422
    assert client.patch(path, json={"status": "unrecognized"}).status_code == 422
    assert client.post("/api/detection/run", json={"contamination": 0.9}).status_code == 422


def test_timeline_does_not_match_missing_identity(client):
    data = b"".join([
        b"timestamp=2026-03-10T01:00:00 source=ssh user=alice event_type=login_success\n",
        b"timestamp=2026-03-10T01:01:00 source=app user=bob event_type=access\n",
        b"timestamp=2026-03-10T01:02:00 source=app user=alice event_type=access\n",
    ])
    assert client.post("/api/logs/upload", files={"file": ("timeline.log", data)}).status_code == 200
    assert client.post("/api/detection/run", json={"mode": "rules"}).json()["rule_alerts_created"] == 1
    [alert] = client.get("/api/alerts").json()
    timeline = client.get(f"/api/alerts/{alert['id']}/timeline").json()
    assert [item["user"] for item in timeline["events"]] == ["alice", "alice"]


def test_detection_limit_keeps_database_unchanged(client, monkeypatch):
    from app.services import detection

    monkeypatch.setattr(detection, "MAX_DETECTION_EVENTS", 2)
    assert client.post("/api/demo/load/unusual_login_ip.jsonl").status_code == 200
    response = client.post("/api/detection/run", json={})
    assert response.status_code == 422
    assert client.get("/api/alerts").json() == []
    assert client.get("/api/detection/summary").json()["runs"] == []

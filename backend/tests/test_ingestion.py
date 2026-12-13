import hashlib
from datetime import datetime

import pytest

from app.services.parsing import IngestionError, normalize_rows, parse_file_content


@pytest.mark.parametrize(("filename", "content", "raw", "message"), [
    ("test.csv", b'timestamp,message,user\r\n2026-03-10T09:00:00,"alpha\r\nbeta",alice\r\n',
     '2026-03-10T09:00:00,"alpha\r\nbeta",alice', "alpha\r\nbeta"),
    ("test.ndjson", b' {"message": "alpha", "raw_log": "ignore me"} ', ' {"message": "alpha", "raw_log": "ignore me"} ', "alpha"),
    ("test.log", b'timestamp= user=alice message="alpha beta"', 'timestamp= user=alice message="alpha beta"', "alpha beta"),
])
def test_raw_records_and_normalization(filename, content, raw, message):
    _, rows, metadata = parse_file_content(content, filename)
    [event] = normalize_rows(rows, "auto")
    assert metadata["malformed_rows"] == 0
    assert event["raw_log"] == raw
    assert event["message"] == message


@pytest.mark.parametrize(("filename", "content"), [
    ("empty.csv", b"timestamp,message\n"),
    ("empty.jsonl", b"\n"),
    ("empty.log", b""),
    ("bad.csv", b'time,message\nnow,"unterminated'),
    ("bad.csv", b"time,time\n1,2"),
    ("invalid.log", b"\xff\xfe"),
    ("unsupported.exe", b"abcd"),
])
def test_invalid_files(filename, content):
    with pytest.raises(IngestionError):
        parse_file_content(content, filename)


def test_malformed_records_are_retained():
    _, rows, metadata = parse_file_content(b'[]\n{bad}\n{"n":1e999}\n{"user":[],"action":"login_failure"}', "logs.jsonl")
    events = normalize_rows(rows, "auto")
    assert metadata["malformed_rows"] == 3
    assert [row["raw_log"] for row in events[:3]] == ["[]", "{bad}", '{"n":1e999}']
    assert all(row["ingest_error"] for row in events[:3])
    assert events[3]["user"] is None
    assert events[3]["event_type"] == "login_failure"
    for filename, content in [("bad.csv", b"time,msg\n2026-03-10\n"), ("bad.txt", b"bad input")]:
        _, rows, metadata = parse_file_content(content, filename)
        assert metadata["malformed_rows"] == 1
        assert normalize_rows(rows, "auto")[0]["ingest_error"]


def test_timestamp_integrity_and_explicit_fields():
    content = b'\n'.join([
        b'{"timestamp":"2026-03-10T10:00:00+01:00","event_type":"login_success","severity":"critical"}',
        b'{"timestamp":"2026-03-10T09:00:00Z"}',
        b'{"timestamp":"bad"}',
        b'{"timestamp":"2026-03-10T08:59:00"}',
        b'{}',
    ])
    _, rows, _ = parse_file_content(content, "time.jsonl")
    events = normalize_rows(rows, "auto")
    assert events[0]["timestamp"] == events[1]["timestamp"] == datetime(2026, 3, 10, 9)
    assert events[0]["severity"] == "critical"
    assert events[0]["missing_fields_count"] == 5
    assert [row["timestamp_issue"] for row in events] == [None, None, "invalid", "out_of_order", "missing"]


def test_checksum_deduplication_changed_version_and_safe_filename(client):
    content = b"timestamp=2026-03-10T08:59:00 user=alice message=hello"
    first = client.post("/api/logs/upload", files={"file": ("../synthetic.log", content)}).json()
    assert first["filename"] == "synthetic.log"
    assert first["checksum"] == hashlib.sha256(content).hexdigest()
    for _ in range(2):
        duplicate = client.post("/api/logs/upload", files={"file": ("synthetic.log", content)}).json()
        assert duplicate["duplicate"] and duplicate["file_id"] == first["file_id"]
    changed = client.post("/api/logs/upload", files={"file": ("synthetic.log", content + b"\n")}).json()
    assert changed["changed_from_previous"] and changed["file_id"] != first["file_id"]
    assert len(client.get("/api/logs").json()) == 2
    assert client.get("/api/dashboard").json()["integrity"]["changed_files"] == 1


def test_limits_validation_and_same_origin(client):
    path = "/api/logs/upload"
    assert client.post(path, files={"file": ("empty.log", b"")}).status_code == 400
    assert client.post(path, files={"file": ("large.log", b"x" * (2 * 1024 * 1024 + 1))}).status_code == 413
    assert client.post(path, files={"file": ("large.log", b"x" * (3 * 1024 * 1024))}).status_code == 413
    assert client.post(path, params={"parser_name": "invalid"}, files={"file": ("a.log", b"a=1")}).status_code == 422
    assert client.post(path, headers={"Origin": "https://example.test"}, files={"file": ("a.log", b"a=1")}).status_code == 403
    assert client.post(path, headers={"Origin": "http://localhost"}, files={"file": ("a.log", b"a=1")}).status_code == 200
    assert client.post("/api/demo/load/unknown.log").status_code == 404
    assert client.get("/api/dashboard").json()["total_logs"] == 1


def test_concurrent_retries_only_persist_one_file(client):
    from concurrent.futures import ThreadPoolExecutor

    def upload(_):
        return client.post("/api/logs/upload", files={"file": ("retry.log", b"user=test message=synthetic")})

    with ThreadPoolExecutor(max_workers=2) as executor:
        responses = list(executor.map(upload, range(2)))
    assert all(response.status_code == 200 for response in responses)
    results = [response.json() for response in responses]
    assert sum(result["duplicate"] for result in results) == 1
    assert len({result["file_id"] for result in results}) == 1
    assert len(client.get("/api/logs").json()) == 1

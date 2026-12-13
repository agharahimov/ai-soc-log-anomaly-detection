import csv
import json
import re
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from app.utils.time_utils import parse_timestamp

KV_PATTERN = re.compile(r"""(\w+)=(?:"([^"]*)"|'([^']*)'|([^\s"']*))(?=\s|$)""")
FORMATS = {".csv": "csv", ".jsonl": "jsonl", ".ndjson": "jsonl", ".log": "text", ".txt": "text"}
MAX_EVENTS_PER_FILE = 5_000
SEVERITIES = {"low", "medium", "high", "critical"}


class IngestionError(ValueError):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.status_code = status_code


def detect_format(filename: str) -> str:
    file_format = FORMATS.get(Path(filename).suffix.lower())
    if not file_format:
        raise IngestionError("Supported extensions: .csv, .jsonl, .ndjson, .log, .txt", 415)
    return file_format


def parse_file_content(content: bytes, filename: str) -> tuple[str, list[dict[str, Any]], dict[str, Any]]:
    file_format = detect_format(filename)
    try:
        decoded = content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise IngestionError("Files must use UTF-8 encoding") from exc
    if not decoded.strip() or "\x00" in decoded:
        raise IngestionError("Expected a non-empty UTF-8 log file without NUL characters")

    lines = decoded.splitlines(keepends=True)
    records = parse_csv(lines) if file_format == "csv" else parse_lines(lines, file_format)
    rows = []
    for row in records:
        if len(rows) == MAX_EVENTS_PER_FILE:
            raise IngestionError(f"Upload at most {MAX_EVENTS_PER_FILE:,} events per file", 413)
        rows.append(row)
    if not rows:
        raise IngestionError("No log records found")
    return file_format, rows, {
        "total_lines": sum(bool(line.strip()) for line in lines),
        "parsed_rows": len(rows),
        "malformed_rows": sum(bool(row.get("_parse_error")) for row in rows),
    }


def parse_csv(lines: list[str]):
    reader = csv.reader(lines, strict=True)
    try:
        headers = [header.strip() for header in next(reader)]
        if not headers or not all(headers) or len(set(headers)) != len(headers):
            raise IngestionError("CSV requires unique, non-empty column names")
        while True:
            start = reader.line_num
            values = next(reader, None)
            if values is None:
                break
            if not values:
                continue
            raw = "".join(lines[start:reader.line_num]).rstrip("\r\n")
            row = dict(zip(headers, values))
            row["raw_log"] = raw
            row["_parse_error"] = None if len(values) == len(headers) else "CSV record does not match the header"
            yield row
    except csv.Error as exc:
        raise IngestionError(f"Malformed CSV near line {reader.line_num}") from exc


def reject_nonfinite(value: str):
    raise ValueError(f"Invalid JSON number: {value}")


def parse_lines(lines: list[str], file_format: str):
    for line in lines:
        raw = line.rstrip("\r\n")
        if not raw.strip():
            continue
        if file_format == "text":
            yield parse_text_line(raw)
            continue
        try:
            row = json.loads(raw, parse_constant=reject_nonfinite)
            if not isinstance(row, dict):
                raise ValueError("Expected an object")
            # JSON exponent overflow can produce non-finite floats even without NaN tokens.
            json.dumps(row, allow_nan=False)
            yield {**row, "raw_log": raw, "_parse_error": None}
        except (ValueError, RecursionError):
            yield {"raw_log": raw, "_parse_error": "Expected a valid JSON object"}


def parse_text_line(line: str) -> dict[str, Any]:
    result: dict[str, Any] = {}
    position = 0
    malformed = False
    for match in KV_PATTERN.finditer(line):
        key, *values = match.groups()
        malformed |= bool(line[position:match.start()].strip()) or key in result
        result[key] = next(value for value in values if value is not None)
        position = match.end()
    result["_parse_error"] = (
        "Unable to parse complete key=value record"
        if not result or malformed or line[position:].strip()
        else None
    )
    result["raw_log"] = line
    return result


def choose_parser(row: dict[str, Any], parser_name: str) -> str:
    if parser_name != "auto":
        return parser_name
    source = first_present(row, ["source", "service", "app", "program"]) or ""
    event = first_present(row, ["event_type", "action", "event", "type"]) or ""
    message = first_present(row, ["message", "msg", "details", "description"]) or ""
    if source.lower() in {"auth", "ssh", "sshd"} or event.lower().startswith("login") or re.search(
        r"\b(?:failed|accepted|invalid) password\b", message, re.I
    ):
        return "auth"
    if source.lower() in {"http", "web", "nginx", "apache"}:
        return "web"
    return "app"


def normalize_rows(rows: Iterable[dict[str, Any]], parser_name: str) -> list[dict[str, Any]]:
    normalized = []
    previous_ts = None
    for row in rows:
        event = normalize_row(row, choose_parser(row, parser_name))
        timestamp = event["timestamp"]
        if timestamp is not None:
            if previous_ts and timestamp < previous_ts:
                event["timestamp_issue"] = "out_of_order"
            previous_ts = timestamp
        normalized.append(event)
    return normalized


def normalize_row(row: dict[str, Any], parser_name: str) -> dict[str, Any]:
    raw_log = row["raw_log"]
    ts = first_present(row, ["timestamp", "time", "@timestamp", "date"])
    timestamp = parse_timestamp(ts)
    source = first_present(row, ["source", "service", "app", "program"])
    hostname = first_present(row, ["hostname", "host", "device"])
    user = first_present(row, ["user", "username", "account"])
    ip_address = first_present(row, ["ip_address", "ip", "src_ip", "client_ip", "remote_addr"])
    event_type = first_present(row, ["event_type", "action", "event", "type"])
    severity = first_present(row, ["severity", "level", "priority"])
    message = first_present(row, ["message", "msg", "details", "description"])
    missing = sum(value is None for value in (ts, source, hostname, user, ip_address, event_type, severity, message))
    ingest_error = row.get("_parse_error")

    kind = "_".join(event_type.lower().split()) if event_type else "generic"
    inferred_severity = "low"
    if kind == "generic" and not ingest_error:
        kind, inferred_severity = infer_event(parser_name, message or "")
    level = (severity or "").lower()
    return {
        "timestamp": timestamp,
        "timestamp_issue": None if timestamp else ("invalid" if ts else "missing"),
        "source": source or "unknown",
        "hostname": hostname,
        "user": user,
        "ip_address": ip_address,
        "event_type": kind,
        "severity": level if level in SEVERITIES else inferred_severity,
        "message": message or raw_log,
        "raw_log": raw_log,
        "parsed_fields": {key: value for key, value in row.items() if key not in {"raw_log", "_parse_error"}},
        "parser_name": parser_name,
        "ingest_error": ingest_error,
        "missing_fields_count": missing,
    }


def infer_event(parser_name: str, message: str) -> tuple[str, str]:
    lowered = message.lower()
    if "access denied" in lowered or (parser_name == "web" and re.search(r"\b(?:401|403)\b", lowered)):
        return "access_denied", "medium"
    if parser_name == "auth":
        if re.search(r"\b(?:(?:failed|invalid) password|login failed)\b", lowered):
            return "login_failure", "high"
        if re.search(r"\b(?:accepted password|login successful)\b", lowered):
            return "login_success", "medium"
    if parser_name == "web" and re.search(r"\b5\d{2}\b", lowered):
        return "server_error", "high"
    if parser_name == "app" and re.search(r"\berror\b", lowered):
        return "application_error", "high"
    if parser_name == "app" and re.search(r"\bwarning\b", lowered):
        return "warning", "medium"
    return "generic", "low"


def first_present(row: dict[str, Any], keys: list[str]) -> str | None:
    for key in keys:
        value = row.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
        if type(value) in (int, float):
            return str(value)
    return None

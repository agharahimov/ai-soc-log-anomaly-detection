import csv
import io
import json
import re
from collections.abc import Iterable
from typing import Any

from app.utils.time_utils import parse_timestamp

KV_PATTERN = re.compile(r'(\w+)=(".*?"|\'.*?\'|\S+)')


def detect_format(filename: str) -> str:
    lower = filename.lower()
    if lower.endswith(".csv"):
        return "csv"
    if lower.endswith(".jsonl") or lower.endswith(".ndjson"):
        return "jsonl"
    return "text"


def parse_file_content(content: bytes, filename: str) -> tuple[str, list[dict[str, Any]], dict[str, Any]]:
    decoded = content.decode("utf-8", errors="replace")
    file_format = detect_format(filename)
    malformed = 0

    if file_format == "csv":
        reader = csv.DictReader(io.StringIO(decoded))
        rows = [dict(row) for row in reader]
    elif file_format == "jsonl":
        rows = []
        for line in decoded.splitlines():
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                malformed += 1
                rows.append({"raw_log": line, "_parse_error": "Malformed JSONL line"})
    else:
        rows = []
        for line in decoded.splitlines():
            if not line.strip():
                continue
            row = parse_text_line(line)
            if row.get("_parse_error"):
                malformed += 1
            rows.append(row)

    metadata = {
        "total_lines": len([line for line in decoded.splitlines() if line.strip()]),
        "parsed_rows": len(rows),
        "malformed_rows": malformed,
    }
    return file_format, rows, metadata


def parse_text_line(line: str) -> dict[str, Any]:
    result: dict[str, Any] = {"raw_log": line}
    matches = list(KV_PATTERN.finditer(line))
    if not matches:
        result["_parse_error"] = "Unable to parse key=value text line"
        result["message"] = line
        return result

    for match in matches:
        key, value = match.groups()
        result[key] = value.strip("\"'")

    consumed = " ".join(match.group(0) for match in matches)
    if consumed != line:
        remainder = line.replace(consumed, "").strip()
        if remainder:
            result["message"] = f"{result.get('message', '')} {remainder}".strip()
    return result


def choose_parser(row: dict[str, Any], parser_name: str) -> str:
    if parser_name != "auto":
        return parser_name

    event_type = str(row.get("event_type", "")).lower()
    message = str(row.get("message", "")).lower()
    source = str(row.get("source", "")).lower()

    if any(token in (event_type + " " + message + " " + source) for token in ["login", "auth", "ssh", "failed password"]):
        return "auth"
    if any(token in (event_type + " " + message + " " + source) for token in ["http", "web", "nginx", "apache", "request"]):
        return "web"
    return "app"


def normalize_rows(rows: Iterable[dict[str, Any]], parser_name: str) -> list[dict[str, Any]]:
    normalized: list[dict[str, Any]] = []
    previous_ts = None

    for row in rows:
        selected_parser = choose_parser(row, parser_name)
        normalized_row = normalize_row(row, selected_parser)
        timestamp_issue = None
        if normalized_row["timestamp"] is None:
            timestamp_issue = "missing"
        elif previous_ts and normalized_row["timestamp"] < previous_ts:
            timestamp_issue = "out_of_order"
        if normalized_row["timestamp"] is not None:
            previous_ts = normalized_row["timestamp"]
        normalized_row["timestamp_issue"] = timestamp_issue
        normalized.append(normalized_row)

    return normalized


def normalize_row(row: dict[str, Any], parser_name: str) -> dict[str, Any]:
    raw_log = str(row.get("raw_log") or json.dumps(row, ensure_ascii=True))
    ts = first_present(row, ["timestamp", "time", "@timestamp", "date"])
    timestamp = parse_timestamp(ts)
    source = first_present(row, ["source", "service", "app", "program"], "unknown")
    hostname = first_present(row, ["hostname", "host", "device"], None)
    user = first_present(row, ["user", "username", "account"], None)
    ip_address = first_present(row, ["ip_address", "ip", "src_ip", "client_ip", "remote_addr"], None)
    event_type = first_present(row, ["event_type", "action", "event", "type"], "generic")
    severity = first_present(row, ["severity", "level", "priority"], "low")
    message = first_present(row, ["message", "msg", "details", "description"], raw_log)
    ingest_error = row.get("_parse_error")

    if parser_name == "auth":
        event_type, severity = normalize_auth_fields(event_type, severity, message)
    elif parser_name == "web":
        event_type, severity = normalize_web_fields(event_type, severity, message)
    else:
        event_type, severity = normalize_app_fields(event_type, severity, message)

    parsed_fields = {key: value for key, value in row.items() if key not in {"raw_log", "_parse_error"}}
    missing_fields = sum(1 for value in [ts, source, hostname, user, ip_address, event_type, severity, message] if value in [None, ""])

    return {
        "timestamp": timestamp,
        "source": str(source),
        "hostname": hostname,
        "user": user,
        "ip_address": ip_address,
        "event_type": str(event_type).lower().replace(" ", "_"),
        "severity": str(severity).lower(),
        "message": str(message),
        "raw_log": raw_log,
        "parsed_fields": parsed_fields,
        "parser_name": parser_name,
        "ingest_error": ingest_error,
        "missing_fields_count": missing_fields,
    }


def normalize_auth_fields(event_type: str, severity: str, message: str) -> tuple[str, str]:
    lowered = f"{event_type} {message}".lower()
    if "failed" in lowered or "invalid password" in lowered:
        return "login_failure", "high"
    if "success" in lowered or "accepted password" in lowered:
        return "login_success", "medium"
    if "access denied" in lowered:
        return "access_denied", "high"
    return event_type or "auth_event", severity


def normalize_web_fields(event_type: str, severity: str, message: str) -> tuple[str, str]:
    lowered = f"{event_type} {message}".lower()
    if "401" in lowered or "403" in lowered:
        return "access_denied", "medium"
    if "500" in lowered or "error" in lowered:
        return "server_error", "high"
    return event_type or "web_request", severity


def normalize_app_fields(event_type: str, severity: str, message: str) -> tuple[str, str]:
    lowered = f"{event_type} {message}".lower()
    if "error" in lowered:
        return "application_error", "high"
    if "warning" in lowered:
        return "warning", "medium"
    return event_type or "application_event", severity


def first_present(row: dict[str, Any], keys: list[str], default: Any = "") -> Any:
    for key in keys:
        value = row.get(key)
        if value not in [None, ""]:
            return value
    return default


from __future__ import annotations

from collections import Counter, defaultdict
from datetime import timedelta
from typing import Any

from app.models import LogEvent


SEVERITY_MAP = {"low": 1, "medium": 2, "high": 3, "critical": 4}


def build_feature_frame(events: list[LogEvent]):
    import pandas as pd
    from sklearn.feature_extraction import DictVectorizer

    ordered = sorted(events, key=lambda event: event.timestamp or event.created_at)
    history_user_host: set[tuple[str, str]] = set()
    history_user_ip: set[tuple[str, str]] = set()
    host_event_counts = Counter((event.hostname or "unknown", event.event_type) for event in ordered)
    counters_by_ip: defaultdict[str, list] = defaultdict(list)
    counters_by_user: defaultdict[str, list] = defaultdict(list)
    rows: list[dict[str, Any]] = []
    contexts: list[dict[str, Any]] = []

    for event in ordered:
        current_ts = event.timestamp or event.created_at
        ip_key = event.ip_address or "unknown"
        user_key = event.user or "unknown"

        trim_old(counters_by_ip[ip_key], current_ts, 30)
        trim_old(counters_by_user[user_key], current_ts, 30)

        failed_login = int(event.event_type == "login_failure")
        access_denied = int(event.event_type == "access_denied")
        unusual_hour = int(current_ts.hour < 6 or current_ts.hour > 22)
        user_host_combo = (user_key, event.hostname or "unknown")
        user_ip_combo = (user_key, ip_key)
        new_user_host = int(user_host_combo not in history_user_host)
        new_user_ip = int(user_ip_combo not in history_user_ip)
        rare_event = int(host_event_counts[(event.hostname or "unknown", event.event_type)] <= 2)
        parse_failure = int(event.ingest_error is not None)
        timestamp_problem = int(event.timestamp_issue in {"missing", "out_of_order"})
        failed_ip_30m = sum(item["failed_login"] for item in counters_by_ip[ip_key])
        failed_user_30m = sum(item["failed_login"] for item in counters_by_user[user_key])
        denied_user_30m = sum(item["access_denied"] for item in counters_by_user[user_key])

        feature_row = {
            "event_type": event.event_type,
            "source": event.source,
            "hostname": event.hostname or "unknown",
            "severity": event.severity,
            "hour": current_ts.hour,
            "weekday": current_ts.weekday(),
            "message_length": len(event.message or ""),
            "failed_login": failed_login,
            "access_denied": access_denied,
            "unusual_hour": unusual_hour,
            "new_user_host": new_user_host,
            "new_user_ip": new_user_ip,
            "rare_event_type": rare_event,
            "parse_failure": parse_failure,
            "timestamp_problem": timestamp_problem,
            "failed_ip_30m": failed_ip_30m,
            "failed_user_30m": failed_user_30m,
            "denied_user_30m": denied_user_30m,
            "missing_fields_count": event.missing_fields_count,
            "severity_value": SEVERITY_MAP.get(event.severity, 1),
        }
        context_row = {
            "event_id": event.id,
            "timestamp": current_ts,
            "user": event.user,
            "hostname": event.hostname,
            "ip_address": event.ip_address,
            **feature_row,
        }

        rows.append(feature_row)
        contexts.append(context_row)
        history_user_host.add(user_host_combo)
        history_user_ip.add(user_ip_combo)
        counters_by_ip[ip_key].append({"timestamp": current_ts, "failed_login": failed_login})
        counters_by_user[user_key].append(
            {"timestamp": current_ts, "failed_login": failed_login, "access_denied": access_denied}
        )

    vectorizer = DictVectorizer(sparse=False)
    matrix = vectorizer.fit_transform(rows)
    frame = pd.DataFrame(matrix, columns=vectorizer.get_feature_names_out())
    return frame, contexts, vectorizer


def trim_old(items: list[dict[str, Any]], current_ts, minutes: int) -> None:
    cutoff = current_ts - timedelta(minutes=minutes)
    while items and items[0]["timestamp"] < cutoff:
        items.pop(0)

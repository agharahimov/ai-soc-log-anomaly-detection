from collections import Counter, defaultdict, deque
from datetime import timedelta

from sklearn.feature_extraction import DictVectorizer

SEVERITY_MAP = {"low": 1, "medium": 2, "high": 3, "critical": 4}


def build_feature_matrix(events):
    # Untimed records carry integrity features but never form behavioral time windows.
    ordered = sorted(events, key=lambda event: (event.timestamp is None, event.timestamp or event.created_at, event.id))
    user_hosts, user_ips = defaultdict(set), defaultdict(set)
    host_counts = Counter((event.hostname, event.event_type) for event in ordered if event.hostname)
    failures_by_ip, failures_by_user, denies_by_user = (defaultdict(deque) for _ in range(3))
    rows = []

    for event in ordered:
        ts = event.timestamp
        auth_failure = event.event_type == "login_failure" and not event.ingest_error
        denied = event.event_type == "access_denied" and not event.ingest_error
        host_history = user_hosts[event.user]
        ip_history = user_ips[event.user]
        rows.append({
            "event_type": event.event_type,
            "source": event.source,
            "severity": SEVERITY_MAP.get(event.severity, 1),
            "message_length": len(event.message or ""),
            "failed_login": int(auth_failure),
            "access_denied": int(denied),
            "unusual_hour": int(ts is not None and (ts.hour < 6 or ts.hour >= 23)),
            "new_user_host": int(bool(ts and event.user and event.hostname and host_history and event.hostname not in host_history)),
            "new_user_ip": int(bool(ts and event.user and event.ip_address and ip_history and event.ip_address not in ip_history)),
            "rare_event_type": int(bool(event.hostname and host_counts[event.hostname, event.event_type] <= 2)),
            "parse_failure": int(bool(event.ingest_error)),
            "timestamp_problem": int(bool(event.timestamp_issue)),
            "failed_ip_30m": rolling_count(failures_by_ip, event.ip_address, ts, auth_failure, event.ingest_error),
            "failed_user_30m": rolling_count(failures_by_user, event.user, ts, auth_failure, event.ingest_error),
            "denied_user_30m": rolling_count(denies_by_user, event.user, ts, denied, event.ingest_error),
            "missing_fields_count": event.missing_fields_count or 0,
        })
        if ts and event.user and not event.ingest_error:
            if event.hostname:
                host_history.add(event.hostname)
            if event.ip_address:
                ip_history.add(event.ip_address)

    vectorizer = DictVectorizer()
    matrix = vectorizer.fit_transform(rows)
    return matrix, list(zip(ordered, rows)), vectorizer.get_feature_names_out().tolist()


def rolling_count(windows, identity, timestamp, matches, parse_error):
    if not identity or timestamp is None or parse_error:
        return 0
    history = windows[identity]
    cutoff = timestamp - timedelta(minutes=30)
    while history and history[0] < cutoff:
        history.popleft()
    if matches:
        history.append(timestamp)
    return len(history)

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import timedelta
from typing import Any

from sqlalchemy.orm import Session

from app.models import Alert, LogEvent, ModelRun


def analyze_missed_attacks(db: Session) -> dict[str, Any]:
    events = db.query(LogEvent).all()
    ordered = sorted(events, key=lambda event: event.timestamp or event.created_at)
    latest_run = db.query(ModelRun).order_by(ModelRun.trained_at.desc()).first()
    threshold = latest_run.threshold if latest_run else 0.55
    ai_scores = compute_ai_scores(ordered, latest_run)
    ai_alerted_event_ids = {
        alert.event_id for alert in db.query(Alert).filter(Alert.alert_type == "ai").all()
    }

    findings: dict[int, dict[str, Any]] = {}

    detect_low_and_slow_bruteforce(ordered, ai_scores, ai_alerted_event_ids, threshold, findings)
    detect_unusual_hour_for_user(ordered, ai_scores, ai_alerted_event_ids, threshold, findings)
    detect_rare_user_host(ordered, ai_scores, ai_alerted_event_ids, threshold, findings)
    detect_suspicious_sequence(ordered, ai_scores, ai_alerted_event_ids, threshold, findings)

    results = sorted(findings.values(), key=lambda item: item["timestamp"] or "", reverse=True)
    return {
        "explanation": (
            "These events match suspicious patterns but were not flagged by the anomaly detection model, "
            "demonstrating AI detection gaps."
        ),
        "results": results,
    }


def compute_ai_scores(events: list[LogEvent], latest_run: ModelRun | None) -> dict[int, float | None]:
    if not events:
        return {}
    model_type = latest_run.model_type if latest_run else "isolation_forest"
    contamination = latest_run.contamination if latest_run else 0.12
    try:
        from app.services.detection import normalize_scores, score_events
        from app.services.features import build_feature_frame

        frame, contexts, _ = build_feature_frame(events)
        scores = normalize_scores(score_events(frame.to_numpy(), model_type, contamination))
        return {context["event_id"]: float(score) for context, score in zip(contexts, scores)}
    except Exception:
        return {event.id: None for event in events}


def detect_low_and_slow_bruteforce(
    events: list[LogEvent],
    ai_scores: dict[int, float | None],
    ai_alerted_event_ids: set[int],
    threshold: float,
    findings: dict[int, dict[str, Any]],
) -> None:
    failures_by_ip: defaultdict[str, list[LogEvent]] = defaultdict(list)

    for event in events:
        if event.event_type != "login_failure":
            continue
        ip = event.ip_address or "unknown"
        failures = failures_by_ip[ip]
        failures.append(event)
        cutoff = (event.timestamp or event.created_at) - timedelta(hours=8)
        while failures and (failures[0].timestamp or failures[0].created_at) < cutoff:
            failures.pop(0)

        if len(failures) >= 4:
            span = (failures[-1].timestamp or failures[-1].created_at) - (failures[0].timestamp or failures[0].created_at)
            if span >= timedelta(hours=2):
                add_finding(
                    findings,
                    event,
                    ai_scores,
                    ai_alerted_event_ids,
                    threshold,
                    reason="Low-and-slow brute force attempt not flagged by AI",
                    rule_trigger="low_and_slow_bruteforce",
                    risk_level="high",
                )


def detect_unusual_hour_for_user(
    events: list[LogEvent],
    ai_scores: dict[int, float | None],
    ai_alerted_event_ids: set[int],
    threshold: float,
    findings: dict[int, dict[str, Any]],
) -> None:
    login_hours: defaultdict[str, list[int]] = defaultdict(list)

    for event in events:
        ts = event.timestamp or event.created_at
        if event.event_type == "login_success" and event.user:
            if len(login_hours[event.user]) >= 3:
                typical_hours = login_hours[event.user]
                daytime_ratio = sum(8 <= hour <= 18 for hour in typical_hours) / len(typical_hours)
                if daytime_ratio >= 0.75 and ts.hour < 6:
                    add_finding(
                        findings,
                        event,
                        ai_scores,
                        ai_alerted_event_ids,
                        threshold,
                        reason="Login at an unusual hour for this user was not flagged by AI",
                        rule_trigger="unusual_hour_for_user",
                        risk_level="moderate",
                    )
            login_hours[event.user].append(ts.hour)


def detect_rare_user_host(
    events: list[LogEvent],
    ai_scores: dict[int, float | None],
    ai_alerted_event_ids: set[int],
    threshold: float,
    findings: dict[int, dict[str, Any]],
) -> None:
    seen_hosts_by_user: defaultdict[str, set[str]] = defaultdict(set)

    for event in events:
        if not event.user or not event.hostname:
            continue
        known_hosts = seen_hosts_by_user[event.user]
        if known_hosts and event.hostname not in known_hosts and event.event_type in {"login_success", "access", "process_start"}:
            add_finding(
                findings,
                event,
                ai_scores,
                ai_alerted_event_ids,
                threshold,
                reason="Rare user-host combination was not flagged by AI",
                rule_trigger="rare_user_host_combination",
                risk_level="moderate",
            )
        known_hosts.add(event.hostname)


def detect_suspicious_sequence(
    events: list[LogEvent],
    ai_scores: dict[int, float | None],
    ai_alerted_event_ids: set[int],
    threshold: float,
    findings: dict[int, dict[str, Any]],
) -> None:
    events_by_identity: defaultdict[tuple[str, str], list[LogEvent]] = defaultdict(list)

    for event in events:
        key = (event.user or "unknown", event.ip_address or "unknown")
        identity_events = events_by_identity[key]
        identity_events.append(event)
        cutoff = (event.timestamp or event.created_at) - timedelta(minutes=45)
        while identity_events and (identity_events[0].timestamp or identity_events[0].created_at) < cutoff:
            identity_events.pop(0)

        types = [item.event_type for item in identity_events]
        has_failure = "login_failure" in types
        has_success = "login_success" in types
        has_privilege = any(
            item.event_type in {"privilege_change", "process_start"}
            and any(token in (item.message or "").lower() for token in ["sudo", "admin", "powershell", "privilege", "encoded"])
            for item in identity_events
        )
        if has_failure and has_success and has_privilege:
            add_finding(
                findings,
                event,
                ai_scores,
                ai_alerted_event_ids,
                threshold,
                reason="Failed login, success, and privilege-related activity formed a suspicious sequence not flagged by AI",
                rule_trigger="suspicious_sequence",
                risk_level="high",
            )


def add_finding(
    findings: dict[int, dict[str, Any]],
    event: LogEvent,
    ai_scores: dict[int, float | None],
    ai_alerted_event_ids: set[int],
    threshold: float,
    reason: str,
    rule_trigger: str,
    risk_level: str,
) -> None:
    score = ai_scores.get(event.id)
    if event.id in ai_alerted_event_ids:
        return
    if score is not None and score >= threshold:
        return

    risk_rank = {"low": 1, "moderate": 2, "high": 3}
    existing = findings.get(event.id)
    payload = {
        "timestamp": (event.timestamp or event.created_at).isoformat() if (event.timestamp or event.created_at) else None,
        "user": event.user,
        "host": event.hostname,
        "ip": event.ip_address,
        "event_type": event.event_type,
        "reason": reason,
        "ai_score": round(score, 3) if score is not None else None,
        "rule_trigger": rule_trigger,
        "risk_level": risk_level,
    }
    if not existing or risk_rank[risk_level] >= risk_rank[existing["risk_level"]]:
        findings[event.id] = payload


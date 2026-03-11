from __future__ import annotations

from collections import defaultdict
from datetime import timedelta

from sqlalchemy.orm import Session

from app.models import Alert, LogEvent


def run_rule_detection(db: Session, events: list[LogEvent]) -> int:
    ordered = sorted(events, key=lambda event: event.timestamp or event.created_at)
    fail_windows: defaultdict[str, list[LogEvent]] = defaultdict(list)
    deny_windows: defaultdict[str, list[LogEvent]] = defaultdict(list)
    user_success: defaultdict[str, list[LogEvent]] = defaultdict(list)
    created = 0

    for event in ordered:
        ts = event.timestamp or event.created_at
        ip_key = event.ip_address or "unknown"
        user_key = event.user or "unknown"
        trim_events(fail_windows[ip_key], ts, 15)
        trim_events(deny_windows[user_key], ts, 10)
        trim_events(user_success[user_key], ts, 60)

        if event.event_type == "login_failure":
            fail_windows[ip_key].append(event)
            if len(fail_windows[ip_key]) >= 5:
                created += create_alert(
                    db,
                    event,
                    title="Rule: Failed login spike",
                    reason=f"{len(fail_windows[ip_key])} failed logins from the same IP within 15 minutes",
                    severity="high",
                    rule_name="failed_login_spike",
                )

        if event.event_type == "access_denied":
            deny_windows[user_key].append(event)
            if len(deny_windows[user_key]) >= 3:
                created += create_alert(
                    db,
                    event,
                    title="Rule: Repeated access denied",
                    reason=f"{len(deny_windows[user_key])} access denied events for the same user within 10 minutes",
                    severity="medium",
                    rule_name="repeated_access_denied",
                )

        if event.event_type in {"login_failure", "login_success"} and ts.hour < 6:
            created += create_alert(
                db,
                event,
                title="Rule: Unusual login hour",
                reason="Authentication activity occurred during an unusual overnight hour",
                severity="medium",
                rule_name="unusual_login_hour",
            )

        if event.event_type == "login_success":
            prior_events = user_success[user_key]
            if prior_events and any(prior.ip_address != event.ip_address for prior in prior_events if prior.ip_address and event.ip_address):
                created += create_alert(
                    db,
                    event,
                    title="Rule: Impossible travel style IP switch",
                    reason="Same user logged in from different IPs within a short window; simplified impossible travel heuristic",
                    severity="high",
                    rule_name="impossible_travel_simplified",
                )
            user_success[user_key].append(event)

    db.commit()
    return created


def trim_events(items: list[LogEvent], current_ts, minutes: int) -> None:
    cutoff = current_ts - timedelta(minutes=minutes)
    while items and (items[0].timestamp or items[0].created_at) < cutoff:
        items.pop(0)


def create_alert(db: Session, event: LogEvent, title: str, reason: str, severity: str, rule_name: str) -> int:
    exists = (
        db.query(Alert)
        .filter(Alert.event_id == event.id, Alert.alert_type == "rule", Alert.rule_name == rule_name)
        .first()
    )
    if exists:
        return 0

    alert = Alert(
        event_id=event.id,
        alert_type="rule",
        status="new",
        severity=severity,
        title=title,
        reason=reason,
        explanation=reason,
        anomaly_score=None,
        confidence=0.65,
        rule_name=rule_name,
        related_user=event.user,
        related_host=event.hostname,
        related_ip=event.ip_address,
    )
    db.add(alert)
    return 1


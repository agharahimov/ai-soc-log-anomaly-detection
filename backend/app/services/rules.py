from collections import defaultdict, deque
from datetime import datetime, timedelta

from app.models import Alert


def rule_matches(events):
    failures = defaultdict(deque)
    bursts = defaultdict(deque)
    denials = defaultdict(deque)
    success_ips = defaultdict(deque)
    last_failure = {}
    failure_then_success = {}
    user_hosts = defaultdict(set)
    login_history = defaultdict(lambda: [0, 0])
    ordered = sorted(
        (event for event in events if event.timestamp is not None and not event.ingest_error),
        key=lambda event: (event.timestamp, event.id),
    )

    for event in ordered:
        ts, user, ip = event.timestamp, event.user, event.ip_address
        if user and ip:
            identity = (user, ip)
            cutoff = ts - timedelta(minutes=45)
            if event.event_type == "login_failure":
                last_failure[identity] = ts
            elif event.event_type == "login_success" and last_failure.get(identity, datetime.min) >= cutoff:
                failure_then_success[identity] = last_failure[identity]
            elif (
                event.event_type in {"privilege_change", "process_start"}
                and failure_then_success.get(identity, datetime.min) >= cutoff
                and (event.event_type == "privilege_change" or any(
                    term in (event.message or "").lower() for term in ("sudo", "admin", "powershell", "privilege")
                ))
            ):
                yield event, "suspicious_sequence", "Authentication and privilege sequence", "Failed login, successful login, then privilege-related activity for one user and IP within 45 minutes", "high"

        if event.event_type == "login_failure" and ip:
            window = failures[ip]
            trim(window, ts - timedelta(hours=8))
            window.append((ts, None))
            burst = bursts[ip]
            trim(burst, ts - timedelta(minutes=15))
            burst.append((ts, None))
            recent = len(burst)
            if recent >= 5:
                yield event, "failed_login_spike", "Failed login spike", f"{recent} failures from one IP within 15 minutes", "high"
            if len(window) >= 4 and ts - window[0][0] >= timedelta(hours=2) and recent < 5:
                yield event, "low_and_slow_bruteforce", "Spread-out login failures", "At least four failures from one IP within eight hours, spanning at least two hours", "medium"

        if event.event_type == "access_denied" and user:
            window = denials[user]
            trim(window, ts - timedelta(minutes=10))
            window.append((ts, None))
            if len(window) >= 3:
                yield event, "repeated_access_denied", "Repeated access denied", f"{len(window)} denials for one user within 10 minutes", "medium"

        if event.event_type in {"login_failure", "login_success"} and ts.hour < 6:
            yield event, "unusual_login_hour", "Overnight login", "Authentication occurred between midnight and 06:00 UTC", "medium"

        if event.event_type == "login_success" and user:
            total, daytime = login_history[user]
            if total >= 3 and daytime / total >= 0.75 and ts.hour < 6:
                yield event, "unusual_hour_for_user", "Atypical login hour for user", "Overnight login for a user whose previous observed logins were mostly daytime", "medium"
            login_history[user] = [total + 1, daytime + int(8 <= ts.hour <= 18)]
            if ip:
                window = success_ips[user]
                trim(window, ts - timedelta(hours=1))
                if any(old_ip != ip for _, old_ip in window):
                    yield event, "impossible_travel_simplified", "Rapid login IP change", "Same user logged in from different IPs within one hour", "medium"
                window.append((ts, ip))

        if user and event.hostname:
            hosts = user_hosts[user]
            if hosts and event.hostname not in hosts and event.event_type in {"login_success", "access", "process_start"}:
                yield event, "rare_user_host_combination", "New host for user", "User activity on a host absent from their earlier observed history", "medium"
            hosts.add(event.hostname)


def trim(window, cutoff):
    while window and window[0][0] < cutoff:
        window.popleft()


def run_rule_detection(db, events):
    existing = set(db.query(Alert.event_id, Alert.rule_name).filter_by(alert_type="rule").all())
    created = 0
    for event, rule, title, reason, severity in rule_matches(events):
        if (event.id, rule) in existing:
            continue
        db.add(Alert(
            event_id=event.id, alert_type="rule", status="new", severity=severity, title=f"Rule: {title}",
            reason=reason, explanation=reason, rule_name=rule, related_user=event.user,
            related_host=event.hostname, related_ip=event.ip_address,
        ))
        created += 1
    return created

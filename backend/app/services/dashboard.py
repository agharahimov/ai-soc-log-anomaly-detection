from collections import Counter, defaultdict

from sqlalchemy.orm import Session

from app.models import Alert, LogEvent, LogFile


def get_dashboard_metrics(db: Session) -> dict:
    events = db.query(LogEvent).all()
    alerts = db.query(Alert).all()
    files = db.query(LogFile).all()
    trend = defaultdict(int)
    integrity = {"changed_files": 0, "missing_timestamps": 0, "out_of_order": 0, "parse_failures": 0}

    for event in events:
        key = (event.timestamp or event.created_at).strftime("%Y-%m-%d %H:00")
        trend[key] += len(event.alerts)
        if event.timestamp_issue == "missing":
            integrity["missing_timestamps"] += 1
        if event.timestamp_issue == "out_of_order":
            integrity["out_of_order"] += 1
        if event.ingest_error:
            integrity["parse_failures"] += 1

    integrity["changed_files"] = sum(file.changed_from_previous for file in files)

    severity_breakdown = Counter(alert.severity for alert in alerts)
    alert_types = Counter(alert.alert_type for alert in alerts)
    statuses = Counter(alert.status for alert in alerts)

    return {
        "total_logs": len(events),
        "total_alerts": len(alerts),
        "severity_breakdown": severity_breakdown,
        "alert_types": alert_types,
        "alert_statuses": statuses,
        "anomaly_trend": [{"bucket": bucket, "count": count} for bucket, count in sorted(trend.items())],
        "integrity": integrity,
        "model_limits": {
            "message": "Anomaly detection is assistive. Stealthy attacks, poisoning, and benign bursts can create misses or false positives.",
            "low_confidence_alerts": len([alert for alert in alerts if (alert.confidence or 0) < 0.7]),
            "false_positives_marked": len([alert for alert in alerts if alert.status == "false_positive"]),
            "rule_only_suspicious": len(
                [
                    alert
                    for alert in alerts
                    if alert.alert_type == "rule"
                    and not any(other.alert_type == "ai" for other in alert.event.alerts)
                ]
            ),
        },
    }


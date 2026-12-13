from collections import Counter, defaultdict

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import Alert, LogEvent, LogFile


def get_dashboard_metrics(db: Session) -> dict:
    alerts = db.query(Alert.alert_type, Alert.status, Alert.severity, Alert.event_id, LogEvent.timestamp).join(
        LogEvent, Alert.event_id == LogEvent.id
    ).all()
    issues = dict(db.query(LogEvent.timestamp_issue, func.count()).group_by(LogEvent.timestamp_issue).all())
    trend = defaultdict(int)
    for alert in alerts:
        if alert.timestamp is not None:
            trend[alert.timestamp.strftime("%Y-%m-%d %H:00")] += 1
    rule_events = {alert.event_id for alert in alerts if alert.alert_type == "rule"}
    ml_events = {alert.event_id for alert in alerts if alert.alert_type == "ai"}
    statuses = Counter(alert.status for alert in alerts)
    return {
        "total_logs": db.query(LogEvent).count(),
        "total_alerts": len(alerts),
        "severity_breakdown": Counter(alert.severity for alert in alerts),
        "alert_types": Counter(alert.alert_type for alert in alerts),
        "alert_statuses": statuses,
        "anomaly_trend": [{"bucket": bucket, "count": count} for bucket, count in sorted(trend.items())],
        "integrity": {
            "changed_files": db.query(LogFile).filter_by(changed_from_previous=1).count(),
            "missing_timestamps": issues.get("missing", 0),
            "invalid_timestamps": issues.get("invalid", 0),
            "out_of_order": issues.get("out_of_order", 0),
            "parse_failures": db.query(LogEvent).filter(LogEvent.ingest_error.isnot(None)).count(),
        },
        "model_limits": {
            "false_positives_marked": statuses["false_positive"],
            "rule_only_suspicious": len(rule_events - ml_events),
        },
    }

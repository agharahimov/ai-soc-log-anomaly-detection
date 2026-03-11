from datetime import timedelta

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models import Alert, LogEvent


def build_alert_timeline(db: Session, alert_id: int, window_minutes: int = 120) -> dict:
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert or not alert.event:
        return {"alert": None, "events": []}

    center_event = alert.event
    center_ts = center_event.timestamp or center_event.created_at
    start = center_ts - timedelta(minutes=window_minutes)
    end = center_ts + timedelta(minutes=window_minutes)

    correlated_events = (
        db.query(LogEvent)
        .filter(
            LogEvent.timestamp.isnot(None),
            LogEvent.timestamp >= start,
            LogEvent.timestamp <= end,
            or_(
                LogEvent.user == center_event.user,
                LogEvent.hostname == center_event.hostname,
                LogEvent.ip_address == center_event.ip_address,
            ),
        )
        .order_by(LogEvent.timestamp.asc())
        .all()
    )

    return {
        "alert_id": alert.id,
        "center_event_id": center_event.id,
        "window_minutes": window_minutes,
        "entities": {
            "user": center_event.user,
            "hostname": center_event.hostname,
            "ip_address": center_event.ip_address,
        },
        "events": [
            {
                "id": event.id,
                "timestamp": event.timestamp or event.created_at,
                "event_type": event.event_type,
                "severity": event.severity,
                "message": event.message,
                "user": event.user,
                "hostname": event.hostname,
                "ip_address": event.ip_address,
                "raw_log": event.raw_log,
            }
            for event in correlated_events
        ],
    }


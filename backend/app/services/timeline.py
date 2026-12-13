from datetime import timedelta

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models import Alert, LogEvent


def build_alert_timeline(db: Session, alert: Alert, window_minutes: int = 120) -> dict:
    center = alert.event
    entities = {"user": center.user, "hostname": center.hostname, "ip_address": center.ip_address}
    matches = [getattr(LogEvent, field) == value for field, value in entities.items() if value]
    correlated = [center]
    if center.timestamp is not None and matches:
        window = timedelta(minutes=window_minutes)
        correlated = (
            db.query(LogEvent)
            .filter(
                LogEvent.timestamp >= center.timestamp - window,
                LogEvent.timestamp <= center.timestamp + window,
                or_(*matches),
            )
            .order_by(LogEvent.timestamp, LogEvent.id)
            .all()
        )
    return {
        "alert_id": alert.id,
        "center_event_id": center.id,
        "window_minutes": window_minutes,
        "entities": entities,
        "events": [
            {
                "id": event.id, "timestamp": event.timestamp, "event_type": event.event_type,
                "severity": event.severity, "message": event.message, "user": event.user,
                "hostname": event.hostname, "ip_address": event.ip_address, "raw_log": event.raw_log,
            }
            for event in correlated
        ],
    }

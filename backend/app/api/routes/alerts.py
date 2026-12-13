from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload

from typing import Literal

from app.db.database import get_db
from app.models import Alert, AnalystNote, LogEvent
from app.schemas.common import AlertUpdateRequest
from app.services.timeline import build_alert_timeline

router = APIRouter()


@router.get("")
def list_alerts(
    db: Session = Depends(get_db),
    severity: str | None = None,
    host: str | None = None,
    user: str | None = None,
    event_type: str | None = None,
    status: str | None = None,
    alert_type: Literal["ai", "rule"] | None = None,
):
    query = db.query(Alert).options(joinedload(Alert.event))
    if alert_type:
        query = query.filter(Alert.alert_type == alert_type)
    if severity:
        query = query.filter(Alert.severity == severity)
    if host:
        query = query.filter(Alert.related_host == host)
    if user:
        query = query.filter(Alert.related_user == user)
    if status:
        query = query.filter(Alert.status == status)
    if event_type:
        query = query.join(LogEvent, Alert.event_id == LogEvent.id).filter(LogEvent.event_type == event_type)

    alerts = query.order_by(Alert.id.desc()).all()
    return [serialize_alert(alert) for alert in alerts]


@router.get("/{alert_id}")
def get_alert(alert_id: int, db: Session = Depends(get_db)):
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    payload = serialize_alert(alert)
    payload["analyst_notes"] = [
        {"id": note.id, "note": note.note, "created_at": note.created_at} for note in sorted(alert.analyst_notes, key=lambda note: note.id)
    ]
    payload["neighboring_events"] = build_alert_timeline(db, alert, window_minutes=30)["events"]
    return payload


@router.patch("/{alert_id}")
def update_alert(alert_id: int, payload: AlertUpdateRequest, db: Session = Depends(get_db)):
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    if payload.status:
        alert.status = payload.status
    if payload.notes is not None:
        alert.notes = payload.notes
    if payload.analyst_note:
        db.add(AnalystNote(alert_id=alert.id, note=payload.analyst_note))
    db.commit()
    db.refresh(alert)
    return serialize_alert(alert)


@router.get("/{alert_id}/timeline")
def get_timeline(alert_id: int, window_minutes: int = Query(default=120, ge=1, le=1440), db: Session = Depends(get_db)):
    alert = db.get(Alert, alert_id)
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    return build_alert_timeline(db, alert, window_minutes)


def serialize_alert(alert: Alert) -> dict:
    event = alert.event
    return {
        "id": alert.id,
        "event_id": alert.event_id,
        "model_run_id": alert.model_run_id,
        "alert_type": alert.alert_type,
        "status": alert.status,
        "severity": alert.severity,
        "title": alert.title,
        "reason": alert.reason,
        "explanation": alert.explanation,
        "anomaly_score": alert.anomaly_score,
        "confidence": None,
        "rule_name": alert.rule_name,
        "related_user": alert.related_user,
        "related_host": alert.related_host,
        "related_ip": alert.related_ip,
        "notes": alert.notes,
        "created_at": alert.created_at,
        "updated_at": alert.updated_at,
        "event": {
            "timestamp": event.timestamp if event else None,
            "event_type": event.event_type if event else None,
            "message": event.message if event else None,
            "raw_log": event.raw_log if event else None,
            "source": event.source if event else None,
            "hostname": event.hostname if event else None,
            "user": event.user if event else None,
            "ip_address": event.ip_address if event else None,
        },
    }

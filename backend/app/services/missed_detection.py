from sqlalchemy.orm import Session, joinedload

from app.models import Alert, ModelRun


def analyze_missed_attacks(db: Session) -> dict:
    latest = db.query(ModelRun).order_by(ModelRun.id.desc()).first()
    scores = (latest.metrics or {}).get("event_scores") if latest else None
    if scores is None:
        return {
            "model_run_id": None,
            "unscored_rule_events": None,
            "explanation": "Run ML detection and rules to compare their results on the same events.",
            "results": [],
        }

    results = {}
    unscored = set()
    alerts = (
        db.query(Alert).options(joinedload(Alert.event)).filter_by(alert_type="rule")
        .order_by(Alert.id).all()
    )
    for alert in alerts:
        event = alert.event
        result = scores.get(str(event.id))
        if result is None:
            unscored.add(event.id)
        elif not result["flagged"]:
            finding = results.setdefault(event.id, {
                "event_id": event.id,
                "timestamp": event.timestamp,
                "user": event.user,
                "host": event.hostname,
                "ip": event.ip_address,
                "event_type": event.event_type,
                "ai_score": round(result["score"], 3),
                "rules": [],
            })
            finding["rules"].append({"name": alert.title, "reason": alert.reason, "status": alert.status})

    return {
        "model_run_id": latest.id,
        "unscored_rule_events": len(unscored),
        "explanation": "These events triggered rules and were scored but not flagged by the latest ML run. Rule matches indicate suspicious activity. Confirmed attack labels are unavailable.",
        "results": sorted(results.values(), key=lambda item: (item["timestamp"] is not None, item["timestamp"], item["event_id"]), reverse=True),
    }

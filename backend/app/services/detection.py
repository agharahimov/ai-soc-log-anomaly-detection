from __future__ import annotations

from collections import Counter
from typing import Any

from sqlalchemy.orm import Session

from app.models import Alert, LogEvent, ModelRun
from app.services.features import build_feature_frame


def run_detection(
    db: Session,
    model_type: str = "isolation_forest",
    contamination: float = 0.12,
    threshold: float = 0.55,
    min_events: int = 10,
) -> dict[str, Any]:
    import numpy as np

    events = db.query(LogEvent).all()
    if len(events) < min_events:
        return {
            "message": f"Need at least {min_events} events before running model detection",
            "model_run_id": None,
            "ai_alerts_created": 0,
            "rule_alerts_created": 0,
        }

    frame, contexts, vectorizer = build_feature_frame(events)
    scores = score_events(frame.to_numpy(), model_type=model_type, contamination=contamination)
    normalized = normalize_scores(scores)
    model_run = ModelRun(
        name=f"{model_type} run",
        model_type=model_type,
        threshold=threshold,
        contamination=contamination,
        feature_summary={
            "feature_count": int(frame.shape[1]),
            "features": vectorizer.get_feature_names_out().tolist(),
        },
        metrics={
            "event_count": len(events),
            "mean_score": float(np.mean(normalized)),
            "max_score": float(np.max(normalized)),
        },
        notes="Assistive anomaly detection only. Alerts require analyst validation.",
    )
    db.add(model_run)
    db.flush()

    created = 0
    for context, score in zip(contexts, normalized):
        if score < threshold:
            continue
        event = db.query(LogEvent).filter(LogEvent.id == context["event_id"]).first()
        if not event:
            continue
        exists = db.query(Alert).filter(Alert.event_id == event.id, Alert.alert_type == "ai").first()
        if exists:
            continue
        reasons = build_reasons(context, score)
        severity = score_to_severity(score, context)
        alert = Alert(
            event_id=event.id,
            model_run_id=model_run.id,
            alert_type="ai",
            status="new",
            severity=severity,
            title="AI anomaly detection alert",
            reason="; ".join(reasons),
            explanation="Assistive anomaly generated from feature deviation and local baseline comparisons.",
            anomaly_score=float(score),
            confidence=float(min(score, 0.99)),
            related_user=event.user,
            related_host=event.hostname,
            related_ip=event.ip_address,
        )
        db.add(alert)
        created += 1

    db.commit()
    from app.services.rules import run_rule_detection

    rule_alerts = run_rule_detection(db, events)
    return {
        "message": "Detection run completed",
        "model_run_id": model_run.id,
        "ai_alerts_created": created,
        "rule_alerts_created": rule_alerts,
        "feature_summary": model_run.feature_summary,
    }


def score_events(matrix, model_type: str, contamination: float):
    import numpy as np
    from sklearn.ensemble import IsolationForest
    from sklearn.neighbors import LocalOutlierFactor

    if model_type == "lof":
        model = LocalOutlierFactor(contamination=contamination, novelty=False)
        predictions = model.fit_predict(matrix)
        raw = -model.negative_outlier_factor_
        return raw * (predictions == -1) + raw.mean() * (predictions == 1)

    model = IsolationForest(
        contamination=contamination,
        n_estimators=150,
        random_state=42,
    )
    model.fit(matrix)
    return -model.decision_function(matrix)


def normalize_scores(scores):
    import numpy as np

    if np.max(scores) == np.min(scores):
        return np.ones_like(scores) * 0.5
    return (scores - np.min(scores)) / (np.max(scores) - np.min(scores))


def build_reasons(context: dict[str, Any], score: float) -> list[str]:
    reasons: list[str] = []
    if context["new_user_ip"]:
        reasons.append("Login or activity from IP never seen before for this user")
    if context["new_user_host"]:
        reasons.append("New user-host combination observed")
    if context["failed_ip_30m"] >= 4:
        reasons.append("Spike in failed logins from the same IP in a short interval")
    if context["failed_user_30m"] >= 3:
        reasons.append("Repeated failed logins for the same user")
    if context["denied_user_30m"] >= 2:
        reasons.append("Repeated access denied pattern for the same user")
    if context["unusual_hour"]:
        reasons.append("Activity occurred at an unusual hour")
    if context["rare_event_type"]:
        reasons.append("Rare event type on this host")
    if context["parse_failure"] or context["timestamp_problem"]:
        reasons.append("Log integrity or parsing anomaly detected")
    if not reasons:
        reasons.append("Composite anomaly score deviates from the learned local baseline")
    if score > 0.9:
        reasons.append("High outlier score relative to other events in the dataset")
    return reasons


def score_to_severity(score: float, context: dict[str, Any]) -> str:
    high_risk_flags = Counter(
        [
            context["failed_ip_30m"] >= 4,
            context["failed_user_30m"] >= 3,
            context["rare_event_type"] == 1,
            context["unusual_hour"] == 1,
        ]
    )[True]
    if score >= 0.85 or high_risk_flags >= 3:
        return "high"
    if score >= 0.65:
        return "medium"
    return "low"

import hashlib
from math import isqrt

import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.neighbors import LocalOutlierFactor
from sklearn.preprocessing import MaxAbsScaler
from sqlalchemy.orm import Session

from app.db.database import begin_write
from app.models import Alert, LogEvent, ModelRun
from app.services.features import build_feature_matrix
from app.services.parsing import IngestionError
from app.services.rules import run_rule_detection

MAX_DETECTION_EVENTS = 5_000
MODEL_VERSION = "2"


def run_detection(
    db: Session,
    model_type: str = "isolation_forest",
    contamination: float = 0.12,
    threshold: float = 0.55,
    min_events: int = 10,
    mode: str = "both",
) -> dict:
    begin_write(db)
    events = db.query(LogEvent).order_by(LogEvent.id).limit(MAX_DETECTION_EVENTS + 1).all()
    if len(events) > MAX_DETECTION_EVENTS:
        raise IngestionError(f"Detection supports at most {MAX_DETECTION_EVENTS:,} stored events", 422)

    result = {
        "message": "Detection completed",
        "model_run_id": None,
        "ai_alerts_created": 0,
        "rule_alerts_created": 0,
        "reused": False,
    }
    if mode != "ml":
        result["rule_alerts_created"] = run_rule_detection(db, events)
    if mode == "rules":
        result["message"] = "Rule detection completed"
    elif len(events) < min_events:
        result["message"] = f"Model skipped. Load at least {min_events} events to run ML detection."
    else:
        result.update(run_model(db, events, model_type, contamination, threshold))
    db.commit()
    return result


def run_model(db, events, model_type, contamination, threshold):
    snapshot = hashlib.sha256(",".join(str(event.id) for event in events).encode()).hexdigest()
    latest = db.query(ModelRun).order_by(ModelRun.id.desc()).first()
    if (
        latest and latest.model_type == model_type and latest.contamination == contamination
        and latest.threshold == threshold and latest.metrics.get("snapshot") == snapshot
        and latest.metrics.get("model_version") == MODEL_VERSION
    ):
        return {
            "message": "Latest model run already covers these events and settings",
            "model_run_id": latest.id,
            "feature_summary": latest.feature_summary,
            "reused": True,
        }

    matrix, contexts, feature_names = build_feature_matrix(events)
    scores, outliers = score_events(matrix, model_type, contamination)
    span = float(np.ptp(scores))
    relative = (scores - scores.min()) / span if span > 1e-12 else np.zeros(len(scores))
    selected = outliers & (relative >= threshold) & (span > 1e-12)
    model_run = ModelRun(
        name=f"{model_type} run", model_type=model_type, threshold=threshold, contamination=contamination,
        feature_summary={"feature_count": len(feature_names), "features": feature_names},
        metrics={
            "event_count": len(events),
            "model_outliers": int(outliers.sum()),
            "flagged_events": int(selected.sum()),
            "mean_score": float(relative.mean()),
            "max_score": float(relative.max()),
            "snapshot": snapshot,
            "model_version": MODEL_VERSION,
            "event_scores": {
                str(event.id): {"score": float(score), "flagged": bool(flagged)}
                for (event, _), score, flagged in zip(contexts, relative, selected)
            },
        },
        notes="Batch fitted and scored on the same events. Scores are within-run relative outlier scores.",
    )
    db.add(model_run)
    db.flush()
    existing = set(db.scalars(db.query(Alert.event_id).filter_by(alert_type="ai").statement))
    created = 0
    for (event, features), score, flagged in zip(contexts, relative, selected):
        if not flagged or event.id in existing:
            continue
        db.add(Alert(
            event_id=event.id, model_run_id=model_run.id, alert_type="ai", status="new",
            severity="high" if score >= 0.85 else "medium",
            title="ML anomaly detection alert", reason=describe_features(features),
            explanation="Observed feature values provide context. The score is a relative outlier score for this run.",
            anomaly_score=float(score), related_user=event.user, related_host=event.hostname,
            related_ip=event.ip_address,
        ))
        created += 1
    return {"model_run_id": model_run.id, "ai_alerts_created": created, "feature_summary": model_run.feature_summary}


def score_events(matrix, model_type, contamination):
    if model_type == "lof":
        matrix = MaxAbsScaler().fit_transform(matrix)
        neighbors = min(20, max(2, isqrt(matrix.shape[0])), matrix.shape[0] - 1)
        model = LocalOutlierFactor(n_neighbors=neighbors, contamination=contamination)
        outliers = model.fit_predict(matrix) == -1
        return -model.negative_outlier_factor_, outliers
    model = IsolationForest(contamination=contamination, n_estimators=150, random_state=42).fit(matrix)
    return -model.score_samples(matrix), model.decision_function(matrix) < 0


def describe_features(features):
    return (
        f"{features['event_type']} · {features['failed_ip_30m']} IP failures, "
        f"{features['failed_user_30m']} user failures and {features['denied_user_30m']} user denials in 30 min · "
        f"new user/IP {'yes' if features['new_user_ip'] else 'no'} · "
        f"new user/host {'yes' if features['new_user_host'] else 'no'} · "
        f"timestamp issue {'yes' if features['timestamp_problem'] else 'no'}"
    )

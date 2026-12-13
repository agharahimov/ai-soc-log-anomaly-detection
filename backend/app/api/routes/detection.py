from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models import Alert, ModelRun
from app.schemas.common import DetectionRunRequest
from app.services.detection import run_detection

router = APIRouter()


@router.post("/run")
def trigger_detection(payload: DetectionRunRequest, db: Session = Depends(get_db)):
    return run_detection(
        db,
        model_type=payload.model_type,
        contamination=payload.contamination,
        threshold=payload.threshold,
        min_events=payload.min_events,
        mode=payload.mode,
    )


@router.get("/summary")
def detection_summary(db: Session = Depends(get_db)):
    runs = db.query(ModelRun).order_by(ModelRun.id.desc()).limit(50).all()
    ai_alerts = db.query(Alert).filter(Alert.alert_type == "ai").count()
    rule_alerts = db.query(Alert).filter(Alert.alert_type == "rule").count()
    return {
        "runs": [
            {
                "id": run.id,
                "name": run.name,
                "model_type": run.model_type,
                "threshold": run.threshold,
                "contamination": run.contamination,
                "trained_at": run.trained_at,
                "feature_summary": run.feature_summary,
                "metrics": {key: value for key, value in (run.metrics or {}).items()
                            if key not in {"event_scores", "snapshot", "model_version"}},
                "notes": run.notes,
                "legacy": not bool((run.metrics or {}).get("model_version")),
            }
            for run in runs
        ],
        "comparison": {
            "ai_alerts": ai_alerts,
            "rule_alerts": rule_alerts,
            "message": "Rule alerts help surface suspicious behaviors that AI anomaly scoring may miss.",
        },
    }


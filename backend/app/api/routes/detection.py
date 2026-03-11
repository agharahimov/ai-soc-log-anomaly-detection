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
    )


@router.get("/summary")
def detection_summary(db: Session = Depends(get_db)):
    runs = db.query(ModelRun).order_by(ModelRun.trained_at.desc()).all()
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
                "metrics": run.metrics,
                "notes": run.notes,
            }
            for run in runs
        ],
        "comparison": {
            "ai_alerts": ai_alerts,
            "rule_alerts": rule_alerts,
            "message": "Rule alerts help surface suspicious behaviors that AI anomaly scoring may miss.",
        },
    }


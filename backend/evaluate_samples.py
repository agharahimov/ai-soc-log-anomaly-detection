"""Print event-level coverage for the combined synthetic sample batch."""
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db.database import Base
from app.models import Alert, LogFile, ModelRun
from app.services.demo_data import dataset_paths, load_dataset
from app.services.detection import run_detection


def main():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine, autoflush=False) as db:
        for name in dataset_paths():
            load_dataset(db, name)
        rule_result = run_detection(db, mode="rules")
        rules = set(db.scalars(db.query(Alert.event_id).filter_by(alert_type="rule").statement))
        flagged = []
        print(f"Rule alerts: {rule_result['rule_alerts_created']} across {len(rules)} distinct events")
        for model in ("isolation_forest", "lof"):
            outcome = run_detection(db, model_type=model, mode="ml")
            run = db.get(ModelRun, outcome["model_run_id"])
            flagged.append({int(i) for i, decision in run.metrics["event_scores"].items() if decision["flagged"]})
        print("| Dataset | Events | Rule matched | IF flagged | LOF flagged | Rule ∩ IF | Rule ∩ LOF |")
        print("| --- | ---: | ---: | ---: | ---: | ---: | ---: |")
        forest, lof = flagged
        for file in db.query(LogFile).order_by(LogFile.filename):
            ids = {event.id for event in file.events}
            print(f"| `{file.filename}` | {len(ids)} | {len(ids & rules)} | {len(ids & forest)} | {len(ids & lof)} | {len(ids & rules & forest)} | {len(ids & rules & lof)} |")
        print(f"| **Combined** | **{sum(len(file.events) for file in db.query(LogFile))}** | **{len(rules)}** | **{len(forest)}** | **{len(lof)}** | **{len(rules & forest)}** | **{len(rules & lof)}** |")
        print(f"Both models flagged {len(forest & lof)} common events.")
    engine.dispose()


if __name__ == "__main__":
    main()

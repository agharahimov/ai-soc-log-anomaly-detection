from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.services.missed_detection import analyze_missed_attacks

router = APIRouter()


@router.get("/missed-attacks")
def missed_attacks(db: Session = Depends(get_db)):
    return analyze_missed_attacks(db)

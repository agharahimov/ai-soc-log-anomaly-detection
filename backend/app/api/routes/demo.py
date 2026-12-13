from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.schemas.common import ParserName
from app.services.demo_data import list_datasets, load_dataset

router = APIRouter()


@router.get("/datasets")
def datasets():
    return {"datasets": list_datasets()}


@router.post("/load/{dataset_name}")
def load_demo_dataset(dataset_name: str, parser_name: ParserName = "auto", db: Session = Depends(get_db)):
    try:
        return load_dataset(db, dataset_name, parser_name=parser_name)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Dataset not found") from exc


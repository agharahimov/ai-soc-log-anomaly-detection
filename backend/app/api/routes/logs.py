from fastapi import APIRouter, Depends, File, Query, UploadFile
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models import LogEvent, LogFile
from app.schemas.common import LogEventResponse, ParserName
from app.services.ingestion import MAX_UPLOAD_BYTES, ingest_uploaded_file

router = APIRouter()


@router.post("/upload")
def upload_logs(
    file: UploadFile = File(...),
    parser_name: ParserName = Query(default="auto"),
    db: Session = Depends(get_db),
):
    content = file.file.read(MAX_UPLOAD_BYTES + 1)
    return ingest_uploaded_file(db, file.filename or "", content, parser_name=parser_name)


@router.get("", response_model=list[LogEventResponse])
def list_logs(
    db: Session = Depends(get_db),
    severity: str | None = None,
    host: str | None = None,
    user: str | None = None,
    event_type: str | None = None,
):
    query = db.query(LogEvent)
    if severity:
        query = query.filter(LogEvent.severity == severity)
    if host:
        query = query.filter(LogEvent.hostname == host)
    if user:
        query = query.filter(LogEvent.user == user)
    if event_type:
        query = query.filter(LogEvent.event_type == event_type)
    return query.order_by(LogEvent.id.desc()).limit(500).all()


@router.get("/files")
def list_log_files(db: Session = Depends(get_db)):
    files = db.query(LogFile).order_by(LogFile.id.desc()).all()
    return [
        {
            "id": file.id,
            "filename": file.filename,
            "checksum": file.checksum,
            "file_format": file.file_format,
            "parser_name": file.parser_name,
            "uploaded_at": file.uploaded_at,
            "file_size": file.file_size,
            "changed_from_previous": bool(file.changed_from_previous),
            "ingestion_metadata": file.ingestion_metadata,
        }
        for file in files
    ]

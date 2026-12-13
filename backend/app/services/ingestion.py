from sqlalchemy.orm import Session

from app.db.database import begin_write
from app.models import LogEvent, LogFile
from app.services.parsing import IngestionError, normalize_rows, parse_file_content
from app.utils.hash_utils import sha256_bytes

MAX_UPLOAD_BYTES = 2 * 1024 * 1024


def ingest_uploaded_file(db: Session, filename: str, content: bytes, parser_name: str = "auto") -> dict:
    filename = filename.replace("\\", "/").rsplit("/", 1)[-1].strip()
    if not filename or len(filename) > 255 or any(ord(char) < 32 or ord(char) == 127 for char in filename):
        raise IngestionError("Invalid filename")
    if len(content) > MAX_UPLOAD_BYTES:
        raise IngestionError("Upload limit is 2 MiB per file", 413)

    checksum = sha256_bytes(content)
    file_format, rows, metadata = parse_file_content(content, filename)
    normalized = normalize_rows(rows, parser_name)
    begin_write(db)
    existing = (
        db.query(LogFile)
        .filter_by(filename=filename, checksum=checksum, parser_name=parser_name)
        .order_by(LogFile.id.desc())
        .first()
    )
    if existing:
        return ingestion_result(existing, db.query(LogEvent).filter_by(log_file_id=existing.id).count(), True)

    previous = db.query(LogFile).filter_by(filename=filename).order_by(LogFile.id.desc()).first()
    file_record = LogFile(
        filename=filename, file_format=file_format, parser_name=parser_name, checksum=checksum,
        file_size=len(content), changed_from_previous=int(bool(previous and previous.checksum != checksum)),
        ingestion_metadata=metadata,
    )
    db.add(file_record)
    db.flush()
    db.add_all(LogEvent(log_file_id=file_record.id, **row) for row in normalized)
    db.commit()
    return ingestion_result(file_record, len(normalized), False)


def ingestion_result(file_record: LogFile, count: int, duplicate: bool) -> dict:
    return {
        "file_id": file_record.id,
        "filename": file_record.filename,
        "checksum": file_record.checksum,
        "changed_from_previous": bool(file_record.changed_from_previous),
        "parsed_events": count,
        "duplicate": duplicate,
        "metadata": file_record.ingestion_metadata,
    }

from typing import Any

from sqlalchemy.orm import Session

from app.models import LogEvent, LogFile
from app.services.parsing import normalize_rows, parse_file_content
from app.utils.hash_utils import sha256_bytes


def ingest_uploaded_file(db: Session, filename: str, content: bytes, parser_name: str = "auto") -> dict[str, Any]:
    checksum = sha256_bytes(content)
    file_format, rows, metadata = parse_file_content(content, filename)
    previous = (
        db.query(LogFile)
        .filter(LogFile.filename == filename)
        .order_by(LogFile.uploaded_at.desc())
        .first()
    )
    changed = 1 if previous and previous.checksum != checksum else 0

    normalized_rows = normalize_rows(rows, parser_name)
    file_record = LogFile(
        filename=filename,
        file_format=file_format,
        parser_name=parser_name,
        checksum=checksum,
        file_size=len(content),
        changed_from_previous=changed,
        ingestion_metadata=metadata,
    )
    db.add(file_record)
    db.flush()

    for row in normalized_rows:
        event = LogEvent(log_file_id=file_record.id, **row)
        db.add(event)

    db.commit()
    db.refresh(file_record)

    return {
        "file_id": file_record.id,
        "filename": filename,
        "checksum": checksum,
        "changed_from_previous": bool(changed),
        "parsed_events": len(normalized_rows),
        "metadata": metadata,
    }


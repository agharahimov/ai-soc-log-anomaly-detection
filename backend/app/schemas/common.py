from datetime import datetime
from typing import Any

from pydantic import BaseModel


class LogEventResponse(BaseModel):
    id: int
    log_file_id: int
    timestamp: datetime | None
    source: str
    hostname: str | None
    user: str | None
    ip_address: str | None
    event_type: str
    severity: str
    message: str
    raw_log: str
    parsed_fields: dict[str, Any]
    parser_name: str
    ingest_error: str | None
    missing_fields_count: int
    timestamp_issue: str | None

    class Config:
        from_attributes = True


class AlertUpdateRequest(BaseModel):
    status: str | None = None
    notes: str | None = None
    analyst_note: str | None = None


class DetectionRunRequest(BaseModel):
    model_type: str = "isolation_forest"
    contamination: float = 0.12
    threshold: float = 0.55
    min_events: int = 10


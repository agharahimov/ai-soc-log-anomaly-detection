from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from typing import Annotated

ParserName = Literal["auto", "auth", "web", "app"]
ModelType = Literal["isolation_forest", "lof"]
AlertStatus = Literal["new", "investigating", "closed", "false_positive"]
Note = Annotated[str, StringConstraints(strip_whitespace=True, max_length=4000)]


class LogEventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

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


class AlertUpdateRequest(BaseModel):
    status: AlertStatus | None = None
    notes: Note | None = None
    analyst_note: Note | None = None


class DetectionRunRequest(BaseModel):
    model_type: ModelType = "isolation_forest"
    contamination: float = Field(default=0.12, gt=0, le=0.5)
    threshold: float = Field(default=0.55, ge=0, le=1)
    min_events: int = Field(default=10, ge=3, le=5000)
    mode: Literal["both", "rules", "ml"] = "both"

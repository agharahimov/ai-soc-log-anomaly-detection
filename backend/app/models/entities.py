from sqlalchemy import JSON, Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db.database import Base


class LogFile(Base):
    __tablename__ = "log_files"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String, nullable=False, index=True)
    file_format = Column(String, nullable=False)
    parser_name = Column(String, nullable=False, default="auto")
    checksum = Column(String, nullable=False, index=True)
    file_size = Column(Integer, nullable=False)
    uploaded_at = Column(DateTime(timezone=True), server_default=func.now())
    changed_from_previous = Column(Integer, default=0)
    ingestion_metadata = Column(JSON, default=dict)

    events = relationship("LogEvent", back_populates="log_file", cascade="all, delete-orphan")


class LogEvent(Base):
    __tablename__ = "log_events"

    id = Column(Integer, primary_key=True, index=True)
    log_file_id = Column(Integer, ForeignKey("log_files.id"), nullable=False, index=True)
    timestamp = Column(DateTime(timezone=True), nullable=True, index=True)
    source = Column(String, default="unknown", index=True)
    hostname = Column(String, nullable=True, index=True)
    user = Column(String, nullable=True, index=True)
    ip_address = Column(String, nullable=True, index=True)
    event_type = Column(String, default="generic", index=True)
    severity = Column(String, default="low", index=True)
    message = Column(Text, default="")
    raw_log = Column(Text, nullable=False)
    parsed_fields = Column(JSON, default=dict)
    parser_name = Column(String, default="generic")
    ingest_error = Column(String, nullable=True)
    missing_fields_count = Column(Integer, default=0)
    timestamp_issue = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    log_file = relationship("LogFile", back_populates="events")
    alerts = relationship("Alert", back_populates="event")


class ModelRun(Base):
    __tablename__ = "model_runs"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    model_type = Column(String, nullable=False)
    threshold = Column(Float, nullable=False)
    contamination = Column(Float, nullable=False)
    trained_at = Column(DateTime(timezone=True), server_default=func.now())
    feature_summary = Column(JSON, default=dict)
    metrics = Column(JSON, default=dict)
    notes = Column(Text, nullable=True)

    alerts = relationship("Alert", back_populates="model_run")


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("log_events.id"), nullable=False, index=True)
    model_run_id = Column(Integer, ForeignKey("model_runs.id"), nullable=True, index=True)
    alert_type = Column(String, nullable=False, index=True)
    status = Column(String, default="new", index=True)
    severity = Column(String, default="medium", index=True)
    title = Column(String, nullable=False)
    reason = Column(Text, nullable=False)
    explanation = Column(Text, nullable=True)
    anomaly_score = Column(Float, nullable=True)
    confidence = Column(Float, nullable=True)
    rule_name = Column(String, nullable=True)
    related_user = Column(String, nullable=True, index=True)
    related_host = Column(String, nullable=True, index=True)
    related_ip = Column(String, nullable=True, index=True)
    notes = Column(Text, default="")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    event = relationship("LogEvent", back_populates="alerts")
    model_run = relationship("ModelRun", back_populates="alerts")
    analyst_notes = relationship("AnalystNote", back_populates="alert", cascade="all, delete-orphan")


class AnalystNote(Base):
    __tablename__ = "analyst_notes"

    id = Column(Integer, primary_key=True, index=True)
    alert_id = Column(Integer, ForeignKey("alerts.id"), nullable=False, index=True)
    note = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    alert = relationship("Alert", back_populates="analyst_notes")


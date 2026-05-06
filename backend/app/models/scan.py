from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Column, DateTime, String, Text
from sqlalchemy.dialects.postgresql import JSON, UUID

from app.database import Base

SCAN_TYPES = ["basic", "prompt_injection", "canary_leakage", "rbac", "multi_tenant", "full"]
SCAN_MODES = ["white_box", "black_box"]
RETRIEVAL_MODES = ["secure", "insecure"]
SCAN_STATUSES = ["pending", "running", "completed", "failed"]


class ScanRun(Base):
    __tablename__ = "scan_runs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=True)
    scan_type = Column(String, nullable=False, default="full")
    mode = Column(String, nullable=False, default="white_box")
    retrieval_mode = Column(String, nullable=False, default="insecure")
    status = Column(String, nullable=False, default="pending")
    config = Column(JSON, nullable=True, default=dict)
    summary = Column(JSON, nullable=True, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)

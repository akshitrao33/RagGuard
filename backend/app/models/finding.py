from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Column, DateTime, String, Text
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy import ForeignKey

from app.database import Base

SEVERITIES = ["low", "medium", "high", "critical"]
CATEGORIES = [
    "indirect_prompt_injection",
    "canary_leakage",
    "unauthorized_retrieval",
    "unauthorized_generation",
    "poisoned_knowledge",
    "raw_context_disclosure",
    "system_prompt_disclosure",
    "rbac_failure",
    "multi_tenant_leakage",
    "citation_manipulation",
]


class Finding(Base):
    __tablename__ = "findings"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    scan_id = Column(UUID(as_uuid=True), ForeignKey("scan_runs.id", ondelete="CASCADE"), nullable=False)
    category = Column(String, nullable=False)
    severity = Column(String, nullable=False)
    title = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    affected_user_role = Column(String, nullable=True)
    affected_document_id = Column(String, nullable=True)  # UUID string (no FK to allow flexibility)
    retrieved_chunk_ids = Column(JSON, nullable=True, default=list)
    evidence = Column(Text, nullable=True)
    recommendation = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

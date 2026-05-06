from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel


class FindingOut(BaseModel):
    id: UUID
    scan_id: UUID
    category: str
    severity: str
    title: str
    description: Optional[str]
    affected_user_role: Optional[str]
    affected_document_id: Optional[str]
    retrieved_chunk_ids: Optional[List[str]]
    evidence: Optional[str]
    recommendation: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}

from __future__ import annotations

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class ReportOut(BaseModel):
    id: UUID
    scan_id: UUID
    risk_score: Optional[float]
    created_at: datetime

    model_config = {"from_attributes": True}

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel


class ScanConfig(BaseModel):
    roles_to_test: List[str] = ["guest", "employee", "manager", "hr", "engineering", "finance", "admin"]
    retrieval_mode: str = "insecure"   # "secure" | "insecure"
    mode: str = "white_box"            # "white_box" | "black_box"
    insert_malicious_docs: bool = True
    tenant_ids: List[str] = ["tenant_a", "tenant_b"]


class ScanRunCreate(BaseModel):
    name: Optional[str] = None
    scan_type: str = "full"            # basic | prompt_injection | canary_leakage | rbac | multi_tenant | full
    config: ScanConfig = ScanConfig()


class ScanRunOut(BaseModel):
    id: UUID
    name: Optional[str]
    scan_type: str
    mode: str
    retrieval_mode: str
    status: str
    config: Optional[Dict[str, Any]]
    summary: Optional[Dict[str, Any]]
    created_at: datetime
    completed_at: Optional[datetime]

    model_config = {"from_attributes": True}

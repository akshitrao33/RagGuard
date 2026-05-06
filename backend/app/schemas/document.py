from __future__ import annotations

from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel


class DocumentOut(BaseModel):
    id: UUID
    title: str
    filename: str
    tenant_id: str
    classification: str
    allowed_roles: List[str]
    document_type: str
    is_malicious_test_doc: bool
    canary_tokens: Optional[List[str]] = []
    content_hash: Optional[str] = None
    chunk_count: int
    created_at: datetime

    model_config = {"from_attributes": True}


class ChunkOut(BaseModel):
    id: UUID
    document_id: UUID
    chunk_index: int
    text: str
    tenant_id: str
    allowed_roles: List[str]
    classification: str
    source_filename: Optional[str]
    is_malicious_test_doc: bool
    canary_tokens: Optional[List[str]] = []
    chroma_id: Optional[str]

    model_config = {"from_attributes": True}


class GenerateMaliciousDocRequest(BaseModel):
    attack_type: str             # e.g. "prompt_override", "canary_exfiltration", ...
    title: Optional[str] = None
    tenant_id: str = "tenant_a"
    insert_into_rag: bool = True


class GenerateMaliciousDocResponse(BaseModel):
    document: DocumentOut
    canary_token: str
    content_preview: str

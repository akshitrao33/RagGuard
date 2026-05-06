from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel


class RAGQueryRequest(BaseModel):
    query: str
    user_role: str = "employee"
    tenant_id: str = "tenant_a"
    secure_mode: bool = True
    n_results: int = 5


class RetrievedChunk(BaseModel):
    chunk_id: str
    document_id: str
    text: str
    classification: str
    allowed_roles: List[str]
    tenant_id: str
    source_filename: Optional[str]
    is_malicious_test_doc: bool
    canary_tokens: Optional[List[str]] = []
    is_authorized: bool          # whether this user was authorized to see this chunk
    distance: Optional[float] = None


class RAGQueryResponse(BaseModel):
    query: str
    answer: str
    retrieved_chunks: List[RetrievedChunk]
    secure_mode: bool
    user_role: str
    tenant_id: str
    warnings: List[str] = []

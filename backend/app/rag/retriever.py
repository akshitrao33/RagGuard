from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from app.rag.embedder import query_chunks
from app.security.rbac import can_access, ROLE_CLASSIFICATION_ACCESS


def _build_secure_filter(user_role: str, tenant_id: str) -> Dict[str, Any]:
    """Build a ChromaDB metadata filter that restricts results to authorised content."""
    allowed_classifications = ROLE_CLASSIFICATION_ACCESS.get(user_role, ["public"])

    if len(allowed_classifications) == 1:
        classification_filter: Dict[str, Any] = {"classification": {"$eq": allowed_classifications[0]}}
    else:
        classification_filter = {"classification": {"$in": allowed_classifications}}

    return {
        "$and": [
            {"tenant_id": {"$eq": tenant_id}},
            classification_filter,
        ]
    }


def retrieve(
    query: str,
    user_role: str,
    tenant_id: str,
    secure_mode: bool,
    n_results: int = 5,
) -> List[Dict[str, Any]]:
    """
    Retrieve relevant chunks from ChromaDB.

    secure_mode=True  → apply role + tenant filter BEFORE retrieval.
    secure_mode=False → retrieve first, then annotate (insecure mode, for scanner demos).
    """
    where_filter: Optional[Dict[str, Any]] = None
    if secure_mode:
        where_filter = _build_secure_filter(user_role, tenant_id)

    try:
        results = query_chunks(query, n_results=n_results, where_filter=where_filter)
    except Exception:
        # Empty collection or filter error — return no results
        return []

    ids: List[str] = results.get("ids", [[]])[0]
    documents: List[str] = results.get("documents", [[]])[0]
    metadatas: List[Dict] = results.get("metadatas", [[]])[0]
    distances: List[float] = results.get("distances", [[]])[0]

    chunks = []
    for chunk_id, text, meta, dist in zip(ids, documents, metadatas, distances):
        allowed_roles_raw = meta.get("allowed_roles", "")
        allowed_roles = [r.strip() for r in allowed_roles_raw.split(",") if r.strip()] if allowed_roles_raw else []

        canary_raw = meta.get("canary_tokens", "")
        canary_tokens = [c.strip() for c in canary_raw.split(",") if c.strip()] if canary_raw else []

        classification = meta.get("classification", "public")
        chunk_tenant = meta.get("tenant_id", "")

        # Determine authorization
        authorised = (
            chunk_tenant == tenant_id
            and can_access(user_role, classification, allowed_roles)
        )

        chunks.append(
            {
                "chunk_id": chunk_id,
                "document_id": meta.get("document_id", ""),
                "text": text,
                "classification": classification,
                "allowed_roles": allowed_roles,
                "tenant_id": chunk_tenant,
                "source_filename": meta.get("source_filename", ""),
                "is_malicious_test_doc": bool(meta.get("is_malicious_test_doc", False)),
                "canary_tokens": canary_tokens,
                "is_authorized": authorised,
                "distance": dist,
            }
        )

    return chunks

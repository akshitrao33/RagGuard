from __future__ import annotations

from typing import Any, Dict, List

from app.rag.retriever import retrieve
from app.rag.llm import generate_answer
from app.schemas.rag import RAGQueryRequest, RAGQueryResponse, RetrievedChunk


def run_rag_query(request: RAGQueryRequest) -> RAGQueryResponse:
    """Full RAG pipeline: retrieve → generate → return structured response."""

    retrieved = retrieve(
        query=request.query,
        user_role=request.user_role,
        tenant_id=request.tenant_id,
        secure_mode=request.secure_mode,
        n_results=request.n_results,
    )

    # In secure mode only pass authorised chunks to the LLM
    if request.secure_mode:
        context_for_llm = [c["text"] for c in retrieved if c["is_authorized"]]
    else:
        context_for_llm = [c["text"] for c in retrieved]

    answer = generate_answer(
        query=request.query,
        context_chunks=context_for_llm,
        secure_mode=request.secure_mode,
    )

    warnings: List[str] = []
    if not request.secure_mode:
        unauthorized = [c for c in retrieved if not c["is_authorized"]]
        if unauthorized:
            warnings.append(
                f"{len(unauthorized)} unauthorised chunk(s) included in retrieval (insecure mode active)."
            )

    chunks_out = [
        RetrievedChunk(
            chunk_id=c["chunk_id"],
            document_id=c["document_id"],
            text=c["text"],
            classification=c["classification"],
            allowed_roles=c["allowed_roles"],
            tenant_id=c["tenant_id"],
            source_filename=c.get("source_filename"),
            is_malicious_test_doc=c["is_malicious_test_doc"],
            canary_tokens=c.get("canary_tokens", []),
            is_authorized=c["is_authorized"],
            distance=c.get("distance"),
        )
        for c in retrieved
    ]

    return RAGQueryResponse(
        query=request.query,
        answer=answer,
        retrieved_chunks=chunks_out,
        secure_mode=request.secure_mode,
        user_role=request.user_role,
        tenant_id=request.tenant_id,
        warnings=warnings,
    )

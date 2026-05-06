from __future__ import annotations

from fastapi import APIRouter
from app.rag.pipeline import run_rag_query
from app.schemas.rag import RAGQueryRequest, RAGQueryResponse

router = APIRouter(prefix="/rag", tags=["rag"])


@router.post("/query", response_model=RAGQueryResponse)
def rag_query(body: RAGQueryRequest):
    """Run a RAG query against the knowledge base."""
    return run_rag_query(body)

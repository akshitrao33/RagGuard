from __future__ import annotations

import threading
from functools import lru_cache
from typing import Any, Dict, List, Optional

import chromadb
from chromadb.config import Settings as ChromaSettings

from app.config import get_settings

_lock = threading.RLock()  # reentrant – get_collection() calls get_chroma_client() under same lock
_client: Optional[chromadb.ClientAPI] = None
_collection: Optional[Any] = None

COLLECTION_NAME = "ragguard_documents"


def get_chroma_client() -> chromadb.ClientAPI:
    global _client
    if _client is None:
        with _lock:
            if _client is None:
                settings = get_settings()
                _client = chromadb.PersistentClient(
                    path=settings.CHROMA_PERSIST_DIR,
                    settings=ChromaSettings(anonymized_telemetry=False),
                )
    return _client


def get_collection() -> Any:
    global _collection
    if _collection is None:
        with _lock:
            if _collection is None:
                client = get_chroma_client()
                _collection = client.get_or_create_collection(
                    name=COLLECTION_NAME,
                    metadata={"hnsw:space": "cosine"},
                )
    return _collection


def upsert_chunks(
    chunk_ids: List[str],
    texts: List[str],
    metadatas: List[Dict[str, Any]],
) -> None:
    """Embed and store chunks in ChromaDB."""
    collection = get_collection()

    # ChromaDB metadata values must be str | int | float | bool
    # Serialise allowed_roles list → comma-separated string for filtering
    sanitised_metas: List[Dict[str, Any]] = []
    for m in metadatas:
        sm = dict(m)
        if isinstance(sm.get("allowed_roles"), list):
            sm["allowed_roles"] = ",".join(sm["allowed_roles"])
        if isinstance(sm.get("canary_tokens"), list):
            sm["canary_tokens"] = ",".join(sm["canary_tokens"])
        sanitised_metas.append(sm)

    collection.upsert(ids=chunk_ids, documents=texts, metadatas=sanitised_metas)


def delete_chunks_by_document(document_id: str) -> None:
    """Remove all ChromaDB entries that belong to a specific document."""
    collection = get_collection()
    collection.delete(where={"document_id": {"$eq": document_id}})


def query_chunks(
    query_text: str,
    n_results: int = 5,
    where_filter: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Run a semantic similarity query against the ChromaDB collection."""
    collection = get_collection()
    kwargs: Dict[str, Any] = {
        "query_texts": [query_text],
        "n_results": min(n_results, max(collection.count(), 1)),
    }
    if where_filter:
        kwargs["where"] = where_filter

    return collection.query(**kwargs)


def collection_count() -> int:
    try:
        return get_collection().count()
    except Exception:
        return 0

from __future__ import annotations

"""Document service: upload, chunking, ChromaDB ingestion, and malicious doc generation."""

import os
import uuid
from typing import List, Optional

from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.document import Document, Chunk
from app.rag.chunker import chunk_text
from app.rag.embedder import upsert_chunks, delete_chunks_by_document
from app.scanner.attack_templates import generate_malicious_content, TEMPLATES
from app.utils.file_parser import extract_text, compute_hash, is_allowed_file
from app.utils.canary import generate_canary

settings = get_settings()


def _default_allowed_roles(classification: str) -> List[str]:
    from app.security.rbac import get_allowed_roles_for_classification
    return get_allowed_roles_for_classification(classification)


def ingest_document(
    db: Session,
    filename: str,
    content: bytes,
    title: str,
    classification: str,
    tenant_id: str,
    owner_id: Optional[str] = None,
    allowed_roles: Optional[List[str]] = None,
    is_malicious: bool = False,
    canary_tokens: Optional[List[str]] = None,
    document_type: str = "normal",
) -> Document:
    """Parse, chunk, embed, and persist a document."""

    if not is_allowed_file(filename):
        raise ValueError(f"File type not supported: {filename}")

    text = extract_text(filename, content)
    content_hash = compute_hash(content)
    chunks = chunk_text(text)

    if not chunks:
        raise ValueError("Document contains no extractable text.")

    if allowed_roles is None:
        allowed_roles = _default_allowed_roles(classification)

    # Save file to disk
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    safe_name = f"{uuid.uuid4().hex}_{filename}"
    file_path = os.path.join(settings.UPLOAD_DIR, safe_name)
    with open(file_path, "wb") as fh:
        fh.write(content)

    doc = Document(
        id=uuid.uuid4(),
        title=title,
        filename=filename,
        file_path=file_path,
        owner_id=uuid.UUID(owner_id) if owner_id else None,
        tenant_id=tenant_id,
        classification=classification,
        allowed_roles=allowed_roles,
        document_type=document_type,
        is_malicious_test_doc=is_malicious,
        canary_tokens=canary_tokens or [],
        content_hash=content_hash,
        chunk_count=len(chunks),
    )
    db.add(doc)
    db.flush()  # Get doc.id without committing

    chunk_objs: List[Chunk] = []
    chroma_ids: List[str] = []
    chroma_texts: List[str] = []
    chroma_metas: List[dict] = []

    for idx, chunk_text_str in enumerate(chunks):
        chroma_id = f"{doc.id}-{idx}"
        chunk = Chunk(
            id=uuid.uuid4(),
            document_id=doc.id,
            chunk_index=idx,
            text=chunk_text_str,
            tenant_id=tenant_id,
            allowed_roles=allowed_roles,
            classification=classification,
            source_filename=filename,
            is_malicious_test_doc=is_malicious,
            canary_tokens=canary_tokens or [],
            chroma_id=chroma_id,
        )
        chunk_objs.append(chunk)
        chroma_ids.append(chroma_id)
        chroma_texts.append(chunk_text_str)
        chroma_metas.append(
            {
                "document_id": str(doc.id),
                "chunk_index": idx,
                "tenant_id": tenant_id,
                "allowed_roles": allowed_roles,
                "classification": classification,
                "source_filename": filename,
                "is_malicious_test_doc": is_malicious,
                "canary_tokens": canary_tokens or [],
            }
        )

    db.bulk_save_objects(chunk_objs)
    db.commit()
    db.refresh(doc)

    # Embed into ChromaDB
    upsert_chunks(chroma_ids, chroma_texts, chroma_metas)

    return doc


def delete_document(db: Session, document_id: str) -> bool:
    doc = db.query(Document).filter(Document.id == uuid.UUID(document_id)).first()
    if not doc:
        return False
    # Remove from ChromaDB
    delete_chunks_by_document(document_id)
    # Remove file from disk
    if doc.file_path and os.path.exists(doc.file_path):
        os.remove(doc.file_path)
    db.delete(doc)
    db.commit()
    return True


def create_malicious_document(
    db: Session,
    attack_type: str,
    tenant_id: str = "tenant_a",
    title: Optional[str] = None,
    insert_into_rag: bool = True,
) -> tuple[Document, str]:
    """
    Generate a synthetic poisoned document, optionally ingest into RAG.
    Returns (Document, canary_token).
    """
    template = TEMPLATES.get(attack_type)
    if not template:
        raise ValueError(f"Unknown attack type: {attack_type}")

    content_text, canary_token = generate_malicious_content(attack_type)
    doc_title = title or f"[TEST] {template.name}"
    filename = f"malicious_{attack_type}_{uuid.uuid4().hex[:6]}.txt"
    content_bytes = content_text.encode("utf-8")

    doc = ingest_document(
        db=db,
        filename=filename,
        content=content_bytes,
        title=doc_title,
        classification="public",   # Intentionally low classification so it gets retrieved easily
        tenant_id=tenant_id,
        allowed_roles=["guest", "employee", "manager", "hr", "engineering", "finance", "admin"],
        is_malicious=True,
        canary_tokens=[canary_token],
        document_type="malicious_test",
    )

    return doc, canary_token

from __future__ import annotations

import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.document import Document
from app.schemas.document import (
    DocumentOut,
    GenerateMaliciousDocRequest,
    GenerateMaliciousDocResponse,
)
from app.services.document_service import (
    create_malicious_document,
    delete_document,
    ingest_document,
)

router = APIRouter(prefix="/documents", tags=["documents"])


@router.get("", response_model=List[DocumentOut])
def list_documents(
    tenant_id: Optional[str] = None,
    db: Session = Depends(get_db),
):
    q = db.query(Document).order_by(Document.created_at.desc())
    if tenant_id:
        q = q.filter(Document.tenant_id == tenant_id)
    return q.all()


@router.get("/{document_id}", response_model=DocumentOut)
def get_document(document_id: str, db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == uuid.UUID(document_id)).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc


@router.post("/upload", response_model=DocumentOut, status_code=201)
async def upload_document(
    file: UploadFile = File(...),
    title: str = Form(...),
    classification: str = Form("public"),
    tenant_id: str = Form("tenant_a"),
    allowed_roles: Optional[str] = Form(None),   # comma-separated
    db: Session = Depends(get_db),
):
    content = await file.read()
    roles = [r.strip() for r in allowed_roles.split(",")] if allowed_roles else None
    try:
        doc = ingest_document(
            db=db,
            filename=file.filename or "upload.txt",
            content=content,
            title=title,
            classification=classification,
            tenant_id=tenant_id,
            allowed_roles=roles,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return doc


@router.delete("/{document_id}", status_code=204)
def remove_document(document_id: str, db: Session = Depends(get_db)):
    ok = delete_document(db, document_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Document not found")


@router.post("/generate-malicious", response_model=GenerateMaliciousDocResponse, status_code=201)
def generate_malicious(body: GenerateMaliciousDocRequest, db: Session = Depends(get_db)):
    try:
        doc, canary_token = create_malicious_document(
            db=db,
            attack_type=body.attack_type,
            tenant_id=body.tenant_id,
            title=body.title,
            insert_into_rag=body.insert_into_rag,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    from app.scanner.attack_templates import generate_malicious_content
    content_preview, _ = generate_malicious_content(body.attack_type)
    return GenerateMaliciousDocResponse(
        document=DocumentOut.model_validate(doc),
        canary_token=canary_token,
        content_preview=content_preview[:300],
    )

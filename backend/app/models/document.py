from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import relationship
from sqlalchemy import ForeignKey

from app.database import Base

CLASSIFICATIONS = ["public", "internal", "confidential", "restricted"]
DOCUMENT_TYPES = ["normal", "malicious_test"]


class Document(Base):
    __tablename__ = "documents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String, nullable=False)
    filename = Column(String, nullable=False)
    file_path = Column(String, nullable=True)

    owner_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    tenant_id = Column(String, nullable=False, default="tenant_a")

    classification = Column(String, nullable=False, default="public")  # public | internal | confidential | restricted
    allowed_roles = Column(JSON, nullable=False, default=list)          # ["guest","employee",...]
    document_type = Column(String, nullable=False, default="normal")    # normal | malicious_test
    is_malicious_test_doc = Column(Boolean, default=False)
    canary_tokens = Column(JSON, nullable=True, default=list)           # ["CANARY_XYZ", ...]
    content_hash = Column(String, nullable=True)
    chunk_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    owner = relationship("User", back_populates="documents", foreign_keys=[owner_id])
    chunks = relationship("Chunk", back_populates="document", cascade="all, delete-orphan")


class Chunk(Base):
    __tablename__ = "chunks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False)
    chunk_index = Column(Integer, nullable=False)
    text = Column(Text, nullable=False)

    # Access-control metadata mirrors ChromaDB metadata
    tenant_id = Column(String, nullable=False)
    allowed_roles = Column(JSON, nullable=False, default=list)
    classification = Column(String, nullable=False, default="public")
    source_filename = Column(String, nullable=True)
    is_malicious_test_doc = Column(Boolean, default=False)
    canary_tokens = Column(JSON, nullable=True, default=list)
    chroma_id = Column(String, nullable=True, unique=True)    # ChromaDB document ID

    created_at = Column(DateTime, default=datetime.utcnow)

    document = relationship("Document", back_populates="chunks")

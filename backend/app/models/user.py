from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base

ROLES = ["guest", "employee", "manager", "hr", "engineering", "finance", "admin"]
TENANTS = ["tenant_a", "tenant_b"]


class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False, index=True)
    role = Column(String, nullable=False)          # guest | employee | manager | hr | engineering | finance | admin
    tenant_id = Column(String, nullable=False)     # tenant_a | tenant_b
    hashed_password = Column(String, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    documents = relationship("Document", back_populates="owner", foreign_keys="Document.owner_id")

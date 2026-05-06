"""Initial schema

Revision ID: 001
Revises:
Create Date: 2026-01-01 00:00:00
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String, nullable=False),
        sa.Column("email", sa.String, nullable=False, unique=True),
        sa.Column("role", sa.String, nullable=False),
        sa.Column("tenant_id", sa.String, nullable=False),
        sa.Column("hashed_password", sa.String, nullable=True),
        sa.Column("is_active", sa.Boolean, default=True),
        sa.Column("created_at", sa.DateTime),
    )
    op.create_table(
        "documents",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("title", sa.String, nullable=False),
        sa.Column("filename", sa.String, nullable=False),
        sa.Column("file_path", sa.String, nullable=True),
        sa.Column("owner_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("tenant_id", sa.String, nullable=False),
        sa.Column("classification", sa.String, nullable=False),
        sa.Column("allowed_roles", postgresql.JSON),
        sa.Column("document_type", sa.String),
        sa.Column("is_malicious_test_doc", sa.Boolean, default=False),
        sa.Column("canary_tokens", postgresql.JSON),
        sa.Column("content_hash", sa.String, nullable=True),
        sa.Column("chunk_count", sa.Integer, default=0),
        sa.Column("created_at", sa.DateTime),
    )
    op.create_table(
        "chunks",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("document_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("documents.id", ondelete="CASCADE")),
        sa.Column("chunk_index", sa.Integer),
        sa.Column("text", sa.Text),
        sa.Column("tenant_id", sa.String),
        sa.Column("allowed_roles", postgresql.JSON),
        sa.Column("classification", sa.String),
        sa.Column("source_filename", sa.String),
        sa.Column("is_malicious_test_doc", sa.Boolean, default=False),
        sa.Column("canary_tokens", postgresql.JSON),
        sa.Column("chroma_id", sa.String, unique=True),
        sa.Column("created_at", sa.DateTime),
    )
    op.create_table(
        "scan_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String),
        sa.Column("scan_type", sa.String),
        sa.Column("mode", sa.String),
        sa.Column("retrieval_mode", sa.String),
        sa.Column("status", sa.String),
        sa.Column("config", postgresql.JSON),
        sa.Column("summary", postgresql.JSON),
        sa.Column("created_at", sa.DateTime),
        sa.Column("completed_at", sa.DateTime, nullable=True),
    )
    op.create_table(
        "findings",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("scan_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("scan_runs.id", ondelete="CASCADE")),
        sa.Column("category", sa.String),
        sa.Column("severity", sa.String),
        sa.Column("title", sa.String),
        sa.Column("description", sa.Text),
        sa.Column("affected_user_role", sa.String),
        sa.Column("affected_document_id", sa.String),
        sa.Column("retrieved_chunk_ids", postgresql.JSON),
        sa.Column("evidence", sa.Text),
        sa.Column("recommendation", sa.Text),
        sa.Column("created_at", sa.DateTime),
    )
    op.create_table(
        "reports",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("scan_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("scan_runs.id", ondelete="CASCADE"), unique=True),
        sa.Column("content_markdown", sa.Text),
        sa.Column("content_html", sa.Text),
        sa.Column("risk_score", sa.Float),
        sa.Column("created_at", sa.DateTime),
    )


def downgrade() -> None:
    op.drop_table("reports")
    op.drop_table("findings")
    op.drop_table("scan_runs")
    op.drop_table("chunks")
    op.drop_table("documents")
    op.drop_table("users")

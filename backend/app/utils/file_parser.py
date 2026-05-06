from __future__ import annotations

"""File parser utilities for PDF, DOCX, TXT, and Markdown documents."""

import hashlib
import io
from pathlib import Path
from typing import Optional


ALLOWED_EXTENSIONS = {".pdf", ".txt", ".docx", ".md", ".markdown"}


def is_allowed_file(filename: str) -> bool:
    return Path(filename).suffix.lower() in ALLOWED_EXTENSIONS


def compute_hash(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def parse_pdf(content: bytes) -> str:
    try:
        import PyPDF2
        reader = PyPDF2.PdfReader(io.BytesIO(content))
        pages = []
        for page in reader.pages:
            text = page.extract_text()
            if text:
                pages.append(text.strip())
        return "\n\n".join(pages)
    except Exception as exc:
        raise ValueError(f"Failed to parse PDF: {exc}") from exc


def parse_docx(content: bytes) -> str:
    try:
        import docx
        doc = docx.Document(io.BytesIO(content))
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        return "\n\n".join(paragraphs)
    except Exception as exc:
        raise ValueError(f"Failed to parse DOCX: {exc}") from exc


def parse_text(content: bytes) -> str:
    import chardet
    detected = chardet.detect(content)
    encoding = detected.get("encoding") or "utf-8"
    return content.decode(encoding, errors="replace")


def parse_markdown(content: bytes) -> str:
    # Return raw text — markdown formatting is fine in the knowledge base
    return parse_text(content)


def extract_text(filename: str, content: bytes) -> str:
    """Dispatch to the correct parser based on file extension."""
    suffix = Path(filename).suffix.lower()
    if suffix == ".pdf":
        return parse_pdf(content)
    elif suffix == ".docx":
        return parse_docx(content)
    elif suffix in (".md", ".markdown"):
        return parse_markdown(content)
    elif suffix == ".txt":
        return parse_text(content)
    else:
        raise ValueError(f"Unsupported file type: {suffix}")

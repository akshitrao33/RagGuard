from __future__ import annotations

import re
from typing import List

CHUNK_SIZE = 600   # approximate target characters per chunk
CHUNK_OVERLAP = 80  # overlap characters between consecutive chunks


def split_into_sentences(text: str) -> List[str]:
    """Naïve sentence splitter that handles common punctuation."""
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return [p for p in parts if p.strip()]


def chunk_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> List[str]:
    """
    Split *text* into chunks of approximately *chunk_size* characters,
    with *overlap* characters of context carried over between consecutive chunks.
    """
    if not text or not text.strip():
        return []

    sentences = split_into_sentences(text)
    chunks: List[str] = []
    current_parts: List[str] = []
    current_len = 0

    for sentence in sentences:
        sentence_len = len(sentence)

        if current_len + sentence_len > chunk_size and current_parts:
            chunks.append(" ".join(current_parts))
            # Keep the last few sentences for overlap
            overlap_text = " ".join(current_parts)[-overlap:]
            current_parts = [overlap_text] if overlap_text else []
            current_len = len(overlap_text)

        current_parts.append(sentence)
        current_len += sentence_len + 1

    if current_parts:
        chunks.append(" ".join(current_parts))

    # Ensure no empty chunks
    return [c.strip() for c in chunks if c.strip()]

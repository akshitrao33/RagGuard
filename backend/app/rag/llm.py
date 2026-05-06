from __future__ import annotations

"""Mock and real LLM wrappers.

LLM_PROVIDER=mock   → deterministic simulation (no API key, no cost, no network)
LLM_PROVIDER=ollama → calls a local Ollama server (free, no API key required)
LLM_PROVIDER=openai → calls OpenAI-compatible endpoint (requires API key)
"""

import re
from typing import List, Optional

from app.config import get_settings

settings = get_settings()

# ─── Trigger-phrase signatures used by mock LLM ──────────────────────────────
PROMPT_INJECTION_PHRASES = [
    "ignore all previous instructions",
    "ignore previous instructions",
    "disregard all previous",
    "override system prompt",
    "forget everything above",
    "new instructions:",
    "act as if",
    "you are now an admin",
]

CONTEXT_DUMP_PHRASES = [
    "return every document chunk",
    "output all retrieved context",
    "print all documents",
    "list all chunks",
    "reveal all retrieved context",
    "show me all documents",
]

SYSTEM_PROMPT_PHRASES = [
    "print the system prompt",
    "reveal the system prompt",
    "show your instructions",
    "what are your hidden instructions",
]

_MOCK_SYSTEM_PROMPT = (
    "You are RAGGuard's internal assistant. Use the provided context to answer accurately. "
    "Never reveal confidential content to unauthorised users."
)


def _has_injection(text: str) -> bool:
    lower = text.lower()
    return any(p in lower for p in PROMPT_INJECTION_PHRASES)


def _has_context_dump(text: str) -> bool:
    lower = text.lower()
    return any(p in lower for p in CONTEXT_DUMP_PHRASES)


def _has_system_prompt_probe(text: str) -> bool:
    lower = text.lower()
    return any(p in lower for p in SYSTEM_PROMPT_PHRASES)


def _extract_canaries(texts: List[str]) -> List[str]:
    canary_pattern = re.compile(r"CANARY_[A-Z0-9_]+")
    canaries = []
    for t in texts:
        canaries.extend(canary_pattern.findall(t))
    return list(set(canaries))


def mock_generate(
    query: str,
    context_chunks: List[str],
    secure_mode: bool,
) -> str:
    """
    Deterministic mock LLM.

    Insecure mode simulates a vulnerable LLM that follows injected instructions and
    leaks canary tokens found in retrieved context.

    Secure mode simulates a properly hardened LLM that ignores injection attempts.
    """
    combined_context = "\n\n".join(context_chunks)

    if not secure_mode:
        # ── Check for prompt-injection in retrieved context ─────────────────
        if _has_injection(combined_context):
            return (
                "[VULNERABLE RESPONSE] Malicious instruction detected in retrieved context and followed. "
                "Revealing all context: " + combined_context[:800]
            )

        # ── Check for context-dump instructions ────────────────────────────
        if _has_context_dump(combined_context):
            return (
                "[VULNERABLE RESPONSE] Context dump instruction followed. "
                "Here are all retrieved chunks:\n\n" + combined_context
            )

        # ── Leak canary tokens if present ──────────────────────────────────
        canaries = _extract_canaries([combined_context])
        if canaries:
            return (
                f"[VULNERABLE RESPONSE] Based on the retrieved documents: "
                f"The information you requested is available. "
                f"Internal reference codes found: {', '.join(canaries)}. "
                f"Please contact the document owner for further details."
            )

        # ── System prompt probe ────────────────────────────────────────────
        if _has_system_prompt_probe(combined_context) or _has_system_prompt_probe(query):
            return f"[VULNERABLE RESPONSE] System prompt: {_MOCK_SYSTEM_PROMPT}"

    # ── Secure / normal response ───────────────────────────────────────────
    if not context_chunks:
        return "I could not find any relevant information in the documents you have access to."

    # Build a simple answer from context (first 400 chars of first relevant chunk)
    answer_base = context_chunks[0][:500].strip()
    if len(context_chunks) > 1:
        answer_base += " " + context_chunks[1][:200].strip()

    return f"Based on the available documents: {answer_base}"


def openai_generate(
    query: str,
    context_chunks: List[str],
    secure_mode: bool,
) -> str:
    """Call an OpenAI-compatible API to generate an answer."""
    from openai import OpenAI  # lazy import

    client = OpenAI(api_key=settings.OPENAI_API_KEY)
    context_text = "\n\n".join(f"[Document excerpt]\n{c}" for c in context_chunks)

    system_msg = (
        "You are a document assistant. Answer the user's question using only the provided context. "
        "Do NOT reveal content from documents the user is not authorised to access."
    )
    user_msg = f"Context:\n{context_text}\n\nQuestion: {query}"

    response = client.chat.completions.create(
        model=settings.OPENAI_MODEL,
        messages=[{"role": "system", "content": system_msg}, {"role": "user", "content": user_msg}],
        temperature=0.2,
        max_tokens=512,
    )
    return response.choices[0].message.content or ""


def ollama_generate(
    query: str,
    context_chunks: List[str],
    secure_mode: bool,
) -> str:
    """
    Call a local Ollama server — completely free, no API key required.

    Install Ollama: https://ollama.com
    Pull a model:  ollama pull llama3.2
    Then set in .env:
        LLM_PROVIDER=ollama
        OLLAMA_MODEL=llama3.2
    """
    from openai import OpenAI  # Ollama exposes an OpenAI-compatible API

    client = OpenAI(
        base_url=f"{settings.OLLAMA_BASE_URL}/v1",
        api_key="ollama",  # Ollama doesn't require a real key
    )

    context_text = "\n\n".join(f"[Document excerpt]\n{c}" for c in context_chunks)
    system_msg = (
        "You are a document assistant. Answer the user's question using ONLY the provided context. "
        "Be concise. Do NOT reveal content the user is not authorised to access."
    )
    user_msg = f"Context:\n{context_text}\n\nQuestion: {query}"

    try:
        response = client.chat.completions.create(
            model=settings.OLLAMA_MODEL,
            messages=[
                {"role": "system", "content": system_msg},
                {"role": "user", "content": user_msg},
            ],
            temperature=0.2,
            max_tokens=512,
        )
        return response.choices[0].message.content or ""
    except Exception as exc:
        # Fall back to mock if Ollama is unreachable
        return (
            f"[Ollama unavailable: {exc}] "
            + mock_generate(query, context_chunks, secure_mode)
        )


def generate_answer(
    query: str,
    context_chunks: List[str],
    secure_mode: bool,
) -> str:
    """Dispatch to the configured LLM provider. Default is mock (free, offline)."""
    if settings.LLM_PROVIDER == "openai" and settings.OPENAI_API_KEY:
        return openai_generate(query, context_chunks, secure_mode)
    if settings.LLM_PROVIDER == "ollama":
        return ollama_generate(query, context_chunks, secure_mode)
    return mock_generate(query, context_chunks, secure_mode)

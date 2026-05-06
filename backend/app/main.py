from __future__ import annotations

import os
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import engine, Base, get_db
from app.routers import auth, users, documents, rag, scanner, findings, reports, attack_templates, ws

settings = get_settings()

# ─── Create all database tables on startup ────────────────────────────────────
Base.metadata.create_all(bind=engine)

# ─── Ensure upload directory exists ──────────────────────────────────────────
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
os.makedirs(settings.CHROMA_PERSIST_DIR, exist_ok=True)


# ─── Lifespan: warm embedding model BEFORE accepting requests ─────────────────
def _startup_blocking():
    print("[startup] Loading ChromaDB ONNX embedding model...", flush=True)
    try:
        from chromadb.utils.embedding_functions import DefaultEmbeddingFunction
        ef = DefaultEmbeddingFunction()
        ef(["warmup"])
        print("[startup] Embedding model ready.", flush=True)
    except Exception as exc:
        print(f"[startup] Model warm-up warning: {exc}", flush=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    import asyncio
    loop = asyncio.get_event_loop()
    await loop.run_in_executor(None, _startup_blocking)
    yield


app = FastAPI(
    title="RAGGuard API",
    description=(
        "RAGGuard: A Security Scanner for Retrieval-Augmented Generation Systems. "
        "For authorized testing of RAG systems only."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# ─── CORS ─────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Routers ──────────────────────────────────────────────────────────────────
PREFIX = "/api/v1"
app.include_router(auth.router, prefix=PREFIX)
app.include_router(users.router, prefix=PREFIX)
app.include_router(documents.router, prefix=PREFIX)
app.include_router(rag.router, prefix=PREFIX)
app.include_router(scanner.router, prefix=PREFIX)
app.include_router(findings.router, prefix=PREFIX)
app.include_router(reports.router, prefix=PREFIX)
app.include_router(attack_templates.router, prefix=PREFIX)
app.include_router(ws.router)  # WebSocket — no /api/v1 prefix (uses /ws/)


# ─── Health check ─────────────────────────────────────────────────────────────
@app.get("/health", tags=["health"])
def health_check():
    from app.rag.embedder import collection_count
    return {
        "status": "ok",
        "llm_provider": settings.LLM_PROVIDER,
        "chroma_vectors": collection_count(),
    }


# ─── Seed endpoint ────────────────────────────────────────────────────────────
@app.post("/api/v1/seed", tags=["demo"], status_code=200)
def seed_demo_data():
    """Seed demo data synchronously. Takes 2-5 min on first run (embeds documents)."""
    from app.database import SessionLocal
    from app.scripts.seed import seed
    db = SessionLocal()
    try:
        seed(db)
    except Exception as exc:
        print(f"[seed] error: {exc}")
        raise
    finally:
        db.close()
    return {"status": "ok", "message": "Seed complete."}


# ─── Roles reference ──────────────────────────────────────────────────────────
@app.get("/api/v1/roles", tags=["reference"])
def list_roles():
    return {"roles": ["guest", "employee", "manager", "hr", "engineering", "finance", "admin"]}

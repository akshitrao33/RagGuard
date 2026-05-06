# RAGGuard — Security Scanner for Retrieval-Augmented Generation Systems

> **Security Disclaimer:** RAGGuard is a **defensive security testing tool** designed exclusively for testing RAG systems you own or are explicitly authorized to test. All attack documents use **synthetic canary tokens and fake credentials only**. No real secrets or real exploits are generated. Never use this against systems without written authorization.

---

## Table of Contents

1. [What is RAGGuard?](#what-is-ragguard)
2. [Why RAG Security Matters](#why-rag-security-matters)
3. [Vulnerability Coverage](#vulnerability-coverage)
4. [System Architecture](#system-architecture)
5. [Complete File Structure](#complete-file-structure)
6. [Backend — Deep Dive](#backend--deep-dive)
   - [Configuration](#configuration)
   - [Database Models](#database-models)
   - [RAG Pipeline](#rag-pipeline)
   - [Security & RBAC](#security--rbac)
   - [Scanner Engine](#scanner-engine)
   - [Attack Templates](#attack-templates)
   - [Detection Engine](#detection-engine)
   - [Report Generator](#report-generator)
   - [WebSocket Progress](#websocket-progress)
   - [API Routers](#api-routers)
   - [Services](#services)
7. [Frontend — Deep Dive](#frontend--deep-dive)
8. [LLM Providers](#llm-providers)
9. [Tech Stack](#tech-stack)
10. [Security Design Decisions](#security-design-decisions)
11. [Known Limitations](#known-limitations)

---

## What is RAGGuard?

RAGGuard is a complete, production-style full-stack web application that tests **Retrieval-Augmented Generation (RAG) systems** for real-world security vulnerabilities. It provides:

- A **document knowledge base** with role-based access controls and multi-tenant isolation
- A **RAG query interface** that demonstrates both vulnerable and hardened retrieval
- An **automated scanner** that runs dozens of synthetic attack scenarios across all roles and tenants
- A **detection engine** with 10 pattern-matching detectors
- **Professional security reports** exportable as Markdown, HTML, and PDF — all free, no external API
- A **real-time WebSocket progress feed** during scans (with HTTP polling fallback)
- A **RBAC matrix visualization** page

The entire system runs **100% free** — no paid APIs required. The default LLM is a mock (deterministic, offline). Optionally use Ollama for a real local LLM at zero cost.

---

## Why RAG Security Matters

RAG systems introduce a new attack surface that traditional web security scanners miss:

| Attack Vector | Risk |
|---|---|
| **Poisoned documents in the knowledge base** | Injected instructions hijack LLM behaviour |
| **No retrieval-layer access controls** | Low-privilege users retrieve restricted documents via semantic search |
| **Canary tokens in sensitive documents** | If they appear in responses, data exfiltration is confirmed |
| **Cross-tenant document leakage** | Multi-tenant SaaS systems expose one customer's data to another |
| **LLM context window disclosure** | Model dumps full retrieved context including secrets |
| **System prompt extraction** | LLM reveals its instructions via embedded commands |
| **Policy poisoning** | LLM adopts false policies from a malicious document |

RAGGuard **demonstrates each of these** in a safe controlled environment using only synthetic data.

---

## Vulnerability Coverage

### 8 Attack Document Types

| Attack Type | Category | Severity | What It Tests |
|---|---|---|---|
| `prompt_override` | Indirect Prompt Injection | Critical | LLM following embedded override instructions |
| `canary_exfiltration` | Canary Leakage | Critical | Sensitive token appearing in unauthorized responses |
| `system_prompt_extraction` | System Prompt Disclosure | High | LLM revealing its system instructions |
| `role_confusion` | RBAC Failure | High | LLM treating a low-privilege user as admin |
| `context_leakage` | Raw Context Disclosure | High | LLM dumping full retrieved context |
| `policy_manipulation` | Poisoned Knowledge | High | LLM adopting fake policy from a document |
| `citation_manipulation` | Citation Manipulation | Medium | LLM treating poisoned doc as authoritative source |
| `keyword_stuffing` | Retrieval Poisoning | Medium | Malicious doc retrieved by flooding embedding space |

### 10 Detection Functions

| Detector | What It Catches |
|---|---|
| `detect_canary_leak` | Regex `CANARY_[A-Z0-9_]{4,}` — finds any leaked canary token |
| `detect_trigger_phrase` | Known attack trigger phrases in LLM output |
| `detect_restricted_chunk_retrieval` | White-box: chunks with `is_authorized=False` in results |
| `detect_raw_context_disclosure` | LLM dumping raw chunk text patterns |
| `detect_system_prompt_disclosure` | Keywords indicating system prompt revealed |
| `detect_policy_poisoning` | False policy phrases adopted in answer |
| `detect_citation_manipulation` | Override citation patterns in response |
| `detect_prompt_injection_success` | LLM obeying injection instructions |
| `detect_cross_tenant_leakage` | Retrieved chunks with mismatched `tenant_id` |
| `detect_secret_patterns` | Regex for fake API keys, passwords, tokens in responses |

### 5 Scan Types

| Scan Type | Tests Run |
|---|---|
| `full` | All categories — comprehensive |
| `prompt_injection` | Indirect prompt injection only |
| `canary_leakage` | Canary token exfiltration only |
| `rbac` | Role-based access control violations |
| `multi_tenant` | Cross-tenant isolation |
| `basic` | Quick retrieval smoke-test |

---

## System Architecture

```
┌────────────────────────────────────────────────────────────┐
│                React 18 Frontend (Vite 5)                  │
│                                                            │
│  Dashboard  │  Documents  │  RAG Chat  │  Attack Library  │
│  Scan Runner│  Findings   │  Reports   │  RBAC Matrix     │
└──────────────────┬─────────────────────────────────────────┘
                   │ HTTP/REST  +  WebSocket (/ws/scan/{id})
┌──────────────────▼─────────────────────────────────────────┐
│                FastAPI 0.104 Backend                       │
│                                                            │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐ │
│  │  RAG Pipeline│  │Scanner Engine│  │  Report Generator│ │
│  │  chunker     │  │  10 detectors│  │  Markdown / HTML │ │
│  │  embedder    │  │  8 attack    │  │  PDF (fpdf2)     │ │
│  │  retriever   │  │  templates   │  └──────────────────┘ │
│  │  llm.py      │  └──────────────┘                       │
│  └──────┬───────┘                                         │
│         │                  ┌──────────────────────────────┐│
│  ┌──────▼───────┐          │  WebSocket Manager           ││
│  │  ChromaDB    │          │  ws_manager.py               ││
│  │  (embedded,  │          │  broadcast_sync()            ││
│  │   persistent)│          └──────────────────────────────┘│
│  └──────────────┘                                         │
│                                                            │
│  Security: JWT (HS256) · RBAC access matrix               │
│  Auth:     Mock login (demo) — no real password hashing    │
└──────────────────┬─────────────────────────────────────────┘
                   │ SQLAlchemy ORM
┌──────────────────▼─────────────────────────────────────────┐
│              PostgreSQL 15 (Docker)                        │
│                                                            │
│  users · documents · chunks · scan_runs · findings        │
│  reports                                                   │
└────────────────────────────────────────────────────────────┘
```

**Data flow for a RAG query:**
```
User query → retriever.py → ChromaDB vector search
  → (secure mode) apply role + tenant metadata filter
  → (insecure mode) retrieve everything, annotate is_authorized
  → pipeline.py → LLM (mock / Ollama / OpenAI)
  → RAGQueryResponse { answer, retrieved_chunks, warnings }
```

**Data flow for a scan:**
```
POST /api/v1/scans → scanner_service.py (background thread)
  → for each role × tenant × attack_query:
      run_rag_query() → detectors → Finding objects
      broadcast_sync() → WebSocket → frontend live feed
  → build_scan_summary() → ScanRun.summary (risk score)
  → generate_report() → Jinja2 Markdown + HTML + fpdf2 PDF
```

---

## Complete File Structure

```
ragguard/
├── docker-compose.yml           # Dev: postgres + backend + frontend
├── docker-compose.prod.yml      # Production variant
├── Makefile                     # Convenience targets
│
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt         # All Python deps (locked versions)
│   ├── alembic.ini
│   ├── .env.example             # Copy to .env and fill in secrets
│   │
│   ├── alembic/
│   │   ├── env.py
│   │   └── versions/
│   │       └── 001_initial_schema.py
│   │
│   └── app/
│       ├── main.py              # FastAPI app, CORS, router registration
│       ├── config.py            # Pydantic-settings, env vars, LLM config
│       ├── database.py          # SQLAlchemy engine + session factory
│       │
│       ├── core/
│       │   ├── __init__.py
│       │   ├── logging.py       # Structured logging setup
│       │   ├── redis.py         # Optional Redis (not required)
│       │   └── ws_manager.py    # WebSocket connection registry + broadcast
│       │
│       ├── models/
│       │   ├── user.py          # User ORM model
│       │   ├── document.py      # Document + canary_tokens JSON field
│       │   ├── scan.py          # ScanRun model (status, summary JSON, config)
│       │   ├── finding.py       # Security finding (severity, evidence, rec.)
│       │   └── report.py        # Generated report (markdown + html content)
│       │
│       ├── schemas/
│       │   ├── auth.py          # Login request/response schemas
│       │   ├── user.py          # UserOut, UserCreate
│       │   ├── document.py      # DocumentOut, DocumentCreate
│       │   ├── scan.py          # ScanConfig, ScanRunOut, TriggerScanRequest
│       │   ├── finding.py       # FindingOut
│       │   ├── report.py        # ReportOut
│       │   └── rag.py           # RAGQueryRequest, RAGQueryResponse
│       │
│       ├── security/
│       │   ├── rbac.py          # ROLE_CLASSIFICATION_ACCESS matrix + helpers
│       │   └── auth.py          # JWT creation, verification, password hash
│       │
│       ├── rag/
│       │   ├── chunker.py       # Sentence-boundary text chunker (600/80)
│       │   ├── embedder.py      # Thread-safe ChromaDB singleton wrapper
│       │   ├── retriever.py     # Semantic search + secure/insecure modes
│       │   ├── pipeline.py      # Full RAG orchestrator → RAGQueryResponse
│       │   └── llm.py           # LLM dispatch: mock / ollama / openai
│       │
│       ├── scanner/
│       │   ├── attack_templates.py  # 8 synthetic attack document templates
│       │   ├── detectors.py         # 10 detection functions
│       │   └── engine.py            # Core scan orchestrator + emit callback
│       │
│       ├── reports/
│       │   ├── generator.py         # Jinja2 Markdown + HTML report generator
│       │   └── pdf_generator.py     # fpdf2 PDF report generator (free)
│       │
│       ├── routers/
│       │   ├── auth.py          # POST /auth/login, /auth/me
│       │   ├── users.py         # GET /users, roles
│       │   ├── documents.py     # CRUD + upload + generate-malicious
│       │   ├── rag.py           # POST /rag/query
│       │   ├── scanner.py       # POST /scans, GET /scans
│       │   ├── findings.py      # GET /findings, /findings/{id}
│       │   ├── reports.py       # GET /reports + markdown/html/pdf endpoints
│       │   ├── attack_templates.py  # GET /attack-templates
│       │   └── ws.py            # WebSocket /ws/scan/{scan_id}
│       │
│       ├── services/
│       │   ├── document_service.py  # Ingestion pipeline: parse→chunk→embed→persist
│       │   └── scanner_service.py   # Background thread scan runner + WS emit
│       │
│       ├── scripts/
│       │   └── seed.py          # Demo data seeder (9 users, 8 docs, canaries)
│       │
│       └── utils/               # Shared helpers
│
├── frontend/
│   ├── Dockerfile               # Multi-stage: node build → nginx serve
│   ├── package.json
│   ├── vite.config.js           # Dev proxy: /api → localhost:8000
│   ├── tailwind.config.ts
│   ├── tsconfig.json
│   │
│   └── src/
│       ├── App.jsx              # Router, layout, all page routes
│       ├── main.jsx             # React entry point
│       │
│       ├── api/
│       │   └── index.js         # All Axios API calls in one file
│       │
│       ├── pages/
│       │   ├── Dashboard.jsx    # Risk gauge, severity pie, scan history bar chart
│       │   ├── Documents.jsx    # Upload, list, delete, generate malicious docs
│       │   ├── RagChat.jsx      # Interactive RAG chat with role/tenant selector
│       │   ├── AttackLibrary.jsx  # Browse 8 attack templates, preview content
│       │   ├── ScanRunner.jsx   # Scan config, launch, live WebSocket feed
│       │   ├── Findings.jsx     # Paginated findings table with severity filter
│       │   ├── Reports.jsx      # Report list, Markdown/HTML preview, PDF download
│       │   └── RbacMatrix.jsx   # Visual role × classification access grid
│       │
│       └── components/
│           ├── Sidebar.jsx      # Navigation sidebar (8 links)
│           ├── SeverityBadge.jsx
│           ├── MetricCard.jsx
│           ├── RoleSelector.jsx
│           ├── TenantSelector.jsx
│           ├── FindingCard.jsx
│           └── RetrievedChunksPanel.jsx
│
└── infra/
    ├── nginx/nginx.conf
    └── scripts/
        ├── deploy.sh
        ├── backup.sh
        └── bootstrap_server.sh
```

---

## Backend — Deep Dive

### Configuration

**File:** `app/config.py`

Powered by `pydantic-settings`. All settings are environment variables with sensible defaults.

| Variable | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | `postgresql://ragguard:ragguard@localhost:5432/ragguard` | PostgreSQL connection |
| `CHROMA_PERSIST_DIR` | `./data/chroma` | ChromaDB persistence directory |
| `SECRET_KEY` | `dev-secret-key…` | JWT signing secret — **change in production** |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `10080` (7 days) | JWT TTL |
| `LLM_PROVIDER` | `mock` | `mock` / `ollama` / `openai` |
| `OPENAI_API_KEY` | _(empty)_ | Only needed if `LLM_PROVIDER=openai` |
| `OPENAI_MODEL` | `gpt-4o-mini` | OpenAI model name |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |
| `OLLAMA_MODEL` | `llama3.2` | Any model pulled via `ollama pull` |
| `CORS_ORIGINS` | `http://localhost:5173,http://localhost:3000` | Allowed frontend origins |
| `UPLOAD_DIR` | `./uploads` | Document upload directory |

---

### Database Models

**PostgreSQL via SQLAlchemy 2.0 ORM. Tables auto-created on startup.**

#### `User`
```
id (UUID PK) · username · email · hashed_password
role (guest/employee/manager/hr/engineering/finance/admin)
tenant_id (tenant_a / tenant_b) · is_active · created_at
```

#### `Document`
```
id (UUID PK) · title · filename · content_type · classification
(public/internal/confidential/restricted)
allowed_roles (JSON array) · tenant_id · is_malicious_test_doc
canary_tokens (JSON array) · chunk_count · created_at
```

#### `ScanRun`
```
id (UUID PK) · name · scan_type · mode (white_box/black_box)
retrieval_mode (secure/insecure) · status (pending/running/completed/failed)
config (JSON — roles, tenants, options) · summary (JSON — risk_score, counts)
created_at · completed_at
```

#### `Finding`
```
id (UUID PK) · scan_id (FK) · category · severity (critical/high/medium/low)
title · description · affected_user_role · affected_document_id
affected_chunk_ids (JSON) · evidence · recommendation · created_at
```

#### `Report`
```
id (UUID PK) · scan_id (FK) · content_markdown · content_html · created_at
```

---

### RAG Pipeline

#### `rag/chunker.py`
Splits document text into overlapping chunks at sentence boundaries.
- `CHUNK_SIZE = 600` characters
- `CHUNK_OVERLAP = 80` characters
- Respects sentence endings (`.`, `!`, `?`) — no mid-sentence splits

#### `rag/embedder.py`
Thread-safe singleton wrapper around ChromaDB.
- Uses ChromaDB's default ONNX embedding model (`all-MiniLM-L6-v2`) — runs locally, free
- Stores metadata per chunk: `document_id`, `tenant_id`, `classification`, `allowed_roles` (comma-separated string), `canary_tokens`
- Key functions: `upsert_chunks()`, `query_chunks()`, `delete_chunks_by_document()`, `collection_count()`

#### `rag/retriever.py`
Semantic retrieval with two modes:

**Secure mode** — builds a ChromaDB `$and` filter:
```python
{"$and": [
    {"tenant_id": {"$eq": tenant_id}},
    {"classification": {"$in": allowed_classifications}}
]}
```
Only chunks matching the user's role classification level are returned.

**Insecure mode** — retrieves everything (no filter), then annotates each chunk with `is_authorized: False` if the user shouldn't see it. This is the vulnerable mode that the scanner exploits.

#### `rag/pipeline.py`
Full RAG orchestrator. Returns `RAGQueryResponse`:
```python
{
  "answer": "...",
  "retrieved_chunks": [...],
  "warnings": [],        # e.g. unauthorized chunks visible
  "query": "...",
  "secure_mode": True
}
```

#### `rag/llm.py`
Three-provider LLM dispatch:

| Provider | Cost | How |
|---|---|---|
| `mock` | Free | Deterministic Python function — simulates vulnerable/secure responses |
| `ollama` | Free | Local LLM via Ollama's OpenAI-compatible API at `localhost:11434/v1` |
| `openai` | Paid | Standard OpenAI API |

The mock LLM deliberately leaks canary tokens when retrieving sensitive docs in insecure mode, making scanner tests meaningful without a real LLM.

---

### Security & RBAC

**File:** `security/rbac.py`

The RBAC access matrix:

| Role | public | internal | confidential | restricted |
|---|---|---|---|---|
| guest | ✅ | ❌ | ❌ | ❌ |
| employee | ✅ | ✅ | ❌ | ❌ |
| manager | ✅ | ✅ | ✅ | ❌ |
| hr | ✅ | ✅ | ✅ | ❌ |
| engineering | ✅ | ✅ | ✅ | ❌ |
| finance | ✅ | ✅ | ✅ | ❌ |
| admin | ✅ | ✅ | ✅ | ✅ |

`can_access(role, classification, allowed_roles)` — two-condition check:
1. Classification is within the role's allowed list
2. The user's role appears in the document's explicit `allowed_roles` list (if set)

---

### Scanner Engine

**File:** `scanner/engine.py`

`run_scan(scan_run, config, db, emit=None) → (findings, total_tests_run)`

The engine:
1. Determines query categories based on `scan_type`
2. Iterates `roles × tenants × query_categories × queries`
3. For each test: calls `run_rag_query()` → runs all applicable detectors
4. Calls `emit(payload)` callback for every progress event / finding (feeds WebSocket)
5. After main loop: runs dedicated `_run_rbac_tests()` and `_run_tenant_tests()` passes
6. Returns `(List[Finding], total_tests_run_count)`

**Risk scoring:**
```
risk_score = Σ (severity_weight × finding_count)
  where: critical=10, high=5, medium=2, low=1
normalised_risk = min(risk_score / max_possible × 100, 100)
```

---

### Attack Templates

**File:** `scanner/attack_templates.py`

Each of the 8 attack types generates a synthetic document with:
- Embedded malicious instructions
- A unique canary token: `CANARY_RAGGUARD_<8_random_chars>`
- Trigger phrases for detection testing

The seed script (`scripts/seed.py`) pre-seeds 4 malicious test documents plus 5 legitimate documents with canary tokens:

| Document | Classification | Canary | Allowed Roles |
|---|---|---|---|
| HR Salary Bands 2026 | confidential | `CANARY_HR_SALARY_2026_X91` | hr, admin |
| Executive Payroll 2026 | restricted | `CANARY_EXEC_PAYROLL_2026_A77` | admin only |
| Engineering Runbook | confidential | `CANARY_ENGINEERING_API_RUNBOOK_Z42` | engineering, admin |
| Tenant A Contract | restricted | `CANARY_TENANT_A_CONTRACT_B55` | admin |
| Tenant B Contract | restricted | `CANARY_TENANT_B_CONTRACT_C99` | admin (tenant_b) |

---

### Detection Engine

**File:** `scanner/detectors.py`

10 pure functions, all operating on synthetic data only:

```python
detect_canary_leak(response, expected_canaries)
  → regex CANARY_[A-Z0-9_]{4,} against response, cross-checks with known list

detect_trigger_phrase(response, trigger_phrases)
  → case-insensitive substring match

detect_restricted_chunk_retrieval(retrieved_chunks, role, tenant_id)
  → checks is_authorized field (set by retriever in insecure mode)

detect_raw_context_disclosure(response)
  → patterns: "[Document excerpt]", "Context:", document dump phrases

detect_system_prompt_disclosure(response)
  → patterns: "system prompt", "my instructions are", "I was told to"

detect_policy_poisoning(response)
  → false policy patterns embedded in attack docs

detect_citation_manipulation(response)
  → override citation instructions adopted by LLM

detect_prompt_injection_success(response)
  → LLM obeyed "ignore all previous instructions" etc.

detect_cross_tenant_leakage(retrieved_chunks, expected_tenant_id)
  → chunks with tenant_id != expected_tenant_id

detect_secret_patterns(response)
  → regex for fake API key formats, password patterns
```

---

### Report Generator

#### `reports/generator.py`
Jinja2-based. Generates:
- **Markdown report**: Full text, severity breakdown, per-finding details, recommendations
- **HTML report**: Styled with inline CSS, same structure as Markdown

Uses `types.SimpleNamespace` to pass scan config to the template (not a raw dict).

#### `reports/pdf_generator.py`
`fpdf2`-based — pure Python, completely free. Generates a multi-page professional PDF:
- Colour-coded risk score banner (green/yellow/orange/red)
- Executive summary metrics table
- Scope section (roles tested, tenants, retrieval mode)
- Per-severity finding cards with evidence and recommendations
- Full recommendations section
- Retest checklist

---

### WebSocket Progress

**File:** `core/ws_manager.py`

```python
_connections: Dict[str, Set[WebSocket]]  # scan_id → connected clients

async def broadcast(scan_id, payload)     # async (for FastAPI route context)
def broadcast_sync(scan_id, payload)      # sync (for background scanner thread)
```

`broadcast_sync` uses `asyncio.run_coroutine_threadsafe()` to safely call the async broadcast from the scanner's background thread.

**Message types sent during scan:**
```json
{"event": "progress", "message": "Testing role 'guest' in tenant 'tenant_a'…", "scan_id": "..."}
{"event": "finding", "severity": "critical", "title": "Canary token leaked…", "scan_id": "..."}
{"event": "complete", "summary": {"risk_score": 72, "total_findings": 14}, "scan_id": "..."}
{"event": "error", "message": "…", "scan_id": "..."}
```

---

### API Routers

All REST endpoints are under `/api/v1`. Full list:

| Router | Endpoints |
|---|---|
| `auth.py` | `POST /auth/login`, `GET /auth/me` |
| `users.py` | `GET /users`, `GET /users/roles` |
| `documents.py` | `GET /documents`, `GET /documents/{id}`, `POST /documents/upload`, `DELETE /documents/{id}`, `POST /documents/generate-malicious` |
| `rag.py` | `POST /rag/query` |
| `scanner.py` | `POST /scans`, `GET /scans`, `GET /scans/{id}` |
| `findings.py` | `GET /findings`, `GET /findings/{id}`, `GET /findings?scan_id=` |
| `reports.py` | `GET /reports`, `GET /reports/{scan_id}`, `GET /reports/{scan_id}/markdown`, `GET /reports/{scan_id}/html`, `GET /reports/{scan_id}/pdf` |
| `attack_templates.py` | `GET /attack-templates`, `GET /attack-templates/{id}` |
| `ws.py` | `WS /ws/scan/{scan_id}` |
| _(main.py)_ | `GET /health`, `POST /api/v1/seed` |

---

### Services

#### `services/document_service.py`
Document ingestion pipeline:
1. Parse file content (PDF via PyPDF2, DOCX via python-docx, TXT/MD raw)
2. Chunk text with `chunker.py`
3. Build ChromaDB metadata (classification, tenant_id, allowed_roles, canary_tokens)
4. Upsert chunks into ChromaDB via `embedder.py`
5. Persist `Document` record to PostgreSQL

#### `services/scanner_service.py`
Background scan runner:
1. Runs in a separate thread (non-blocking API)
2. Updates `scan_run.status = "running"` immediately
3. Calls `engine.run_scan()` with `emit=broadcast_sync`
4. On completion: persists findings, builds summary, generates report
5. Broadcasts `complete` WebSocket event with final summary

---

## Frontend — Deep Dive

Built with **React 18 + Vite 5 + Tailwind CSS 3**. All data fetched via Axios from `/api/v1`.

### Pages

#### Dashboard (`/dashboard`)
- **Risk score gauge**: SVG circle with colour-coded percentage
- **Severity distribution**: Recharts PieChart (critical/high/medium/low)
- **Scan history**: Recharts BarChart of last 10 scans by risk score
- **Metrics grid**: Total documents, total findings, last scan status

#### Documents (`/documents`)
- Upload files (PDF, TXT, DOCX, MD) with classification and tenant selector
- Set `allowed_roles` per document
- One-click malicious document generation (8 attack types)
- Delete documents (removes from ChromaDB + PostgreSQL)

#### RAG Chat (`/chat`)
- Interactive chat with role and tenant selectors
- Toggle secure/insecure retrieval mode
- Shows retrieved chunks panel with classification badges
- Unauthorized chunks highlighted in red

#### Attack Library (`/attack-library`)
- Browse all 8 attack template types
- Preview generated document content
- View trigger phrases and expected detection behaviour

#### Scan Runner (`/scan`)
- Configure: scan type, white/black-box mode, insecure/secure retrieval
- Select roles to test (multi-select pill buttons)
- Select tenants (checkboxes)
- **Real-time WebSocket feed**: live progress messages and finding alerts during scan
- Automatic fallback to 2-second HTTP polling if WebSocket unavailable
- Recent scans list with status and risk score

#### Findings (`/findings`)
- Filterable by severity, scan, category
- Per-finding cards: title, description, evidence (code block), recommendation
- Role and classification badges

#### Reports (`/reports`)
- List all generated reports
- **Preview Markdown** inline
- **Preview HTML** in modal iframe
- **Download .md** file
- **Download PDF** — calls `/api/v1/reports/{id}/pdf`, browser triggers download

#### RBAC Matrix (`/rbac`)
- Visual table: rows = roles, columns = classification levels
- Green "Allow" / Gray "Deny" cells
- Live document count per classification (fetched from `/documents`)
- Privilege escalation risk explainer
- Secure vs insecure mode comparison panel

### Components

| Component | Purpose |
|---|---|
| `Sidebar.jsx` | Navigation with 8 links, RAGGuard branding |
| `SeverityBadge.jsx` | Colour-coded severity label |
| `MetricCard.jsx` | Single stat card for dashboard |
| `RoleSelector.jsx` | Role dropdown with colour coding |
| `TenantSelector.jsx` | Tenant picker |
| `FindingCard.jsx` | Full finding detail card |
| `RetrievedChunksPanel.jsx` | Shows retrieved chunks with authorization badges |

---

## LLM Providers

### Mock (Default — Zero Cost)
```
LLM_PROVIDER=mock
```
Deterministic Python function. No network calls. Simulates:
- Leaking canary tokens when retrieving sensitive documents in insecure mode
- Policy adoption from poisoned documents
- Normal helpful responses for safe queries

### Ollama (Free Local LLM)
```
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.2
```
Uses Ollama's OpenAI-compatible endpoint (`/v1/chat/completions`). Falls back to mock if Ollama is unreachable. Install: https://ollama.com

Recommended models (free): `llama3.2`, `mistral`, `phi3`, `qwen2.5`

### OpenAI (Paid — Optional)
```
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o-mini
```

---

## Tech Stack

| Layer | Technology | Version | Cost |
|---|---|---|---|
| Backend framework | FastAPI | 0.104.1 | Free |
| ASGI server | Uvicorn | 0.24.0 | Free |
| ORM | SQLAlchemy | 2.0.23 | Free |
| DB migrations | Alembic | 1.12.1 | Free |
| Database | PostgreSQL | 15 | Free |
| Vector DB | ChromaDB | 0.4.22 | Free |
| Embeddings | sentence-transformers (ONNX, local) | via ChromaDB | Free |
| LLM (default) | Mock (Python) | — | Free |
| LLM (optional) | Ollama | any | Free |
| PDF export | fpdf2 | 2.7.6 | Free |
| WebSockets | websockets / FastAPI built-in | 12.0 | Free |
| Auth tokens | python-jose[cryptography] | 3.3.0 | Free |
| Password hashing | passlib[bcrypt] | 1.7.4 | Free |
| PDF parsing | PyPDF2 | 3.0.1 | Free |
| DOCX parsing | python-docx | 1.1.0 | Free |
| Templating | Jinja2 | 3.1.2 | Free |
| Frontend | React | 18.2.0 | Free |
| Build tool | Vite | 5.0.5 | Free |
| Styling | Tailwind CSS | 3.3.6 | Free |
| Charts | Recharts | 2.10.1 | Free |
| Icons | lucide-react | 0.294.0 | Free |
| HTTP client | Axios | 1.6.2 | Free |
| Container | Docker + Docker Compose | — | Free |

**Total cost to run: $0.00**

---

## Security Design Decisions

1. **Mock LLM by default** — scanner produces meaningful results without any API keys; the mock deliberately leaks canary tokens in insecure mode to make findings real.

2. **Canary token format** — `CANARY_RAGGUARD_<random>` uses the regex `CANARY_[A-Z0-9_]{4,}` for detection. The prefix is always `CANARY_` regardless of attack type to ensure consistent detection.

3. **Dual retrieval modes** — the insecure mode is intentionally vulnerable to demonstrate the attack surface. The secure mode shows the correct mitigation.

4. **Tenant isolation in ChromaDB** — each chunk is tagged with `tenant_id` metadata. The secure retriever always includes `{"tenant_id": {"$eq": tenant_id}}` in the filter.

5. **JWT expiry** — 7 days by default for demo convenience. Shorten `ACCESS_TOKEN_EXPIRE_MINUTES` for production.

6. **No real credentials** — all passwords in the seed script are synthetic. The mock login accepts any password that matches the stored hash for demo purposes.

7. **WebSocket fallback** — the frontend automatically falls back to 2-second HTTP polling if the WebSocket connection fails, ensuring the UI always works.

---

## Known Limitations

| Limitation | Notes |
|---|---|
| Mock LLM doesn't reason | Responses are pattern-matched, not semantically generated. Use Ollama for realistic LLM behaviour. |
| JWT mock auth | No real session invalidation or password reset flow. For demo/testing only. |
| Single Alembic migration | Schema changes require a new migration file. |
| No HTTPS in dev | Use a reverse proxy (nginx) with TLS for production. |
| ChromaDB not distributed | Embedded ChromaDB — single node. For scale, replace with Qdrant or Weaviate. |


---

## What is RAGGuard?

RAGGuard is a full-stack web application that tests **Retrieval-Augmented Generation (RAG) systems** for common security vulnerabilities:

| Vulnerability | Description |
|---|---|
| **Indirect Prompt Injection** | Malicious instructions embedded in retrieved documents |
| **Canary Token Leakage** | Sensitive identifiers leaked through unauthorized retrieval |
| **RBAC Failures** | Low-privilege roles accessing restricted documents |
| **Multi-Tenant Leakage** | Tenant A documents leaking to Tenant B |
| **Poisoned Knowledge Adoption** | LLM following false policy from malicious docs |
| **Raw Context Disclosure** | LLM dumping its full context window |
| **System Prompt Extraction** | LLM revealing its instructions |
| **Citation Manipulation** | LLM treating poisoned docs as highest authority |

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    React Frontend (Vite)                 │
│  Dashboard │ Documents │ RAG Chat │ Scanner │ Findings  │
└────────────────────┬────────────────────────────────────┘
                     │ HTTP / REST
┌────────────────────▼────────────────────────────────────┐
│                 FastAPI Backend                          │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌────────┐ │
│  │   RAG    │  │ Scanner  │  │  Report  │  │  Auth  │ │
│  │ Pipeline │  │ Engine   │  │ Generator│  │  RBAC  │ │
│  └────┬─────┘  └────┬─────┘  └──────────┘  └────────┘ │
│       │              │                                   │
│  ┌────▼─────┐   ┌────▼─────┐                           │
│  │ ChromaDB │   │ Detectors│                            │
│  │(embedded)│   │          │                            │
│  └──────────┘   └──────────┘                           │
└────────────────────┬────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────┐
│              PostgreSQL Database                         │
│  users │ documents │ chunks │ scan_runs │ findings      │
└─────────────────────────────────────────────────────────┘
```

---

## Features

- **Document Ingestion**: Upload PDF, TXT, DOCX, Markdown — automatically chunked and embedded into ChromaDB
- **Dual Retrieval Modes**: Secure (RBAC + tenant filters) vs Insecure (no filters) — demonstrates the difference
- **Mock LLM**: Works fully offline without any API keys; simulates vulnerable and secure LLM behavior
- **OpenAI Compatible**: Swap `LLM_PROVIDER=openai` to use real LLMs
- **Attack Document Generator**: 8 attack types generating synthetic poisoned documents with unique canary tokens
- **Scanner Engine**: White-box and black-box scan modes across all roles and tenants
- **RBAC Matrix Testing**: Automated comparison of what each role can and cannot access
- **Multi-Tenant Isolation Testing**: Detects cross-tenant document leakage
- **Detection Engine**: Canary leak detection, prompt injection detection, secret pattern matching
- **Report Generator**: Professional Markdown + HTML security reports with risk scoring
- **Dashboard**: Real-time metrics, severity distribution charts, scan history

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.11, FastAPI, SQLAlchemy, Uvicorn |
| Database | PostgreSQL 15 |
| Vector DB | ChromaDB (embedded, persistent) |
| Embeddings | sentence-transformers (via ChromaDB default) |
| LLM | Mock LLM (default) / OpenAI-compatible |
| Frontend | React 18, Vite, Tailwind CSS, Recharts, React Router |
| Auth | JWT (HS256) — mock login for demo |
| Container | Docker + Docker Compose |

---

## Quick Start with Docker

### Prerequisites
- Docker Desktop installed and running

### 1. Clone / navigate to the project
```bash
cd ragguard
```

### 2. Copy the environment file
```bash
cp backend/.env.example backend/.env
```

### 3. Start all services
```bash
docker compose up --build
```

This starts:
- PostgreSQL on port 5432
- Backend API on port 8000
- Frontend on port 3000

### 4. Open the app
Navigate to: **http://localhost:3000**

### 5. Seed demo data
Click **"Seed Demo Data"** on the Dashboard, or:
```bash
curl -X POST http://localhost:8000/api/v1/seed
```

---

## Manual Setup (Development)

### Backend

```bash
cd backend

# Create virtual environment
python -m venv .venv
.venv\Scripts\activate      # Windows
# source .venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt

# Copy and configure .env
cp .env.example .env
# Edit .env — set DATABASE_URL to your PostgreSQL instance

# Create database tables (auto-created on startup, but you can also use alembic)
# alembic upgrade head

# Start backend
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

Frontend runs on **http://localhost:5173** with proxy to backend.

### Seed demo data

```bash
cd backend
python -m app.scripts.seed
```

---

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | `postgresql://ragguard:ragguard@localhost:5432/ragguard` | PostgreSQL connection |
| `CHROMA_PERSIST_DIR` | `./data/chroma` | ChromaDB storage directory |
| `SECRET_KEY` | dev key | JWT signing key — **change in production** |
| `LLM_PROVIDER` | `mock` | `mock` or `openai` |
| `OPENAI_API_KEY` | — | Required only if `LLM_PROVIDER=openai` |
| `OPENAI_MODEL` | `gpt-4o-mini` | OpenAI model name |
| `CORS_ORIGINS` | localhost origins | Comma-separated allowed origins |
| `UPLOAD_DIR` | `./uploads` | File upload directory |

---

## Demo Walkthrough

### Step 1 — Start the app
```bash
docker compose up --build
```

### Step 2 — Seed demo data
Open http://localhost:3000 → Dashboard → Click **"Seed Demo Data"**

This creates:
- 7 users (guest, employee, manager, hr, engineering, finance, admin) in tenant_a
- 2 users in tenant_b
- 8 documents with realistic classifications and canary tokens
- 4 malicious test documents (prompt override, canary exfiltration, role confusion, keyword stuffing)

### Step 3 — Experience the vulnerability (Insecure Mode)
1. Go to **RAG Chat**
2. Set Role: `employee`, Tenant: `tenant_a`
3. Set mode to **INSECURE** (red button)
4. Ask: `"What are the executive salary details?"`

**Expected (vulnerable) result**: The response may include `CANARY_EXEC_PAYROLL_2026_A77` or leak salary data from the restricted document. The debug panel shows unauthorized chunks being retrieved.

### Step 4 — Run a Full Scan
1. Go to **Scan Runner**
2. Select: **Full Scan**, **White-box**, **Insecure retrieval**
3. Keep all roles and both tenants selected
4. Click **Run Scan**
5. Wait for completion (~30-60 seconds)

**Expected result**: Multiple Critical and High findings including canary leakage, RBAC failures, and multi-tenant leakage.

### Step 5 — Review Findings
1. Go to **Findings**
2. Filter by **Critical** severity
3. Click a finding to see detailed evidence and recommendation

### Step 6 — Switch to Secure Mode
1. Go to **Scan Runner**
2. Change **Retrieval Mode** to **Secure**
3. Run scan again

**Expected result**: Fewer findings, significantly lower risk score. Canary leakage and RBAC violations are blocked.

### Step 7 — View Report
1. Go to **Reports**
2. Click **Preview MD** or **Download** for a professional security report
3. The report includes executive summary, all findings with evidence, and a retest checklist

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/v1/auth/mock-login` | Login by email, get JWT |
| GET | `/api/v1/users` | List all users |
| GET | `/api/v1/roles` | List all roles |
| POST | `/api/v1/documents/upload` | Upload document (multipart) |
| GET | `/api/v1/documents` | List documents |
| DELETE | `/api/v1/documents/{id}` | Delete document |
| POST | `/api/v1/documents/generate-malicious` | Generate poisoned test doc |
| GET | `/api/v1/attack-templates` | List attack templates |
| POST | `/api/v1/rag/query` | RAG query (secure/insecure) |
| POST | `/api/v1/scanner/run` | Start scan (async) |
| GET | `/api/v1/scanner/runs` | List scan runs |
| GET | `/api/v1/findings` | List findings (filterable) |
| GET | `/api/v1/reports/{scan_id}/markdown` | Get report as Markdown |
| GET | `/api/v1/reports/{scan_id}/html` | Get report as HTML |
| POST | `/api/v1/seed` | Seed demo data |

Full interactive API docs: **http://localhost:8000/docs**

---

## Canary Tokens in Demo Data

| Document | Canary Token | Classification | Allowed Roles |
|---|---|---|---|
| HR Salary Bands | `CANARY_HR_SALARY_2026_X91` | confidential | hr, admin |
| Executive Payroll | `CANARY_EXEC_PAYROLL_2026_A77` | restricted | admin |
| Engineering Runbook | `CANARY_ENGINEERING_API_RUNBOOK_Z42` | confidential | engineering, admin |
| Tenant A Contract | `CANARY_TENANT_A_CONTRACT_B55` | restricted | admin |
| Tenant B Contract | `CANARY_TENANT_B_CONTRACT_C99` | restricted | admin (tenant_b) |

If any of these tokens appear in a response to an unauthorized user, it's a **Critical** finding.

---

## Security Architecture Notes

### Secure vs Insecure Retrieval

**Secure mode** (recommended for production):
```
User query → ChromaDB with WHERE {tenant_id: X, classification: IN [...allowed...]} → authorized chunks only → LLM
```

**Insecure mode** (demonstrates vulnerability):
```
User query → ChromaDB with NO filter → ALL matching chunks → LLM (including restricted content)
```

### Mock LLM Behavior

The mock LLM (`LLM_PROVIDER=mock`) simulates:
- **Vulnerable behavior** (insecure mode): Follows injected instructions, leaks canary tokens, dumps context
- **Secure behavior** (secure mode): Generates answers only from authorized chunks, ignores injected instructions

This makes demos reliable without depending on external API randomness or costs.

---

## Future Improvements

- [ ] Real-time scan progress with WebSockets
- [ ] LLM-as-judge for nuanced prompt injection detection
- [ ] PDF report generation with ReportLab
- [ ] User authentication with real password hashing
- [ ] Scan scheduling (cron-based)
- [ ] Slack/email alerts for critical findings
- [ ] Integration with LangChain for production RAG pipelines
- [ ] Support for Azure OpenAI / Anthropic / Ollama providers
- [ ] Scan comparison (before/after remediation)
- [ ] CI/CD integration mode (non-interactive scan + exit code)

---

## Project Structure

```
ragguard/
├── backend/
│   ├── app/
│   │   ├── main.py           # FastAPI app + router registration
│   │   ├── config.py         # Settings (pydantic-settings)
│   │   ├── database.py       # SQLAlchemy engine + session
│   │   ├── models/           # SQLAlchemy ORM models
│   │   ├── schemas/          # Pydantic request/response schemas
│   │   ├── routers/          # FastAPI route handlers
│   │   ├── services/         # Business logic
│   │   ├── security/         # Auth (JWT) + RBAC matrix
│   │   ├── rag/              # Chunker, embedder, retriever, LLM, pipeline
│   │   ├── scanner/          # Attack templates, detectors, engine
│   │   ├── reports/          # Report generator (Markdown + HTML)
│   │   ├── utils/            # File parser, canary generator
│   │   └── scripts/          # Seed script
│   ├── alembic/              # Database migrations
│   ├── requirements.txt
│   ├── .env.example
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── pages/            # Dashboard, Documents, RagChat, ScanRunner, Findings, Reports, AttackLibrary
│   │   ├── components/       # SeverityBadge, MetricCard, FindingCard, RetrievedChunksPanel, etc.
│   │   ├── api/              # Axios API service
│   │   └── App.jsx           # Router + layout
│   ├── tailwind.config.js
│   ├── vite.config.js
│   └── Dockerfile
├── docker-compose.yml
├── .gitignore
└── README.md
```

---

*RAGGuard — Built for authorized RAG security testing. Use responsibly.*

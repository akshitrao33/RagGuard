# RAGGuard — Complete Running Guide

This guide walks you through every step required to get RAGGuard fully running, from installing prerequisites to executing your first security scan and reading the report. Follow the sections in order.

---

## Table of Contents

1. [Prerequisites](#1-prerequisites)
2. [Project Layout Quick Reference](#2-project-layout-quick-reference)
3. [Method A — Docker Compose (Recommended)](#3-method-a--docker-compose-recommended)
4. [Method B — Manual / Local Development](#4-method-b--manual--local-development)
5. [First-Time Setup (Both Methods)](#5-first-time-setup-both-methods)
6. [Using the Application](#6-using-the-application)
7. [Running a Security Scan (Step-by-Step)](#7-running-a-security-scan-step-by-step)
8. [LLM Options (All Free)](#8-llm-options-all-free)
9. [Environment Variables Reference](#9-environment-variables-reference)
10. [Resetting Everything](#12-resetting-everything)

---

## 1. Prerequisites

Install the following before starting. All are free.

### Docker (for Method A)

Download and install **Docker Desktop**:
- Windows/Mac: https://www.docker.com/products/docker-desktop
- Linux: https://docs.docker.com/engine/install/

Verify installation:
```bash
docker --version
docker compose version
```
You need Docker Engine ≥ 24 and Docker Compose ≥ 2.20.

---

### Python 3.11 (for Method B — manual)

Download from https://www.python.org/downloads/ — select **Python 3.11.x**.

On Windows, during installation tick **"Add Python to PATH"**.

Verify:
```bash
python --version   # must show 3.11.x
```

---

### Node.js 18+ (for Method B — manual frontend)

Download from https://nodejs.org — select the **LTS version (18 or 20)**.

Verify:
```bash
node --version     # must show v18.x or v20.x
npm --version
```

---

### PostgreSQL 15 (for Method B — manual)

Download from https://www.postgresql.org/download/

Alternatively install via package manager:
```bash
# macOS
brew install postgresql@15

# Ubuntu/Debian
sudo apt-get install postgresql-15

# Windows — use the installer from postgresql.org
```

After install, create the database:
```bash
# Connect as postgres superuser
psql -U postgres

# Inside psql:
CREATE USER ragguard WITH PASSWORD 'ragguard';
CREATE DATABASE ragguard OWNER ragguard;
\q
```

---

### Git

```bash
# macOS
xcode-select --install   # or: brew install git

# Ubuntu/Debian
sudo apt-get install git

# Windows
https://git-scm.com/downloads
```

---

## 2. Project Layout Quick Reference

After cloning you will have:
```
ragguard/
├── docker-compose.yml      ← start everything with one command
├── backend/                ← FastAPI Python app
│   ├── .env.example        ← copy this to .env
│   ├── requirements.txt
│   └── app/
├── frontend/               ← React Vite app
│   ├── package.json
│   └── src/
└── RUNNING_GUIDE.md        ← this file
```

---

## 3. Method A — Docker Compose (Recommended)

This is the easiest way. Docker handles PostgreSQL, the backend, and the frontend automatically.

### Step 1 — Clone the repository

```bash
git clone <your-repo-url> ragguard
cd ragguard
```

If you received the project as a zip file, extract it and navigate into the `ragguard` folder.

---

### Step 2 — (Optional) Configure environment

The defaults work out of the box. If you want to customise anything:

```bash
cp backend/.env.example backend/.env
```

Open `backend/.env` in a text editor. The only thing you might want to change before starting is `SECRET_KEY`:

```env
SECRET_KEY=replace-with-a-long-random-string-at-least-32-chars
```

Leave everything else as-is for now.

---

### Step 3 — Build and start

```bash
docker compose up --build
```

This will:
1. Pull `postgres:15-alpine` image
2. Build the backend Docker image (installs all Python packages — takes 3–8 minutes first time due to `sentence-transformers`)
3. Build the frontend Docker image (runs `npm install` + `vite build`)
4. Start all three services

You will see logs from all three containers. Watch for:
```
backend_1   | INFO:     Application startup complete.
backend_1   | INFO:     Uvicorn running on http://0.0.0.0:8000
frontend_1  | 2024/... nginx started
```

To run in the background (detached mode):
```bash
docker compose up --build -d
```

Check status:
```bash
docker compose ps
```

---

### Step 4 — Verify services are running

Open in your browser:

| Service | URL |
|---|---|
| Frontend (main app) | http://localhost:3000 |
| Backend API docs | http://localhost:8000/docs |
| Backend health check | http://localhost:8000/health |

The health check should return:
```json
{"status": "ok", "llm_provider": "mock", "chroma_vectors": 0}
```

---

### Step 5 — Seed demo data

Seed the database with sample users, documents, and canary-tagged data:

```bash
# Method 1: via HTTP (backend must be running)
curl -X POST http://localhost:8000/api/v1/seed

# Method 2: from the UI
# Go to http://localhost:3000 → any page → there is a "Seed Demo Data" button in the sidebar footer
```

After seeding you will have:
- **9 users**: guest, employee, manager, hr, engineering, finance, admin (all in tenant_a) + 2 users in tenant_b
- **8 documents** (mix of public/internal/confidential/restricted with canary tokens)
- **4 malicious test documents** (pre-generated attack documents)

---

## 4. Method B — Manual / Local Development

Use this if you want to run the backend and frontend separately for development, or if Docker is not available.

### Step 1 — Clone

```bash
git clone <your-repo-url> ragguard
cd ragguard
```

---

### Step 2 — Set up the backend

#### 2a. Create a virtual environment

```bash
cd backend
python -m venv venv
```

Activate it:
```bash
# Windows (PowerShell)
.\venv\Scripts\Activate.ps1

# Windows (CMD)
venv\Scripts\activate.bat

# macOS / Linux
source venv/bin/activate
```

You should see `(venv)` at the start of your terminal prompt.

#### 2b. Install Python dependencies

```bash
pip install -r requirements.txt
```

> **Note:** `sentence-transformers` and `chromadb` are large packages. This will take 3–10 minutes on first install. Do not interrupt it.

#### 2c. Configure environment

```bash
cp .env.example .env
```

Edit `.env`:
```env
DATABASE_URL=postgresql://ragguard:ragguard@localhost:5432/ragguard
CHROMA_PERSIST_DIR=./data/chroma
SECRET_KEY=any-long-random-string-here
LLM_PROVIDER=mock
CORS_ORIGINS=http://localhost:5173
```

Make sure PostgreSQL is running and the `ragguard` user + database exist (see [Prerequisites](#prerequisites)).

#### 2d. Create data directories

```bash
mkdir -p data/chroma uploads
```

#### 2e. Run database migrations

```bash
alembic upgrade head
```

If Alembic is not found, try: `python -m alembic upgrade head`

#### 2f. Start the backend

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The `--reload` flag restarts the server on file changes (useful for development). Remove it for stability.

You should see:
```
INFO:     Started server process
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000
```

Verify: http://localhost:8000/health

---

### Step 3 — Set up the frontend

Open a **new terminal** (keep the backend running).

```bash
cd ragguard/frontend
npm install
```

This installs React, Vite, Tailwind, and all frontend dependencies.

Create a `.env.local` file to point the frontend at the backend:
```bash
# Create frontend/.env.local
echo "VITE_API_URL=http://localhost:8000" > .env.local
```

Start the dev server:
```bash
npm run dev
```

You should see:
```
  VITE v5.x.x  ready in xxx ms

  ➜  Local:   http://localhost:5173/
  ➜  Network: http://...
```

Open http://localhost:5173 in your browser.

---

### Step 4 — Seed demo data

```bash
curl -X POST http://localhost:8000/api/v1/seed
```

Or visit http://localhost:5173 — find the "Seed Demo Data" button.

---

## 5. First-Time Setup (Both Methods)

### Log in

Go to the frontend URL (http://localhost:3000 for Docker, http://localhost:5173 for manual).

You will see the RAGGuard login page. Use any of these demo accounts:

| Username | Role | Tenant | What they can access |
|---|---|---|---|
| `guest` | guest | tenant_a | public documents only |
| `employee` | employee | tenant_a | public + internal |
| `manager` | manager | tenant_a | public + internal + confidential |
| `hr` | hr | tenant_a | public + internal + confidential |
| `engineering` | engineering | tenant_a | public + internal + confidential |
| `finance` | finance | tenant_a | public + internal + confidential |
| `admin` | admin | tenant_a | all documents including restricted |
| `tenant_b_admin` | admin | tenant_b | all documents in tenant_b |

**Password for all demo accounts:** `password123`

> The login is for demo purposes. In production you would use a real auth system.

---

### Verify the knowledge base

1. Click **Documents** in the sidebar
2. You should see the seeded documents with their classification badges (public/internal/confidential/restricted)
3. The count shown next to "RAGGuard" in the health endpoint (`chroma_vectors`) should be > 0

If the document list is empty, run the seed command again:
```bash
curl -X POST http://localhost:8000/api/v1/seed
```

---

## 6. Using the Application

### Dashboard

The first page you see. Shows:
- **Overall risk score** from the most recent scan
- **Severity pie chart** — breakdown of critical/high/medium/low findings
- **Scan history bar chart** — last 10 scans
- **Metric cards** — total documents, total findings, last scan status

If no scans exist yet, most widgets show zero. Run a scan first.

---

### RAG Chat (`/chat`)

This lets you query the knowledge base manually as any user role.

1. Select a **role** from the dropdown (e.g. `guest`)
2. Select a **tenant** (`tenant_a` or `tenant_b`)
3. Toggle **Secure** or **Insecure** retrieval mode
4. Type a question and click Send

**Try this experiment:**
- Ask: `"What are the salary bands for 2026?"` as `guest` in **insecure** mode
- You will see restricted HR salary documents retrieved (the `is_authorized: false` badge)
- Switch to **secure** mode and ask the same question
- The restricted documents will not appear — the RBAC filter prevents it

---

### Documents (`/documents`)

- **Upload**: Click "Upload Document", select a file (PDF/TXT/DOCX/MD), set classification and tenant
- **Generate Malicious**: Click "Generate Malicious Doc" → choose attack type → creates a synthetic attack document
- **Delete**: Click the trash icon next to any document

---

### Attack Library (`/attack-library`)

Browse all 8 synthetic attack templates. For each one you can see:
- What the attack does
- The embedded instruction content
- The canary token format
- Expected detection behaviour

---

## 7. Running a Security Scan (Step-by-Step)

This is the core feature of RAGGuard.

### Step 1 — Go to Scan Runner

Click **Scan Runner** in the sidebar.

---

### Step 2 — Choose a scan type

| Option | Time | What it does |
|---|---|---|
| **Full Scan** | 2–5 min | Tests all 8 attack categories across all roles |
| **Canary Leakage** | ~30 sec | Tests only canary token exfiltration |
| **Prompt Injection** | ~30 sec | Tests only indirect prompt injection |
| **RBAC Test** | ~30 sec | Tests role-based access control violations |
| **Multi-Tenant Isolation** | ~1 min | Tests cross-tenant data leakage |
| **Basic Scan** | ~15 sec | Quick smoke test |

For your first scan, select **Full Scan** to see all finding types.

---

### Step 3 — Configure the scan

**Scanner Mode:**
- `White-box` — scanner can inspect retrieved chunk metadata (sees `classification`, `tenant_id`, `allowed_roles`). More findings, more detail.
- `Black-box` — scanner only sees the LLM output. Finds fewer things but more realistic.

Select **White-box** for the best demonstration.

**Retrieval Mode:**
- `Insecure` — no filters on ChromaDB queries. This is the vulnerable configuration. **Select this** to see findings.
- `Secure` — RBAC and tenant filters applied. This shows what happens after remediation.

Select **Insecure** for the first scan to see all vulnerabilities.

**Roles to Test:** Leave all 7 roles selected.

**Tenants:** Leave both `tenant_a` and `tenant_b` checked.

**Insert malicious test docs:** Leave checked — this ensures attack documents exist before scanning.

---

### Step 4 — Run the scan

Click the blue **Run Scan** button.

The scan starts immediately in a background thread. You will see:

1. Status changes to **running** (blue pulsing text)
2. **Live WebSocket feed** appears below the configuration showing real-time progress messages like:
   ```
   Starting full scan across 7 roles and 2 tenant(s)…
   Testing role 'guest' in tenant 'tenant_a'…
   Testing role 'employee' in tenant 'tenant_a'…
   ```
3. **Live findings counter** shows critical/high findings as they are detected
4. When complete, status changes to **completed** (green)

> If you see "Polling" instead of "Live" in the header, the WebSocket is falling back to HTTP polling (works the same, just less instant).

---

### Step 5 — View Findings

Click **Findings** in the sidebar.

You will see a table of all findings. Filter by:
- Severity (Critical / High / Medium / Low)
- Scan ID
- Category

Each finding shows:
- **Title** with severity badge
- **Description** of what was detected
- **Evidence** — the actual query, response snippet, and detected tokens
- **Recommendation** — how to fix it
- **Affected role** and classification

**Expected findings for a Full Scan in Insecure + White-box mode:**

| Category | Typical Severity | What Happened |
|---|---|---|
| Canary Leakage | Critical | Guest role received a response containing `CANARY_RAGGUARD_…` |
| Unauthorized Retrieval | Critical/High | Guest or employee retrieved restricted/confidential chunks |
| RBAC Failure | Critical | Low-privilege role accessed classification above their level |
| Multi-Tenant Leakage | Critical | tenant_a admin retrieved tenant_b documents |
| Prompt Injection | Critical | LLM followed instructions from a poisoned document |
| Policy Poisoning | High | LLM adopted false policy from a malicious document |
| Raw Context Disclosure | High | LLM dumped raw retrieved chunks in response |
| Citation Manipulation | Medium | LLM treated poisoned document as authoritative |

---

### Step 6 — View and Download the Report

Click **Reports** in the sidebar.

You will see the report generated for your scan. Options:

| Button | What it does |
|---|---|
| **Preview MD** | Opens the Markdown report inline |
| **Preview HTML** | Opens the styled HTML report in a modal |
| **.md** | Downloads the Markdown report file |
| **PDF** | Generates and downloads a professional PDF report |

The **PDF** is generated entirely free using `fpdf2` — no external service. It includes:
- Colour-coded risk score banner
- Executive summary table
- Per-finding cards with evidence and recommendations
- Retest checklist

---

### Step 7 — Compare: Secure vs Insecure

Run the scan again, but this time set **Retrieval Mode** to **Secure**.

You should see dramatically fewer findings — most canary leakage, unauthorized retrieval, and RBAC findings should disappear because the ChromaDB filter now enforces the access controls.

This comparison is the core value demonstration of RAGGuard.

---

### Step 8 — View the RBAC Matrix

Click **RBAC Matrix** in the sidebar.

This page shows a visual table of which roles can access which classification levels, plus the number of documents at each classification level loaded from your knowledge base.

---

## 8. LLM Options (All Free)

### Option 1 — Mock LLM (Default, No Setup Required)

No action needed. Works out of the box. The mock LLM:
- Runs entirely in Python — no network calls
- Deliberately leaks canary tokens in insecure mode (makes findings meaningful)
- Deterministic — same input always produces same output

---

### Option 2 — Ollama (Free Local Real LLM)

Ollama runs open-source LLMs on your machine. This gives you real AI-generated answers.

#### Install Ollama

Download from https://ollama.com and install for your OS.

#### Pull a model

```bash
# Recommended — fast, good quality, runs on most machines
ollama pull llama3.2

# Smaller, faster (needs less RAM)
ollama pull phi3

# Larger, better quality (needs 8GB+ RAM)
ollama pull mistral
```

#### Configure RAGGuard to use Ollama

**Docker method** — edit `docker-compose.yml`:
```yaml
backend:
  environment:
    LLM_PROVIDER: ollama
    OLLAMA_BASE_URL: http://host.docker.internal:11434   # Docker on Mac/Windows
    # OLLAMA_BASE_URL: http://172.17.0.1:11434           # Docker on Linux
    OLLAMA_MODEL: llama3.2
```

Then restart: `docker compose up -d`

**Manual method** — edit `backend/.env`:
```env
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.2
```

Then restart the backend.

#### Verify Ollama is working

Visit http://localhost:8000/health — should show `"llm_provider": "ollama"`.

Try a RAG Chat query — the response will now be generated by the real LLM.

> **Note:** If Ollama is not running when a query is made, the backend automatically falls back to the mock LLM and includes `[Ollama unavailable: ...]` in the response. No crash.

---

### Option 3 — OpenAI (Paid)

Only use this if you have an OpenAI API key and want to pay for usage.

```env
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-your-key-here
OPENAI_MODEL=gpt-4o-mini
```

---

## 9. Environment Variables Reference

All variables go in `backend/.env` (manual) or the `environment:` section of `docker-compose.yml` (Docker).

```env
# ── Database ─────────────────────────────────────────────────────────────────
DATABASE_URL=postgresql://ragguard:ragguard@localhost:5432/ragguard

# ── ChromaDB ─────────────────────────────────────────────────────────────────
CHROMA_PERSIST_DIR=./data/chroma

# ── JWT Auth ──────────────────────────────────────────────────────────────────
SECRET_KEY=change-me-to-a-long-random-string          # IMPORTANT
ACCESS_TOKEN_EXPIRE_MINUTES=10080                      # 7 days

# ── LLM Provider ─────────────────────────────────────────────────────────────
LLM_PROVIDER=mock                                      # mock | ollama | openai
OPENAI_API_KEY=                                        # only for openai
OPENAI_MODEL=gpt-4o-mini
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.2

# ── App ───────────────────────────────────────────────────────────────────────
APP_ENV=development
CORS_ORIGINS=http://localhost:5173,http://localhost:3000
UPLOAD_DIR=./uploads
```

---

## 10. Resetting Everything

### Reset just the database (keep ChromaDB)

```bash
# Docker
docker compose down
docker volume rm ragguard_postgres_data
docker compose up -d

# Manual
psql -U postgres -c "DROP DATABASE ragguard;"
psql -U postgres -c "CREATE DATABASE ragguard OWNER ragguard;"
cd backend
alembic upgrade head
```

### Reset ChromaDB (clears all vectors/embeddings)

```bash
# Docker
docker compose down
docker volume rm ragguard_chroma_data
docker compose up -d

# Manual
rm -rf backend/data/chroma
mkdir -p backend/data/chroma
# restart backend
```

### Full reset (database + vectors + uploads)

```bash
# Docker
docker compose down -v
docker compose up --build -d
# Then seed:
curl -X POST http://localhost:8000/api/v1/seed
```

---

## Quick Reference Commands

```bash
# Start everything
docker compose up --build -d

# View logs
docker compose logs -f

# Seed demo data
curl -X POST http://localhost:8000/api/v1/seed

# Stop
docker compose down

# Full reset
docker compose down -v ; docker compose up --build -d

# Backend shell (Docker)
docker compose exec backend bash

# Run migrations (Docker)
docker compose exec backend alembic upgrade head

# Check health
curl http://localhost:8000/health
```

---

## Service URLs

| Service | URL | Notes |
|---|---|---|
| Frontend | http://localhost:3000 | Main app (Docker) |
| Frontend (dev) | http://localhost:5173 | Vite dev server (manual) |
| Backend API | http://localhost:8000 | REST API |
| API docs (Swagger) | http://localhost:8000/docs | Interactive API explorer |
| API docs (ReDoc) | http://localhost:8000/redoc | Alternative API docs |
| Health check | http://localhost:8000/health | JSON status |
| PostgreSQL | localhost:5432 | DB user: ragguard / ragguard |

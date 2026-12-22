# Government Benefit Discovery and Application Assistant — Modules 1–10

An Agentic AI-powered citizen services platform designed to help citizens discover suitable government welfare schemes, check eligibility, manage and verify documents, extract structured document data via OCR, prepare auto-filled applications, hand off securely to official portals, and track application status.

This repository currently implements:
- **Module 1: User Registration and Login** (Citizen accounts, JWT + HttpOnly cookies, CSRF, password reset)
- **Module 2: Citizen Profile Management** (Multi-section personal, location, education, occupation, income, and family profiles structured for Modules 3–7)
- **Module 3: AI-Powered Government Scheme Discovery Agent** (LangGraph 6-node agent workflow, LangChain LLM provider abstraction, ChromaDB RAG pipeline, official scheme knowledge base, and React Scheme Discovery Dashboard)
- **Module 4: AI-Powered Scheme Eligibility Analysis** (Deterministic rule engine with AND/OR groups, LangGraph 8-stage evaluation & explanation workflow, assessment history, admin rule CRUD/verification, and React Eligibility Checker/Report/History pages)
- **Module 5: Document Requirement and Verification System** (Private local document vault with magic-byte/MIME/size validation, citizen document lifecycle, scheme-wise mandatory/optional checklists & completion progress, admin verification queue & audit history, and React My Documents/Upload/Checklist/Details/Admin Verification pages)
- **Module 6: OCR Document Processing and Information Extraction** (PyMuPDF digital text & scanned-PDF rendering, OpenCV/Pillow image preprocessing, Tesseract OCR engine with optional EasyOCR & grounded LangChain structuring, validation without silent guessing, citizen review/edit/confirm workflow separating raw OCR vs confirmed Module 7 auto-fill data, and OCR processing history)
- **Module 7: Application Form Assistance and Auto-Fill** (Scheme-specific multi-section dynamic forms across all field types, auto-fill from Module 2 Citizen Profile + explicitly confirmed Module 6 OCR records with field-level source provenance, draft saving/editing without mutating source records, application preview with document references & completion %, and explicit confirmation workflow without external portal submission)
- **Module 8: Application Submission** (Readiness validation across Module 7 fields and Module 5 mandatory documents, verified official government portal lookup without URL fabrication, citizen-controlled external portal redirection without CAPTCHA/OTP bypass, citizen-reported submission recording with optional private acknowledgement receipt upload, and automatic synchronization into Module 9 tracking)
- **Module 9: Application Status Tracking** (Centralized tracking dashboard with status filters & search, 8-state status transition validation distinguishing Official Verified / Administrator Verified / Citizen Reported updates, chronological timeline merging tracking & Module 5 document review events, Additional Information Request action recording linked to Module 5 documents, optional Official Status API sync client, and event-driven Notification Center)
- **Module 10: Admin Management** (Role-gated Administration console placed in a dedicated bottom sidebar dock with Overview & Review Queues linking to Document Verification and Tracking Management, User & Role governance with self-protection checks, Scheme catalog verification & domain validation, and RAG ingestion trigger)

---

## Tech Stack

- **Frontend:** React.js, Vite, JavaScript, Tailwind CSS, React Router DOM, Axios, Lucide React
- **Backend:** Python, FastAPI, SQLAlchemy ORM, Alembic, Pydantic, PyJWT, Passlib (`bcrypt`), SlowAPI
- **Database:** PostgreSQL
- **API Docs:** Swagger UI (`/docs`) & ReDoc (`/redoc`)

---

## Project Structure

```text
gov-benefit-assistant/
├── backend/
│   ├── alembic/                  # Alembic migration environment & versioned scripts
│   ├── app/
│   │   ├── api/
│   │   │   ├── dependencies.py   # Auth, CSRF, RBAC, and rate-limiter dependencies
│   │   │   ├── router.py         # Central API router (Modules 1–10 extension point)
│   │   │   └── v1/
│   │   │       ├── auth.py       # Registration, login, logout, password reset endpoints
│   │   │       └── users.py      # Basic user profile endpoints
│   │   ├── core/
│   │   │   ├── config.py         # Pydantic environment settings
│   │   │   ├── permissions.py    # Role-based access control utilities
│   │   │   └── security.py       # Bcrypt password hashing, JWT, CSRF, reset token hashing
│   │   ├── database/
│   │   │   ├── base.py           # SQLAlchemy DeclarativeBase
│   │   │   └── session.py        # Engine and session dependency
│   │   ├── middleware/
│   │   │   └── error_handler.py  # Structured JSON exception handlers
│   │   ├── models/
│   │   │   └── user.py           # User, UserProfile, PasswordResetToken ORM models
│   │   ├── repositories/
│   │   │   └── user_repository.py
│   │   ├── schemas/
│   │   │   ├── auth.py
│   │   │   └── user.py
│   │   ├── services/
│   │   │   ├── auth_service.py   # Auth workflows & EmailDeliveryService interface
│   │   │   └── user_service.py
│   │   └── main.py               # FastAPI application factory
│   ├── tests/
│   │   ├── conftest.py
│   │   ├── test_auth.py
│   │   └── test_users.py
│   ├── alembic.ini
│   ├── requirements.txt
│   └── .env.example
└── frontend/
    ├── src/
    │   ├── components/           # Reusable UI, AuthLayout, PasswordInput, Route Guards
    │   ├── context/              # AuthContext (session-backed, no localStorage tokens)
    │   ├── pages/                # Register, Login, ForgotPassword, ResetPassword, Dashboard
    │   ├── services/             # Centralized Axios client with CSRF & 401 handling
    │   ├── tests/                # Vitest + React Testing Library test suites
    │   └── utils/                # Client-side field validators
    ├── package.json
    ├── vite.config.js
    └── .env.example
```

---

## 1. Required Software Installation

Install the following before running the project locally:

1. **Python 3.11+** (tested with Python 3.14)
2. **Node.js 20+** and **npm 10+**
3. **PostgreSQL 15+** (local server or Docker container)
4. **Git**

---

## 2. Database Creation (PostgreSQL)

Start PostgreSQL and create the application database and user (or use your existing PostgreSQL superuser):

```sql
CREATE DATABASE gov_benefit_db;
CREATE USER gov_user WITH ENCRYPTED PASSWORD 'your_strong_password';
GRANT ALL PRIVILEGES ON DATABASE gov_benefit_db TO gov_user;
```

Or via `psql` CLI:

```bash
psql -U postgres -c "CREATE DATABASE gov_benefit_db;"
```

---

## 3. Environment Configuration

### Backend (`backend/.env`)

Copy `backend/.env.example` to `backend/.env` and update values:

```bash
cd backend
cp .env.example .env
```

Key variables in `backend/.env`:
- `DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/gov_benefit_db`
- `JWT_SECRET_KEY=<generate with: python -c "import secrets; print(secrets.token_urlsafe(64))">`
- `CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173`
- `COOKIE_SECURE=false` for local HTTP (`true` in HTTPS production)
- `DOCUMENT_STORAGE_DIR=./private_storage` (private local document vault outside frontend public folders)
- `MAX_DOCUMENT_FILE_SIZE_BYTES=5242880` (5 MB upload size limit)
- `ALLOWED_DOCUMENT_EXTENSIONS=pdf,jpg,jpeg,png`
- `RATE_LIMIT_DOCUMENT_UPLOAD=20/minute`
- `OCR_PRIMARY_ENGINE=tesseract` (`tesseract` or optional `easyocr`; install system Tesseract OCR binary for scanned PDFs/images and optionally set `TESSERACT_CMD`)
- `OCR_PDF_DPI=200`
- `OCR_MIN_CONFIDENCE=55.0`
- `OCR_USE_LLM_EXTRACTION=false` (set `true` with `LLM_API_KEY` to enable grounded LangChain fallback extraction strictly constrained to OCR text)

#### Configuring Email Delivery for Password Reset

- **Production / SMTP:** Set `EMAIL_ENABLED=true` and provide `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM_EMAIL`, and `SMTP_USE_TLS=true`.
- **Development Mode (`EMAIL_ENABLED=false`):** Reset tokens are **never** returned in API responses. Instead, the backend logs the generated password reset URL (`http://localhost:5173/reset-password?token=...`) to the backend console logs so you can test the full workflow safely without SMTP credentials.

### Frontend (`frontend/.env`)

```bash
cd frontend
cp .env.example .env
```

Default value:
```env
VITE_API_BASE_URL=http://localhost:8000/api/v1
```

---

## 4. Backend Setup, Migrations, and Execution

### Create Virtual Environment & Install Dependencies

```bash
cd backend
python -m venv .venv
```

Activate the virtual environment:
- **Windows (PowerShell):** `.\.venv\Scripts\Activate.ps1`
- **macOS / Linux:** `source .venv/bin/activate`

Install packages:

```bash
pip install -r requirements.txt
```

### Run Database Migrations (Alembic)

```bash
alembic upgrade head
```

### Ingest Verified Official Schemes, Rules & Document Requirements

```bash
python -m app.rag.seed_catalog
```

*(Seeds official central/state schemes into PostgreSQL & ChromaDB along with synthetic sample eligibility rules and scheme document requirements for testing. Alternatively, an authenticated `admin` user can trigger ingestion asynchronously via `POST /api/v1/admin/schemes/ingest`.)*

### Configure LLM & Embeddings (Optional for Grounded Fallback, Required for Live LLM Synthesis)

In `backend/.env`:
- `LLM_PROVIDER=gemini` (or `openai`)
- `LLM_MODEL=gemini-2.5-flash` (or `gpt-4o-mini`)
- `LLM_API_KEY=<your provider API key>`
- `EMBEDDING_PROVIDER=sentence_transformers` (or `gemini`, `openai`, `local_hash`)
- `EMBEDDING_MODEL=all-MiniLM-L6-v2`
- `CHROMA_PERSIST_DIRECTORY=./data/chroma`

### Start the FastAPI Server

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

---

## 5. Frontend Setup and Execution

```bash
cd frontend
npm install
npm run dev
```

Open the application in your browser at:
- **Frontend Portal:** http://localhost:5173

---

## 6. API Documentation Access

With the backend running, access interactive API documentation at:
- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc
- **Health Check:** http://localhost:8000/health

### Implemented Module 1 Endpoints

| Method | Endpoint | Description | Auth Required |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/auth/register` | Register a new citizen account & basic profile | No |
| `POST` | `/api/v1/auth/login` | Authenticate user & set HttpOnly JWT + CSRF cookies | No |
| `POST` | `/api/v1/auth/logout` | Clear auth and CSRF cookies | Cookie CSRF if logged in |
| `GET` | `/api/v1/auth/me` | Retrieve current authenticated user details | Yes |
| `POST` | `/api/v1/auth/forgot-password` | Request a time-limited password reset link | No |
| `POST` | `/api/v1/auth/reset-password` | Reset password with a valid single-use token | No |
| `GET` | `/api/v1/users/me` | Retrieve user profile basics | Yes |
| `PUT` | `/api/v1/users/me` | Update full name, mobile number, or language | Yes (+ CSRF for cookies) |

### Implemented Module 2 Endpoints (Citizen Profile & Family)

| Method | Endpoint | Description | Auth Required |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/profiles/` | Create citizen profile (one per user) | Yes (+ CSRF for cookies) |
| `GET` | `/api/v1/profiles/me` | Retrieve full structured citizen profile | Yes |
| `PUT` | `/api/v1/profiles/me` | Full update of citizen profile | Yes (+ CSRF for cookies) |
| `PATCH` | `/api/v1/profiles/me` | Partial update of citizen profile | Yes (+ CSRF for cookies) |
| `GET` | `/api/v1/profiles/me/completion` | Retrieve dynamic completion % & section status | Yes |
| `POST` | `/api/v1/profiles/me/family` | Add a family member record | Yes (+ CSRF for cookies) |
| `GET` | `/api/v1/profiles/me/family` | List all family members for current citizen | Yes |
| `PUT` | `/api/v1/profiles/me/family/{family_id}` | Update a specific family member record | Yes (+ CSRF for cookies) |
| `DELETE` | `/api/v1/profiles/me/family/{family_id}` | Delete a specific family member record | Yes (+ CSRF for cookies) |

### Implemented Module 3 Endpoints (Schemes, RAG & AI Discovery Agent)

| Method | Endpoint | Description | Auth Required |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/schemes` | List verified schemes with category/state/search filters | Yes |
| `GET` | `/api/v1/schemes/categories` | List available scheme categories | Yes |
| `GET` | `/api/v1/schemes/{scheme_id}` | Retrieve full scheme details & required documents | Yes |
| `POST` | `/api/v1/agents/discover` | Run LangGraph RAG discovery for authenticated citizen | Yes (+ CSRF for cookies) |
| `POST` | `/api/v1/agents/discover/search` | Natural-language scheme search via LangGraph agent | Yes (+ CSRF for cookies) |
| `GET` | `/api/v1/agents/discover/{session_id}` | Retrieve saved discovery session results | Yes |
| `POST` | `/api/v1/admin/schemes/ingest` | Trigger background official source ingestion & indexing | Admin (`role=admin`) |
| `GET` | `/api/v1/admin/schemes/ingestion-status` | Check latest background ingestion job status | Admin (`role=admin`) |

### Implemented Module 4 Endpoints (Eligibility Rules & Analysis)

| Method | Endpoint | Description | Auth Required |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/eligibility/analyze/{scheme_id}` | Evaluate citizen eligibility via rule engine & LangGraph | Yes (+ CSRF for cookies) |
| `GET` | `/api/v1/eligibility/assessments` | List authenticated citizen's assessment history | Yes |
| `GET` | `/api/v1/eligibility/assessments/{assessment_id}` | Retrieve saved eligibility assessment report | Yes |
| `GET` | `/api/v1/eligibility/schemes/{scheme_id}/requirements` | Retrieve published eligibility rules for a scheme | Yes |
| `POST` | `/api/v1/eligibility/assessments/{assessment_id}/refresh` | Re-run evaluation against latest profile & rules | Yes (+ CSRF for cookies) |
| `POST` | `/api/v1/admin/eligibility-rules/` | Create a scheme eligibility rule | Admin (`role=admin`) |
| `GET` | `/api/v1/admin/eligibility-rules/{scheme_id}` | List all rules for a scheme | Admin (`role=admin`) |
| `PUT` | `/api/v1/admin/eligibility-rules/{rule_id}` | Update rule & increment rule version | Admin (`role=admin`) |
| `DELETE` | `/api/v1/admin/eligibility-rules/{rule_id}` | Delete a scheme eligibility rule | Admin (`role=admin`) |
| `POST` | `/api/v1/admin/eligibility-rules/{rule_id}/verify` | Mark rule verified with UTC timestamp | Admin (`role=admin`) |

### Implemented Module 5 Endpoints (Documents, Checklists & Verification)

| Method | Endpoint | Description | Auth Required |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/documents/upload` | Upload & validate document (`PDF/JPG/JPEG/PNG`) to private storage | Yes (+ CSRF for cookies) |
| `GET` | `/api/v1/documents/` | List authenticated citizen's documents with status/search filters | Yes |
| `GET` | `/api/v1/documents/{document_id}` | Retrieve document details & verification audit history | Yes (owner) |
| `GET` | `/api/v1/documents/{document_id}/download` | Authenticated private file download/preview (`nosniff`, `no-store`) | Yes (owner) |
| `PUT` | `/api/v1/documents/{document_id}` | Update document metadata (JSON) or replace uploaded file (`multipart`) | Yes (+ CSRF for cookies) |
| `DELETE` | `/api/v1/documents/{document_id}` | Delete document metadata and stored private file | Yes (+ CSRF for cookies) |
| `GET` | `/api/v1/schemes/{scheme_id}/documents` | List document requirements for a scheme | Yes |
| `GET` | `/api/v1/schemes/{scheme_id}/documents/checklist` | Scheme document checklist matched against citizen uploads | Yes |
| `GET` | `/api/v1/schemes/{scheme_id}/documents/completion` | Mandatory document completion metrics (`verified` & non-expired only) | Yes |
| `POST` | `/api/v1/admin/document-requirements` | Create a scheme document requirement | Admin (`role=admin`) |
| `PUT` | `/api/v1/admin/document-requirements/{requirement_id}` | Update a scheme document requirement | Admin (`role=admin`) |
| `DELETE` | `/api/v1/admin/document-requirements/{requirement_id}` | Delete a scheme document requirement | Admin (`role=admin`) |
| `GET` | `/api/v1/admin/documents/pending` | List documents awaiting verification | Admin (`role=admin`) |
| `GET` | `/api/v1/admin/documents/{document_id}` | Retrieve document metadata, owner summary & verification history | Admin (`role=admin`) |
| `GET` | `/api/v1/admin/documents/{document_id}/download` | Stream private file for administrator preview | Admin (`role=admin`) |
| `POST` | `/api/v1/admin/documents/{document_id}/approve` | Approve document (`verified`) & log audit record | Admin (`role=admin`) |
| `POST` | `/api/v1/admin/documents/{document_id}/reject` | Reject document (`rejected` / `needs_replacement`) with reason | Admin (`role=admin`) |
| `GET` | `/api/v1/admin/documents/{document_id}/history` | Retrieve document verification audit trail | Admin (`role=admin`) |

### Implemented Module 6 Endpoints (OCR Processing & Structured Extraction)

| Method | Endpoint | Description | Auth Required |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/ocr/documents/{document_id}/process` | Run PyMuPDF/OpenCV/Tesseract OCR & structured extraction on a Module 5 document | Yes (+ CSRF for cookies) |
| `GET` | `/api/v1/ocr/jobs` | List OCR processing history for the authenticated citizen | Yes |
| `GET` | `/api/v1/ocr/documents/{document_id}/history` | List OCR processing runs for a specific citizen document | Yes (owner) |
| `GET` | `/api/v1/ocr/jobs/{job_id}` | Retrieve OCR job text, metadata, validation flags, and citizen edits | Yes (owner) |
| `PUT` | `/api/v1/ocr/jobs/{job_id}/review` | Save citizen corrections & manual entries (preserves raw OCR fields) | Yes (+ CSRF for cookies) |
| `POST` | `/api/v1/ocr/jobs/{job_id}/confirm` | Explicitly confirm reviewed fields for Module 7 Auto-Fill (never auto-overwrites CitizenProfile) | Yes (+ CSRF for cookies) |
| `GET` | `/api/v1/ocr/confirmed-data` | Retrieve confirmed OCR structured records for Module 7 Auto-Fill | Yes |

### Implemented Module 7 Endpoints (Application Forms & Auto-Fill)

| Method | Endpoint | Description | Auth Required |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/applications/forms` | List available scheme-specific application form definitions | Yes |
| `GET` | `/api/v1/applications/schemes/{scheme_id}/form` | Retrieve structured sections, fields, and rules for a scheme form | Yes |
| `POST` | `/api/v1/applications/schemes/{scheme_id}/start` | Create or resume an auto-filled application draft (Profile + Confirmed OCR only) | Yes (+ CSRF for cookies) |
| `GET` | `/api/v1/applications/` | List authenticated citizen's prepared application drafts and confirmed forms | Yes |
| `GET` | `/api/v1/applications/{application_id}` | Retrieve application draft values, sources, and validation summary | Yes (owner) |
| `POST` | `/api/v1/applications/{application_id}/autofill` | Refresh blank/unedited fields from latest Profile & confirmed OCR | Yes (+ CSRF for cookies) |
| `PUT` | `/api/v1/applications/{application_id}/draft` | Save incomplete or edited draft without altering Profile/OCR source records | Yes (+ CSRF for cookies) |
| `GET` | `/api/v1/applications/{application_id}/preview` | Section-by-section application preview with missing fields & Module 5 document refs | Yes (owner) |
| `POST` | `/api/v1/applications/{application_id}/confirm` | Validate required fields & confirm readiness (`CONFIRMED`; does not submit externally) | Yes (+ CSRF for cookies) |
| `DELETE` | `/api/v1/applications/{application_id}` | Delete a prepared application draft | Yes (+ CSRF for cookies) |

### Implemented Module 8 Endpoints (Application Submission)

| Method | Endpoint | Description | Auth Required |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/submission/ready-applications` | List prepared Module 7 applications with readiness & submission status | Yes |
| `GET` | `/api/v1/submission/{application_id}/readiness` | Evaluate readiness across Module 7 fields, Module 5 docs & portal link | Yes (owner) |
| `GET` | `/api/v1/submission/{application_id}/portal` | Retrieve verified official government portal URL & instructions | Yes (owner) |
| `POST` | `/api/v1/submission/{application_id}/record` | Record citizen-reported submission & optional private receipt upload | Yes (+ CSRF for cookies) |
| `GET` | `/api/v1/submission/{application_id}/record` | Retrieve recorded submission confirmation summary | Yes (owner) |
| `PUT` | `/api/v1/submission/{application_id}/record` | Update recorded submission details or replace receipt | Yes (+ CSRF for cookies) |
| `PUT` | `/api/v1/submission/admin/schemes/{scheme_id}/portal` | Update official portal URL & instructions for a scheme | Admin (`role=admin`) |

### Implemented Module 9 Endpoints (Application Tracking & Notifications)

| Method | Endpoint | Description | Auth Required |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/tracking/applications` | List tracked citizen applications with status filters & search | Yes |
| `POST` | `/api/v1/tracking/applications/{application_id}/start` | Register portal reference & submission date to start tracking | Yes (+ CSRF for cookies) |
| `GET` | `/api/v1/tracking/applications/{application_id}` | Retrieve tracked application details, additional info request & docs | Yes (owner) |
| `GET` | `/api/v1/tracking/applications/{application_id}/timeline` | Retrieve chronological status + Module 5 document review timeline | Yes (owner) |
| `GET` | `/api/v1/tracking/applications/{application_id}/status` | Retrieve current status snapshot and sync metadata | Yes (owner) |
| `POST` | `/api/v1/tracking/applications/{application_id}/manual-update` | Record citizen-reported portal update (`CITIZEN_REPORTED`) | Yes (+ CSRF for cookies) |
| `POST` | `/api/v1/tracking/applications/{application_id}/additional-info-action` | Record citizen completion action for an information request | Yes (+ CSRF for cookies) |
| `POST` | `/api/v1/tracking/applications/{application_id}/sync` | Sync via documented Official Status API (graceful when unconfigured) | Yes (+ CSRF for cookies) |
| `GET` | `/api/v1/notifications` | List in-app notifications (`unread_only` filter supported) | Yes |
| `GET` | `/api/v1/notifications/unread-count` | Retrieve unread notification badge count | Yes |
| `PUT` | `/api/v1/notifications/{notification_id}/read` | Mark a single notification as read | Yes (+ CSRF for cookies) |
| `PUT` | `/api/v1/notifications/mark-all-read` | Mark all unread notifications for the citizen as read | Yes (+ CSRF for cookies) |
| `GET` | `/api/v1/admin/tracking/applications` | List all tracked applications across citizens | Admin (`role=admin`) |
| `POST` | `/api/v1/admin/tracking/applications/{application_id}/status` | Publish `ADMIN_VERIFIED` status update & emit notification | Admin (`role=admin`) |

### Implemented Module 10 Endpoints (Admin Management)

| Method | Endpoint | Description | Auth Required |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/admin/management/overview` | Retrieve portal-wide metrics across users, schemes, documents, submissions, and tracking | Admin (`role=admin`) |
| `GET` | `/api/v1/admin/management/users` | Search and filter user accounts without exposing password hashes | Admin (`role=admin`) |
| `PATCH` | `/api/v1/admin/management/users/{user_id}` | Promote/demote roles or activate/deactivate accounts (blocks self-lockout) | Admin (`role=admin`) |
| `GET` | `/api/v1/admin/management/schemes` | List and filter schemes with verification status and portal metadata | Admin (`role=admin`) |
| `PATCH` | `/api/v1/admin/management/schemes/{scheme_id}` | Verify schemes, toggle availability, or update approved portal URLs | Admin (`role=admin`) |

---

## 7. Running Tests

### Backend Tests (`pytest`)

```bash
cd backend
pytest -v
```

### Frontend Tests (`Vitest` + React Testing Library)

```bash
cd frontend
npm test
```

### Frontend Production Build Check

```bash
cd frontend
npm run build
```

---

## Security Highlights

- **Password Hashing:** Bcrypt via Passlib (`CryptContext`); plain-text passwords are never stored.
- **Session Handling:** JWT access tokens stored in `HttpOnly`, `SameSite=Lax` cookies (no `localStorage` tokens).
- **CSRF Protection:** Double-submit `csrf_token` cookie validated via `X-CSRF-Token` header on mutating cookie-authenticated requests.
- **Password Reset Security:** Cryptographically random tokens (`secrets.token_urlsafe(32)`), stored as SHA-256 hashes with expiration and single-use invalidation.
- **Rate Limiting:** SlowAPI limits registration, login, and password reset endpoints.
- **RBAC Ready:** `UserRole` (`user`, `admin`) and `require_admin_user` dependency ready for Module 10.

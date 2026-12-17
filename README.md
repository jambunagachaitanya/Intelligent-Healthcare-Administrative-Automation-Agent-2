# MediAdmin AI — Intelligent Healthcare Administrative Automation

MediAdmin AI is a full-stack healthcare administrative automation web application built with **React**, **Tailwind CSS**, **FastAPI**, **SQLite + SQLAlchemy**, and **Google Gemini AI** (with a clearly labeled deterministic Demo Mode fallback when `GEMINI_API_KEY` is omitted).

> **Prototype & Privacy Notice:** This project uses synthetic, fictional demonstration records only. Do not store or upload real personal health information (PHI). The AI assistant strictly handles administrative workflows and blocks clinical/diagnostic queries.

---

## 1. Project Folder Structure

```text
mediadmin-ai/
├── README.md
├── backend/
│   ├── .env.example
│   ├── requirements.txt
│   ├── app/
│   │   ├── __init__.py
│   │   ├── config.py              # Environment settings, upload rules, CORS
│   │   ├── database.py            # SQLite engine & SQLAlchemy session
│   │   ├── main.py                # FastAPI app, lifespan seeding, zero-build SPA fallback
│   │   ├── models.py              # SQLAlchemy ORM models
│   │   ├── schemas.py             # Pydantic v2 validation schemas
│   │   ├── security.py            # PBKDF2 password hashing, JWT, RBAC, audit logging
│   │   ├── seed.py                # Fictional initial clinic dataset
│   │   ├── routers/
│   │   │   ├── ai_assistant.py    # /api/ai/* status, chat, human confirmation
│   │   │   ├── appointments.py    # /api/appointments/* CRUD + conflict detection
│   │   │   ├── auth.py            # /api/auth/* login, register, reset, users, audit logs
│   │   │   ├── billing.py         # /api/billing/* CRUD, mark-paid, summaries
│   │   │   ├── dashboard.py       # /api/dashboard/summary KPIs & charts
│   │   │   ├── documents.py       # /api/documents/* upload, text extraction, download
│   │   │   ├── insurance.py       # /api/insurance/* collection & manual verification
│   │   │   ├── notifications.py   # /api/notifications/* alerts & reminders
│   │   │   └── patients.py        # /api/patients/* CRUD & registration history
│   │   └── services/
│   │       ├── ai_agent.py        # Gemini AI / Demo Mode NLP + human-in-the-loop workflow
│   │       └── operations.py      # Shared business IDs, conflict & billing logic
│   └── tests/
│       └── test_api.py            # Pytest end-to-end API & RBAC test suite
└── frontend/
    ├── index.html
    ├── package.json
    ├── postcss.config.js
    ├── tailwind.config.js
    ├── vite.config.js
    └── src/
        ├── App.jsx
        ├── main.jsx
        ├── index.css
        ├── api/
        │   └── client.js
        ├── components/
        │   ├── Icons.jsx
        │   └── Layout.jsx
        ├── context/
        │   └── AuthContext.jsx
        └── pages/
            ├── AppointmentsPage.jsx
            ├── AssistantPage.jsx
            ├── AuthPage.jsx
            ├── BillingPage.jsx
            ├── DashboardPage.jsx
            ├── DocumentsPage.jsx
            ├── InsurancePage.jsx
            ├── NotificationsPage.jsx
            └── SettingsPage.jsx
```

---

## 2. Features & Modules

1. **Authentication & RBAC (`/api/auth/*`)**: Login, registration, forgot/reset password, change password, JWT logout revocation, `admin` & `staff` roles, and user management.
2. **Dashboard (`/api/dashboard/summary`)**: KPIs (total patients, today's/pending/completed appointments, pending bills, pending insurance), 7-day appointment bar chart, billing collection bar, department breakdown, quick actions, and recent activity feed.
3. **Patient Management (`/api/patients/*`)**: Register, edit, search by name/ID/email/phone, delete (Admin), and view full patient registration history across appointments, bills, insurance, and documents.
4. **Appointment Management (`/api/appointments/*`)**: Schedule, reschedule, cancel, filter by date/status, and automatic doctor/date/time conflict detection (`HTTP 409`).
5. **AI Administrative Assistant (`/api/ai/*`)**:
   - Uses Google Gemini (`google-genai`) when `GEMINI_API_KEY` is configured, or clearly labeled **Demo Mode** otherwise.
   - Grounded in live SQLite data (never invents records).
   - Blocks clinical diagnoses/treatment advice.
   - Requests missing fields and requires explicit staff confirmation (`/api/ai/confirm`) before modifying database records.
6. **Billing Management (`/api/billing/*`)**: Create sample bills, track `Unpaid`/`Partial`/`Paid`, search by patient ID, mark paid, and view collection summaries.
7. **Insurance Management (`/api/insurance/*`)**: Collect provider, policy, group, and plan details; track pending verification; never auto-approves claims (only `admin` can set `Verified` or `Rejected`).
8. **Document Management (`/api/documents/*`)**: Upload `.txt`, `.csv`, `.json`, `.md`, `.pdf`, `.png`, `.jpg`, `.jpeg` (max 5 MB), extract text (UTF-8 & `pypdf`), search, download securely, and delete (Admin).
9. **Notifications (`/api/notifications/*`)**: Filterable alerts for appointments, billing, insurance, and custom administrative reminders.
10. **Settings & Audit Logs**: Password management, AI integration status, Admin role management, and full security audit trail.

---

## 3. Environment Variables (`backend/.env`)

Copy `backend/.env.example` to `backend/.env`:

```env
MEDIADMIN_SECRET_KEY=change-this-to-a-strong-random-secret
DATABASE_URL=sqlite:///./mediadmin.db
GEMINI_API_KEY=
GEMINI_MODEL=gemini-2.5-flash
ACCESS_TOKEN_EXPIRE_MINUTES=480
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173,http://localhost:8000,http://127.0.0.1:8000
```

- Leave `GEMINI_API_KEY` blank to run in **Demo Mode** (all database queries and human-confirmed actions still work end-to-end).
- Provide a valid `GEMINI_API_KEY` to enable **Live Gemini AI** mode.

---

## 4. Installation & Running Locally

### Backend Setup (Required)

```powershell
cd mediadmin-ai\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Start the FastAPI backend:

```powershell
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### Option A: Single-Server Mode (No Node.js Required)

When `frontend/dist` has not been built, FastAPI automatically serves the React application from `frontend/src` at **http://127.0.0.1:8000** via `/spa-sources`!

### Option B: Vite Dev Server (If Node.js is Installed)

```powershell
cd mediadmin-ai\frontend
npm install
npm run dev
```

Open **http://127.0.0.1:5173** (proxies `/api/*` to `http://127.0.0.1:8000`). For production, run `npm run build` so FastAPI serves `frontend/dist` directly.

### Demo Login Credentials (Fictional)

- **Admin:** `admin` / `Admin@123`
- **Staff:** `staff` / `Staff@123`

---

## 5. API Documentation

Interactive Swagger / OpenAPI docs are available automatically when the backend is running:
- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`

Key Endpoints:
- `GET /api/health` — Service health & active AI mode (`live_gemini` or `demo_mode`)
- `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/logout`, `POST /api/auth/forgot-password`, `POST /api/auth/reset-password`
- `GET /api/auth/me`, `POST /api/auth/change-password`, `GET /api/auth/users`, `PATCH /api/auth/users/{id}/role`, `GET /api/auth/audit-logs`
- `GET /api/dashboard/summary`
- `GET/POST /api/patients`, `GET/PUT/DELETE /api/patients/{patient_id}`, `GET /api/patients/{patient_id}/history`
- `GET/POST /api/appointments`, `PUT /api/appointments/{appointment_id}`, `POST /api/appointments/{appointment_id}/cancel`
- `GET/POST /api/billing`, `GET /api/billing/summary`, `PUT /api/billing/{bill_id}`, `POST /api/billing/{bill_id}/mark-paid`
- `GET/POST /api/insurance`, `PUT /api/insurance/{insurance_id}`
- `GET/POST /api/documents`, `GET /api/documents/{document_id}`, `GET /api/documents/{document_id}/download`, `DELETE /api/documents/{document_id}`
- `GET/POST /api/notifications`, `POST /api/notifications/{id}/read`, `POST /api/notifications/read-all`
- `GET /api/ai/status`, `POST /api/ai/chat`, `POST /api/ai/confirm`

---

## 6. Running Tests

```powershell
cd mediadmin-ai\backend
.\.venv\Scripts\python.exe -m pytest -v
```

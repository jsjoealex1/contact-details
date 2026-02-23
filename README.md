# Contact Details Collection App

Production-ready, OS-agnostic web application to collect user contact details with secure 4-digit PIN auth. Single HTTPS URL suitable for sharing over WhatsApp.

## Stack

- **Frontend:** React 18 (Vite), minimal SPA
- **Backend:** FastAPI + Uvicorn (Python 3.12)
- **DB:** PostgreSQL
- **ORM / Migrations:** SQLAlchemy 2 + Alembic
- **Phone:** python-phonenumbers (E.164)
- **PIN hashing:** argon2-cffi (Argon2id)
- **Packaging:** Docker; docker-compose for local

All components are open-source with no license cost.

## Local run

### Prerequisites

- Docker and Docker Compose
- Or: Python 3.12, Node 20+, PostgreSQL 16

### With Docker Compose (recommended)

```bash
docker compose up --build
```

- API + SPA: **http://localhost:8000**
- Postgres: `localhost:5432` (user `postgres`, password `postgres`, db `sample`)

Migrations run automatically on container startup.

### Without Docker

1. **Database**

   Create a database and run migrations:

   ```bash
   cd backend
   pip install -r requirements.txt
   export DATABASE_URL=postgresql+psycopg2://postgres:postgres@localhost:5432/sample
   alembic upgrade head
   ```

2. **Backend**

   ```bash
   cd backend
   export SECRET_KEY=dev-secret
   export DEFAULT_COUNTRY=GB
   export ADMIN_TOKEN=dev-admin-token
   uvicorn app.main:app --reload --port 8000
   ```

3. **Frontend (dev)**

   ```bash
   cd frontend
   npm ci && npm run dev
   ```

   Use the Vite dev server URL (e.g. http://localhost:5173) and set the API base in the app if needed. For a single-URL production build, use the Docker build (frontend is served by FastAPI).

## Environment variables

| Variable | Description | Example |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL URL | `postgresql+psycopg2://user:pass@host:5432/db` |
| `SECRET_KEY` | Secret for signing tokens | Random string |
| `DEFAULT_COUNTRY` | Default country for phone parsing (non-US) | `GB` |
| `CORS_ALLOW_ORIGINS` | Allowed origins (use `*` for same-origin) | `*` |
| `ADMIN_TOKEN` | Static token for admin endpoints (`Authorization: Bearer <token>`) | Random string |

Copy `backend/.env.example` to `backend/.env` and set values.

## DB initialization and migrations

- Migrations: `backend/alembic/`.  
- Apply: `alembic upgrade head` (from `backend/` with `DATABASE_URL` set).  
- In Docker, migrations run in the container CMD before starting Uvicorn.

## Security notes

- **PII:** Email, phone, and address are treated as PII; handle and store accordingly.
- **PIN:** Stored only as Argon2id hash; never logged or exported.
- **Lockout:** 5 failed PIN attempts → 15-minute lockout; events logged in audit.
- **Admin (MVP):** Admin endpoints use a static `ADMIN_TOKEN` in `Authorization: Bearer`. For production, replace with JWT or OAuth2 and document in your security notes.
- **HTTPS:** Use HTTPS in production; the app does not terminate TLS (handled by the platform).

## API overview

- `POST /api/people/find-or-create` — Create or find by (email, phone); returns 201 created / 200 existing.
- `POST /api/people/auth` — Authenticate with email + phone + PIN; returns token and `person_id`.
- `GET /api/people/{personId}` — Get person (requires `Authorization: Bearer <user token>`).
- `PUT /api/people/{personId}` — Update person (requires user token).
- `POST /api/people/{personId}/pin` — Change PIN (requires user token, old + new PIN).
- `GET /api/admin/people/export.csv` — CSV export of all contacts (no PIN/pinHash). Requires `Authorization: Bearer <ADMIN_TOKEN>`.
- `POST /api/admin/people/{personId}/reset-pin` — Generate short-lived reset token. Requires admin token.
- `GET /healthz` — Health check.

OpenAPI: `/openapi.json`.

## Deploy (single HTTPS URL for WhatsApp)

The app is built as one image: FastAPI serves the API and the built React SPA from the same origin, so one URL works for both (and for WhatsApp sharing).

### Render.com

1. Create a **PostgreSQL** database (Render dashboard).
2. Create a **Web Service**; connect your repo; set **Dockerfile path** to `Dockerfile` (repo root).
3. Add environment variables: `DATABASE_URL` (from the Postgres service), `SECRET_KEY`, `DEFAULT_COUNTRY`, `ADMIN_TOKEN`, `CORS_ALLOW_ORIGINS` (e.g. `*` for same origin).
4. Deploy. Migrations run on startup.
5. Use the generated HTTPS URL (e.g. `https://your-service.onrender.com`) as your single link for WhatsApp.

### Fly.io

1. Create app and attach Postgres (or use existing):

   ```bash
   fly postgres create
   fly postgres attach <postgres-app-name>
   ```

2. Set secrets:

   ```bash
   fly secrets set SECRET_KEY=xxx DEFAULT_COUNTRY=GB ADMIN_TOKEN=xxx
   ```

3. Deploy (Dockerfile at repo root):

   ```bash
   fly deploy
   ```

4. Your app will be at `https://<app-name>.fly.dev`. Use this as your single HTTPS URL for WhatsApp.

## WhatsApp publish checklist

- [ ] Build and run locally: `docker compose up --build`.
- [ ] Apply migrations (automatic in Docker, or run `alembic upgrade head`).
- [ ] Deploy to Render or Fly; set all required env vars.
- [ ] Confirm form loads at the HTTPS URL.
- [ ] Test: submit new contact (201), submit again same email+phone (200).
- [ ] Test: sign in with email + phone + PIN; edit details and change PIN.
- [ ] Test: wrong PIN 5 times → 423 Locked.
- [ ] Test: admin export CSV with `Authorization: Bearer <ADMIN_TOKEN>`; confirm no PIN/pinHash in CSV.
- [ ] Share the single HTTPS URL via WhatsApp.

## Tests

From `backend/`:

```bash
pip install -r requirements.txt
pytest
```

Runs unit tests for normalization, PIN hashing/verify, lockout, and uniqueness (schema). Integration tests that need Postgres are under the `integration` marker; run with `pytest -m integration` when a test database is available.

## Project layout

```
backend/
  app/
    api/          # Routers (people, admin, health)
    core/         # Config, security, lockout, logging
    db/           # Models, session, Alembic
    schemas/      # Pydantic request/response
    services/     # Normalize, people, auth, audit
    main.py
  alembic/
  tests/
  requirements.txt
  .env.example
frontend/         # Vite + React 18 SPA
docker-compose.yml
Dockerfile        # Multi-stage: frontend build + backend + static
README.md
```

## Admin note (MVP)

Admin endpoints (`/api/admin/*`) are protected by a static token in `Authorization: Bearer <ADMIN_TOKEN>`. For production, replace this with proper authentication (e.g. JWT or OAuth2) and document your chosen approach.

# CRM Data Migration Mapping Intelligence

A deterministic, explainable MVP for recommending mappings between source and destination CRM schemas. The implementation follows the ABIP reference project's layered FastAPI + React structure while keeping the Product Bible as the domain source of truth.

## What is included

- Five structured, deterministic agent responsibilities: Schema Analyzer, Field Mapping, Transformation, Validation, and Migration Decision.
- A visible run-scoped shared workflow context with ordered agent responsibilities, run-specific input summaries, context updates, structured outputs, recommendation, explanation, and audit reference.
- Explicit input, profile, mapping, validation, result, and audit models.
- Exact-name, alias, compatible-type, safe-conversion, configured-default, required-field, and relationship checks.
- Sample conversion failures become validation issues: required targets are blocked; optional targets require human review.
- Explainable field-level evidence, confidence, transformation steps, validation findings, and an in-memory audit trail.
- Six upload-ready JSON examples for direct mappings, aliases and transformations, relationship review, and optional/required conversion failures.
- JSON schema upload/editor. Analysis is advisory only and does not write production data.

## Run locally

Backend (Python 3.10+):

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Frontend (Node.js):

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. API documentation is available at `http://localhost:8000/docs`.

## API

- `GET /health` — service health
- `GET /api/scenarios` — seeded demo scenarios and request payloads
- `POST /api/migrations/analyze` — validate and analyze a schema migration request
- `GET /api/audit` — latest 100 in-memory workflow audit records

Example request shape:

```json
{
  "source_schema": {
    "name": "Legacy CRM",
    "tables": [{
      "name": "contacts",
      "columns": [
        {"name": "email_address", "type": "string"},
        {"name": "created_on", "type": "string"}
      ]
    }],
    "relationships": []
  },
  "destination_schema": {
    "name": "Target CRM",
    "tables": [{
      "name": "contacts",
      "columns": [
        {"name": "email", "type": "string"},
        {"name": "created_at", "type": "datetime", "required": true}
      ]
    }],
    "relationships": []
  },
  "sample_rows": {"contacts": [{"email_address": "analyst@example.test"}]},
  "aliases": {"contacts.email": ["contacts.email_address"]}
}
```

Aliases are keyed by destination field (`table.column`, or just `column`) and list possible source field names. Samples are a table-name-to-rows map.

## Docker Compose

From the project root:

```powershell
docker compose up --build
```

The frontend image is built with `VITE_API_BASE_URL=http://localhost:8000` by default so the user's browser can reach the backend through its published host port. Override it at build time if the backend is published at another browser-accessible URL. `BACKEND_PORT` and `FRONTEND_PORT` can be overridden through the shell or a local `.env` file; the CORS and browser API URL defaults follow those ports. Set `CRM_ALLOWED_ORIGINS` or `VITE_API_BASE_URL` explicitly when using a non-local browser hostname. Defaults are for local development and contain no credentials.

- Frontend: `http://localhost:5173`
- Backend health: `http://localhost:8000/health`
- Backend API docs: `http://localhost:8000/docs`

Audit records are held in memory by the existing application and are lost when the backend container is recreated. No database or production persistence is added for this MVP.

## Validation

```powershell
cd backend
python -m pytest
```

```powershell
cd frontend
npm run build
```

Deterministic rules are authoritative. This MVP does not use an LLM, perform production writes, or claim autonomous/production-ready migration.

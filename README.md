# CRM Data Migration Mapping Intelligence

A deterministic, explainable MVP for recommending mappings between source and destination CRM schemas. The implementation follows the ABIP reference project's layered FastAPI + React structure while keeping the Product Bible as the domain source of truth.

## What is included

- Five structured, deterministic agent responsibilities: Schema Analyzer, Field Mapping, Transformation, Validation, and Migration Decision.
- A LangGraph workflow with a typed run-scoped state, ordered agent nodes, deterministic conditional routing, explicit state updates, recommendation, explanation, audit reference, and graph trace.
- Explicit input, profile, mapping, validation, result, and audit models.
- Exact-name, alias, compatible-type, safe-conversion, configured-default, required-field, and relationship checks.
- Sample conversion failures become validation issues: required targets are blocked; optional targets require human review.
- Explainable field-level evidence, confidence, transformation steps, validation findings, and an in-memory audit trail.
- Six upload-ready JSON examples for direct mappings, aliases and transformations, relationship review, and optional/required conversion failures.
- JSON schema upload/editor. Analysis is advisory only and does not write production data.

## LangGraph workflow mapping

| Existing component | LangGraph component |
|---|---|
| `WorkflowContext` and the run's `MigrationRequest` | `MigrationGraphState`, carrying schemas, agent outputs, mapping candidates, transformations, validation, recommendation, explanation, audit reference, and errors |
| Context initialization in the sequential orchestrator | `context_builder` node |
| Schema Analyzer Agent (`analyze_schemas`) | `schema_analyzer` node |
| Field Mapping Agent (`map_fields`) | `field_mapper` node |
| Transformation Agent (`plan_transformations`) | `transformation_planner` node |
| Validation Agent (`validate_mappings`) | `validator` node |
| Migration Decision Agent (`decide`) | `decision_agent` node |
| Existing explanation and audit assembly | `explanation_audit` node |
| Sequential `run_migration` orchestration | Compiled `StateGraph`, invoked behind the unchanged `POST /api/migrations/analyze` endpoint |
| Deterministic decision status | Conditional edge after `decision_agent`: `READY` → `ready_continue`, `REVIEW_REQUIRED` → `human_review`, `BLOCKED` → `blocked_resolution` |

The graph branches only after the Decision Agent has produced its existing deterministic status. Route selection, destination, evidence, outcome, and graph trace are returned by the API and included in audit records without changing the existing five-agent `agent_sequence`. Deterministic business rules remain in their existing agent services.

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
docker compose build
```

Builds the frontend and backend images.

```powershell
docker compose up -d
```

Starts both containers in the background.

```powershell
docker compose ps
```

Checks that the containers are running and the backend is healthy.

```powershell
docker compose logs -f backend frontend
```

Shows container logs while you test the application.

```powershell
docker compose down
```

Stops and removes the containers when finished.

The frontend image is built with `VITE_API_BASE_URL=http://localhost:8000` by default so the user's browser can reach the backend through its published host port. Override it at build time if the backend is published at another browser-accessible URL. `BACKEND_PORT` and `FRONTEND_PORT` can be overridden through the shell or a local `.env` file; the CORS and browser API URL defaults follow those ports. Set `CRM_ALLOWED_ORIGINS` or `VITE_API_BASE_URL` explicitly when using a non-local browser hostname. Defaults are for local development and contain no credentials.

- Frontend: `http://localhost:5173`
- Backend health: `http://localhost:8000/health`
- Backend API docs: `http://localhost:8000/docs`

Audit records are held in memory by the existing application and are lost when the backend container is recreated. No database or production persistence is added for this MVP.

## Phase 1.4 Cloud Deployment

The application is publicly deployed with a Vercel frontend and a Render backend. The public frontend, backend health check, cross-origin configuration, and a complete browser workflow have been validated.

- Frontend: <https://aa-008-crm-data-migration-mapping-i.vercel.app/>
- Backend: <https://aa008-crm-data-migration-mapping.onrender.com/>
- Backend health: <https://aa008-crm-data-migration-mapping.onrender.com/health>

### Deployment configuration

- Vercel project root: `frontend`
- Vercel build command: `npm run build`
- Vercel output directory: `dist`
- Vercel build-time environment variable:
  - `VITE_API_BASE_URL=https://aa008-crm-data-migration-mapping.onrender.com`
- Render backend uses `backend/Dockerfile`; the container listens on port `8000` and exposes `GET /health`.
- Render runtime environment variable:
  - `CRM_ALLOWED_ORIGINS=https://aa-008-crm-data-migration-mapping-i.vercel.app`

`VITE_API_BASE_URL` is embedded in the frontend bundle at build time. `CRM_ALLOWED_ORIGINS` must contain the exact deployed frontend origin, without a trailing slash. `BACKEND_PORT` and `FRONTEND_PORT` are local Docker Compose host-port overrides and are not required by these cloud services. No application secrets are required.

### Cloud workflow validation

Validated on 2026-12-10 using `ui_test_samples/02_aliases_and_transforms.json` through the public Vercel application:

- The workflow returned `READY` with 84% average mapping confidence and 100% required-field coverage.
- Four mappings were shown: one direct map, two transformations, and one configured default. Transformation previews included integer casting, whitespace trimming, and datetime parsing.
- Validation reported zero issues.
- All five agents, the run-scoped workflow context, the recommendation, and explanation were visible.
- Audit reference `AUD-4E4F692DFD2E` was returned and displayed in the audit history.
- The Vercel origin's CORS preflight to the Render API returned HTTP 200 with the expected `Access-Control-Allow-Origin` value.

### Audit persistence limitation

Audit records remain in the backend process's in-memory store (latest 100 records). They are not persisted to a database and can be lost when Render restarts or replaces the backend instance, including after an idle spin-down. Audit retrieval is therefore demonstrational, not durable.

### Backend deployment identity

The authenticated Render Dashboard confirms that the submitted backend URL belongs to a service connected to `abhay-coder-infocreon/AA008-CRM-Data-Migration-Mapping-Intelligence` on branch `main`. The last successfully deployed application commit shown by Render is `55a581c495156caa98c962dbfbb8fd0d24a4a35b`. The later GitHub commit `a2db3399e3236d059e11af6963cc1baa6e41006a` contains only the README and regenerated Repomix; Render has not deployed that documentation-only commit. The submitted backend URL is correct.

## Validation

```powershell
cd backend
python -m pytest
```

```powershell
cd frontend
npm run build
```

## Phase 2.3 Controlled LLM

The one approved LLM role is presentation: after the deterministic decision and conditional route, it summarizes supplied deterministic evidence and produces a concise, bounded explanation. It cannot change mapping status, route, validation, or transformation results.

- Required input: deterministic status, mapping confidence, required coverage, relationship conflicts, route name, mapping counts, and validation issue codes.
- Structured output: `summary`, `reasons`, and `confidence_note`, validated by Pydantic.
- Graph position: `decision_agent` -> selected route -> `controlled_llm` -> `explanation_audit`.
- Fallback: deterministic template explanation with `llm_used=false` whenever configuration is missing, the provider times out/errors, or output is malformed or invalid.
- Trace/audit: provider, model, llm status, llm used, fallback used, validation status, graph position, explanation, and audit reference. API keys are never logged.

Configure locally by copying `.env.example` to `.env` and setting `LLM_API_KEY`. `LLM_PROVIDER`, `LLM_MODEL`, `LLM_API_BASE`, and `LLM_TIMEOUT` are optional overrides. If no key is configured, the workflow remains fully functional in deterministic fallback mode.

Deterministic rules remain authoritative. This MVP does not perform production writes or claim autonomous/production-ready migration.

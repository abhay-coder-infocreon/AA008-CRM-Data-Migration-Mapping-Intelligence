# CRM Data Migration Mapping Intelligence

A deterministic, explainable CRM mapping workspace for migration analysts. The productized Phase 3 application keeps Agentic AI and LangGraph orchestration in the backend while presenting a clear business workflow: provide schema context, review a recommendation, act on the result, and inspect evidence.

## Phase 3 product experience

- Dashboard with recent mapping cases and readiness counts.
- Guided **New mapping case** flow with seeded scenarios, JSON upload, and editable request content.
- Business-facing recommendation with status, confidence, required-field coverage, next action, and review/acceptance controls.
- Field-level mapping evidence, transformations, sample previews, validation findings, and explicit next steps.
- Browser-local recent cases and review decisions.
- Dedicated **Advanced & Audit** view for agent contributions, deterministic rules, graph routing, controlled LLM trace, and audit records.
- Responsive layouts for normal desktop and narrower screens.

The application is advisory. It does not write CRM records, execute a migration, or authorize a production migration. Recommendation acceptance records a user decision only.

## What is included

- Five structured, deterministic agent responsibilities: Schema Analyzer, Field Mapping, Transformation, Validation, and Migration Decision.
- A LangGraph workflow with a typed run-scoped state, ordered agent nodes, deterministic conditional routing, explicit state updates, recommendation, explanation, audit reference, and graph trace.
- Explicit input, profile, mapping, validation, result, and audit models.
- Exact-name, alias, compatible-type, safe-conversion, configured-default, required-field, and relationship checks.
- Sample conversion failures become validation issues: required targets are blocked; optional targets require human review.
- Explainable field-level evidence, confidence, transformation steps, validation findings, and an in-memory backend audit trail.
- Six upload-ready JSON examples for direct mappings, aliases and transformations, relationship review, and optional/required conversion failures.
- JSON schema upload/editor. Analysis is advisory only and does not write production data.

## Persistence boundaries

- **Recent cases and review decisions:** stored only in the current browser's `localStorage`. They are not shared across browsers or devices and can be removed by clearing browser site data.
- **Backend audit records:** held in the backend process's in-memory store, limited to the latest 100 runs. They are not durable and may disappear when the backend restarts or is replaced.
- **No production migration persistence:** the application does not persist CRM records or execute migration writes.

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

## Phase 3 deployment

The application is deployed with a Vercel frontend and Render backend. The backend preserves deterministic migration decisions and uses Gemini only to summarize the resulting structured evidence.

- Frontend: <https://aa-008-crm-data-migration-mapping-i.vercel.app/>
- Backend: <https://aa008-crm-data-migration-mapping.onrender.com/>
- Backend health: <https://aa008-crm-data-migration-mapping.onrender.com/health>

The latest frontend deployment was confirmed live on 2026-12-15 with the Phase 3 title and product bundle. The Render backend returned HTTP 503 during final validation after repeated wake attempts, so a fresh live Gemini execution could not be confirmed at that time. The previously verified live Gemini execution remains documented below, and deterministic fallback behavior is covered by the full regression suite.

### Deployment configuration

- Vercel project root: `frontend`; build command: `npm run build`; output: `dist`.
- Vercel build-time variable: `VITE_API_BASE_URL=https://aa008-crm-data-migration-mapping.onrender.com`.
- Render backend is connected to this repository's `main` branch, builds `backend/Dockerfile`, and serves port `8000`.
- Render CORS variable: `CRM_ALLOWED_ORIGINS=https://aa-008-crm-data-migration-mapping-i.vercel.app`.
- Render backend LLM variables: `LLM_PROVIDER=gemini`, `LLM_MODEL=gemini-3.5-flash-lite`, and `LLM_API_BASE=https://generativelanguage.googleapis.com/v1beta/openai/chat/completions`.
- `LLM_API_KEY` is configured only as a secret in the Render backend environment. Never place it in source control, frontend variables, or logs.
- `LLM_TIMEOUT` controls the provider request timeout; the service defaults to 10 seconds when it is not set.

`VITE_API_BASE_URL` is embedded in the frontend bundle at build time. `CRM_ALLOWED_ORIGINS` must exactly match the deployed frontend origin, without a trailing slash. Cloud audit records are held in memory and may be lost when the backend restarts.

### Previously verified live LLM workflow

Verified on 2026-12-14 against the deployed Render API after the Phase 2.3 hardening deployment, using the aliases-and-transformations workflow:

- Workflow: `8e89bbd1-d321-4dd3-9fd1-eceefae805c2`
- Audit reference: `AUD-17294C5698BE`
- Provider/model: `gemini` / `gemini-3.5-flash-lite`
- Trace: `llm_used=true`, `status=success`, `validation_status=passed`, `fallback_used=false`
- Deterministic result remained `READY`; conditional route remained `READY_CONTINUE`.
- Deterministic evidence: 86% mapping confidence, 100% required-field coverage, 0 validation issues; 1 direct and 1 transformation mapping.
- The live audit record included the same LLM trace, graph path, recommendation, route, and explanation.

This is a successful live request reference, not a guarantee of Gemini availability. If the provider is unavailable, the deterministic fallback remains in effect. The final 2026-12-15 deployment check could not repeat it because the backend returned HTTP 503.

### Audit persistence limitation

Audit records remain in the backend process's in-memory store (latest 100 records). They are not persisted to a database and can be lost when Render restarts or replaces the backend instance, including after an idle spin-down. Audit retrieval is therefore demonstrational, not durable.

### Backend deployment identity

The Render backend is connected to `abhay-coder-infocreon/AA008-CRM-Data-Migration-Mapping-Intelligence` on branch `main`. Frontend and backend are independently built by Vercel and Render respectively.

## Final validation

```powershell
cd backend
python -m pytest
```

Latest full backend regression run: **33 passed**, including all existing deterministic workflow tests and the controlled LLM service tests for successful structured responses, provider timeout/error, malformed output, invalid provider structure, missing configuration, and output limits.

```powershell
cd frontend
npm run build
```

The production frontend build succeeded after the Phase 3 productization.

### Deterministic outcome demonstrations

All demonstrations used synthetic data and runtime JSON requests:

| Input | Result | Route | Required coverage | Review items |
|---|---|---|---|---|
| `ui_test_samples/01_direct_mapping.json` | `READY` | `READY_CONTINUE` | 100% | 0 |
| `ui_test_samples/04_review_required_relationship.json` | `REVIEW_REQUIRED` | `HUMAN_REVIEW` | 100% | 1 |
| `ui_test_samples/06_required_conversion_failure_blocked.json` | `BLOCKED` | `REQUIRED_FIELD_RESOLUTION` | 0% | 1 |

The previously unseen **Northstar CRM → Unified CRM** pair from `01_direct_mapping.json` was submitted through the runtime JSON endpoint and produced `READY`, `READY_CONTINUE`, six mappings, and an audit reference. It was not one of the seeded scenario API cases.

The responsive UI was checked at 1366px desktop width and 390px narrow width with no horizontal overflow.

### Controlled LLM validation

- Structured Gemini-compatible response: **passed** in the controlled service test suite.
- Timeout and provider errors: **deterministic fallback passed**.
- Malformed or invalid provider output: **deterministic fallback passed**.
- Missing API key: **deterministic fallback passed without provider access**.
- Deterministic status, route, mappings, validation, and audit remain authoritative and unchanged by presentation enhancement.

## Phase 2.3 Controlled LLM

The one approved LLM role is presentation: after the deterministic decision and conditional route, it summarizes supplied deterministic evidence and produces a concise, bounded explanation. It cannot change mapping status, route, validation, or transformation results.

- Required input: deterministic status, mapping confidence, required coverage, relationship conflicts, route name, mapping counts, and validation issue codes.
- Structured output: `summary`, `reasons`, and `confidence_note`, validated by Pydantic.
- Graph position: `decision_agent` -> selected route -> `controlled_llm` -> `explanation_audit`.
- Fallback: deterministic template explanation with `llm_used=false` whenever configuration is missing, the provider times out/errors, or output is malformed or invalid.
- Trace/audit: provider, model, llm status, llm used, fallback used, validation status, graph position, explanation, and audit reference. API keys are never logged.

Configure locally by copying `.env.example` to `.env` and setting `LLM_API_KEY`. `LLM_PROVIDER`, `LLM_MODEL`, `LLM_API_BASE`, and `LLM_TIMEOUT` are optional overrides. If no key is configured, the workflow remains fully functional in deterministic fallback mode.

Deterministic rules remain authoritative. This MVP does not perform production writes or claim autonomous/production-ready migration. Synthetic demonstration data only; accepting a recommendation does not authorize or execute an actual migration.

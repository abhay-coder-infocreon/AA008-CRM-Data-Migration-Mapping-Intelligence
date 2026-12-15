# CRM Data Migration Mapping Intelligence

An advisory CRM schema-mapping workspace for migration analysts, data engineers, and CRM implementation leads. It analyzes source and destination schemas, recommends field mappings and transformations, identifies unsafe or unresolved items, and exposes the evidence behind each result.

This is an internship MVP, not a production migration system. It does not write CRM records, execute migrations, or grant autonomous migration authority.

## Product overview

Different CRM schemas often disagree on field names, types, required fields, defaults, samples, and relationship metadata. The application turns those inputs into a structured recommendation:

- `DIRECT_MAP`
- `TRANSFORM`
- `DEFAULT`
- `UNMAPPED`
- `REVIEW`

The result also includes confidence, required-field coverage, validation findings, transformation previews, an explanation, and an audit reference.

**Primary users**

- Migration analysts
- Data engineers
- CRM implementation leads

**Implemented workflow**

```text
Schema JSON and optional samples/aliases
  -> validate and build run-scoped context
  -> Schema Analyzer
  -> Field Mapping
  -> Transformation Planner
  -> Validator
  -> Migration Decision
  -> deterministic route
  -> controlled LLM presentation
  -> explanation and audit
  -> business UI
```

## Architecture summary

The backend exposes a FastAPI API and compiles a LangGraph `StateGraph`. The graph preserves the existing five domain-agent responsibilities while adding typed shared state, an execution trace, conditional routing, and final explanation/audit assembly.

| Component | Implemented responsibility |
|---|---|
| Schema Analyzer Agent | Profiles tables, fields, types, constraints, relationships, and supplied source samples. |
| Field Mapping Agent | Applies normalized exact-name and configured alias matching, compatible-type checks, defaults, and ambiguity detection. |
| Transformation Agent | Plans supported casts, parsing, defaults, and sample-evidenced whitespace normalization. |
| Validation Agent | Checks required-target coverage, sample conversion outcomes, and destination relationship preservation. |
| Migration Decision Agent | Applies deterministic precedence and returns `READY`, `REVIEW_REQUIRED`, or `BLOCKED` with average mapping confidence. |
| LangGraph | Carries run-scoped state and routes each decision to one of three explicit branches. |
| Controlled LLM | Summarizes supplied deterministic evidence only; it cannot change mappings, status, route, or validation. |
| Explanation/Audit | Returns agent evidence, triggered rules, graph trace, route evidence, LLM trace, and an audit reference. |

### Deterministic rules

- Exact normalized field name plus compatible type -> `DIRECT_MAP`.
- Configured alias plus compatible type -> `DIRECT_MAP`.
- A supported declared-type conversion -> `TRANSFORM`.
- No source match but a target default -> `DEFAULT`.
- No source match for an optional target -> `UNMAPPED`.
- Multiple source candidates or an unsafe type match -> `REVIEW`.
- Unresolved required target or failed required conversion -> `BLOCKED`.
- Unpreserved relationship or failed optional conversion -> `REVIEW_REQUIRED`.

The same input and configured rules produce the same deterministic decision.

### Conditional routes

| Decision | LangGraph route | Outcome |
|---|---|---|
| `READY` | `READY_CONTINUE` | Proceed with the advisory recommendation after transformation review. |
| `REVIEW_REQUIRED` | `HUMAN_REVIEW` | Keep the result advisory and require human review. |
| `BLOCKED` | `REQUIRED_FIELD_RESOLUTION` | Resolve required-field or conversion failures before use. |

The graph then runs the controlled LLM node and the explanation/audit node for every route.

### Controlled LLM and fallback

The LLM receives only status, confidence, required coverage, relationship conflicts, route, mapping counts, and validation issue codes. Its structured response is validated before use. Missing configuration, provider timeout/error, malformed JSON, invalid structure, or output-length violations produce a deterministic template explanation with an explicit fallback trace.

## Implemented features

- Business-facing dashboard, new-case flow, recommendation view, recent cases, and Advanced & Audit view.
- Seeded scenarios plus JSON upload/editor for source schema, destination schema, sample rows, and aliases.
- Field-level mapping status, confidence, evidence, transformations, and sample previews.
- Required-field, conversion, and relationship validation.
- Five structured agent outputs with inputs, responsibilities, context updates, and artifacts.
- LangGraph execution trace and three deterministic conditional routes.
- Controlled LLM presentation with traceable fallback behavior.
- In-memory audit records and browser-local recent-case/review state.
- Dockerized frontend and backend.

## Reproducible demo scenarios

Use the UI's scenario selector or upload the listed JSON file.

1. **Direct mapping — `ui_test_samples/01_direct_mapping.json`**
   - Result: `READY`
   - Route: `READY_CONTINUE`
   - Demonstrates six direct mappings, 100% required-field coverage, and preserved relationships.

2. **Relationship review — `ui_test_samples/04_review_required_relationship.json`**
   - Result: `REVIEW_REQUIRED`
   - Route: `HUMAN_REVIEW`
   - Demonstrates alias mappings with an unverified destination relationship.

3. **Required conversion failure — `ui_test_samples/06_required_conversion_failure_blocked.json`**
   - Result: `BLOCKED`
   - Route: `REQUIRED_FIELD_RESOLUTION`
   - Demonstrates why invalid sample data for a required target prevents progression.

For a transformation example, also use `ui_test_samples/02_aliases_and_transforms.json`.

## 2–3 minute demo flow

1. **Problem — 15s:** Explain that CRM migrations need consistent, explainable mapping decisions across mismatched schemas.
2. **Input — 20s:** Open a scenario or upload `01_direct_mapping.json`; show source, destination, samples, and aliases.
3. **Workflow — 20s:** Open Advanced & Audit and show the five agents and graph trace.
4. **Recommendation — 20s:** Return to the recommendation and show status, confidence, required coverage, and field mappings.
5. **Evidence — 20s:** Expand a field and show matching evidence plus any transformation preview.
6. **Alternate route — 25s:** Run `04_review_required_relationship.json` or `06_required_conversion_failure_blocked.json` and explain the selected conditional branch.
7. **Controlled LLM — 20s:** Show the LLM trace and explain that it summarizes deterministic evidence; with no API key or provider failure, the app uses deterministic fallback.
8. **Business value — 15s:** Close with faster review, explicit risk visibility, and auditable recommendations without claiming autonomous migration authority.

## Technology stack

- **Frontend:** React, TypeScript, Vite
- **Backend:** Python, FastAPI, Pydantic
- **Orchestration:** LangGraph
- **LLM integration:** Configurable OpenAI-compatible chat-completions endpoint
- **Testing:** Pytest, FastAPI TestClient
- **Deployment:** Docker, Docker Compose, Vercel, Render

## Run locally

### Backend

Requires Python 3.10+.

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Frontend

Requires Node.js and npm.

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. API documentation is available at `http://localhost:8000/docs`.

The LLM is optional. Copy `.env.example` to `.env` and set `LLM_API_KEY` to enable provider calls; otherwise the application runs in deterministic fallback mode.

### Docker Compose

```powershell
docker compose build
docker compose up -d
docker compose ps
```

Frontend: `http://localhost:5173`
Backend health: `http://localhost:8000/health`

## Cloud deployment

The current deployed endpoints are:

- Frontend: <https://aa-008-crm-data-migration-mapping-i.vercel.app/>
- Backend health: <https://aa008-crm-data-migration-mapping.onrender.com/health>
- API docs: <https://aa008-crm-data-migration-mapping.onrender.com/docs>

Both endpoints returned HTTP 200 during validation on 2026-12-15. Availability may change because the Render service can sleep or restart. Replace these URLs with your own deployment URLs when redeploying.

The frontend uses `VITE_API_BASE_URL`; the backend uses `CRM_ALLOWED_ORIGINS`. LLM settings are server-side environment variables, and `LLM_API_KEY` must remain a secret.

## Screenshots

No screenshot assets are currently committed in this repository. For a portfolio submission, capture:

- Dashboard / overview
- New mapping case with a selected scenario
- Recommendation and field evidence
- Alternate `HUMAN_REVIEW` or `REQUIRED_FIELD_RESOLUTION` route
- Advanced & Audit trace

Store captures under `docs/screenshots/` and link them here after they are added.

## Limitations

- The application analyzes synthetic or user-supplied schemas; it has no live CRM connectors.
- It does not execute a migration or write CRM records.
- Audit records are kept in the backend process's memory, limited to the latest 100 runs, and are lost on restart.
- Recent cases and review decisions are stored only in browser `localStorage`.
- The LLM can be unavailable or return invalid output; deterministic fallback remains functional.
- No authentication, authorization, RBAC, durable database, encryption-at-rest, compliance certification, or enterprise security controls are demonstrated.
- Supported transformations are intentionally limited to configured type conversions, defaults, and sample-evidenced whitespace normalization.
- Mapping quality depends on schema metadata, aliases, samples, and the implemented deterministic rules.

## Future improvements

- Persist audit records and case history in a durable database.
- Add authentication, role-based access, and tenant isolation.
- Add governed connectors and a separately authorized migration execution phase.
- Expand transformation and relationship rules with a reviewed rule registry.
- Add broader datasets, regression tests, and measurable evaluation of mapping quality.
- Add production observability, secret management, backup, and recovery controls.

## Validation

```powershell
cd backend
python -m pytest -q
```

Current result: **33 passed**.

```powershell
cd frontend
npm run build
```

Current result: **production build succeeded**.

## Final README checklist

- [x] Business problem and primary users are stated.
- [x] Implemented workflow and five agents are documented.
- [x] Deterministic rules and three conditional routes are explicit.
- [x] LangGraph state and orchestration are described.
- [x] Controlled LLM role and fallback are bounded.
- [x] Explanation and audit behavior are documented.
- [x] Reproducible demo scenarios and run steps are included.
- [x] Deployment state and live endpoint checks are stated accurately.
- [x] Limitations and non-goals are explicit.
- [x] Claims were checked against the application and latest Repomix.

## Demo checklist

- [ ] Open the live or local application.
- [ ] Run the direct-mapping scenario.
- [ ] Show field evidence and transformation/validation details.
- [ ] Run the relationship-review scenario.
- [ ] Run the required-conversion-blocked scenario.
- [ ] Show the graph trace and selected conditional route.
- [ ] Explain the controlled LLM and deterministic fallback.
- [ ] Keep the closing statement focused on advisory business value.

## Portfolio checklist

- [x] Repository README is concise and evidence-based.
- [x] Architecture, stack, and demo scenarios are included.
- [x] Cloud URLs and local run instructions are provided.
- [x] Limitations and future improvements are honest.
- [ ] Add current screenshots to `docs/screenshots/`.
- [ ] Add a short demo video if desired.
- [ ] Confirm the deployed URLs before sharing the portfolio.

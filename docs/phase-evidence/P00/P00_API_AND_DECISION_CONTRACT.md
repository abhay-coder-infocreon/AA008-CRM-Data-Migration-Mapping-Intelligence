# P00 API and decision contract (inherited AA008 candidate)

Tested commit: `6a70681e9390c8b7a0c9784db7b9ed798716dcb5`. Observed from `backend/app/routes/migration_routes.py`, `backend/app/models/schemas.py`, `backend/app/services/orchestrators/migration_orchestrator.py`, `backend/app/services/agents/`, `backend/app/services/llm_service.py` and live local runs.

## HTTP API

| Method | Path | Request | Response | Notes |
| --- | --- | --- | --- | --- |
| GET | `/health` | none | `{"status":"ok"}` | Observed HTTP 200 |
| GET | `/api/scenarios` | none | `list[DemoScenario]` | Three seeded scenarios: `simple-schema`, `naming-mismatch`, `relationship-mismatch` |
| POST | `/api/migrations/analyze` | `MigrationRequest` | `MigrationResult` | Deterministic analysis; no destination writes |
| GET | `/api/audit` | none | `list[AuditRecord]` | In-memory list, newest first, capped at latest 100 runs, lost on restart |

CORS defaults: `CRM_ALLOWED_ORIGINS` or `http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173,http://127.0.0.1:4173` (candidate differs from Phase 2.3 only by adding these defaults). No authentication, tenant, project, role or authorization layer exists.

## Request contract (`MigrationRequest`)

- `source_schema` / `destination_schema`: `name`, `tables[{name, columns[{name, type="string", nullable=true, required=false, default=null, primary_key=false, foreign_key=null}]}]`, `relationships[{name, source_table, source_field, target_table, target_field}]`.
- Table names unique (case-insensitive); column names unique within a table; relationship endpoints must reference existing fields — invalid input returns HTTP 422.
- `sample_rows`: optional map of table -> list of row objects (synthetic samples only).
- `aliases`: optional map of target field key/name -> list of source field names or keys.

## Deterministic decision contract

Five domain agents run in fixed order inside a LangGraph `StateGraph`:

`context_builder -> schema_analyzer -> field_mapper -> transformation_planner -> validator -> decision_agent -> <route> -> controlled_llm -> explanation_audit`

Agent responsibilities (observed in `agent_sequence` and `/api/audit`):

1. Schema Analyzer Agent — profiles tables, fields, types, constraints, relationships, supplied source samples.
2. Field Mapping Agent — normalized exact-name and configured-alias matching, type conversion planning, defaults, ambiguity review.
3. Transformation Agent — plans casts, parsing, defaults, sample-evidenced whitespace normalization and previews.
4. Validation Agent — required-target coverage, sample conversion outcomes, destination relationship preservation.
5. Migration Decision Agent — deterministic precedence, average confidence score, status and triggered rules.

Mapping statuses: `DIRECT_MAP`, `TRANSFORM`, `DEFAULT`, `UNMAPPED`, `REVIEW`.

Decision precedence observed:

- `BLOCKED` when required coverage < 1 (unresolved required target or failed required sample conversion).
- `REVIEW_REQUIRED` for failed optional conversion, relationship conflict, or ambiguous/unsafe `REVIEW` mapping.
- `READY` otherwise.

Routes:

| Status | Route name | Condition | Destination node |
| --- | --- | --- | --- |
| `READY` | `READY_CONTINUE` | `status == "READY"` | `ready_continue` |
| `REVIEW_REQUIRED` | `HUMAN_REVIEW` | `status == "REVIEW_REQUIRED"` | `human_review` |
| `BLOCKED` | `REQUIRED_FIELD_RESOLUTION` | `status == "BLOCKED"` | `blocked_resolution` |

Every route continues through `controlled_llm` and `explanation_audit`.

## Controlled LLM contract

- Provider: configurable OpenAI-compatible chat-completions endpoint (`LLM_PROVIDER`, `LLM_MODEL`, `LLM_API_KEY`, `LLM_API_BASE`, `LLM_TIMEOUT`).
- Prompt input is bounded deterministic evidence only: status, score string, required coverage string, relationship conflict count, route name, mapping counts, validation issue codes. No raw sample rows or customer records.
- Response must be JSON with `summary` (20–700 chars), 1–5 `reasons` (each 1–500 chars), `confidence_note` (10–300 chars).
- Missing key -> `not_configured` fallback; timeout -> `timeout` fallback; HTTP/transport error -> `provider_error` fallback; malformed JSON/structure/length -> `invalid_output` fallback with `validation_status` `failed`/`not_attempted`.
- LLM output is presentation-only and never changes mappings, status, route, validation or audit decisions.
- Observed P00 runs with no key: every case returned `llm_used=false`, `fallback_used=true`, `status=not_configured`, `validation_status=not_attempted`.

## Result / audit contract

`MigrationResult` contains: `workflow_id`, `status`, `score`, `summary`, `mappings`, `transformation_plan`, `validation`, `schema_profile`, `agent_outputs`, `agent_sequence`, `triggered_rules`, `explanation`, `audit_reference`, `errors`, `graph_trace`, `route`, `llm_trace`, `llm_explanation`.

`AuditRecord` adds: `executed_at`, source/destination schema names, mapping count, and full copies of the above evidence. Audit records are held only in process memory (`AUDIT_LOG`, max 100). The UI also stores up to 12 recent cases and review status in browser `localStorage` under `crm-migration-recent-cases`; this is not a durable audit store.

## Observed characterization (9 cases, live local API)

| Case | Status | Route | Required coverage | Conflicts | Issues |
| --- | --- | --- | --- | --- | --- |
| seed `simple-schema` | READY | READY_CONTINUE | 100% | 0 | none |
| seed `naming-mismatch` | READY | READY_CONTINUE | 100% | 0 | none |
| seed `relationship-mismatch` | REVIEW_REQUIRED | HUMAN_REVIEW | 100% | 1 | RELATIONSHIP_NOT_PRESERVED |
| sample `01_direct_mapping.json` | READY | READY_CONTINUE | 100% | 0 | none |
| sample `02_aliases_and_transforms.json` | READY | READY_CONTINUE | 100% | 0 | none |
| sample `03_review_required_relationship.json` | BLOCKED | REQUIRED_FIELD_RESOLUTION | 0% | 1 | REQUIRED_FIELD_UNRESOLVED, RELATIONSHIP_NOT_PRESERVED |
| sample `04_review_required_relationship.json` | REVIEW_REQUIRED | HUMAN_REVIEW | 100% | 1 | RELATIONSHIP_NOT_PRESERVED |
| sample `05_optional_conversion_failure_review.json` | REVIEW_REQUIRED | HUMAN_REVIEW | 100% | 0 | SAMPLE_CONVERSION_FAILED (warning) |
| sample `06_required_conversion_failure_blocked.json` | BLOCKED | REQUIRED_FIELD_RESOLUTION | 0% | 0 | SAMPLE_CONVERSION_FAILED (error) |

All 9 cases: HTTP 200, 5 agents, audit record found, no-key fallback, explanation contains selected route. Negative API checks: duplicate columns HTTP 422; unknown relationship endpoint HTTP 422.

Comparison with Phase 2.3 reference `59efa99`: all 9 deterministic decision surfaces (status, route, condition, deterministic test, agent sequence, graph trace, triggered rules, mappings, coverage, conflicts, issue codes, score, summary, llm trace, explanation route marker) are identical. See `api/p00_baseline_comparison.json`.

## Advisory-only statement

The API analyzes supplied schemas and synthetic samples. It has no CRM connector, no source database access, no destination write, no migration execution, no schema-only live introspection, no retry/idempotency, and no reconciliation. This matches P00 scope (preserve accepted behavior; no new business features).

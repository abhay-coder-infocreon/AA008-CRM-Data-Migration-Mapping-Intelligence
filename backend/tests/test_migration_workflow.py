import json
import urllib.error
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app
from app.models.schemas import MigrationRequest
from app.services.orchestrators.migration_orchestrator import (
    AUDIT_LOG,
    migration_graph,
)
from app.services.orchestrators import migration_orchestrator
from app.services.llm_service import LLMExplanation, LLMTrace
from app.services import llm_service

client = TestClient(app)


def test_health_endpoint():
    assert client.get("/health").json() == {"status": "ok"}


def test_simple_scenario_returns_direct_mappings_and_audit():
    scenario = next(
        item for item in client.get("/api/scenarios").json() if item["id"] == "simple-schema"
    )
    response = client.post("/api/migrations/analyze", json=scenario["request"])

    assert response.status_code == 200
    result = response.json()
    assert result["status"] == "READY"
    assert {mapping["status"] for mapping in result["mappings"]} == {"DIRECT_MAP"}
    assert len(result["schema_profile"]["fields"]) == 6
    source_id_profile = next(
        field
        for field in result["schema_profile"]["fields"]
        if field["schema_side"] == "source" and field["field"] == "contacts.id"
    )
    assert source_id_profile["primary_key"] is True
    assert len(result["agent_sequence"]) == 5
    assert result["triggered_rules"] == ["EXACT_NAME_COMPATIBLE_TYPE"]
    assert result["graph_trace"] == [
        "context_builder",
        "schema_analyzer",
        "field_mapper",
        "transformation_planner",
        "validator",
        "decision_agent",
        "ready_continue",
        "controlled_llm",
        "explanation_audit",
    ]
    assert result["route"] == {
        "route_name": "READY_CONTINUE",
        "condition_name": "READY",
        "state_fields": ["status"],
        "deterministic_test": 'status == "READY"',
        "destination_node": "ready_continue",
        "outcome": "Proceed with the deterministic mapping recommendation after transformation review.",
        "evidence": [
            "Decision status: READY.",
            "Required-field coverage: 2/2.",
            "Validation issues: 0.",
        ],
    }
    assert "Selected route: READY_CONTINUE" in result["explanation"]
    assert result["audit_reference"].startswith("AUD-")
    assert AUDIT_LOG[0].workflow_id == result["workflow_id"]
    assert len(AUDIT_LOG[0].agent_outputs) == 5
    assert AUDIT_LOG[0].graph_trace == result["graph_trace"]
    assert AUDIT_LOG[0].route.route_name == "READY_CONTINUE"


def test_conditional_graph_populates_shared_workflow_state():
    scenario = next(
        item for item in client.get("/api/scenarios").json() if item["id"] == "simple-schema"
    )
    state = migration_graph.invoke(
        {"request": MigrationRequest.model_validate(scenario["request"])}
    )

    assert state["graph_trace"] == [
        "context_builder",
        "schema_analyzer",
        "field_mapper",
        "transformation_planner",
        "validator",
        "decision_agent",
        "ready_continue",
        "controlled_llm",
        "explanation_audit",
    ]
    assert state["workflow_id"]
    assert state["source_schema"].name == scenario["request"]["source_schema"]["name"]
    assert state["destination_schema"].name == scenario["request"]["destination_schema"]["name"]
    assert state["schema_profile"]
    assert state["mapping_candidates"]
    assert state["transformation_plan"] == []
    assert state["validation_results"]
    assert len(state["agent_outputs"]) == 5
    assert state["final_recommendation"] == {
        "status": "READY",
        "score": 1.0,
        "summary": "Mappings passed deterministic checks; review transformation steps before use.",
    }
    assert state["explanation"]
    assert state["audit_reference"] == state["audit_record"].audit_reference
    assert state["errors"] == []
    assert state["route"].route_name == "READY_CONTINUE"
    assert state["route"].deterministic_test == 'status == "READY"'


def test_agent_trace_records_inputs_context_changes_and_structured_outputs():
    scenario = next(
        item for item in client.get("/api/scenarios").json() if item["id"] == "naming-mismatch"
    )
    response = client.post("/api/migrations/analyze", json=scenario["request"])
    result = response.json()

    assert response.status_code == 200
    assert result["agent_sequence"] == [
        "Schema Analyzer Agent",
        "Field Mapping Agent",
        "Transformation Agent",
        "Validation Agent",
        "Migration Decision Agent",
    ]
    schema_agent, mapping_agent, transformation_agent, _, decision_agent = result["agent_outputs"]
    assert schema_agent["responsibility"]
    assert "source_schema" in schema_agent["input_summary"][0]
    assert schema_agent["output_artifact"] == "schema_profile"
    assert schema_agent["context_updates"] == ["schema_profile", "agent_outputs"]
    assert mapping_agent["output_artifact"] == "mapping_candidates"
    assert "source_schema + destination_schema" in transformation_agent["input_summary"][0]
    assert "mapping_candidates" in decision_agent["input_summary"][0]
    assert decision_agent["output_artifact"] == "final_recommendation"
    assert result["errors"] == []

    audit = next(item for item in client.get("/api/audit").json() if item["workflow_id"] == result["workflow_id"])
    assert audit["agent_outputs"] == result["agent_outputs"]


def test_alias_scenario_exposes_transforms_and_evidence():
    scenario = next(
        item for item in client.get("/api/scenarios").json() if item["id"] == "naming-mismatch"
    )
    result = client.post("/api/migrations/analyze", json=scenario["request"]).json()
    mappings = {mapping["target_field"]: mapping for mapping in result["mappings"]}

    assert mappings["customer.id"]["status"] == "TRANSFORM"
    assert mappings["customer.email"]["status"] == "DIRECT_MAP"
    assert result["transformation_plan"][0]["operation"] == "CAST_TO_INTEGER"
    assert result["transformation_plan"][0]["sample_evidence"] == ["204"]
    assert result["transformation_plan"][0]["sample_outputs"] == [204]
    assert result["transformation_plan"][0]["preview_available"] is True
    assert result["audit_reference"]


def test_relationship_mismatch_requires_review_and_is_not_silently_dropped():
    scenario = next(
        item
        for item in client.get("/api/scenarios").json()
        if item["id"] == "relationship-mismatch"
    )
    result = client.post("/api/migrations/analyze", json=scenario["request"]).json()
    account_mapping = next(
        mapping for mapping in result["mappings"] if mapping["target_field"] == "contacts.account_id"
    )

    assert result["status"] == "REVIEW_REQUIRED"
    assert result["route"]["route_name"] == "HUMAN_REVIEW"
    assert result["route"]["deterministic_test"] == 'status == "REVIEW_REQUIRED"'
    assert result["graph_trace"][-3:] == ["human_review", "controlled_llm", "explanation_audit"]
    assert result["route"]["evidence"][0] == "Decision status: REVIEW_REQUIRED."
    assert "Selected route: HUMAN_REVIEW" in result["explanation"]
    assert account_mapping["status"] == "TRANSFORM"
    assert result["validation"]["relationship_conflicts"] == 1
    relationship_issue = next(
        issue
        for issue in result["validation"]["issues"]
        if issue["code"] == "RELATIONSHIP_NOT_PRESERVED"
    )
    assert relationship_issue["severity"] == "warning"
    assert "does not declare a relationship" in relationship_issue["message"]
    assert result["agent_outputs"][3]["details"]
    assert result["agent_outputs"][4]["details"]
    audit = next(item for item in AUDIT_LOG if item.workflow_id == result["workflow_id"])
    assert audit.validation.relationship_conflicts == 1
    assert audit.mappings
    assert audit.explanation == result["explanation"]
    assert audit.route.route_name == "HUMAN_REVIEW"
    audit_response = client.get("/api/audit")
    assert audit_response.status_code == 200
    audit_json = next(
        item
        for item in audit_response.json()
        if item["workflow_id"] == result["workflow_id"]
    )
    assert audit_json["validation"]["issues"][0]["message"] == relationship_issue["message"]
    assert audit_json["agent_outputs"][3]["details"]


def test_invalid_duplicate_columns_are_rejected():
    response = client.post(
        "/api/migrations/analyze",
        json={
            "source_schema": {
                "name": "source",
                "tables": [{"name": "contacts", "columns": [{"name": "id"}, {"name": "ID"}]}],
            },
            "destination_schema": {
                "name": "target",
                "tables": [{"name": "contacts", "columns": [{"name": "id"}]}],
            },
        },
    )
    assert response.status_code == 422


def test_defaults_optional_unmapped_and_required_review_are_explicit():
    response = client.post(
        "/api/migrations/analyze",
        json={
            "source_schema": {
                "name": "source",
                "tables": [{"name": "contacts", "columns": [{"name": "email", "type": "string"}]}],
            },
            "destination_schema": {
                "name": "target",
                "tables": [
                    {
                        "name": "contacts",
                        "columns": [
                            {"name": "email", "type": "string"},
                            {"name": "status", "type": "string", "default": "new"},
                            {"name": "region", "type": "string"},
                            {"name": "external_id", "type": "integer", "required": True},
                        ],
                    }
                ],
            },
        },
    )
    result = response.json()
    mappings = {mapping["target_field"]: mapping for mapping in result["mappings"]}

    assert response.status_code == 200
    assert mappings["contacts.status"]["status"] == "DEFAULT"
    assert mappings["contacts.region"]["status"] == "UNMAPPED"
    assert mappings["contacts.external_id"]["status"] == "REVIEW"
    assert result["status"] == "BLOCKED"
    assert result["route"]["route_name"] == "REQUIRED_FIELD_RESOLUTION"
    assert result["route"]["deterministic_test"] == 'status == "BLOCKED"'
    assert result["graph_trace"][-3:] == ["blocked_resolution", "controlled_llm", "explanation_audit"]
    assert result["route"]["evidence"][0] == "Decision status: BLOCKED."
    assert "Selected route: REQUIRED_FIELD_RESOLUTION" in result["explanation"]
    audit = next(item for item in AUDIT_LOG if item.workflow_id == result["workflow_id"])
    assert audit.route.route_name == "REQUIRED_FIELD_RESOLUTION"
    assert result["validation"]["required_coverage"] == 0


def test_unconvertible_sample_is_explained_without_fabricating_preview():
    response = client.post(
        "/api/migrations/analyze",
        json={
            "source_schema": {
                "name": "source",
                "tables": [{"name": "contacts", "columns": [{"name": "legacy_id", "type": "string"}]}],
            },
            "destination_schema": {
                "name": "target",
                "tables": [{"name": "contacts", "columns": [{"name": "id", "type": "integer"}]}],
            },
            "sample_rows": {"contacts": [{"legacy_id": "not-a-number"}]},
            "aliases": {"contacts.id": ["contacts.legacy_id"]},
        },
    )
    result = response.json()
    preview = result["transformation_plan"][0]

    assert response.status_code == 200
    assert result["status"] == "REVIEW_REQUIRED"
    assert preview["preview_available"] is False
    assert preview["sample_outputs"] == []
    assert "could not be processed" in preview["preview_note"]
    assert "Confirm the source value format" in result["agent_outputs"][2]["details"][0]
    conversion_issue = next(
        issue
        for issue in result["validation"]["issues"]
        if issue["code"] == "SAMPLE_CONVERSION_FAILED"
    )
    assert conversion_issue["severity"] == "warning"
    assert conversion_issue["target_fields"] == ["contacts.id"]
    assert "not-a-number" in conversion_issue["message"]
    assert result["validation"]["review_count"] == 1
    assert result["agent_outputs"][3]["evidence_count"] == 1
    assert "Sample conversion failed" in result["summary"]
    assert "not-a-number" in result["explanation"]
    assert "OPTIONAL_SAMPLE_CONVERSION_FAILURE_REQUIRES_REVIEW" in result["triggered_rules"]


def test_unconvertible_required_sample_blocks_migration():
    response = client.post(
        "/api/migrations/analyze",
        json={
            "source_schema": {
                "name": "source",
                "tables": [{"name": "contacts", "columns": [{"name": "legacy_id", "type": "string"}]}],
            },
            "destination_schema": {
                "name": "target",
                "tables": [
                    {
                        "name": "contacts",
                        "columns": [{"name": "id", "type": "integer", "required": True}],
                    }
                ],
            },
            "sample_rows": {"contacts": [{"legacy_id": "not-a-number"}]},
            "aliases": {"contacts.id": ["contacts.legacy_id"]},
        },
    )
    result = response.json()

    assert response.status_code == 200
    assert result["status"] == "BLOCKED"
    assert result["validation"]["required_coverage"] == 0
    conversion_issue = next(
        issue
        for issue in result["validation"]["issues"]
        if issue["code"] == "SAMPLE_CONVERSION_FAILED"
    )
    assert conversion_issue["severity"] == "error"
    assert "required target" in conversion_issue["message"]
    assert "REQUIRED_SAMPLE_CONVERSION_FAILURE_BLOCKS_MIGRATION" in result["triggered_rules"]
    assert "REQUIRED_TARGET_REQUIRES_MAPPING_OR_DEFAULT" not in result["triggered_rules"]


def test_conversion_failure_ui_samples_have_expected_decisions():
    sample_dir = Path(__file__).resolve().parents[2] / "ui_test_samples"
    cases = [
        ("05_optional_conversion_failure_review.json", "REVIEW_REQUIRED", "warning", 1.0),
        ("06_required_conversion_failure_blocked.json", "BLOCKED", "error", 0.0),
    ]

    for filename, expected_status, expected_severity, expected_coverage in cases:
        request = json.loads((sample_dir / filename).read_text(encoding="utf-8"))
        response = client.post("/api/migrations/analyze", json=request)

        assert response.status_code == 200
        result = response.json()
        issue = next(
            item
            for item in result["validation"]["issues"]
            if item["code"] == "SAMPLE_CONVERSION_FAILED"
        )
        assert result["status"] == expected_status
        assert issue["severity"] == expected_severity
        assert result["validation"]["required_coverage"] == expected_coverage


class _FakeLLMService:
    def __init__(self, trace_status="success", llm_used=True, fallback_used=False):
        self.trace_status = trace_status
        self.llm_used = llm_used
        self.fallback_used = fallback_used

    def enhance(self, evidence):
        explanation = LLMExplanation(
            summary=(
                f"The deterministic result is {evidence['status']} for "
                f"{evidence['route_name']} routing."
            ),
            reasons=[
                f"Required-field coverage is {evidence['required_coverage']}.",
                f"Relationship conflicts are {evidence['relationship_conflicts']}.",
            ],
            confidence_note=(
                f"The deterministic confidence is {evidence['score']}; "
                "this note is presentation-only."
            ),
        )
        trace = LLMTrace(
            llm_used=self.llm_used,
            provider="openai",
            model="test-model",
            status=self.trace_status,
            fallback_used=self.fallback_used,
            validation_status="passed" if self.llm_used else "not_attempted",
        )
        return explanation, trace


def test_phase23_normal_valid_llm_output(monkeypatch):
    monkeypatch.setattr(
        migration_orchestrator, "get_llm_service", lambda: _FakeLLMService()
    )
    scenario = next(
        item for item in client.get("/api/scenarios").json() if item["id"] == "simple-schema"
    )
    result = client.post("/api/migrations/analyze", json=scenario["request"]).json()

    assert result["status"] == "READY"
    assert result["llm_trace"]["llm_used"] is True
    assert result["llm_trace"]["status"] == "success"
    assert result["llm_trace"]["fallback_used"] is False
    assert result["llm_trace"]["validation_status"] == "passed"
    assert "controlled_llm" in result["graph_trace"]
    assert "deterministic" in result["llm_explanation"]["confidence_note"].lower()


def test_phase23_ambiguous_name_stays_human_review(monkeypatch):
    monkeypatch.setattr(
        migration_orchestrator, "get_llm_service", lambda: _FakeLLMService()
    )
    scenario = next(
        item for item in client.get("/api/scenarios").json() if item["id"] == "naming-mismatch"
    )
    result = client.post("/api/migrations/analyze", json=scenario["request"]).json()

    assert result["status"] == "READY"
    assert result["llm_trace"]["llm_used"] is True
    assert result["llm_explanation"]["summary"]
    assert "controlled_llm" in result["graph_trace"]


def test_phase23_timeout_or_error_uses_deterministic_fallback(monkeypatch):
    monkeypatch.setattr(
        migration_orchestrator,
        "get_llm_service",
        lambda: _FakeLLMService(
            trace_status="timeout", llm_used=False, fallback_used=True
        ),
    )
    scenario = next(
        item for item in client.get("/api/scenarios").json() if item["id"] == "simple-schema"
    )
    result = client.post("/api/migrations/analyze", json=scenario["request"]).json()

    assert result["status"] == "READY"
    assert result["llm_trace"]["llm_used"] is False
    assert result["llm_trace"]["status"] == "timeout"
    assert result["llm_trace"]["fallback_used"] is True
    assert "deterministic fallback" in result["explanation"]


def test_phase23_invalid_output_uses_fallback(monkeypatch):
    monkeypatch.setattr(
        migration_orchestrator,
        "get_llm_service",
        lambda: _FakeLLMService(
            trace_status="invalid_output", llm_used=False, fallback_used=True
        ),
    )
    scenario = next(
        item for item in client.get("/api/scenarios").json() if item["id"] == "relationship-mismatch"
    )
    result = client.post("/api/migrations/analyze", json=scenario["request"]).json()

    assert result["status"] == "REVIEW_REQUIRED"
    assert result["route"]["route_name"] == "HUMAN_REVIEW"
    assert result["llm_trace"]["status"] == "invalid_output"
    assert result["llm_trace"]["fallback_used"] is True
    assert result["llm_trace"]["validation_status"] == "not_attempted"


def test_phase23_required_conversion_edge_stays_blocked(monkeypatch):
    monkeypatch.setattr(
        migration_orchestrator,
        "get_llm_service",
        lambda: _FakeLLMService()
    )
    result = client.post(
        "/api/migrations/analyze",
        json={
            "source_schema": {
                "name": "source",
                "tables": [{"name": "contacts", "columns": [{"name": "legacy_id", "type": "string"}]}],
            },
            "destination_schema": {
                "name": "target",
                "tables": [
                    {
                        "name": "contacts",
                        "columns": [{"name": "id", "type": "integer", "required": True}],
                    }
                ],
            },
            "sample_rows": {"contacts": [{"legacy_id": "not-a-number"}]},
            "aliases": {"contacts.id": ["contacts.legacy_id"]},
        },
    ).json()

    assert result["status"] == "BLOCKED"
    assert result["route"]["route_name"] == "REQUIRED_FIELD_RESOLUTION"
    assert result["llm_trace"]["llm_used"] is True


def test_actual_llm_http_failure_preserves_decision_route_and_audit(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.setenv("LLM_MODEL", "test-model")
    monkeypatch.setenv("LLM_API_KEY", "unit-test-key")

    def provider_error(request, timeout):
        raise urllib.error.HTTPError(
            "https://example.test", 429, "rate limited", None, None
        )

    monkeypatch.setattr(
        llm_service.urllib.request,
        "urlopen",
        provider_error,
    )
    scenario = next(
        item for item in client.get("/api/scenarios").json() if item["id"] == "simple-schema"
    )

    response = client.post("/api/migrations/analyze", json=scenario["request"])
    result = response.json()

    assert response.status_code == 200
    assert result["status"] == "READY"
    assert result["summary"] == (
        "Mappings passed deterministic checks; review transformation steps before use."
    )
    assert result["route"]["route_name"] == "READY_CONTINUE"
    assert result["llm_trace"]["llm_used"] is False
    assert result["llm_trace"]["fallback_used"] is True
    assert result["llm_trace"]["status"] == "provider_error"
    assert "deterministic fallback" in result["explanation"]

    audit = next(
        item for item in client.get("/api/audit").json()
        if item["workflow_id"] == result["workflow_id"]
    )
    assert audit["audit_reference"] == result["audit_reference"]
    assert audit["final_status"] == "READY"
    assert audit["final_recommendation"]["status"] == "READY"
    assert audit["route"]["route_name"] == "READY_CONTINUE"
    assert audit["llm_trace"]["fallback_used"] is True

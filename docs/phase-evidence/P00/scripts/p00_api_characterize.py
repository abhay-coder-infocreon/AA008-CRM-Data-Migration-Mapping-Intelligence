"""P00 characterization of the inherited AA008 API.

Runs the seeded scenarios and the ui_test_samples request files against a live
backend started from the pinned AA008 candidate and writes a JSON evidence file.
No source code is changed. No external writes are performed.
"""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

BASE = "http://127.0.0.1:8000"
OUT = Path(__file__).resolve().parents[1] / "api" / "p00_api_runs.json"
SAMPLES = Path(__file__).resolve().parents[1] / "api" / "requests"


def request_json(method: str, path: str, body: dict | None = None):
    data = None
    headers = {"Accept": "application/json"}
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            return response.status, json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        raw = error.read().decode("utf-8", errors="replace")
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            payload = raw
        return error.code, payload


def summarize(name: str, request: dict, response_status: int, result: dict, audit_match: bool):
    validation = result.get("validation", {})
    trace = result.get("llm_trace", {})
    return {
        "case": name,
        "http_status": response_status,
        "status": result.get("status"),
        "route": result.get("route", {}).get("route_name"),
        "condition": result.get("route", {}).get("condition_name"),
        "deterministic_test": result.get("route", {}).get("deterministic_test"),
        "agent_sequence": result.get("agent_sequence"),
        "agent_count": len(result.get("agent_outputs", [])),
        "agent_agents": [item.get("agent") for item in result.get("agent_outputs", [])],
        "graph_trace": result.get("graph_trace"),
        "triggered_rules": result.get("triggered_rules"),
        "required_coverage": validation.get("required_coverage"),
        "required_targets": validation.get("required_targets"),
        "required_targets_covered": validation.get("required_targets_covered"),
        "relationship_conflicts": validation.get("relationship_conflicts"),
        "review_count": validation.get("review_count"),
        "validation_issue_codes": [issue.get("code") for issue in validation.get("issues", [])],
        "mapping_statuses": {
            status: sum(1 for mapping in result.get("mappings", []) if mapping.get("status") == status)
            for status in ("DIRECT_MAP", "TRANSFORM", "DEFAULT", "UNMAPPED", "REVIEW")
        },
        "score": result.get("score"),
        "summary": result.get("summary"),
        "audit_reference": result.get("audit_reference"),
        "audit_record_found": audit_match,
        "llm_trace": trace,
        "explanation_contains_route": f"Selected route: {result.get('route', {}).get('route_name')}" in result.get("explanation", ""),
        "explanation_prefix": (result.get("explanation") or "")[:400],
        "input_schema_names": [
            request.get("source_schema", {}).get("name"),
            request.get("destination_schema", {}).get("name"),
        ],
    }


def main() -> int:
    evidence = {
        "phase": "P00",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "base_url": BASE,
        "runs": [],
        "negative_cases": [],
        "notes": [
            "Backend started from clean git archive of 6a70681e9390c8b7a0c9784db7b9ed798716dcb5 with LLM_API_KEY unset.",
            "No live provider call was authorized or executed; llm_trace is expected to show not_configured fallback.",
        ],
    }

    health_status, health_body = request_json("GET", "/health")
    evidence["health"] = {"http_status": health_status, "body": health_body}

    scenario_status, scenarios = request_json("GET", "/api/scenarios")
    evidence["scenarios_endpoint"] = {
        "http_status": scenario_status,
        "ids": [item["id"] for item in scenarios],
        "names": [item["name"] for item in scenarios],
    }

    audit_status, audit_before = request_json("GET", "/api/audit")
    evidence["audit_endpoint_before"] = {
        "http_status": audit_status,
        "count": len(audit_before) if isinstance(audit_before, list) else None,
    }

    for scenario in scenarios:
        status, result = request_json("POST", "/api/migrations/analyze", scenario["request"])
        audit_match = False
        if status == 200:
            _, audit_items = request_json("GET", "/api/audit")
            audit_match = any(
                item.get("workflow_id") == result.get("workflow_id")
                and item.get("audit_reference") == result.get("audit_reference")
                for item in audit_items
            )
        summary = summarize(f"seed:{scenario['id']}", scenario["request"], status, result, audit_match)
        evidence["runs"].append(summary)

    sample_dir = SAMPLES
    for path in sorted(sample_dir.glob("*.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        status, result = request_json("POST", "/api/migrations/analyze", payload)
        audit_match = False
        if status == 200:
            _, audit_items = request_json("GET", "/api/audit")
            audit_match = any(
                item.get("workflow_id") == result.get("workflow_id")
                and item.get("audit_reference") == result.get("audit_reference")
                for item in audit_items
            )
        evidence["runs"].append(summarize(f"sample:{path.name}", payload, status, result, audit_match))

    # Negative input validation case: duplicate column names must be rejected.
    bad = {
        "source_schema": {
            "name": "source",
            "tables": [{"name": "contacts", "columns": [{"name": "id"}, {"name": "ID"}]}],
        },
        "destination_schema": {
            "name": "target",
            "tables": [{"name": "contacts", "columns": [{"name": "id"}]}],
        },
    }
    bad_status, bad_result = request_json("POST", "/api/migrations/analyze", bad)
    evidence["negative_cases"].append(
        {
            "case": "duplicate_columns_rejected",
            "http_status": bad_status,
            "expected": 422,
            "observed_error": bool(bad_result),
        }
    )

    # Negative input validation case: malformed relationship endpoint must be rejected.
    bad_rel = {
        "source_schema": {
            "name": "source",
            "tables": [{"name": "contacts", "columns": [{"name": "id"}]}],
        },
        "destination_schema": {
            "name": "target",
            "tables": [{"name": "contacts", "columns": [{"name": "id"}, {"name": "account_id"}]}],
            "relationships": [
                {
                    "name": "contact_account",
                    "source_table": "contacts",
                    "source_field": "account_id",
                    "target_table": "accounts",
                    "target_field": "id",
                }
            ],
        },
    }
    bad_rel_status, bad_rel_result = request_json("POST", "/api/migrations/analyze", bad_rel)
    evidence["negative_cases"].append(
        {
            "case": "unknown_relationship_endpoint_rejected",
            "http_status": bad_rel_status,
            "expected": 422,
            "observed_error": bool(bad_rel_result),
        }
    )

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(evidence, indent=2), encoding="utf-8")

    print(f"health={health_status} scenarios={len(scenarios)}")
    for run in evidence["runs"]:
        print(
            f"{run['case']:<55} http={run['http_status']} status={run['status']:<15} "
            f"route={run['route']:<24} agents={run['agent_count']} "
            f"audit={run['audit_record_found']} llm={run['llm_trace'].get('status')} "
            f"fallback={run['llm_trace'].get('fallback_used')}"
        )
    for item in evidence["negative_cases"]:
        print(item)
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

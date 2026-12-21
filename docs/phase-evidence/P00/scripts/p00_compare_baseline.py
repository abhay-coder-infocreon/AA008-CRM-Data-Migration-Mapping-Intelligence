"""Run the inherited API decision surface for one clean AA008 tree.

Usage: python p00_compare_baseline.py <tree-root> <output.json>

The script imports the backend package from the given tree, calls the API via
TestClient, and records only deterministic decision fields. It sets no provider
key and does not perform external writes.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path


def main() -> int:
    root = Path(sys.argv[1]).resolve()
    out = Path(sys.argv[2]).resolve()
    backend = root / "backend"
    sys.path.insert(0, str(backend))
    os.chdir(backend)
    for key in ("LLM_API_KEY", "LLM_PROVIDER", "LLM_MODEL", "LLM_API_BASE"):
        os.environ.pop(key, None)

    from fastapi.testclient import TestClient  # noqa: E402
    from app.main import app  # noqa: E402
    from app.services.orchestrators import migration_orchestrator  # noqa: E402

    client = TestClient(app)

    def summarize(payload: dict) -> dict:
        response = client.post("/api/migrations/analyze", json=payload)
        result = response.json()
        return {
            "http_status": response.status_code,
            "status": result.get("status"),
            "route": result.get("route", {}).get("route_name"),
            "condition": result.get("route", {}).get("condition_name"),
            "deterministic_test": result.get("route", {}).get("deterministic_test"),
            "agent_sequence": result.get("agent_sequence"),
            "graph_trace": result.get("graph_trace"),
            "triggered_rules": result.get("triggered_rules"),
            "mappings": [
                {
                    "source_field": item.get("source_field"),
                    "target_field": item.get("target_field"),
                    "status": item.get("status"),
                    "confidence": item.get("confidence"),
                    "transformation": item.get("transformation"),
                    "default_value": item.get("default_value"),
                }
                for item in result.get("mappings", [])
            ],
            "required_coverage": result.get("validation", {}).get("required_coverage"),
            "relationship_conflicts": result.get("validation", {}).get("relationship_conflicts"),
            "validation_issue_codes": [
                issue.get("code") for issue in result.get("validation", {}).get("issues", [])
            ],
            "score": result.get("score"),
            "summary": result.get("summary"),
            "llm_trace": result.get("llm_trace"),
            "explanation_has_route": f"Selected route: {result.get('route', {}).get('route_name')}"
            in (result.get("explanation") or ""),
        }

    cases: dict[str, dict] = {}
    scenarios = client.get("/api/scenarios").json()
    for scenario in scenarios:
        cases[f"seed:{scenario['id']}"] = summarize(scenario["request"])
    sample_dir = root / "ui_test_samples"
    for path in sorted(sample_dir.glob("*.json")):
        cases[f"sample:{path.name}"] = summarize(
            json.loads(path.read_text(encoding="utf-8"))
        )

    output = {
        "tree": str(root),
        "cases": cases,
        "scenario_ids": [scenario["id"] for scenario in scenarios],
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(output, indent=2), encoding="utf-8")
    print(f"{root.name}: {len(cases)} cases -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

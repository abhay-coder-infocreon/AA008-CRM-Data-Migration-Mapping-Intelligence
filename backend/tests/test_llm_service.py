import json
import socket
import urllib.error

import pytest

from app.services.llm_service import ControlledLLMService


EVIDENCE = {
    "status": "READY",
    "score": "86%",
    "required_coverage": "100%",
    "relationship_conflicts": 0,
    "route_name": "READY_CONTINUE",
    "mapping_counts": {
        "direct": 1,
        "transform": 1,
        "default": 0,
        "review": 0,
        "unmapped": 0,
    },
    "validation_issue_codes": [],
}


class _MockResponse:
    def __init__(self, body):
        self.body = json.dumps(body).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def read(self):
        return self.body


def _configure_service(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.setenv("LLM_MODEL", "gemini-3.5-flash-lite")
    monkeypatch.setenv("LLM_API_KEY", "unit-test-key")
    monkeypatch.setenv(
        "LLM_API_BASE",
        "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
    )
    return ControlledLLMService()


def _provider_response(content):
    return {
        "choices": [
            {
                "message": {
                    "content": json.dumps(content),
                }
            }
        ]
    }


def test_controlled_llm_accepts_valid_structured_provider_response(monkeypatch):
    service = _configure_service(monkeypatch)
    monkeypatch.setattr(
        "app.services.llm_service.urllib.request.urlopen",
        lambda request, timeout: _MockResponse(
            _provider_response(
                {
                    "summary": "The deterministic migration is ready for review.",
                    "reasons": ["All required fields are covered."],
                    "confidence_note": "Confidence remains deterministic at 86%.",
                }
            )
        ),
    )

    explanation, trace = service.enhance(EVIDENCE)

    assert explanation.summary == "The deterministic migration is ready for review."
    assert explanation.reasons == ["All required fields are covered."]
    assert trace.llm_used is True
    assert trace.status == "success"
    assert trace.validation_status == "passed"
    assert trace.fallback_used is False


@pytest.mark.parametrize(
    ("failure", "expected_status"),
    [
        (socket.timeout("provider timeout"), "timeout"),
        (
            urllib.error.HTTPError(
                "https://example.test", 403, "forbidden", None, None
            ),
            "provider_error",
        ),
    ],
)
def test_controlled_llm_provider_failure_uses_deterministic_fallback(
    monkeypatch, failure, expected_status
):
    service = _configure_service(monkeypatch)

    def fail_request(request, timeout):
        raise failure

    monkeypatch.setattr(
        "app.services.llm_service.urllib.request.urlopen", fail_request
    )

    explanation, trace = service.enhance(EVIDENCE)

    assert "READY" in explanation.summary
    assert "READY_CONTINUE" in explanation.reasons[1]
    assert trace.llm_used is False
    assert trace.status == expected_status
    assert trace.fallback_used is True


def test_controlled_llm_rejects_malformed_json_content(monkeypatch):
    service = _configure_service(monkeypatch)
    monkeypatch.setattr(
        "app.services.llm_service.urllib.request.urlopen",
        lambda request, timeout: _MockResponse(
            {"choices": [{"message": {"content": "{not-json"}}]}
        ),
    )

    explanation, trace = service.enhance(EVIDENCE)

    assert "READY" in explanation.summary
    assert trace.status == "invalid_output"
    assert trace.validation_status == "failed"
    assert trace.fallback_used is True


@pytest.mark.parametrize(
    "body",
    [
        None,
        {"choices": None},
        {"choices": []},
        {"choices": [None]},
        {"choices": [{"message": None}]},
        {"choices": [{"message": []}]},
        {"choices": [{"message": {"content": None}}]},
        {"choices": [{"message": {"content": {"unexpected": "object"}}}]},
    ],
)
def test_controlled_llm_unexpected_provider_structure_falls_back(monkeypatch, body):
    service = _configure_service(monkeypatch)

    def make_response(request, timeout):
        response_body = json.loads("null") if body is None else body
        return _MockResponse(response_body)

    monkeypatch.setattr(
        "app.services.llm_service.urllib.request.urlopen", make_response
    )

    explanation, trace = service.enhance(EVIDENCE)

    assert "READY" in explanation.summary
    assert trace.status == "invalid_output"
    assert trace.fallback_used is True


def test_controlled_llm_missing_api_key_uses_fallback_without_request(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.setenv("LLM_MODEL", "gemini-3.5-flash-lite")
    monkeypatch.delenv("LLM_API_KEY", raising=False)

    def unexpected_request(request, timeout):
        pytest.fail("Provider should not be called without an API key")

    monkeypatch.setattr(
        "app.services.llm_service.urllib.request.urlopen", unexpected_request
    )
    service = ControlledLLMService()

    explanation, trace = service.enhance(EVIDENCE)

    assert "READY" in explanation.summary
    assert trace.status == "not_configured"
    assert trace.llm_used is False
    assert trace.fallback_used is True


@pytest.mark.parametrize(
    "content",
    [
        {
            "summary": "S" * 701,
            "reasons": ["A valid evidence-backed reason."],
            "confidence_note": "A valid deterministic confidence note.",
        },
        {
            "summary": "A valid structured summary for the deterministic result.",
            "reasons": ["R" * 501],
            "confidence_note": "A valid deterministic confidence note.",
        },
        {
            "summary": "A valid structured summary for the deterministic result.",
            "reasons": ["A valid evidence-backed reason."],
            "confidence_note": "C" * 301,
        },
    ],
)
def test_controlled_llm_rejects_output_over_documented_length_limits(
    monkeypatch, content
):
    service = _configure_service(monkeypatch)
    monkeypatch.setattr(
        "app.services.llm_service.urllib.request.urlopen",
        lambda request, timeout: _MockResponse(_provider_response(content)),
    )

    explanation, trace = service.enhance(EVIDENCE)

    assert len(explanation.summary) <= 700
    assert all(0 < len(reason) <= 500 for reason in explanation.reasons)
    assert len(explanation.confidence_note) <= 300
    assert trace.status == "invalid_output"
    assert trace.validation_status == "failed"
    assert trace.fallback_used is True

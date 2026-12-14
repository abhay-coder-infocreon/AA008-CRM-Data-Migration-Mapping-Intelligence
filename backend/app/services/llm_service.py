import json
import os
import socket
import urllib.error
import urllib.request
from typing import Annotated, Literal

from pydantic import BaseModel, Field, ValidationError


class LLMExplanation(BaseModel):
    summary: str = Field(min_length=20, max_length=700)
    reasons: list[Annotated[str, Field(min_length=1, max_length=500)]] = Field(
        min_length=1, max_length=5
    )
    confidence_note: str = Field(min_length=10, max_length=300)

    @property
    def bounded_text(self) -> str:
        return " ".join(
            [self.summary, *[f"Reason: {reason}" for reason in self.reasons], self.confidence_note]
        )


class LLMTrace(BaseModel):
    llm_used: bool
    provider: str
    model: str
    status: Literal[
        "success",
        "not_configured",
        "timeout",
        "provider_error",
        "invalid_output",
    ]
    fallback_used: bool
    validation_status: Literal["passed", "failed", "not_attempted"]


class ControlledLLMService:
    def __init__(self) -> None:
        self.provider = os.getenv("LLM_PROVIDER", "openai").strip() or "openai"
        self.model = os.getenv("LLM_MODEL", "gpt-4o-mini").strip() or "gpt-4o-mini"
        self.api_key = os.getenv("LLM_API_KEY", "").strip()
        self.api_base = os.getenv(
            "LLM_API_BASE", "https://api.openai.com/v1/chat/completions"
        ).strip()
        try:
            self.timeout = max(1, float(os.getenv("LLM_TIMEOUT", "10")))
        except ValueError:
            self.timeout = 10.0

    def fallback(
        self,
        evidence: dict,
        status: str,
        provider_status: str,
        validation_status: Literal["passed", "failed", "not_attempted"],
    ) -> tuple[LLMExplanation, LLMTrace]:
        mapping_counts = evidence["mapping_counts"]
        summary = (
            f"Deterministic mapping status is {status}. "
            f"{mapping_counts['direct']} direct, {mapping_counts['transform']} transform, "
            f"{mapping_counts['default']} default, {mapping_counts['review']} review, "
            f"and {mapping_counts['unmapped']} optional unmapped mappings were identified."
        )
        reasons = [
            f"Required-field coverage is {evidence['required_coverage']}.",
            f"The deterministic route is {evidence['route_name']}.",
        ]
        if evidence["relationship_conflicts"]:
            reasons.append(
                f"{evidence['relationship_conflicts']} destination relationship conflict(s) remain."
            )
        explanation = LLMExplanation(
            summary=summary,
            reasons=reasons[:5],
            confidence_note=(
                f"The deterministic mapping confidence is {evidence['score']}. "
                "This note does not change the migration decision."
            ),
        )
        trace = LLMTrace(
            llm_used=False,
            provider=self.provider,
            model=self.model,
            status=provider_status,
            fallback_used=True,
            validation_status=validation_status,
        )
        return explanation, trace

    def enhance(self, evidence: dict) -> tuple[LLMExplanation, LLMTrace]:
        if not self.api_key:
            return self.fallback(
                evidence,
                evidence["status"],
                "not_configured",
                "not_attempted",
            )

        prompt = self._build_prompt(evidence)
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": "Return only valid JSON. Never change the decision or invent facts."},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0,
            "response_format": {"type": "json_object"},
        }
        request = urllib.request.Request(
            self.api_base,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                body = json.loads(response.read().decode("utf-8"))
        except (TimeoutError, socket.timeout, urllib.error.URLError) as error:
            reason = "provider_error"
            if isinstance(error, (TimeoutError, socket.timeout)):
                reason = "timeout"
            elif isinstance(getattr(error, "reason", None), (TimeoutError, socket.timeout)):
                reason = "timeout"
            return self.fallback(evidence, evidence["status"], reason, "not_attempted")
        except (urllib.error.HTTPError, json.JSONDecodeError, UnicodeDecodeError):
            return self.fallback(
                evidence, evidence["status"], "provider_error", "not_attempted"
            )

        try:
            content = body["choices"][0]["message"]["content"]
            if not isinstance(content, str) or not content.strip():
                raise ValueError("empty LLM content")
            if content.strip().startswith("```"):
                content = content.strip().strip("`")
                if content.lower().startswith("json"):
                    content = content[4:].strip()
            output = LLMExplanation.model_validate(json.loads(content))
            if any(reason.strip() == "" for reason in output.reasons):
                raise ValueError("empty reason")
            return output, LLMTrace(
                llm_used=True,
                provider=self.provider,
                model=self.model,
                status="success",
                fallback_used=False,
                validation_status="passed",
            )
        except (
            AttributeError,
            IndexError,
            KeyError,
            TypeError,
            json.JSONDecodeError,
            ValidationError,
            ValueError,
        ):
            return self.fallback(
                evidence, evidence["status"], "invalid_output", "failed"
            )

    @staticmethod
    def _build_prompt(evidence: dict) -> str:
        evidence_json = json.dumps(evidence, ensure_ascii=True, sort_keys=True)
        return (
            "ROLE: Summarize only the supplied deterministic CRM migration evidence. "
            "Do not change the status, route, mappings, counts, or validation findings. "
            "Do not invent facts, source values, or migration outcomes.\n\n"
            f"INPUT:\n{evidence_json}\n\n"
            "OUTPUT: Return exactly this JSON object:\n"
            '{"summary":"concise evidence summary","reasons":["evidence-backed reason"],'
            '"confidence_note":"bounded note about deterministic confidence"}\n'
            "Limits: summary 20-700 characters; 1-5 reasons; each reason 1-500 characters; "
            "confidence_note 10-300 characters."
        )

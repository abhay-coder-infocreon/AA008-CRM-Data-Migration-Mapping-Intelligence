from datetime import datetime, timezone
from uuid import uuid4

from app.models.schemas import (
    AgentOutput,
    AuditRecord,
    MigrationRequest,
    MigrationResult,
    WorkflowContext,
)
from app.services.agents.decision_agent import decide
from app.services.agents.field_mapper import map_fields
from app.services.agents.schema_analyzer import analyze_schemas
from app.services.agents.transformation_planner import plan_transformations
from app.services.agents.validator import validate_mappings

AUDIT_LOG: list[AuditRecord] = []


def run_migration(request: MigrationRequest) -> MigrationResult:
    workflow_id = str(uuid4())
    context = WorkflowContext(
        workflow_id=workflow_id,
        source_schema=request.source_schema,
        destination_schema=request.destination_schema,
    )

    context.schema_profile = analyze_schemas(request)
    context.agent_outputs.append(
        AgentOutput(
            agent="Schema Analyzer Agent",
            summary=(
                f"Profiled {context.schema_profile.source_field_count} source fields "
                f"across {context.schema_profile.source_table_count} tables."
            ),
            evidence_count=len(context.schema_profile.fields),
            details=[
                (
                    f"Source schema '{request.source_schema.name}': "
                    f"{context.schema_profile.source_table_count} tables, "
                    f"{context.schema_profile.source_field_count} fields, "
                    f"{context.schema_profile.source_relationship_count} declared relationships."
                ),
                (
                    f"Destination schema '{request.destination_schema.name}': "
                    f"{context.schema_profile.destination_table_count} tables, "
                    f"{context.schema_profile.destination_field_count} fields, "
                    f"{context.schema_profile.destination_relationship_count} declared relationships."
                ),
                (
                    f"Sample profiling found values for "
                    f"{sum(field.sample_count > 0 for field in context.schema_profile.fields)} "
                    f"source fields."
                ),
            ],
        )
    )
    context.mapping_candidates = map_fields(request)
    context.agent_outputs.append(
        AgentOutput(
            agent="Field Mapping Agent",
            summary=f"Evaluated {len(context.mapping_candidates)} destination field mappings.",
            evidence_count=sum(bool(mapping.evidence) for mapping in context.mapping_candidates),
            details=[
                (
                    f"{mapping.source_field or 'No source field'} → {mapping.target_field}: "
                    f"{mapping.status} ({mapping.confidence:.0%} confidence). "
                    f"{' '.join(mapping.evidence)}"
                )
                for mapping in context.mapping_candidates
            ],
        )
    )
    context.transformation_plan = plan_transformations(request, context.mapping_candidates)
    context.agent_outputs.append(
        AgentOutput(
            agent="Transformation Agent",
            summary=f"Prepared {len(context.transformation_plan)} explicit transformation steps.",
            evidence_count=len(context.transformation_plan),
            details=[
                (
                    f"{step.operation}: {step.source_field or 'configured destination default'} "
                    f"→ {step.target_field}. {step.reason}"
                    + (
                        f" Sample values: {', '.join(map(str, step.sample_evidence))}."
                        if step.sample_evidence
                        else ""
                    )
                    + (
                        f" Expected sample output: {', '.join(map(str, step.sample_outputs))}."
                        if step.preview_available
                        else f" {step.preview_note}"
                        if step.preview_note
                        else ""
                    )
                )
                for step in context.transformation_plan
            ]
            or ["No conversions, defaults, or normalizations were required by the configured rules."],
        )
    )
    context.validation_results = validate_mappings(
        request, context.mapping_candidates, context.transformation_plan
    )
    context.agent_outputs.append(
        AgentOutput(
            agent="Validation Agent",
            summary=(
                f"Required coverage {context.validation_results.required_coverage:.0%}; "
                f"{len(context.validation_results.issues)} validation issue(s)."
            ),
            evidence_count=len(context.validation_results.issues),
            details=[
                (
                    f"Required fields: {context.validation_results.required_targets_covered} "
                    f"of {context.validation_results.required_targets} covered."
                ),
                (
                    f"Destination relationships: "
                    f"{context.validation_results.relationship_count - context.validation_results.relationship_conflicts} "
                    f"of {context.validation_results.relationship_count} verified."
                ),
                *[
                    f"{issue.severity.upper()} — {issue.message}"
                    for issue in context.validation_results.issues
                ],
            ]
            if context.validation_results.issues
            else [
                f"All {context.validation_results.required_targets} required target fields are covered.",
                (
                    f"All {context.validation_results.relationship_count} destination relationships "
                    "were verified against source metadata."
                ),
            ],
        )
    )
    status, score, summary, rules = decide(
        context.mapping_candidates, context.validation_results
    )
    context.final_recommendation = {"status": status, "score": score, "summary": summary}
    conversion_failures = [
        issue
        for issue in context.validation_results.issues
        if issue.code == "SAMPLE_CONVERSION_FAILED"
    ]
    blocking_conversion_failures = [
        issue for issue in conversion_failures if issue.severity == "error"
    ]
    if context.validation_results.required_coverage < 1:
        decision_reason = (
            "Blocked because sample conversion failed for required target field(s): "
            + ", ".join(
                issue.target_fields[0]
                for issue in blocking_conversion_failures
                if issue.target_fields
            )
            + ". Correct the source values before migration."
            if blocking_conversion_failures
            else "Blocked because at least one required target field has no safe mapping or default."
        )
    elif conversion_failures:
        decision_reason = (
            "Human review is required because sample conversion failed for optional target "
            "field(s): "
            + ", ".join(
                issue.target_fields[0]
                for issue in conversion_failures
                if issue.target_fields
            )
            + ". Confirm or correct those source values."
        )
    elif status == "REVIEW_REQUIRED":
        decision_reason = (
            "Human review is required because a relationship is not verified or a field "
            "mapping is ambiguous/unsafe."
        )
    else:
        decision_reason = (
            "No required-field gaps, unresolved relationships, or unsafe mappings were found."
        )

    context.agent_outputs.append(
        AgentOutput(
            agent="Migration Decision Agent",
            summary=f"{status}: {summary}",
            evidence_count=len(context.mapping_candidates) + len(context.validation_results.issues),
            details=[
                decision_reason,
                (
                    f"Decision inputs: {context.validation_results.required_targets_covered}/"
                    f"{context.validation_results.required_targets} required fields covered; "
                    f"{context.validation_results.relationship_conflicts} relationship conflict(s); "
                    f"{sum(issue.code == 'SAMPLE_CONVERSION_FAILED' for issue in context.validation_results.issues)} "
                    "sample conversion failure(s); "
                    f"{sum(mapping.status == 'REVIEW' for mapping in context.mapping_candidates)} "
                    "field mapping(s) marked for review."
                ),
                f"Overall mapping confidence: {score:.0%}.",
            ],
        )
    )

    explanation = (
        f"{summary} The deterministic workflow evaluated {len(context.mapping_candidates)} "
        f"target fields: {sum(item.status == 'DIRECT_MAP' for item in context.mapping_candidates)} "
        f"direct, {sum(item.status == 'TRANSFORM' for item in context.mapping_candidates)} "
        f"requiring transformation, {sum(item.status == 'DEFAULT' for item in context.mapping_candidates)} "
        f"using defaults, {sum(item.status == 'REVIEW' for item in context.mapping_candidates)} "
        f"for review, and {sum(item.status == 'UNMAPPED' for item in context.mapping_candidates)} "
        f"optional unmapped. Required-field coverage is "
        f"{context.validation_results.required_coverage:.0%}; "
        f"{context.validation_results.relationship_conflicts} destination relationship(s) "
        "could not be verified against source metadata."
    )
    if conversion_failures:
        explanation += " Sample conversion findings: " + " ".join(
            issue.message for issue in conversion_failures
        )
    context.explanation = explanation
    executed_at = datetime.now(timezone.utc).isoformat()
    audit = AuditRecord(
        audit_reference=f"AUD-{uuid4().hex[:12].upper()}",
        workflow_id=workflow_id,
        executed_at=executed_at,
        agent_sequence=[output.agent for output in context.agent_outputs],
        agent_outputs=context.agent_outputs,
        triggered_rules=rules,
        final_status=status,
        final_recommendation=context.final_recommendation,
        source_schema_name=request.source_schema.name,
        destination_schema_name=request.destination_schema.name,
        mapping_count=len(context.mapping_candidates),
        mappings=context.mapping_candidates,
        transformation_plan=context.transformation_plan,
        schema_profile=context.schema_profile,
        validation=context.validation_results,
        explanation=explanation,
        errors=context.errors,
    )
    context.audit_reference = audit.audit_reference
    AUDIT_LOG.insert(0, audit)
    del AUDIT_LOG[100:]

    return MigrationResult(
        workflow_id=workflow_id,
        status=status,
        score=score,
        summary=summary,
        mappings=context.mapping_candidates,
        transformation_plan=context.transformation_plan,
        validation=context.validation_results,
        schema_profile=context.schema_profile,
        agent_outputs=context.agent_outputs,
        agent_sequence=audit.agent_sequence,
        triggered_rules=rules,
        explanation=explanation,
        audit_reference=audit.audit_reference,
    )

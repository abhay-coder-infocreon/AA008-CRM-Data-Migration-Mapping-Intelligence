from app.models.schemas import (
    MappingRecommendation,
    MigrationRequest,
    Relationship,
    TransformationStep,
    ValidationIssue,
    ValidationResults,
)


def _source_relationship_exists(
    request: MigrationRequest,
    mapping_by_target: dict[str, MappingRecommendation],
    relationship: Relationship,
) -> bool:
    source_from = mapping_by_target.get(
        f"{relationship.source_table}.{relationship.source_field}"
    )
    source_to = mapping_by_target.get(
        f"{relationship.target_table}.{relationship.target_field}"
    )
    if not source_from or not source_to or not source_from.source_field or not source_to.source_field:
        return False
    source_table_a, source_field_a = source_from.source_field.split(".", 1)
    source_table_b, source_field_b = source_to.source_field.split(".", 1)
    return any(
        (rel.source_table, rel.source_field, rel.target_table, rel.target_field)
        == (source_table_a, source_field_a, source_table_b, source_field_b)
        or (rel.source_table, rel.source_field, rel.target_table, rel.target_field)
        == (source_table_b, source_field_b, source_table_a, source_field_a)
        for rel in request.source_schema.relationships
    )


def validate_mappings(
    request: MigrationRequest,
    mappings: list[MappingRecommendation],
    transformation_plan: list[TransformationStep],
) -> ValidationResults:
    destination_columns = {
        f"{table.name}.{column.name}": column
        for table in request.destination_schema.tables
        for column in table.columns
    }
    mapping_by_target = {mapping.target_field: mapping for mapping in mappings}
    required_fields = [
        key
        for key, column in destination_columns.items()
        if column.required or not column.nullable
    ]
    issues: list[ValidationIssue] = []

    for key in required_fields:
        mapping = mapping_by_target.get(key)
        if mapping is None or mapping.status in {"REVIEW", "UNMAPPED"}:
            issues.append(
                ValidationIssue(
                    code="REQUIRED_FIELD_UNRESOLVED",
                    severity="error",
                    message=f"Required target field {key} has no safe mapping or default.",
                    target_fields=[key],
                )
            )

    failed_conversions: set[str] = set()
    for step in transformation_plan:
        if not step.preview_error:
            continue
        failed_conversions.add(step.target_field)
        target_column = destination_columns.get(step.target_field)
        is_required = bool(
            target_column and (target_column.required or not target_column.nullable)
        )
        issues.append(
            ValidationIssue(
                code="SAMPLE_CONVERSION_FAILED",
                severity="error" if is_required else "warning",
                message=(
                    f"Sample conversion failed for {'required' if is_required else 'optional'} "
                    f"target {step.target_field} from {step.source_field or 'the supplied default'} "
                    f"using {step.operation}. {step.preview_error} "
                    + (
                        "This required field must be corrected before migration."
                        if is_required
                        else "Confirm or correct these source values before migration."
                    )
                ),
                target_fields=[step.target_field],
            )
        )

    relationship_conflicts = 0
    for relationship in request.destination_schema.relationships:
        if not _source_relationship_exists(request, mapping_by_target, relationship):
            relationship_conflicts += 1
            fields = [
                f"{relationship.source_table}.{relationship.source_field}",
                f"{relationship.target_table}.{relationship.target_field}",
            ]
            source_fields = []
            for target_field in fields:
                mapping = mapping_by_target.get(target_field)
                source_fields.append(
                    mapping.source_field if mapping and mapping.source_field else "no mapped source field"
                )
            issues.append(
                ValidationIssue(
                    code="RELATIONSHIP_NOT_PRESERVED",
                    severity="warning",
                    message=(
                        f"Destination relationship '{relationship.name}' connects "
                        f"{fields[0]} to {fields[1]}. These fields map to "
                        f"{source_fields[0]} and {source_fields[1]}, but the source schema "
                        "does not declare a relationship between them. Confirm the join "
                        "with the source-system owner; this tool will not infer it."
                    ),
                    target_fields=fields,
                )
            )

    unresolved_required = {
        issue.target_fields[0]
        for issue in issues
        if issue.target_fields
        and (
            issue.code == "REQUIRED_FIELD_UNRESOLVED"
            or (
                issue.code == "SAMPLE_CONVERSION_FAILED"
                and issue.severity == "error"
            )
        )
    }
    required_covered = len(required_fields) - len(unresolved_required)
    return ValidationResults(
        required_targets=len(required_fields),
        required_targets_covered=required_covered,
        required_coverage=required_covered / len(required_fields) if required_fields else 1.0,
        compatible_mapping_count=sum(
            mapping.status in {"DIRECT_MAP", "TRANSFORM", "DEFAULT"} for mapping in mappings
        ),
        review_count=sum(mapping.status == "REVIEW" for mapping in mappings)
        + len(failed_conversions)
        + relationship_conflicts,
        relationship_count=len(request.destination_schema.relationships),
        relationship_conflicts=relationship_conflicts,
        issues=issues,
    )

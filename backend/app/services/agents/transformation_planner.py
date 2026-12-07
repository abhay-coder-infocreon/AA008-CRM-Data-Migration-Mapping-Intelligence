from datetime import date, datetime

from app.models.schemas import (
    MappingRecommendation,
    MigrationRequest,
    TransformationStep,
)


def _preview_operation(operation: str, values: list[object]) -> tuple[list[object], str | None]:
    converters = {
        "CAST_TO_INTEGER": lambda value: int(value),
        "CAST_TO_NUMBER": lambda value: float(value),
        "CAST_TO_STRING": lambda value: str(value),
        "PARSE_DATE": lambda value: date.fromisoformat(str(value)).isoformat(),
        "PARSE_DATETIME": lambda value: datetime.fromisoformat(
            str(value).replace("Z", "+00:00")
        ).isoformat(),
        "DATE_TO_DATETIME": lambda value: datetime.combine(
            date.fromisoformat(str(value)), datetime.min.time()
        ).isoformat(),
        "TRIM_WHITESPACE": lambda value: value.strip() if isinstance(value, str) else value,
        "PARSE_BOOLEAN": lambda value: _parse_boolean(value),
    }
    outputs = []
    for value in values:
        try:
            outputs.append(converters[operation](value))
        except (ValueError, TypeError, OverflowError) as error:
            return [], (
                f"Preview unavailable: sample value {value!r} could not be processed by "
                f"{operation} ({error}). Confirm the source value format."
            )
    return outputs, None


def _parse_boolean(value: object) -> bool:
    normalized = str(value).strip().casefold()
    if normalized in {"true", "1", "yes", "y"}:
        return True
    if normalized in {"false", "0", "no", "n"}:
        return False
    raise ValueError(f"{value!r} is not a recognized boolean value")


def plan_transformations(
    request: MigrationRequest, mappings: list[MappingRecommendation]
) -> list[TransformationStep]:
    sample_values: dict[str, list[object]] = {}
    source_tables = {table.name: table for table in request.source_schema.tables}
    for table_name, rows in request.sample_rows.items():
        for row in rows:
            for column, value in row.items():
                key = f"{table_name}.{column}"
                if value is not None:
                    sample_values.setdefault(key, [])
                    if value not in sample_values[key] and len(sample_values[key]) < 3:
                        sample_values[key].append(value)

    steps = []
    for mapping in mappings:
        if mapping.status == "TRANSFORM" and mapping.transformation:
            samples = sample_values.get(mapping.source_field or "", [])
            outputs, preview_error = _preview_operation(mapping.transformation, samples)
            steps.append(
                TransformationStep(
                    source_field=mapping.source_field,
                    target_field=mapping.target_field,
                    operation=mapping.transformation,
                    reason="Declared source and destination types differ but have a deterministic conversion.",
                    sample_evidence=samples,
                    sample_outputs=outputs,
                    preview_available=bool(samples) and preview_error is None,
                    preview_note=preview_error or (
                        None if samples else "No sample values were supplied for this field."
                    ),
                    preview_error=preview_error,
                )
            )
        elif mapping.status == "DEFAULT":
            steps.append(
                TransformationStep(
                    source_field=None,
                    target_field=mapping.target_field,
                    operation="APPLY_DEFAULT",
                    reason="Use the destination field's configured default.",
                    sample_outputs=[mapping.default_value],
                    preview_available=True,
                    preview_note="Preview shows the configured default; no source record was changed.",
                )
            )
        elif mapping.source_field and mapping.status == "DIRECT_MAP":
            source_table, source_column = mapping.source_field.split(".", 1)
            source = source_tables.get(source_table)
            if source and any(
                column.name == source_column and column.type.casefold() in {"string", "text", "varchar"}
                for column in source.columns
            ):
                values = sample_values.get(mapping.source_field, [])
                if any(isinstance(value, str) and value != value.strip() for value in values):
                    outputs, preview_error = _preview_operation("TRIM_WHITESPACE", values)
                    steps.append(
                        TransformationStep(
                            source_field=mapping.source_field,
                            target_field=mapping.target_field,
                            operation="TRIM_WHITESPACE",
                            reason="Sample values contain leading or trailing whitespace.",
                            sample_evidence=values,
                            sample_outputs=outputs,
                            preview_available=bool(values) and preview_error is None,
                            preview_note=preview_error,
                            preview_error=preview_error,
                        )
                    )
    return steps

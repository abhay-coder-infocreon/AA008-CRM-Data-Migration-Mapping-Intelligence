import re

from app.models.schemas import (
    ColumnSchema,
    MappingRecommendation,
    MigrationRequest,
)

TYPE_GROUPS = {
    "integer": {"int", "integer", "smallint", "bigint"},
    "number": {"number", "numeric", "decimal", "float", "double"},
    "string": {"string", "text", "varchar", "char"},
    "date": {"date"},
    "datetime": {"datetime", "timestamp"},
    "boolean": {"bool", "boolean"},
}


def _normalize(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", value.casefold())


def _type_group(value: str) -> str:
    normalized = value.casefold().strip()
    return next(
        (name for name, members in TYPE_GROUPS.items() if normalized in members),
        normalized,
    )


def _type_conversion(source_type: str, target_type: str) -> str | None:
    source_group = _type_group(source_type)
    target_group = _type_group(target_type)
    if source_group == target_group:
        return None
    conversion = {
        ("string", "integer"): "CAST_TO_INTEGER",
        ("string", "number"): "CAST_TO_NUMBER",
        ("string", "date"): "PARSE_DATE",
        ("string", "datetime"): "PARSE_DATETIME",
        ("string", "boolean"): "PARSE_BOOLEAN",
        ("integer", "string"): "CAST_TO_STRING",
        ("number", "string"): "CAST_TO_STRING",
        ("date", "datetime"): "DATE_TO_DATETIME",
    }
    return conversion.get((source_group, target_group))


def _flatten_source(request: MigrationRequest) -> list[tuple[str, ColumnSchema]]:
    return [
        (table.name, column)
        for table in request.source_schema.tables
        for column in table.columns
    ]


def map_fields(request: MigrationRequest) -> list[MappingRecommendation]:
    sources = _flatten_source(request)
    aliases = {
        _normalize(target): {_normalize(value) for value in values}
        for target, values in request.aliases.items()
    }
    mappings: list[MappingRecommendation] = []

    for target_table in request.destination_schema.tables:
        for target in target_table.columns:
            target_key = f"{target_table.name}.{target.name}"
            normalized_target = _normalize(target_key)
            alias_names = set(aliases.get(normalized_target, set()))
            alias_names.update(aliases.get(_normalize(target.name), set()))
            exact = []
            alias_matches = []
            for source_table, source in sources:
                source_key = f"{source_table}.{source.name}"
                normalized_source = _normalize(source_key)
                if normalized_source == normalized_target:
                    exact.append((source_table, source))
                elif normalized_source in alias_names or _normalize(source.name) in alias_names:
                    alias_matches.append((source_table, source))

            matches = exact or alias_matches
            if len(matches) > 1:
                mappings.append(
                    MappingRecommendation(
                        source_field=None,
                        target_field=target_key,
                        status="REVIEW",
                        confidence=0.35,
                        evidence=[
                            f"Ambiguous source candidates: {', '.join(f'{table}.{column.name}' for table, column in matches)}"
                        ],
                    )
                )
                continue
            if matches:
                source_table, source = matches[0]
                source_key = f"{source_table}.{source.name}"
                conversion = _type_conversion(source.type, target.type)
                evidence = [
                    "Exact normalized field name matched."
                    if exact
                    else "Known mapping alias matched."
                ]
                if conversion:
                    evidence.append(f"Declared types require {conversion}.")
                    mappings.append(
                        MappingRecommendation(
                            source_field=source_key,
                            target_field=target_key,
                            status="TRANSFORM",
                            confidence=0.92 if exact else 0.82,
                            evidence=evidence,
                            transformation=conversion,
                        )
                    )
                elif _type_group(source.type) == _type_group(target.type):
                    mappings.append(
                        MappingRecommendation(
                            source_field=source_key,
                            target_field=target_key,
                            status="DIRECT_MAP",
                            confidence=1.0 if exact else 0.9,
                            evidence=evidence + ["Declared types are compatible."],
                        )
                    )
                else:
                    mappings.append(
                        MappingRecommendation(
                            source_field=source_key,
                            target_field=target_key,
                            status="REVIEW",
                            confidence=0.4,
                            evidence=evidence
                            + [f"No safe conversion from {source.type} to {target.type}."],
                        )
                    )
                continue

            if target.default is not None:
                mappings.append(
                    MappingRecommendation(
                        source_field=None,
                        target_field=target_key,
                        status="DEFAULT",
                        confidence=0.8,
                        evidence=["No source field matched; destination default is configured."],
                        default_value=target.default,
                    )
                )
            elif target.required or not target.nullable:
                mappings.append(
                    MappingRecommendation(
                        source_field=None,
                        target_field=target_key,
                        status="REVIEW",
                        confidence=0.2,
                        evidence=["Required destination field has no source mapping or default."],
                    )
                )
            else:
                mappings.append(
                    MappingRecommendation(
                        source_field=None,
                        target_field=target_key,
                        status="UNMAPPED",
                        confidence=0.2,
                        evidence=["No source field or destination default matched this optional field."],
                    )
                )
    return mappings

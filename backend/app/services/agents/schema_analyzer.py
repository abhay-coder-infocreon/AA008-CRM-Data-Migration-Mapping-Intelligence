from typing import Any

from app.models.schemas import (
    FieldProfile,
    MigrationRequest,
    RelationshipProfile,
    SchemaProfile,
)


def _field_key(table: str, column: str) -> str:
    return f"{table}.{column}"


def analyze_schemas(request: MigrationRequest) -> SchemaProfile:
    profiles: list[FieldProfile] = []
    schemas = (
        ("source", request.source_schema),
        ("destination", request.destination_schema),
    )
    for schema_side, schema in schemas:
        for table in schema.tables:
            for column in table.columns:
                rows = request.sample_rows.get(table.name, []) if schema_side == "source" else []
                values: list[Any] = [
                    row.get(column.name) for row in rows if column.name in row
                ]
                non_null_values = [value for value in values if value is not None]
                profiles.append(
                    FieldProfile(
                        schema_side=schema_side,
                        field=_field_key(table.name, column.name),
                        declared_type=column.type,
                        nullable=column.nullable,
                        required=column.required,
                        primary_key=column.primary_key,
                        foreign_key=column.foreign_key,
                        sample_count=len(values),
                        null_count=sum(value is None for value in values),
                        distinct_count=len({repr(value) for value in non_null_values}),
                        sample_values=non_null_values[:3],
                    )
                )
    relationships = [
        RelationshipProfile(schema_side=schema_side, **relationship.model_dump())
        for schema_side, schema in schemas
        for relationship in schema.relationships
    ]

    return SchemaProfile(
        source_table_count=len(request.source_schema.tables),
        destination_table_count=len(request.destination_schema.tables),
        source_field_count=sum(
            len(table.columns) for table in request.source_schema.tables
        ),
        destination_field_count=sum(
            len(table.columns) for table in request.destination_schema.tables
        ),
        source_relationship_count=len(request.source_schema.relationships),
        destination_relationship_count=len(request.destination_schema.relationships),
        fields=profiles,
        relationships=relationships,
    )

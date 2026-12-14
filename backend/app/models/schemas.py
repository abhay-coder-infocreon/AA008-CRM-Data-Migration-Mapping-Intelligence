from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class Relationship(BaseModel):
    name: str
    source_table: str
    source_field: str
    target_table: str
    target_field: str


class ColumnSchema(BaseModel):
    name: str
    type: str = "string"
    nullable: bool = True
    required: bool = False
    default: Any = None
    primary_key: bool = False
    foreign_key: str | None = None


class TableSchema(BaseModel):
    name: str
    columns: list[ColumnSchema] = Field(min_length=1)

    @field_validator("columns")
    @classmethod
    def unique_column_names(cls, columns: list[ColumnSchema]) -> list[ColumnSchema]:
        names = [column.name.casefold() for column in columns]
        if len(names) != len(set(names)):
            raise ValueError("Column names must be unique within a table")
        return columns


class SchemaDefinition(BaseModel):
    name: str
    tables: list[TableSchema] = Field(min_length=1)
    relationships: list[Relationship] = Field(default_factory=list)

    @field_validator("tables")
    @classmethod
    def unique_table_names(cls, tables: list[TableSchema]) -> list[TableSchema]:
        names = [table.name.casefold() for table in tables]
        if len(names) != len(set(names)):
            raise ValueError("Table names must be unique within a schema")
        return tables

    @model_validator(mode="after")
    def valid_relationship_endpoints(self) -> SchemaDefinition:
        tables = {table.name.casefold(): table for table in self.tables}
        for relationship in self.relationships:
            for table_name, field_name in (
                (relationship.source_table, relationship.source_field),
                (relationship.target_table, relationship.target_field),
            ):
                table = tables.get(table_name.casefold())
                if table is None or not any(
                    column.name.casefold() == field_name.casefold()
                    for column in table.columns
                ):
                    raise ValueError(
                        f"Relationship '{relationship.name}' references unknown field "
                        f"'{table_name}.{field_name}' in schema '{self.name}'"
                    )
        return self


class MigrationRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    source_schema: SchemaDefinition
    destination_schema: SchemaDefinition
    sample_rows: dict[str, list[dict[str, Any]]] = Field(default_factory=dict)
    aliases: dict[str, list[str]] = Field(default_factory=dict)


MappingStatus = Literal["DIRECT_MAP", "TRANSFORM", "DEFAULT", "UNMAPPED", "REVIEW"]


class FieldProfile(BaseModel):
    schema_side: Literal["source", "destination"]
    field: str
    declared_type: str
    nullable: bool
    required: bool
    primary_key: bool
    foreign_key: str | None
    sample_count: int
    null_count: int
    distinct_count: int
    sample_values: list[Any] = Field(default_factory=list)


class RelationshipProfile(BaseModel):
    schema_side: Literal["source", "destination"]
    name: str
    source_table: str
    source_field: str
    target_table: str
    target_field: str


class SchemaProfile(BaseModel):
    source_table_count: int
    destination_table_count: int
    source_field_count: int
    destination_field_count: int
    source_relationship_count: int
    destination_relationship_count: int
    fields: list[FieldProfile]
    relationships: list[RelationshipProfile]


class MappingRecommendation(BaseModel):
    source_field: str | None
    target_field: str
    status: MappingStatus
    confidence: float = Field(ge=0, le=1)
    evidence: list[str]
    transformation: str | None = None
    default_value: Any = None


class TransformationStep(BaseModel):
    source_field: str | None
    target_field: str
    operation: str
    reason: str
    sample_evidence: list[Any] = Field(default_factory=list)
    sample_outputs: list[Any] = Field(default_factory=list)
    preview_available: bool = False
    preview_note: str | None = None
    preview_error: str | None = None


class ValidationIssue(BaseModel):
    code: str
    severity: Literal["info", "warning", "error"]
    message: str
    target_fields: list[str] = Field(default_factory=list)


class ValidationResults(BaseModel):
    required_targets: int
    required_targets_covered: int
    required_coverage: float
    compatible_mapping_count: int
    review_count: int
    relationship_count: int
    relationship_conflicts: int
    issues: list[ValidationIssue]


class AgentOutput(BaseModel):
    agent: str
    summary: str
    evidence_count: int
    details: list[str] = Field(default_factory=list)
    responsibility: str = ""
    input_summary: list[str] = Field(default_factory=list)
    context_updates: list[str] = Field(default_factory=list)
    output_artifact: str | None = None


class RoutingDecision(BaseModel):
    route_name: Literal["READY_CONTINUE", "HUMAN_REVIEW", "REQUIRED_FIELD_RESOLUTION"]
    condition_name: Literal[
        "READY",
        "REVIEW_REQUIRED",
        "BLOCKED",
    ]
    state_fields: list[str]
    deterministic_test: str
    destination_node: str
    outcome: str
    evidence: list[str]


class ControlledLLMExplanation(BaseModel):
    summary: str
    reasons: list[str]
    confidence_note: str


class ControlledLLMTrace(BaseModel):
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


class AuditRecord(BaseModel):
    audit_reference: str
    workflow_id: str
    executed_at: str
    agent_sequence: list[str]
    agent_outputs: list[AgentOutput]
    triggered_rules: list[str]
    final_status: str
    final_recommendation: dict[str, Any]
    source_schema_name: str
    destination_schema_name: str
    mapping_count: int
    mappings: list[MappingRecommendation]
    transformation_plan: list[TransformationStep]
    schema_profile: SchemaProfile
    validation: ValidationResults
    explanation: str
    errors: list[str] = Field(default_factory=list)
    graph_trace: list[str]
    route: RoutingDecision
    llm_trace: ControlledLLMTrace
    llm_explanation: ControlledLLMExplanation


class WorkflowContext(BaseModel):
    workflow_id: str
    source_schema: SchemaDefinition
    destination_schema: SchemaDefinition
    schema_profile: SchemaProfile | None = None
    mapping_candidates: list[MappingRecommendation] = Field(default_factory=list)
    transformation_plan: list[TransformationStep] = Field(default_factory=list)
    validation_results: ValidationResults | None = None
    agent_outputs: list[AgentOutput] = Field(default_factory=list)
    final_recommendation: dict[str, Any] | None = None
    explanation: str | None = None
    audit_reference: str | None = None
    errors: list[str] = Field(default_factory=list)


class MigrationResult(BaseModel):
    workflow_id: str
    status: Literal["READY", "REVIEW_REQUIRED", "BLOCKED"]
    score: float
    summary: str
    mappings: list[MappingRecommendation]
    transformation_plan: list[TransformationStep]
    validation: ValidationResults
    schema_profile: SchemaProfile
    agent_outputs: list[AgentOutput]
    agent_sequence: list[str]
    triggered_rules: list[str]
    explanation: str
    audit_reference: str
    errors: list[str] = Field(default_factory=list)
    graph_trace: list[str]
    route: RoutingDecision
    llm_trace: ControlledLLMTrace
    llm_explanation: ControlledLLMExplanation


class DemoScenario(BaseModel):
    id: str
    name: str
    description: str
    request: MigrationRequest

export const API_BASE =
  import.meta.env.VITE_API_BASE_URL ||
  `${window.location.protocol}//${window.location.hostname}:8000`;

type MigrationTable = { name: string; columns: unknown[] };

export type MigrationRequest = {
  source_schema: { name: string; tables: MigrationTable[]; relationships?: unknown[] };
  destination_schema: { name: string; tables: MigrationTable[]; relationships?: unknown[] };
  sample_rows?: Record<string, Record<string, unknown>[]>;
  aliases?: Record<string, string[]>;
};

export type Mapping = {
  source_field: string | null;
  target_field: string;
  status: 'DIRECT_MAP' | 'TRANSFORM' | 'DEFAULT' | 'UNMAPPED' | 'REVIEW';
  confidence: number;
  evidence: string[];
  transformation: string | null;
  default_value: unknown;
};

export type AgentOutput = {
  agent: string;
  summary: string;
  evidence_count: number;
  details: string[];
  responsibility: string;
  input_summary: string[];
  context_updates: string[];
  output_artifact: string | null;
};

export type TransformationStep = {
  source_field: string | null;
  target_field: string;
  operation: string;
  reason: string;
  sample_evidence: unknown[];
  sample_outputs: unknown[];
  preview_available: boolean;
  preview_note: string | null;
  preview_error: string | null;
};

export type ValidationIssue = {
  code: string;
  severity: string;
  message: string;
  target_fields: string[];
};

export type ValidationResults = {
  required_targets: number;
  required_targets_covered: number;
  required_coverage: number;
  compatible_mapping_count: number;
  review_count: number;
  relationship_count: number;
  relationship_conflicts: number;
  issues: ValidationIssue[];
};

export type SchemaProfile = {
  source_table_count: number;
  destination_table_count: number;
  source_field_count: number;
  destination_field_count: number;
  source_relationship_count: number;
  destination_relationship_count: number;
  fields: {
    field: string;
    schema_side: 'source' | 'destination';
    declared_type: string;
    nullable: boolean;
    required: boolean;
    primary_key: boolean;
    foreign_key: string | null;
    sample_count: number;
    null_count: number;
    distinct_count: number;
    sample_values: unknown[];
  }[];
  relationships: {
    schema_side: 'source' | 'destination';
    name: string;
    source_table: string;
    source_field: string;
    target_table: string;
    target_field: string;
  }[];
};

export type AuditEntry = {
  audit_reference: string;
  workflow_id: string;
  executed_at: string;
  agent_sequence: string[];
  agent_outputs: AgentOutput[];
  triggered_rules: string[];
  final_status: string;
  final_recommendation: { status: string; score: number; summary: string };
  source_schema_name: string;
  destination_schema_name: string;
  mapping_count: number;
  mappings: Mapping[];
  transformation_plan: TransformationStep[];
  schema_profile: SchemaProfile;
  validation: ValidationResults;
  explanation: string;
  errors: string[];
  graph_trace: string[];
  route: RoutingDecision;
  llm_trace: ControlledLLMTrace;
  llm_explanation: ControlledLLMExplanation;
};

export type RoutingDecision = {
  route_name: 'READY_CONTINUE' | 'HUMAN_REVIEW' | 'REQUIRED_FIELD_RESOLUTION';
  condition_name: 'READY' | 'REVIEW_REQUIRED' | 'BLOCKED';
  state_fields: string[];
  deterministic_test: string;
  destination_node: string;
  outcome: string;
  evidence: string[];
};

export type ControlledLLMExplanation = {
  summary: string;
  reasons: string[];
  confidence_note: string;
};

export type ControlledLLMTrace = {
  llm_used: boolean;
  provider: string;
  model: string;
  status: 'success' | 'not_configured' | 'timeout' | 'provider_error' | 'invalid_output';
  fallback_used: boolean;
  validation_status: 'passed' | 'failed' | 'not_attempted';
};

export type MigrationResult = {
  workflow_id: string;
  status: 'READY' | 'REVIEW_REQUIRED' | 'BLOCKED';
  score: number;
  summary: string;
  mappings: Mapping[];
  transformation_plan: TransformationStep[];
  validation: ValidationResults;
  schema_profile: SchemaProfile;
  agent_outputs: AgentOutput[];
  agent_sequence: string[];
  triggered_rules: string[];
  explanation: string;
  audit_reference: string;
  errors: string[];
  graph_trace: string[];
  route: RoutingDecision;
  llm_trace: ControlledLLMTrace;
  llm_explanation: ControlledLLMExplanation;
};

export type DemoScenario = {
  id: string;
  name: string;
  description: string;
  request: MigrationRequest;
};

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, init);
  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const body = await response.json();
      detail = typeof body.detail === 'string' ? body.detail : JSON.stringify(body.detail ?? body);
    } catch {
      // Preserve the HTTP status message when the server does not return JSON.
    }
    throw new Error(detail);
  }
  return response.json() as Promise<T>;
}

export const analyzeMigration = (request: MigrationRequest) =>
  requestJson<MigrationResult>('/api/migrations/analyze', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(request),
  });

export const getAudit = () => requestJson<AuditEntry[]>('/api/audit');

export const getScenarios = () => requestJson<DemoScenario[]>('/api/scenarios');

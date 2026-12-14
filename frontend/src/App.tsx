import { ChangeEvent, useEffect, useState } from 'react';
import {
  analyzeMigration,
  AgentOutput,
  AuditEntry,
  getAudit,
  Mapping,
  MigrationRequest,
  MigrationResult,
  SchemaProfile,
  TransformationStep,
} from './api';

const statusClass = (status: string) => status.toLowerCase().replace(/_/g, '-');

function App() {
  const [request, setRequest] = useState<MigrationRequest | null>(null);
  const [resultRequest, setResultRequest] = useState<MigrationRequest | null>(null);
  const [requestText, setRequestText] = useState('');
  const [inputValid, setInputValid] = useState(true);
  const [result, setResult] = useState<MigrationResult | null>(null);
  const [audit, setAudit] = useState<Awaited<ReturnType<typeof getAudit>>>([]);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    getAudit()
      .then(setAudit)
      .catch((cause: Error) => setError(`Could not load audit history: ${cause.message}`));
  }, []);

  const uploadJson = async (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;
    try {
      const parsed = JSON.parse(await file.text()) as MigrationRequest;
      if (!parsed.source_schema?.tables?.length || !parsed.destination_schema?.tables?.length) {
        throw new Error('JSON must include source_schema and destination_schema tables.');
      }
      setRequest(parsed);
      setResultRequest(null);
      setRequestText(JSON.stringify(parsed, null, 2));
      setInputValid(true);
      setResult(null);
      setError('');
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Unable to read the selected JSON file.');
    } finally {
      event.target.value = '';
    }
  };

  const runAnalysis = async () => {
    if (!request || !inputValid) return;
    const submittedRequest = request;
    setLoading(true);
    setError('');
    try {
      const analysis = await analyzeMigration(submittedRequest);
      setResult(analysis);
      setResultRequest(submittedRequest);
      setAudit(await getAudit());
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Analysis failed.');
    } finally {
      setLoading(false);
    }
  };

  const updateJson = (value: string) => {
    setRequestText(value);
    try {
      setRequest(JSON.parse(value) as MigrationRequest);
      setInputValid(true);
      setError('');
    } catch {
      setInputValid(false);
      setError('Input JSON is not valid yet. Correct it before running the analysis.');
    }
  };

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <a className="brand" href="#" aria-label="Migration Intelligence home">
          <span className="brand-mark">M</span>
          <span>migrate<span className="brand-light">wise</span></span>
        </a>
        <div className="side-label">WORKSPACE</div>
        <a className="nav-item active" href="#overview"><span>◫</span> Migration overview</a>
        <a className="nav-item" href="#mapping"><span>⇄</span> Field mappings</a>
        <a className="nav-item" href="#audit"><span>◷</span> Audit history</a>
        <div className="sidebar-bottom">
          <span className="online-dot" /> Deterministic engine
          <small>CRM MIGRATION MVP · PHASE 1</small>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <div className="breadcrumb">Workspace <span>/</span> Schema migration</div>
          <div className="top-status"><span className="online-dot" /> API connected</div>
        </header>

        <div className="content-wrap">
          <section className="page-heading" id="overview">
            <div>
              <div className="eyebrow">DATA OPERATIONS <span>·</span> MAPPING WORKSPACE</div>
              <h1>Migration intelligence</h1>
              <p>Map source CRM fields to your target schema with deterministic recommendations and traceable evidence.</p>
            </div>
            <div className="heading-tag"><span className="online-dot" /> Rules-first analysis</div>
          </section>

          <section className="workbench card">
            <div className="section-title">
              <div>
                <h2>Configure a mapping run</h2>
                <p>Upload your source and destination schema JSON to begin the analysis.</p>
              </div>
              <div className="run-controls">
                <label className="upload-button">
                  <input type="file" accept=".json,application/json" onChange={uploadJson} />
                  <span>↑</span> Upload JSON
                </label>
                <button className="primary-button" disabled={!request || !inputValid || loading} onClick={runAnalysis}>
                  {loading ? <><span className="spinner" /> Analyzing…</> : <>Run analysis <span>→</span></>}
                </button>
              </div>
            </div>
            <details className="input-editor">
              <summary>Review or edit schema input <span>JSON · source, target, samples, aliases</span></summary>
              <textarea
                aria-label="Migration request JSON"
                value={requestText}
                onChange={(event) => updateJson(event.target.value)}
                spellCheck={false}
              />
            </details>
          </section>

          {error && <div className="error-banner" role="alert"><strong>Could not complete the request.</strong> {error}</div>}

          {result ? (
            <>
              <section className="summary-grid" aria-label="Analysis summary">
                <div className={`summary-card status-card ${statusClass(result.status)}`}>
                  <div className="metric-label">RECOMMENDATION</div>
                  <div className="status-value"><span className="status-dot" />{result.status.replace(/_/g, ' ')}</div>
                  <div className="metric-foot">{result.summary}</div>
                </div>
                <MetricCard label="MAPPING CONFIDENCE" value={`${Math.round(result.score * 100)}%`} foot="Average deterministic confidence" />
                <MetricCard label="REQUIRED COVERAGE" value={`${Math.round(result.validation.required_coverage * 100)}%`} foot={`${result.validation.required_targets_covered} of ${result.validation.required_targets} required fields`} />
                <MetricCard label="REVIEW ITEMS" value={String(result.validation.review_count)} foot={`${result.validation.relationship_conflicts} relationship conflicts`} />
              </section>

              {resultRequest && <WorkflowOverview request={resultRequest} result={result} />}

              <section className="card schema-card">
                <SectionHeading eyebrow="SCHEMA ANALYZER OUTPUT" title="Schema profile" count={result.schema_profile.fields.length} />
                <div className="schema-summary">
                  <span><strong>{result.schema_profile.source_table_count}</strong> source tables</span>
                  <span><strong>{result.schema_profile.source_field_count}</strong> source fields</span>
                  <span><strong>{result.schema_profile.destination_table_count}</strong> target tables</span>
                  <span><strong>{result.schema_profile.destination_field_count}</strong> target fields</span>
                  <span><strong>{result.schema_profile.source_relationship_count}</strong> source relationships</span>
                  <span><strong>{result.schema_profile.destination_relationship_count}</strong> target relationships</span>
                </div>
                <div className="table-scroll profile-scroll"><table>
                  <thead><tr><th>SCHEMA</th><th>FIELD</th><th>TYPE</th><th>CONSTRAINTS</th><th>SAMPLE PROFILE</th></tr></thead>
                  <tbody>{result.schema_profile.fields.map((field) => <tr key={`${field.schema_side}-${field.field}`}>
                    <td><span className={`schema-tag ${field.schema_side}`}>{field.schema_side}</span></td>
                    <td><strong>{field.field}</strong></td>
                    <td>{field.declared_type}</td>
                    <td>{[field.primary_key ? 'primary key' : '', field.foreign_key ? `FK → ${field.foreign_key}` : '', field.required ? 'required' : '', !field.nullable ? 'not nullable' : ''].filter(Boolean).join(' · ') || '—'}</td>
                    <td>{field.schema_side === 'source' ? `${field.sample_count} rows · ${field.null_count} null · ${field.distinct_count} distinct` : 'Not sampled'}</td>
                  </tr>)}</tbody>
                </table></div>
                {result.schema_profile.relationships.length > 0 && <div className="relationship-list">
                  <span className="profile-label">RELATIONSHIPS</span>
                  {result.schema_profile.relationships.map((relationship) => <span className={`relationship-chip ${relationship.schema_side}`} key={`${relationship.schema_side}-${relationship.name}`}>
                    <strong>{relationship.schema_side}</strong> {relationship.source_table}.{relationship.source_field} → {relationship.target_table}.{relationship.target_field}
                  </span>)}
                </div>}
              </section>

              <section className="card mapping-card" id="mapping">
                <div className="section-title mapping-heading">
                  <div>
                    <div className="eyebrow">RECOMMENDATION OUTPUT</div>
                    <h2>Field mapping plan <span className="count-pill">{result.mappings.length}</span></h2>
                    <p>Every match includes its deterministic evidence and proposed action.</p>
                  </div>
                  <span className="audit-chip">Audit · {result.audit_reference}</span>
                </div>
                <div className="table-scroll">
                  <table>
                    <thead><tr><th>SOURCE FIELD</th><th aria-label="mapping direction" /><th>TARGET FIELD</th><th>RECOMMENDATION</th><th>CONFIDENCE</th><th>EVIDENCE</th></tr></thead>
                    <tbody>
                      {result.mappings.map((mapping) => <MappingRow key={mapping.target_field} mapping={mapping} />)}
                    </tbody>
                  </table>
                </div>
              </section>

              <section className="card detail-card">
                <SectionHeading eyebrow="EXPLANATION & SAMPLE DATA" title="Field-by-field explanation" count={result.mappings.length} />
                <p className="section-help">Open a field to see why it matched, which rule applied, the source and destination types, and a sample-only input/output preview. No CRM data is changed.</p>
                <div className="mapping-explanation-list">{result.mappings.map((mapping) => <MappingExplanation
                  key={mapping.target_field}
                  mapping={mapping}
                  schemaProfile={result.schema_profile}
                  transformationPlan={result.transformation_plan}
                />)}</div>
              </section>

              <div className="lower-grid">
                <section className="card">
                  <SectionHeading eyebrow="RULES 3 · 4" title="Transformation plan & data preview" count={result.transformation_plan.length} />
                  {result.transformation_plan.length ? <div className="transform-list">
                    {result.transformation_plan.map((step) => <div className="transform-item" key={`${step.target_field}-${step.operation}`}>
                      <span className="transform-icon">ƒx</span>
                      <div className="transform-content">
                        <strong>{step.operation.replace(/_/g, ' ')}</strong>
                        <p>{step.source_field ?? 'Destination default'} <span>→</span> {step.target_field}</p>
                        <small>{step.reason}</small>
                        <div className="preview-row">
                          <span><b>Sample input</b><code>{formatValues(step.sample_evidence)}</code></span>
                          <span><b>Expected output</b><code>{step.preview_available ? formatValues(step.sample_outputs) : (step.preview_note ?? 'Preview unavailable.')}</code></span>
                        </div>
                        <small className="preview-disclaimer">Preview only; this operation has not been run on CRM records.</small>
                      </div>
                    </div>)}
                  </div> : <EmptyState>No transformations required for this schema.</EmptyState>}
                </section>
                <section className="card">
                  <SectionHeading eyebrow="RULES 5 · 6" title="Validation & constraint summary" count={result.validation.issues.length} />
                  <div className="validation-overview"><div><strong>{result.validation.required_targets_covered}/{result.validation.required_targets}</strong><span>required targets covered</span></div><div><strong>{result.validation.relationship_count - result.validation.relationship_conflicts}/{result.validation.relationship_count}</strong><span>relationships verified</span></div></div>
                  {result.validation.issues.length ? <div className="issue-list">{result.validation.issues.map((issue, index) => <div className={`issue ${statusClass(issue.severity)}`} key={`${issue.code}-${index}`}><span className="issue-icon">!</span><div><strong>{issue.code.replace(/_/g, ' ')} <span className="issue-severity">{issue.severity}</span></strong><p>{issue.message}</p></div></div>)}</div> : <EmptyState>Required coverage and relationship checks passed.</EmptyState>}
                </section>
              </div>

              <section className="card explanation-card">
                <div className="explanation-icon">✳</div>
                <div><div className="eyebrow">EXPLANATION &amp; RULE CITATIONS</div><h2>Why this recommendation?</h2><p>{result.explanation}</p><div className="rule-list">{result.triggered_rules.map((rule) => <span key={rule}>{describeRule(rule)}</span>)}</div><p className="audit-workflow-id">Controlled LLM: {result.llm_trace.llm_used ? 'used' : 'not used'} · {result.llm_trace.status} · provider {result.llm_trace.provider} · model {result.llm_trace.model} · validation {result.llm_trace.validation_status} · fallback {result.llm_trace.fallback_used ? 'yes' : 'no'}</p></div>
              </section>

              <section className="card agents-card">
                <SectionHeading eyebrow="RUN-SCOPED WORKFLOW" title="Agent execution trace" count={result.agent_sequence.length} />
                <p className="section-help">Agents are shown in the sequence recorded by the orchestrator. Expand a step to inspect its inputs, structured output, and context updates.</p>
                <div className="agent-grid">{result.agent_sequence.map((agentName, index) => {
                  const agent = result.agent_outputs.find((output) => output.agent === agentName);
                  return agent ? <AgentTraceCard
                    key={agent.agent}
                    agent={agent}
                    index={index}
                    workflow={result}
                  /> : null;
                })}</div>
              </section>
            </>
          ) : <section className="empty-workspace"><span className="empty-mark">⇄</span><h2>Your mapping results will appear here</h2><p>Upload a schema JSON file, then run the deterministic analysis.</p></section>}

          <section className="card audit-card" id="audit">
            <SectionHeading eyebrow="IN-MEMORY · LATEST 100 RUNS" title="Audit trail" count={audit.length} />
            <p className="section-help">Expand any run to inspect its decision, validation findings, field-by-field evidence, agent outputs, and rules. Records clear when the backend restarts.</p>
            {audit.length ? <div className="audit-list">{audit.map((entry) => <AuditRun key={entry.audit_reference} entry={entry} />)}</div> : <EmptyState>Run an analysis to create the first audit record.</EmptyState>}
          </section>
          <footer>CRM Migration Mapping Intelligence <span>·</span> Deterministic MVP · No production migration writes</footer>
        </div>
      </main>
    </div>
  );
}

function AuditRun({ entry }: { entry: AuditEntry }) {
  const validation = entry.validation;

  return (
    <details className="audit-run">
      <summary className="audit-run-summary">
        <span className="audit-run-identity">
          <strong className="audit-ref">{entry.audit_reference}</strong>
          <small>{new Date(entry.executed_at).toLocaleString()} · {entry.source_schema_name} → {entry.destination_schema_name}</small>
        </span>
        <span className={`status-badge ${statusClass(entry.final_status)}`}>{entry.final_status.replace(/_/g, ' ')}</span>
        <span className="audit-run-count">{entry.mapping_count} fields · {validation.review_count} review item{validation.review_count === 1 ? '' : 's'}</span>
        <span className="audit-expand">View details <span>⌄</span></span>
      </summary>
      <div className="audit-run-body">
        <div className="audit-decision">
          <div className="eyebrow">WHY THIS DECISION</div>
          <strong>{entry.final_recommendation.summary}</strong>
          <p>{entry.explanation}</p>
          <div className="audit-metrics">
            <span><strong>{Math.round(validation.required_coverage * 100)}%</strong> required coverage</span>
            <span><strong>{validation.required_targets_covered}/{validation.required_targets}</strong> required fields</span>
            <span><strong>{validation.relationship_conflicts}</strong> relationship conflicts</span>
            <span><strong>{Math.round(entry.final_recommendation.score * 100)}%</strong> confidence</span>
          </div>
        </div>

        <div className="audit-detail-grid">
          <section className="audit-detail-section">
            <h3>Validation &amp; constraint summary ({validation.issues.length})</h3>
            <div className="validation-overview"><div><strong>{validation.required_targets_covered}/{validation.required_targets}</strong><span>required targets covered</span></div><div><strong>{validation.relationship_count - validation.relationship_conflicts}/{validation.relationship_count}</strong><span>relationships verified</span></div></div>
            {validation.issues.length ? <div className="issue-list">{validation.issues.map((issue, index) => <div className={`issue ${statusClass(issue.severity)}`} key={`${issue.code}-${index}`}>
              <span className="issue-icon">!</span>
              <div><strong>{issue.code.replace(/_/g, ' ')} <span className="issue-severity">{issue.severity}</span></strong><p>{issue.message}</p><small>Target fields: {issue.target_fields.join(', ')}</small></div>
            </div>)}</div> : <EmptyState>No validation issues were found.</EmptyState>}
            {entry.errors.length > 0 && <div className="issue-list">{entry.errors.map((error, index) => <div className="issue" key={`error-${index}`}><span className="issue-icon">!</span><p>{error}</p></div>)}</div>}
          </section>

          <section className="audit-detail-section">
            <h3>Field-by-field explanation ({entry.mappings.length})</h3>
            <div className="mapping-explanation-list">{entry.mappings.map((mapping) => <MappingExplanation
              key={mapping.target_field}
              mapping={mapping}
              schemaProfile={entry.schema_profile}
              transformationPlan={entry.transformation_plan}
            />)}</div>
          </section>
        </div>

        {entry.transformation_plan.length > 0 && <section className="audit-detail-section">
          <h3>Planned transformations ({entry.transformation_plan.length})</h3>
          <ul className="audit-plain-list">{entry.transformation_plan.map((step) => <li key={`${step.target_field}-${step.operation}`}>
            <strong>{step.operation.replace(/_/g, ' ')}</strong>: {step.source_field ?? 'Destination default'} → {step.target_field}. {step.reason}
            <div className="audit-preview"><strong>Sample input:</strong> {formatValues(step.sample_evidence)} <span>·</span> <strong>Expected output:</strong> {step.preview_available ? formatValues(step.sample_outputs) : (step.preview_note ?? 'Preview unavailable.')}</div>
          </li>)}</ul>
        </section>}

        <section className="audit-detail-section">
          <h3>Agent findings</h3>
          <div className="agent-grid">{entry.agent_sequence.map((agentName, index) => {
            const agent = entry.agent_outputs.find((output) => output.agent === agentName);
            return agent ? <AgentTraceCard
              key={`${entry.audit_reference}-${agent.agent}`}
              agent={agent}
              index={index}
              workflow={entry}
            /> : null;
          })}</div>
        </section>

        <section className="audit-detail-section">
          <h3>Rules triggered</h3>
          {entry.triggered_rules.length ? <div className="rule-list">{entry.triggered_rules.map((rule) => <span key={rule}>{describeRule(rule)}</span>)}</div> : <EmptyState>No decision rules were recorded.</EmptyState>}
          <p className="audit-workflow-id">Graph nodes: {entry.graph_trace.join(' → ')}</p>
          <p className="audit-workflow-id">Selected route: {entry.route.route_name} ({entry.route.deterministic_test}) → {entry.route.destination_node}</p>
          <p className="audit-workflow-id">Route outcome: {entry.route.outcome}</p>
          <p className="audit-workflow-id">Controlled LLM: {entry.llm_trace.llm_used ? 'used' : 'not used'} · {entry.llm_trace.status} · provider {entry.llm_trace.provider} · model {entry.llm_trace.model} · validation {entry.llm_trace.validation_status} · fallback {entry.llm_trace.fallback_used ? 'yes' : 'no'}</p>
          <p className="audit-workflow-id">Workflow ID: {entry.workflow_id}</p>
        </section>
      </div>
    </details>
  );
}

function WorkflowOverview({ request, result }: { request: MigrationRequest; result: MigrationResult }) {
  const sourceFields = request.source_schema.tables.reduce(
    (count, table) => count + table.columns.length,
    0,
  );
  const destinationFields = request.destination_schema.tables.reduce(
    (count, table) => count + table.columns.length,
    0,
  );
  const sampleRowCount = Object.values(request.sample_rows ?? {}).reduce(
    (count, rows) => count + rows.length,
    0,
  );
  const contextItems: [string, string][] = [
    ['workflow_id', result.workflow_id],
    ['source_schema', `${request.source_schema.name} · ${request.source_schema.tables.length} tables · ${sourceFields} fields`],
    ['destination_schema', `${request.destination_schema.name} · ${request.destination_schema.tables.length} tables · ${destinationFields} fields`],
    ['schema_profile', `${result.schema_profile.fields.length} fields profiled · ${result.schema_profile.relationships.length} relationships`],
    ['mapping_candidates', `${result.mappings.length} target fields`],
    ['transformation_plan', `${result.transformation_plan.length} planned steps`],
    ['validation_results', `${result.validation.issues.length} issue(s) · ${result.validation.required_targets_covered}/${result.validation.required_targets} required fields covered`],
    ['agent_outputs', result.agent_sequence.join(' → ')],
    ['graph_trace', result.graph_trace.join(' → ')],
    ['selected_route', `${result.route.route_name} · ${result.route.deterministic_test} → ${result.route.destination_node}`],
    ['final_recommendation', `${result.status} · ${Math.round(result.score * 100)}% average mapping confidence`],
    ['explanation', result.explanation],
    ['audit_reference', result.audit_reference],
    ['errors', result.errors.length ? result.errors.join(' · ') : 'None recorded'],
  ];

  return (
    <section className="card workflow-overview" aria-label="Business input and run-scoped shared workflow context">
      <div className="workflow-overview-heading">
        <div>
          <div className="eyebrow">WORKFLOW CONTEXT</div>
          <h2>Business input &amp; run-scoped shared workflow context</h2>
        </div>
        <span className="workflow-id-chip">Workflow · {result.workflow_id}</span>
      </div>
      <div className="workflow-overview-grid">
        <section className="workflow-input-panel">
          <h3>Business input used in this run</h3>
          <p>Validated request submitted to the API before agent execution.</p>
          <dl>
            <div><dt>Source</dt><dd>{request.source_schema.name} · {request.source_schema.tables.length} tables · {sourceFields} fields</dd></div>
            <div><dt>Destination</dt><dd>{request.destination_schema.name} · {request.destination_schema.tables.length} tables · {destinationFields} fields</dd></div>
            <div><dt>Sample rows</dt><dd>{sampleRowCount} supplied across {Object.keys(request.sample_rows ?? {}).length} tables</dd></div>
            <div><dt>Alias targets</dt><dd>{Object.keys(request.aliases ?? {}).length} configured</dd></div>
          </dl>
          <div className="context-builder-note">
            <strong>Context initialization · LangGraph context_builder node</strong>
            <span>Creates the workflow ID and initializes context with source and destination schemas before the five domain agents run.</span>
          </div>
          <details className="business-input-json">
            <summary>Inspect supplied business input</summary>
            <pre>{JSON.stringify(request, null, 2)}</pre>
          </details>
        </section>
        <section className="workflow-context-panel">
          <h3>Current context snapshot</h3>
          <p>Run-local state after recommendation and audit creation.</p>
          <dl className="context-item-list">
            {contextItems.map(([key, value]) => <div key={key}>
              <dt>{key}</dt>
              <dd>{value}</dd>
            </div>)}
          </dl>
        </section>
      </div>
    </section>
  );
}

function AgentTraceCard({
  agent,
  index,
  workflow,
}: {
  agent: AgentOutput;
  index: number;
  workflow: MigrationResult | AuditEntry;
}) {
  const structuredOutput = getStructuredOutput(agent, workflow);

  return (
    <article className="agent-step">
      <div className="agent-card-heading">
        <span className="agent-number">{String(index + 1).padStart(2, '0')}</span>
        <div className="agent-title"><strong>{agent.agent}</strong><small>{agent.evidence_count} evidence item{agent.evidence_count === 1 ? '' : 's'}</small></div>
        <span className="agent-complete">Completed</span>
      </div>
      <p className="agent-responsibility">{agent.responsibility}</p>
      <p className="agent-summary">{agent.summary}</p>
      <details className="agent-inspection">
        <summary>Inspect inputs, structured output &amp; context updates</summary>
        <div className="agent-inspection-grid">
          <section>
            <h4>Important input</h4>
            <ul className="agent-findings">{agent.input_summary.map((item, itemIndex) => <li key={`${agent.agent}-input-${itemIndex}`}>{item}</li>)}</ul>
          </section>
          <section>
            <h4>Context fields updated</h4>
            <div className="context-update-list">{agent.context_updates.map((field) => <code key={`${agent.agent}-${field}`}>{field}</code>)}</div>
          </section>
        </div>
        <details className="agent-output-json">
          <summary>Structured output · {agent.output_artifact ?? 'agent result'}</summary>
          <pre>{JSON.stringify(structuredOutput, null, 2)}</pre>
        </details>
        {agent.details.length > 0 && <section className="agent-evidence-section">
          <h4>Evidence and findings</h4>
          <ul className="agent-findings">{agent.details.map((detail, detailIndex) => <li key={`${agent.agent}-finding-${detailIndex}`}>{detail}</li>)}</ul>
        </section>}
      </details>
    </article>
  );
}

function getStructuredOutput(agent: AgentOutput, workflow: MigrationResult | AuditEntry) {
  switch (agent.output_artifact) {
    case 'schema_profile':
      return workflow.schema_profile;
    case 'mapping_candidates':
      return workflow.mappings;
    case 'transformation_plan':
      return workflow.transformation_plan;
    case 'validation_results':
      return workflow.validation;
    case 'final_recommendation':
      return 'final_recommendation' in workflow
        ? workflow.final_recommendation
        : {
          status: workflow.status,
          score: workflow.score,
          summary: workflow.summary,
        };
    default:
      return { summary: agent.summary, details: agent.details };
  }
}

function MappingExplanation({
  mapping,
  schemaProfile,
  transformationPlan,
}: {
  mapping: Mapping;
  schemaProfile: SchemaProfile;
  transformationPlan: TransformationStep[];
}) {
  const sourceProfile = schemaProfile.fields.find(
    (field) => field.schema_side === 'source' && field.field === mapping.source_field,
  );
  const targetProfile = schemaProfile.fields.find(
    (field) => field.schema_side === 'destination' && field.field === mapping.target_field,
  );
  const transformation = transformationPlan.find(
    (step) => step.target_field === mapping.target_field,
  );
  const inputs = transformation?.sample_evidence ?? sourceProfile?.sample_values ?? [];
  let output: string;

  if (mapping.status === 'REVIEW') {
    output = 'Not generated — a person must review this mapping.';
  } else if (mapping.status === 'UNMAPPED') {
    output = 'No value will be mapped for this optional target field.';
  } else if (transformation) {
    output = transformation.preview_available
      ? formatValues(transformation.sample_outputs)
      : (transformation.preview_note ?? 'Preview unavailable for the supplied sample values.');
  } else if (mapping.status === 'DEFAULT') {
    output = formatValues([mapping.default_value]);
  } else if (mapping.status === 'DIRECT_MAP') {
    output = inputs.length
      ? formatValues(inputs)
      : 'No sample values supplied; direct mapping leaves values unchanged.';
  } else {
    output = 'No output preview is available.';
  }

  return (
    <details className="mapping-explanation">
      <summary>
        <span className="mapping-explanation-fields">
          <strong>{mapping.source_field ?? 'No source field'}</strong>
          <span className="mapping-arrow">→</span>
          <strong>{mapping.target_field}</strong>
        </span>
        <span className={`status-badge ${statusClass(mapping.status)}`}>{mapping.status.replace(/_/g, ' ')}</span>
        <span className="mapping-explanation-confidence">{Math.round(mapping.confidence * 100)}% confidence</span>
      </summary>
      <div className="mapping-explanation-body">
        <div className="mapping-type-line">
          <span>Source type: <strong>{sourceProfile?.declared_type ?? 'not mapped'}</strong></span>
          <span>Target type: <strong>{targetProfile?.declared_type ?? 'unknown'}</strong></span>
          {targetProfile?.required && <span className="required-tag">Required target</span>}
        </div>
        <ul className="mapping-evidence-list">
          {mapping.evidence.map((evidence, index) => <li key={`${mapping.target_field}-evidence-${index}`}>{evidence}</li>)}
        </ul>
        {mapping.status === 'DEFAULT' && <p className="mapping-default-note">Configured target default: <strong>{formatValues([mapping.default_value])}</strong></p>}
        <div className="sample-preview-grid">
          <div><strong>Sample input</strong><code>{inputs.length ? formatValues(inputs) : 'No source sample rows supplied for this field.'}</code></div>
          <div><strong>Expected output preview</strong><code>{output}</code></div>
        </div>
        <small className="preview-disclaimer">Illustrative preview from supplied sample rows only. The app does not execute this mapping on CRM data.</small>
      </div>
    </details>
  );
}

function formatValues(values: unknown[]) {
  return values.length ? values.map((value) => JSON.stringify(value)).join(', ') : 'No sample values supplied.';
}

function MetricCard({ label, value, foot }: { label: string; value: string; foot: string }) {
  return <div className="summary-card"><div className="metric-label">{label}</div><div className="metric-value">{value}</div><div className="metric-foot">{foot}</div></div>;
}

function SectionHeading({ eyebrow, title, count }: { eyebrow: string; title: string; count: number }) {
  return <div className="section-title compact-title"><div><div className="eyebrow">{eyebrow}</div><h2>{title} <span className="count-pill">{count}</span></h2></div></div>;
}

function MappingRow({ mapping }: { mapping: Mapping }) {
  return <tr>
    <td>{mapping.source_field ? <strong>{mapping.source_field}</strong> : <span className="muted">—</span>}</td>
    <td className="mapping-arrow">→</td>
    <td><strong>{mapping.target_field}</strong></td>
    <td><span className={`status-badge ${statusClass(mapping.status)}`}>{mapping.status.replace(/_/g, ' ')}</span>{mapping.transformation && <small className="transform-label">{mapping.transformation.replace(/_/g, ' ')}</small>}</td>
    <td><div className="confidence"><span className="confidence-track"><span style={{ width: `${mapping.confidence * 100}%` }} /></span><strong>{Math.round(mapping.confidence * 100)}%</strong></div></td>
    <td><span className="evidence-text">{mapping.evidence.join(' ')}</span>{mapping.default_value != null && <small className="transform-label">Default: {String(mapping.default_value)}</small>}</td>
  </tr>;
}

function EmptyState({ children }: { children: string }) {
  return <div className="small-empty">{children}</div>;
}

function describeRule(rule: string) {
  const descriptions: Record<string, string> = {
    EXACT_NAME_COMPATIBLE_TYPE: 'Exact field name and compatible type → direct map',
    KNOWN_ALIAS_COMPATIBLE_TYPE: 'Configured alias and compatible type → direct map',
    CONVERTIBLE_TYPE_REQUIRES_TRANSFORM: 'Types can be converted → transformation required',
    CONFIGURED_TARGET_DEFAULT: 'No source match → use configured target default',
    OPTIONAL_TARGET_LEFT_UNMAPPED: 'Optional target without a source → left unmapped',
    REQUIRED_TARGET_REQUIRES_MAPPING_OR_DEFAULT: 'Required target without a safe mapping/default → blocked',
    REQUIRED_SAMPLE_CONVERSION_FAILURE_BLOCKS_MIGRATION: 'Sample conversion failed for required target → blocked',
    OPTIONAL_SAMPLE_CONVERSION_FAILURE_REQUIRES_REVIEW: 'Sample conversion failed for optional target → human review',
    UNPRESERVED_RELATIONSHIP_REQUIRES_REVIEW: 'Target relationship missing from source metadata → review',
    AMBIGUOUS_OR_UNSAFE_MAPPING_REQUIRES_HUMAN_REVIEW: 'Ambiguous or unsafe field match → human review',
  };
  return descriptions[rule] ?? rule.replace(/_/g, ' ').toLowerCase();
}

export default App;

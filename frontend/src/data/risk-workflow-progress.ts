import type { RiskAssessmentDetailRead } from '@/types/risk-assessment';
import type { RiskItemRead } from '@/types/risk-item';
import type { SystemAssessmentState } from '@/types/system-risk';
import type { ProductRequirementMatrixRowRead } from '@/types/requirement-mapping';
import { emptyRiskWorkflow } from '@/types/risk-workflow';
import { workflowRecordFields } from '@/data/risk-workflow-records';

export interface WorkflowProgress {
  state: 'context' | 'missing' | 'review' | 'attention';
  label: string;
  facts: string[];
  gaps: string[];
}

export function workflowProgress(assessment: RiskAssessmentDetailRead, risks: RiskItemRead[] | null, system: SystemAssessmentState | null, matrix: ProductRequirementMatrixRowRead[] | null, today: string): Record<string, WorkflowProgress> {
  const record = { ...emptyRiskWorkflow(), ...assessment.workflow_json };
  const baseline = system?.composition ?? assessment.composition_json;
  const result: Record<string, WorkflowProgress> = {};
  const make = (key: string, facts: string[], gaps: string[], state: WorkflowProgress['state'] = gaps.length ? 'missing' : 'review') => {
    result[key] = { facts, gaps, state, label: { context: 'Context', missing: 'Needs input', review: 'Review evidence', attention: 'Needs attention' }[state] };
  };
  make('cra', ['CRA scope and classification are recorded on the product.'], [], 'context');
  make('requirements', matrix ? [`${matrix.length} requirement decisions`, `${matrix.filter(row => row.applicability_decision === 'undecided').length} undecided`] : [], !assessment.product_release_id ? ['Link this assessment to a release to review its requirements.'] : matrix === null ? ['Requirement decisions have not been loaded.'] : matrix.length === 0 ? ['No requirement baseline is recorded for this release.'] : matrix.filter(row => row.applicability_decision === 'undecided').slice(0, 3).map(row => `Decide applicability: ${row.annex_requirement.code}`));
  make('elements', [`Assessment: ${assessment.status.replaceAll('_', ' ')}`, `Owner: ${assessment.owner_user_id ? 'assigned' : 'not assigned'}`], assessment.product_release_id ? [] : ['Link a release to establish the version and system boundary.']);
  make('context', baseline ? [baseline.intended_purpose, baseline.boundary, baseline.deployment_conditions].filter(Boolean) : [], baseline ? [] : ['Save the intended purpose, product boundary and deployment conditions in system setup.']);
  make('criteria', assessment.methodology?.trim() ? [`Method: ${assessment.methodology}`] : [], assessment.methodology?.trim() ? [] : ['Record the assessment methodology.']);
  make('assets', [`${record.assets.length} assets with objectives`, baseline ? `${baseline.components.length} system components` : 'No saved system inventory'], record.assets.length ? [] : ['Add the data, functions and other assets to protect, with security objectives for each.']);
  const riskIds = new Set((risks ?? []).map(risk => risk.id));
  const pending = system?.candidates.filter(candidate => !baseline?.coverage.some(decision => decision.key === candidate.key && decision.rationale.trim() && (decision.disposition === 'excluded' || decision.disposition === 'assessed' && decision.risk_item_ids.length > 0 && decision.risk_item_ids.every(id => riskIds.has(id))))) ?? [];
  make('threats', risks === null ? [] : [`${risks.length} recorded risk scenarios`, `${pending.length} generated scenarios need review`], risks === null ? ['Risk scenarios have not been loaded.'] : !risks.length ? ['Identify a threat, affected asset, compromised objective and cause; then assess it in the risk register.'] : pending.slice(0, 3).map(candidate => `Review: ${candidate.title}`));
  make('estimation', risks === null ? [] : [`${risks.filter(risk => risk.likelihood && risk.impact && risk.risk_level).length} / ${risks.length} risks rated`], risks === null ? ['Risk ratings have not been loaded.'] : !risks.length ? ['Create and rate a risk scenario using the saved scales and rating method.'] : risks.filter(risk => !risk.likelihood || !risk.impact || !risk.risk_level).map(risk => `Rate: ${risk.title}`));
  make('evaluation', risks === null ? [] : [`${risks.filter(risk => risk.residual_risk_level).length} / ${risks.length} residual ratings recorded`], !risks?.length ? ['Estimate individual risks before evaluating acceptance.'] : risks.filter(risk => !risk.residual_risk_level || !risk.system_review?.residual_reason?.trim()).slice(0, 3).map(risk => `Record residual risk and acceptance reasoning: ${risk.title}`));
  const untreated = (risks ?? []).filter(risk => ['open', 'in_progress'].includes(risk.status) || !risk.residual_risk_level || !risk.system_review?.controls_verified || !risk.system_review.verification_revision_ids.length);
  make('treatment', risks === null ? [] : [`${untreated.length} / ${risks.length} risks need treatment or verification`], !risks?.length ? ['Record risk scenarios before planning treatment.'] : untreated.slice(0, 3).map(risk => `Treat or justify acceptance and verify: ${risk.title}`));
  make('communication', [`${assessment.evidence_items?.length ?? 0} linked evidence items`], !risks?.length ? ['Record evaluated residual risks before preparing stakeholder instructions.'] : []);
  const overdue = !!record.next_review_on && record.next_review_on < today;
  make('monitoring', [`Review owner: ${assessment.owner_user_id ? 'assessment owner' : 'not assigned'}`, ...(system?.changed_sources ?? []).map(source => `Changed: ${source}`)], [...(overdue ? [`The review scheduled for ${record.next_review_on} is overdue.`] : []), ...(system?.sources_stale ? ['Source context changed. Revisit context, affected risks, treatment and communication.'] : [])], overdue || system?.sources_stale ? 'attention' : 'review');
  for (const [stage, fields] of Object.entries(workflowRecordFields)) {
    for (const field of fields) if (!record[field.key]?.trim()) result[stage].gaps.push(`Record ${field.label.toLowerCase()}.`);
    if (result[stage].gaps.length && result[stage].state === 'review') { result[stage].state = 'missing'; result[stage].label = 'Needs input'; }
  }
  if (result.criteria.gaps.length) for (const stage of ['estimation', 'evaluation']) result[stage].gaps.unshift('Define scales, the rating method and acceptance criteria before making decisions.');
  for (const stage of ['estimation', 'evaluation']) if (result[stage].gaps.length) { result[stage].state = 'missing'; result[stage].label = 'Needs input'; }
  const highResidual = (risks ?? []).filter(risk => ['high', 'critical'].includes(risk.residual_risk_level ?? ''));
  if (highResidual.length) { result.evaluation.state = 'attention'; result.evaluation.label = 'Needs attention'; result.evaluation.gaps.unshift(...highResidual.map(risk => `Resolve high or critical residual risk: ${risk.title}`)); }
  return result;
}

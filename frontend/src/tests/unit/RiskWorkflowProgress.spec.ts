import { describe, expect, it } from 'vitest';
import { workflowProgress } from '@/data/risk-workflow-progress';
import { emptyRiskWorkflow } from '@/types/risk-workflow';
import type { RiskAssessmentDetailRead } from '@/types/risk-assessment';
import type { RiskItemRead } from '@/types/risk-item';
import type { SystemAssessmentState } from '@/types/system-risk';
import type { ProductRequirementMatrixRowRead } from '@/types/requirement-mapping';

const assessment = { id: 'assessment', product_release_id: 'release', status: 'draft', methodology: 'STRIDE', owner_user_id: 'owner' } as RiskAssessmentDetailRead;
const risk = { id: 'risk', title: 'Replay', likelihood: 'high', impact: 'high', risk_level: 'high', status: 'open', residual_risk_level: null } as RiskItemRead;
const system = { composition: null, candidates: [], sources_stale: false } as unknown as SystemAssessmentState;

describe('practical workflow progress', () => {
  it('does not treat unknown inputs, a named method or empty risks as completed work', () => {
    const result = workflowProgress(assessment, null, null, null, '2026-12-14');
    expect(result.requirements.gaps).toContain('Requirement decisions have not been loaded.');
    expect(result.criteria.state).toBe('missing');
    expect(result.estimation.state).toBe('missing');
    expect(result.assets.gaps).not.toHaveLength(0);
  });
  it('flags overdue reviews and source changes using saved dates', () => {
    const result = workflowProgress({ ...assessment, workflow_json: { ...emptyRiskWorkflow(), next_review_on: '2026-12-13' } }, [risk], { ...system, sources_stale: true, changed_sources: ['vulnerabilities'] }, [], '2026-12-14');
    expect(result.monitoring.state).toBe('attention');
    expect(result.monitoring.gaps.join(' ')).toContain('overdue');
    expect(result.monitoring.facts).toContain('Changed: vulnerabilities');
    expect(result.evaluation.gaps.join(' ')).toContain('Replay');
  });
  it('requires real risk links for assessed scenario coverage and exposes undecided requirements', () => {
    const saved = { ...system, candidates: [{ key: 'candidate', title: 'Replay', scenario: 'Replay unlock' }], composition: { components: [], coverage: [{ key: 'candidate', disposition: 'assessed', rationale: 'Covered', risk_item_ids: ['unrelated'] }] } } as unknown as SystemAssessmentState;
    const matrix = [{ applicability_decision: 'undecided', annex_requirement: { code: 'I.2' } }] as ProductRequirementMatrixRowRead[];
    const result = workflowProgress(assessment, [risk], saved, matrix, '2026-12-14');
    expect(result.threats.facts).toContain('1 generated scenarios need review');
    expect(result.requirements.gaps).toContain('Decide applicability: I.2');
    saved.composition!.coverage[0].risk_item_ids = ['risk'];
    expect(workflowProgress(assessment, [risk], saved, matrix, '2026-12-14').threats.facts).toContain('0 generated scenarios need review');
  });
});

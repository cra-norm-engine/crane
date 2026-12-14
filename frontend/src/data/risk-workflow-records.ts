import type { RiskWorkflowRecord } from '@/types/risk-workflow';

type NoteKey = Exclude<keyof RiskWorkflowRecord, 'schema_version' | 'assets'>;
export const workflowRecordFields: Record<string, { key: NoteKey; label: string; hint: string; date?: boolean }[]> = {
  context: [
    { key: 'foreseeable_use', label: 'Foreseeable use and misuse', hint: 'Use beyond the intended purpose, integrations and foreseeable mistakes.' },
    { key: 'users', label: 'Users and roles', hint: 'Operators, administrators, integrators and vulnerable users.' },
    { key: 'functions', label: 'Functions and dependencies', hint: 'Security-relevant functions, remote processing and failure modes.' },
  ],
  criteria: [
    { key: 'likelihood_scale', label: 'Likelihood scale', hint: 'Define low, medium, high and critical likelihood with examples.' },
    { key: 'impact_scale', label: 'Impact scale', hint: 'Define loss, disruption and safety consequences at each level.' },
    { key: 'risk_method', label: 'Rating method', hint: 'Explain how likelihood and impact determine the risk level.' },
    { key: 'acceptance_criteria', label: 'Acceptance criteria', hint: 'Which risks are acceptable, which require treatment, and who may accept them?' },
    { key: 'aggregate_risk_method', label: 'Combined risks', hint: 'How will shared causes and combinations of individual risks be evaluated?' },
  ],
  evaluation: [
    { key: 'aggregate_risk_conclusion', label: 'Overall acceptance conclusion', hint: 'Compare individual and combined residual risks with the criteria. Reference risk IDs and acceptance reasons.' },
  ],
  communication: [
    { key: 'communication_audience', label: 'Stakeholders', hint: 'Identify users, integrators and other recipients.' },
    { key: 'communication_instructions', label: 'Risk information and instructions', hint: 'Residual risks, recommended mitigations and accessible instructions for each audience.' },
    { key: 'communication_assumptions', label: 'Assumptions and responsibilities', hint: 'Required environment, user actions and integrator responsibilities.' },
    { key: 'communication_evidence', label: 'Delivery evidence', hint: 'Reference the manual, advisory or other retained evidence, including revision and location.' },
  ],
  monitoring: [
    { key: 'review_frequency', label: 'Review frequency', hint: 'For example, every quarter throughout the support period.' },
    { key: 'review_rationale', label: 'Frequency rationale', hint: 'Why is this frequency appropriate to the product’s risks?' },
    { key: 'next_review_on', label: 'Next review', hint: '', date: true },
    { key: 'review_triggers', label: 'Additional triggers', hint: 'Incidents, exploited vulnerabilities, dependency changes and changes of use.' },
    { key: 'review_record', label: 'Review record', hint: 'Date, reviewer, changes considered, affected risks and follow-up actions. For an initial plan, record that the first review is pending.' },
  ],
};

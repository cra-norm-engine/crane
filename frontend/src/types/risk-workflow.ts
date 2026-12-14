export interface RiskWorkflowRecord {
  schema_version: 1;
  foreseeable_use: string;
  users: string;
  functions: string;
  likelihood_scale: string;
  impact_scale: string;
  risk_method: string;
  acceptance_criteria: string;
  aggregate_risk_method: string;
  assets: { name: string; objectives: string }[];
  aggregate_risk_conclusion: string;
  communication_audience: string;
  communication_instructions: string;
  communication_assumptions: string;
  communication_evidence: string;
  review_frequency: string;
  review_rationale: string;
  next_review_on: string | null;
  review_triggers: string;
  review_record: string;
}

export const emptyRiskWorkflow = (): RiskWorkflowRecord => ({
  schema_version: 1, foreseeable_use: '', users: '', functions: '', likelihood_scale: '',
  impact_scale: '', risk_method: '', acceptance_criteria: '', aggregate_risk_method: '', assets: [],
  aggregate_risk_conclusion: '', communication_audience: '', communication_instructions: '',
  communication_assumptions: '', communication_evidence: '', review_frequency: '', review_rationale: '',
  next_review_on: null, review_triggers: '', review_record: '',
});

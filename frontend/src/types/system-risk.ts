import type { ComponentProfileSnapshot } from '@/types/component-profile';
export interface ComponentInstance {
  assessment_source_id?: string | null;
  profile_snapshot?: ComponentProfileSnapshot | null;
  key: string; name: string; kind: string; version: string; configuration: string; zone: string;
  position?: ModelPoint | null; criticality?: string; internet_exposed?: string; safety_related?: string;
  identity_domain?: string; update_domain?: string; owner?: string; security_notes?: string; data_classes?: string[];
  host_key: string | null; supplier_component_id: string | null; component_release_id: string | null;
}
export interface SystemInterface {
  key: string; source: string; target: string; protocol: string; purpose: string; kind: string;
  authenticated: string; modes: string[]; encrypted?: string; integrity_protected?: string; authorized?: string;
  profile_template_ref?: string;
  bidirectional?: boolean; conduit_key?: string | null; security_notes?: string; data_classification?: string;
}
export interface ComponentClaim {
  key: string; component_key: string; claim: string; source_assessment_id: string | null;
  source_revision_id: string | null; source_locator: string; assumptions: string; assumption_status: string;
  disposition: string; rationale: string; verification_revision_ids: string[];
}
export interface CoverageDecision { key: string; disposition: string; rationale: string; risk_item_ids: string[] }
export interface SystemComposition {
  schema_version: 1; intended_purpose: string; boundary: string; deployment_conditions: string;
  zones?: SecurityZone[]; conduits?: SecurityConduit[]; trust_boundaries?: TrustBoundary[];
  modes: string[]; components: ComponentInstance[]; interfaces: SystemInterface[]; claims: ComponentClaim[];
  coverage: CoverageDecision[]; inventory_reviewed: boolean; interfaces_reviewed: boolean; residual_conclusion: string;
}
export interface SystemRiskReview {
  instance_keys: string[]; interface_keys: string[]; likelihood_reason: string; consequence: string;
  residual_reason: string; confidence: string; verification_revision_ids: string[]; controls_verified: boolean;
}
export interface Candidate {
  mitigation_suggestion?: string;
  key: string; title: string; scenario: string; instance_keys: string[]; interface_keys: string[]; rule_version: string;
}
export interface SystemAssessmentState {
  analysis?: ArchitectureAnalysis | null;
  composition: SystemComposition | null; digest: string | null; catalog_version: string; candidates: Candidate[];
  changed_sources?: string[];
  source_summary?: {claim_key: string; title: string; assessment_id: string | null; revision_id: string | null; sha256: string | null; risk_count: number}[];
  blockers: string[]; sources_stale: boolean; sources: unknown; approved_snapshot: unknown;
}
export interface SystemOptions {
  releases: {id: string; product_id: string; label: string}[];
  assessments: {id: string; release_id: string; label: string}[];
  documents: {id: string; product_id: string; label: string}[];
  supplier_components: {id: string; label: string}[];
}

export interface ModelPoint { x: number; y: number }
export interface ModelRegion { key: string; name: string; description: string; x: number; y: number; width: number; height: number; color: string }
export interface SecurityZone extends ModelRegion { target_security_level: string; trust_level: string }
export interface TrustBoundary extends ModelRegion { zone_keys: string[]; component_keys: string[] }
export interface SecurityConduit { key: string; name: string; source_zone: string; target_zone: string; description: string; permitted_traffic: string; enforcement_keys: string[]; verification_revision_ids: string[] }
export interface ArchitectureFinding { coverage_key?: string; source_assessment_id?: string; source_risk_id?: string; key: string; title: string; severity: 'high' | 'medium' | 'info'; explanation: string; recommendation: string; instance_keys: string[]; interface_keys: string[]; zone_keys: string[]; boundary_keys: string[]; rule: string; analysis_version: string }
export interface ComponentRiskSuggestion extends Candidate {origin: string; priority: 'high'|'medium'|'info'; explanation: string; source_assessment_id: string; source_assessment_title: string; source_assessment_status: string; source_risk_id: string; mode?: string; path?: string[]}
export interface ArchitectureAnalysis {
  component_risks?: {suggestions: ComponentRiskSuggestion[]; propagation_total: number; propagation_returned: number; truncated: boolean; limit:number};
  component_assessments?: {instance_key:string;assessment_id:string;title:string;status:string;risk_count:number}[];
  sources_changed?: boolean;

  baseline_changed?: boolean;
  analysis_version: string; mode: string | null; simulation: boolean; disabled_interface_keys: string[];
  metrics: Record<string, number>; findings: ArchitectureFinding[];
  paths: {source: string; target: string; instance_keys: string[]; interface_keys: string[]}[];
  paths_truncated: boolean; crossings: {interface_key: string; source_zone: string; target_zone: string; boundary_keys: string[]; conduit_key: string | null}[];
  reachability: Record<string, string[]>;
  influences: {instance_key: string; reachable_count: number; critical_reachable_count: number; structural_bottleneck: boolean}[];
  structural_bottlenecks: string[]; limits: string[]; candidates?: Candidate[];
  coverage?: {candidates: number; reviewed: number; blockers: string[]; risk_items: number};
}
export type VisualComposition = SystemComposition & { zones: SecurityZone[]; conduits: SecurityConduit[]; trust_boundaries: TrustBoundary[] };

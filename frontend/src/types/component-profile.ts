import type { ComponentInstance } from '@/types/system-risk';

export type ComponentDefaults = Pick<ComponentInstance, 'name' | 'kind' | 'version' | 'configuration' | 'criticality' | 'internet_exposed' | 'safety_related' | 'identity_domain' | 'update_domain' | 'owner' | 'security_notes' | 'data_classes'>;
export interface ProfileInterface {key: string; name: string; kind: string; direction: string; protocol: string; purpose: string; protection_requirements: string}
export interface ProfileScenario {key: string; title: string; threat_scenario: string; mitigation_guidance: string}
export interface ComponentProfileDefinition {
  properties: ComponentDefaults; tags: string[]; assumptions: string[]; scenarios: ProfileScenario[];
  interfaces: ProfileInterface[]; evidence_expectations: string[]; reference_component_release_id: string | null;
}
export interface ComponentProfileSnapshot {profile_id: string; family_id: string; revision: number; name: string; category: string; description: string; definition: ComponentProfileDefinition}
export interface ComponentProfile {
  id: string; family_id: string; revision: number; name: string; category: string; description: string;
  definition: ComponentProfileDefinition; source: 'builtin' | 'workspace'; status: 'active' | 'archived';
  assessment?: {id:string;title:string;status:string;release_id:string|null}|null;
  source_assessment_id: string | null; created_by_user_id?: string; created_at?: string; snapshot?: ComponentProfileSnapshot;
}
export interface ComponentProfileWrite {name: string; category: string; description: string; definition: ComponentProfileDefinition; source_assessment_id?: string | null}
export interface ComponentProfileLibrary {profiles: ComponentProfile[]; categories: string[]; builtin_count: number; workspace_count: number}

export interface ComponentUsage {assessment_id:string;title:string;status:string;instance_keys:string[]}

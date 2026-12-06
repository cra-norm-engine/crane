import type { ComponentInstance, ModelPoint } from '@/types/system-risk';
import type { RiskItemRead } from '@/types/risk-item';
import type { ComponentProfile, ComponentProfileDefinition, ComponentProfileSnapshot, ComponentProfileWrite } from '@/types/component-profile';
import { cloneModel, newComponent } from '@/utils/system-modeler';

const propertyKeys = ['name','kind','version','configuration','criticality','internet_exposed','safety_related','identity_domain','update_domain','owner','security_notes','data_classes'] as const;
export function snapshotProfile(profile: ComponentProfile): ComponentProfileSnapshot {
  return cloneModel({profile_id: profile.id, family_id: profile.family_id, revision: profile.revision, name: profile.name, category: profile.category, description: profile.description, definition: profile.definition});
}
export function instantiateProfile(profile: ComponentProfile, key: string, zone: string, position: ModelPoint): ComponentInstance {
  return {...newComponent(profile.definition.properties.kind, key, zone, position), ...cloneModel(profile.definition.properties), key, zone, position: {...position}, host_key: null, supplier_component_id: null, component_release_id: profile.definition.reference_component_release_id, profile_snapshot: snapshotProfile(profile), assessment_source_id: profile.assessment?.release_id === profile.definition.reference_component_release_id ? profile.source_assessment_id : null};
}
export function captureComponentProfile(node: ComponentInstance, risks: RiskItemRead[], assumptions: string[] = [], sourceAssessmentId: string | null = null): ComponentProfileWrite {
  const fallback = newComponent(node.kind, node.key, node.zone, node.position ?? {x:0,y:0});
  const properties = Object.fromEntries(propertyKeys.map(key => [key, cloneModel(node[key] ?? fallback[key])])) as ComponentProfileDefinition['properties'];
  const parametrize = (text: string) => text.split(node.name).join('{component}');
  const scenarios = risks.filter(risk => risk.system_review?.instance_keys.includes(node.key)).map(risk => ({key: `risk_${risk.id.replaceAll('-','')}`, title: parametrize(risk.title), threat_scenario: parametrize(risk.threat_scenario), mitigation_guidance: parametrize(risk.mitigation_plan || 'Define treatment and verify its effectiveness in this system.')}));
  return {name: `${node.name} profile`, category: 'Workspace components', description: 'Reusable component defaults and assessment guidance. Reassess applicability and integration for every instance.', source_assessment_id: sourceAssessmentId,
    definition: {properties, tags: [node.kind], assumptions: assumptions.length ? assumptions : ['Confirm the version, configuration, integration assumptions and operating environment for {component}.'], scenarios, interfaces: cloneModel(node.profile_snapshot?.definition.interfaces ?? []), evidence_expectations: cloneModel(node.profile_snapshot?.definition.evidence_expectations ?? ['Device version and deployed security configuration','Component applicability and system integration verification']), reference_component_release_id: node.component_release_id}};
}
export function emptyProfile(): ComponentProfileWrite {
  return captureComponentProfile(newComponent('other','PROFILE','unassigned',{x:0,y:0}),[]);
}

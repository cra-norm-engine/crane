import type { RiskItemRead } from '@/types/risk-item';
import type { ComponentInstance, ModelPoint, SystemComposition, VisualComposition } from '@/types/system-risk';

export function hasVerifiedControls(risk: RiskItemRead, current: boolean): boolean {
  return current && !!risk.system_review?.controls_verified && !!risk.system_review.verification_revision_ids?.length;
}

export const NODE_WIDTH = 216;
export const NODE_HEIGHT = 108;
export const PALETTE = [
  {kind: 'plc', label: 'PLC / controller', symbol: 'PLC', color: '#818cf8'},
  {kind: 'sensor', label: 'Sensor', symbol: 'SNS', color: '#34d399'},
  {kind: 'drive', label: 'Motor drive', symbol: 'DRV', color: '#fbbf24'},
  {kind: 'actuator', label: 'Actuator', symbol: 'ACT', color: '#fb923c'},
  {kind: 'computer', label: 'Computer / HMI', symbol: 'IPC', color: '#60a5fa'},
  {kind: 'software', label: 'Software', symbol: 'APP', color: '#c084fc'},
  {kind: 'network', label: 'Firewall / network', symbol: 'NET', color: '#22d3ee'},
  {kind: 'safety', label: 'Protective controls', symbol: 'SAFE', color: '#f472b6'},
  {kind: 'external', label: 'External system', symbol: 'EXT', color: '#f87171'},
  {kind: 'datastore', label: 'Data store', symbol: 'DB', color: '#a78bfa'},
  {kind: 'service', label: 'Service / cloud', symbol: 'SVC', color: '#38bdf8'},
  {kind: 'identity', label: 'Identity service', symbol: 'IAM', color: '#2dd4bf'},
  {kind: 'operator', label: 'Operator', symbol: 'USR', color: '#94a3b8'},
  {kind: 'power', label: 'Power supply', symbol: 'PWR', color: '#facc15'},
  {kind: 'other', label: 'Other asset', symbol: 'AST', color: '#94a3b8'},
];
export const cloneModel = <T>(value: T): T => JSON.parse(JSON.stringify(value));
export function uniqueKey(prefix: string, keys: string[]): string {
  let index = 1; while (keys.includes(`${prefix}${index}`)) index++; return `${prefix}${index}`;
}
export function newComponent(kind: string, key: string, zone: string, position: ModelPoint): ComponentInstance {
  return {key, name: PALETTE.find(item => item.kind === kind)?.label ?? 'Asset', kind, zone,
    version: 'Unknown', configuration: 'Unknown', position, host_key: null, supplier_component_id: null, component_release_id: null,
    criticality: 'unknown', internet_exposed: 'unknown', safety_related: kind === 'safety' ? 'yes' : 'unknown',
    owner: '', identity_domain: '', update_domain: '', security_notes: '', data_classes: []};
}
export function normalizeModel(input: SystemComposition): VisualComposition {
  const model = {...emptyModel(), ...cloneModel(input)} as VisualComposition;
  model.zones ??= []; model.conduits ??= []; model.trust_boundaries ??= [];
  if (!model.zones.length) {
    const labels = [...new Set(model.components.map(node => node.zone))];
    const zoneKeys = new Map<string,string>();
    for (const [index, label] of labels.entries()) {
      const key = uniqueKey('ZONE', model.zones.map(zone => zone.key));
      model.zones.push({key, name: label || 'Unassigned zone', description: '', x: index * 560, y: 0, width: 520, height: 360, color: ['#6366f1', '#0891b2', '#059669', '#d97706'][index % 4], target_security_level: 'unknown', trust_level: 'unknown'});
      zoneKeys.set(label, key);
    }
    model.components.forEach(node => { node.zone = zoneKeys.get(node.zone)!; });
  }
  model.components.forEach((node, index) => {
    const zone = model.zones.find(item => item.key === node.zone);
    const peers = model.components.filter(item => item.zone === node.zone);
    const local = peers.indexOf(node);
    const position = node.position ?? {x: (zone?.x ?? 0) + 32 + (local % 2) * 230, y: (zone?.y ?? 0) + 72 + Math.floor(local / 2) * 130};
    Object.assign(node, {...newComponent(node.kind, node.key, node.zone, position), ...node, position});
    if (!node.position) node.position = {x: (index % 4) * 230 + 32, y: Math.floor(index / 4) * 130 + 72};
  });
  model.interfaces.forEach(edge => { edge.encrypted ??= 'unknown'; edge.authorized ??= 'unknown'; edge.integrity_protected ??= 'unknown'; edge.bidirectional ??= false; edge.conduit_key ??= null; edge.data_classification ??= 'unknown'; edge.security_notes ??= ''; });
  return model;
}
export function emptyModel(): VisualComposition {
  return {schema_version: 1, intended_purpose: '', boundary: '', deployment_conditions: '', modes: ['normal', 'maintenance', 'update', 'recovery'], components: [], interfaces: [], claims: [], coverage: [], inventory_reviewed: false, interfaces_reviewed: false, residual_conclusion: '', zones: [], conduits: [], trust_boundaries: []};
}
export function sortingStation(): VisualComposition {
  const model = emptyModel();
  model.intended_purpose = 'Sort objects using sensors, conveyor motion and diverter control.';
  model.boundary = 'Integrated sorting station; confirm supplied components and protective functions.';
  model.deployment_conditions = 'Industrial deployment with MES integration and controlled maintenance; verify all assumptions.';
  model.zones = [
    {key: 'ENTERPRISE', name: 'Enterprise / external', description: 'External systems and remote services', x: 0, y: 0, width: 300, height: 580, color: '#ef4444', target_security_level: 'unknown', trust_level: 'untrusted'},
    {key: 'SUPERVISION', name: 'Station supervision', description: 'HMI and sorting decisions', x: 370, y: 0, width: 310, height: 580, color: '#6366f1', target_security_level: 'unknown', trust_level: 'restricted'},
    {key: 'CONTROL', name: 'Process control', description: 'Controller, sensors and drives', x: 750, y: 0, width: 510, height: 580, color: '#0891b2', target_security_level: 'unknown', trust_level: 'restricted'},
    {key: 'SAFETY', name: 'Protective functions', description: 'Independence requires engineering verification', x: 750, y: 650, width: 510, height: 230, color: '#db2777', target_security_level: 'unknown', trust_level: 'restricted'},
  ];
  for (const [key, kind, zone, x, y, name] of [
    ['MES', 'external', 'ENTERPRISE', 50, 90, 'Manufacturing execution'], ['MAINT', 'computer', 'ENTERPRISE', 50, 270, 'Maintenance laptop'],
    ['IPC', 'computer', 'SUPERVISION', 425, 90, 'Station mini PC'], ['APP', 'software', 'SUPERVISION', 425, 300, 'Sorting software'],
    ['PLC', 'plc', 'CONTROL', 800, 90, 'Station PLC'], ['SENSOR1', 'sensor', 'CONTROL', 800, 280, 'Presence sensor 1'],
    ['SENSOR2', 'sensor', 'CONTROL', 1030, 280, 'Presence sensor 2'], ['DRIVE', 'drive', 'CONTROL', 1030, 440, 'Conveyor drive'],
    ['SAFE', 'safety', 'SAFETY', 810, 730, 'Protective controls'],
  ] as [string, string, string, number, number, string][]) { const node = newComponent(kind, key, zone, {x, y}); node.name = name; model.components.push(node); }
  model.components.find(node => node.key === 'APP')!.host_key = 'IPC';
  model.components.find(node => node.key === 'DRIVE')!.criticality = 'critical';
  model.conduits = [
    {key: 'BUSINESS', name: 'Business exchange', source_zone: 'ENTERPRISE', target_zone: 'SUPERVISION', description: '', permitted_traffic: '', enforcement_keys: [], verification_revision_ids: []},
    {key: 'RUNTIME', name: 'Station command conduit', source_zone: 'SUPERVISION', target_zone: 'CONTROL', description: '', permitted_traffic: '', enforcement_keys: [], verification_revision_ids: []},
    {key: 'PROTECTION', name: 'Protective stop dependency', source_zone: 'SAFETY', target_zone: 'CONTROL', description: '', permitted_traffic: '', enforcement_keys: [], verification_revision_ids: []},
  ];
  model.interfaces = [
    ['orders', 'MES', 'APP', 'data', 'BUSINESS'], ['maintenance', 'MAINT', 'IPC', 'management', 'BUSINESS'],
    ['commands', 'APP', 'PLC', 'control', 'RUNTIME'], ['sensor1', 'SENSOR1', 'PLC', 'data', null],
    ['sensor2', 'SENSOR2', 'PLC', 'data', null], ['motion', 'PLC', 'DRIVE', 'control', null], ['protective_stop', 'SAFE', 'DRIVE', 'dependency', 'PROTECTION'],
  ].map(([key, source, target, kind, conduit]) => ({key: key!, source: source!, target: target!, kind: kind!, conduit_key: conduit, protocol: 'Unknown', purpose: 'Describe traffic, privileges and failure behavior', authenticated: 'unknown', encrypted: 'unknown', integrity_protected: 'unknown', authorized: 'unknown', bidirectional: false, data_classification: 'unknown', modes: ['normal', 'recovery']}));
  model.trust_boundaries = [{key: 'PRODUCT', name: 'Station product boundary', description: 'External enterprise systems remain outside this declared trust boundary.', x: 345, y: -45, width: 960, height: 960, color: '#f59e0b', zone_keys: ['SUPERVISION', 'CONTROL', 'SAFETY'], component_keys: []}];
  return model;
}
export function autoLayout(model: VisualComposition): VisualComposition {
  const next = cloneModel(model);
  next.zones.forEach((zone, index) => {
    const members = next.components.filter(node => node.zone === zone.key);
    zone.x = (index % 3) * 570; zone.y = Math.floor(index / 3) * 600; zone.width = 530; zone.height = Math.max(300, 90 + Math.ceil(members.length / 2) * 130);
    members.forEach((node, local) => { node.position = {x: zone.x + 30 + (local % 2) * 240, y: zone.y + 75 + Math.floor(local / 2) * 130}; });
  });
  for (const boundary of next.trust_boundaries) {
    const members = [...next.zones.filter(zone => boundary.zone_keys.includes(zone.key)), ...next.components.filter(node => boundary.component_keys.includes(node.key)).map(node => ({...node.position!, width: NODE_WIDTH, height: NODE_HEIGHT}))];
    if (members.length) { boundary.x = Math.min(...members.map(item => item.x)) - 25; boundary.y = Math.min(...members.map(item => item.y)) - 40; boundary.width = Math.max(240, Math.max(...members.map(item => item.x + item.width)) - boundary.x + 25); boundary.height = Math.max(160, Math.max(...members.map(item => item.y + item.height)) - boundary.y + 25); }
  }
  return next;
}
export function removeElement(model: VisualComposition, type: string, key: string): void {
  if (type === 'component') {
    model.components = model.components.filter(node => node.key !== key);
    const removed = new Set(model.interfaces.filter(edge => edge.source === key || edge.target === key).map(edge => edge.key));
    model.interfaces = model.interfaces.filter(edge => !removed.has(edge.key));
    model.claims = model.claims.filter(claim => claim.component_key !== key);
    model.components.forEach(node => { if (node.host_key === key) node.host_key = null; });
    model.conduits.forEach(conduit => { conduit.enforcement_keys = conduit.enforcement_keys.filter(member => member !== key); });
    model.trust_boundaries.forEach(boundary => { boundary.component_keys = boundary.component_keys.filter(member => member !== key); });
  } else if (type === 'zone') {
    model.zones = model.zones.filter(zone => zone.key !== key);
    model.components.filter(node => node.zone === key).forEach(node => { node.zone = model.zones[0]?.key ?? 'unassigned'; });
    const removed = new Set(model.conduits.filter(conduit => conduit.source_zone === key || conduit.target_zone === key).map(conduit => conduit.key));
    model.conduits = model.conduits.filter(conduit => !removed.has(conduit.key));
    model.interfaces.forEach(edge => { if (edge.conduit_key && removed.has(edge.conduit_key)) edge.conduit_key = null; });
    model.trust_boundaries.forEach(boundary => { boundary.zone_keys = boundary.zone_keys.filter(member => member !== key); });
  } else if (type === 'interface') model.interfaces = model.interfaces.filter(edge => edge.key !== key);
  else if (type === 'conduit') { model.conduits = model.conduits.filter(conduit => conduit.key !== key); model.interfaces.forEach(edge => { if (edge.conduit_key === key) edge.conduit_key = null; }); }
  else if (type === 'boundary') model.trust_boundaries = model.trust_boundaries.filter(boundary => boundary.key !== key);
  // Saved coverage is rebuilt against current candidate keys by the backend.
}

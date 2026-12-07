import { beforeEach, describe, expect, it, vi } from 'vitest';
import { flushPromises, mount } from '@vue/test-utils';
import { nextTick } from 'vue';
import { createMemoryHistory, createRouter } from 'vue-router';
import SystemModelAnalysis from '@/components/SystemModelAnalysis.vue';
import SystemModelCanvas from '@/components/SystemModelCanvas.vue';
import ComponentLibraryPanel from '@/components/ComponentLibraryPanel.vue';
import SystemModelerView from '@/views/SystemModelerView.vue';
import { autoLayout, cloneModel, emptyModel, newComponent, normalizeModel, removeElement, sortingStation } from '@/utils/system-modeler';
import { systemRiskService } from '@/services/system-risk-service';
import { riskAssessmentService } from '@/services/risk-assessment-service';
import { riskItemService } from '@/services/risk-item-service';

vi.mock('@/services/component-profile-service',()=>({componentProfileService:{list:vi.fn(async()=>({profiles:[],categories:[],builtin_count:134,workspace_count:0})),get:vi.fn(),create:vi.fn(),revise:vi.fn(),archive:vi.fn()}}));
vi.mock('@/services/system-risk-service', () => ({systemRiskService:{get:vi.fn(),options:vi.fn(),save:vi.fn(),analyze:vi.fn()}}));
vi.mock('@/services/risk-assessment-service', () => ({riskAssessmentService:{get:vi.fn(),duplicateVersion:vi.fn(),list:vi.fn(async()=>[])}}));
vi.mock('@/services/risk-item-service', () => ({riskItemService:{listByAssessment:vi.fn(),create:vi.fn()}}));
vi.mock('@/stores/auth', () => ({useAuthStore:()=>({hasPermission:()=>true})}));
const button=(wrapper:ReturnType<typeof mount>, text:string)=>wrapper.findAll('button').find(item=>item.text()===text)!;
const choices={releases:[],assessments:[],documents:[],supplier_components:[]};
beforeEach(()=>{vi.clearAllMocks();window.confirm=vi.fn(()=>true);vi.mocked(systemRiskService.options).mockResolvedValue(choices);vi.mocked(riskItemService.listByAssessment).mockResolvedValue([]);vi.mocked(systemRiskService.get).mockResolvedValue({composition:null,digest:null,catalog_version:'system-architecture-2',candidates:[],blockers:[],sources_stale:false,sources:null,approved_snapshot:null});vi.mocked(riskAssessmentService.get).mockResolvedValue({id:'assessment',product_id:'station',product_release_id:'release',title:'Station assessment',status:'draft'} as any);vi.mocked(systemRiskService.analyze).mockResolvedValue({analysis_version:'architecture-1',simulation:false,mode:null,disabled_interface_keys:[],metrics:{exposure_paths:2},findings:[],paths:[],paths_truncated:false,crossings:[],reachability:{},influences:[],structural_bottlenecks:[],limits:[]} as any);});
async function mountStudio(){const router=createRouter({history:createMemoryHistory(),routes:[{path:'/risk-assessments/:assessmentId/model',name:'system-modeler',component:SystemModelerView},{path:'/components',name:'component-library',component:{template:'<div>Components</div>'}},{path:'/risk-assessments/:assessmentId',name:'risk-assessment-detail',component:{template:'<div>Assessment</div>'}}]});await router.push('/risk-assessments/assessment/model');await router.isReady();const wrapper=mount(SystemModelerView,{global:{plugins:[router],stubs:{Teleport:true}}});await flushPromises();return wrapper;}
describe('system model editing',()=>{
  it('builds a station with trust semantics and unknown controls',()=>{const model=sortingStation();expect(model.components.filter(node=>node.kind==='sensor')).toHaveLength(2);expect(model.components.find(node=>node.key==='APP')?.host_key).toBe('IPC');expect(model.conduits).toHaveLength(3);expect(model.trust_boundaries[0].zone_keys).toContain('CONTROL');expect(model.interfaces.every(edge=>edge.authenticated==='unknown')).toBe(true);});
  it('normalizes legacy labels without losing positions or controls',()=>{const model=sortingStation();model.components[0].position={x:123,y:456};const legacy=cloneModel(model);delete (legacy as any).zones;legacy.conduits=[];legacy.trust_boundaries=[];legacy.interfaces.forEach(edge=>edge.conduit_key=null);const normalized=normalizeModel(legacy);expect(normalized.components[0].position).toEqual({x:123,y:456});expect(normalized.zones.length).toBeGreaterThan(0);expect(normalized.components[0].zone).toMatch(/^ZONE/);});
  it('keeps distinct legacy zones even when labels collide with generated keys',()=>{const model=sortingStation();model.components[0].zone='ZONE2';model.components[1].zone='ZONE1';model.zones=[];model.conduits=[];model.trust_boundaries=[];model.interfaces.forEach(edge=>edge.conduit_key=null);const normalized=normalizeModel(model);expect(normalized.components[0].zone).not.toBe(normalized.components[1].zone);});
  it('cleans dependent edges and hosting when removing an asset',()=>{const model=sortingStation();removeElement(model,'component','IPC');expect(model.components.find(node=>node.key==='APP')?.host_key).toBeNull();expect(model.interfaces.some(edge=>edge.source==='IPC'||edge.target==='IPC')).toBe(false);});
  it('lays out zones without changing connection security information',()=>{const model=sortingStation();const laidOut=autoLayout(model);expect(laidOut.interfaces).toEqual(model.interfaces);expect(laidOut.zones[1].x).not.toBe(model.zones[1].x);expect(model.zones[1].x).toBe(370);});
  it('creates a station, supports undo/redo and preserves local input on conflicts',async()=>{const wrapper=await mountStudio();await button(wrapper,'Sorting station example').trigger('click');await nextTick();expect(wrapper.text()).toContain('9 assets');await button(wrapper,'↶ Undo').trigger('click');expect(wrapper.text()).toContain('0 assets');await button(wrapper,'↷ Redo').trigger('click');expect(wrapper.text()).toContain('9 assets');vi.mocked(systemRiskService.save).mockRejectedValue(new Error('Baseline changed; reload before saving.'));await button(wrapper,'Save model').trigger('click');await flushPromises();expect(wrapper.text()).toContain('Baseline changed');expect(wrapper.text()).toContain('9 assets');wrapper.unmount();});
  it('renders approved diagrams without permitting edits',async()=>{vi.mocked(riskAssessmentService.get).mockResolvedValue({id:'assessment',product_id:'station',product_release_id:'release',title:'Station',status:'approved'} as any);const wrapper=await mountStudio();expect(wrapper.text()).toContain('This assessment is locked');expect(button(wrapper,'Sorting station example').attributes('disabled')).toBeDefined();expect(wrapper.findComponent(SystemModelCanvas).props('readonly')).toBe(true);wrapper.unmount();});
  it('creates connections through ports and exposes keyboard selection',async()=>{const wrapper=mount(SystemModelCanvas,{props:{model:sortingStation(),selection:null,tool:'connect:control'}});const ports=wrapper.findAll('.port');await ports[0].trigger('pointerdown');await ports[2].trigger('pointerdown');expect(wrapper.emitted('connect')?.[0]).toEqual(['MES','MAINT','control']);await wrapper.find('.asset').trigger('keydown',{key:'Enter'});expect(wrapper.emitted('select')).toBeTruthy();wrapper.unmount();});
  it('records justified exclusions without assigning ratings or creating a risk',async()=>{
    const saved=sortingStation();
    vi.mocked(systemRiskService.get).mockResolvedValue({composition:saved,digest:'saved',catalog_version:'system-architecture-2',candidates:[],blockers:[],sources_stale:false,sources:null,approved_snapshot:null});
    const wrapper=await mountStudio();
    const finding={key:'interface:commands:commands',title:'Command protection',severity:'high',explanation:'Authorization is unknown.',recommendation:'Verify command authorization.',instance_keys:['PLC'],interface_keys:['commands'],zone_keys:[],boundary_keys:[],rule:'ARC-07',analysis_version:'architecture-1'};
    await button(wrapper,'Analyze system →').trigger('click');await flushPromises();
    wrapper.findComponent(SystemModelAnalysis).vm.$emit('exclude',finding);await nextTick();
    await wrapper.get('.risk-dialog textarea').setValue('This interface is physically absent in the supplied configuration.');
    await wrapper.get('.risk-dialog form').trigger('submit');await flushPromises();
    expect(riskItemService.create).not.toHaveBeenCalled();
    expect(wrapper.text()).toContain('Review decision recorded locally');
    vi.mocked(systemRiskService.save).mockResolvedValue({composition:saved,digest:'next',catalog_version:'system-architecture-2',candidates:[],blockers:[],sources_stale:false,sources:null,approved_snapshot:null});
    await button(wrapper,'Save model').trigger('click');await flushPromises();
    expect(systemRiskService.save).toHaveBeenCalledWith('assessment',expect.objectContaining({coverage:expect.arrayContaining([expect.objectContaining({disposition:'excluded',risk_item_ids:[]})])}),'saved');
    wrapper.unmount();
  });

});

describe('guided graphical workflow',()=>{
  it('moves from modeling to analysis to a concise review without discarding the graph',async()=>{const wrapper=await mountStudio();expect(wrapper.get('[aria-label="System risk assessment workflow"]').text()).toContain('Model');await button(wrapper,'Sorting station example').trigger('click');await nextTick();await button(wrapper,'Analyze system →').trigger('click');await flushPromises();expect(wrapper.get('.step-heading').text()).toContain('Find integration risks');expect(systemRiskService.analyze).toHaveBeenCalled();await button(wrapper,'Review risks →').trigger('click');expect(wrapper.find('.review-panel').exists()).toBe(true);await wrapper.findAll('.workflow button')[0].trigger('click');expect(wrapper.text()).toContain('9 assets');wrapper.unmount();});
  it('preserves the source coverage key when drafting a component suggestion',async()=>{vi.mocked(systemRiskService.get).mockResolvedValue({composition:sortingStation(),digest:'saved',catalog_version:'system-architecture-2',candidates:[],blockers:[],sources_stale:false,sources:null,approved_snapshot:null});const wrapper=await mountStudio();await button(wrapper,'Analyze system →').trigger('click');await flushPromises();const finding={key:'assessment:PLC:risk',coverage_key:'assessment:PLC:risk',title:'Component source risk',severity:'medium',explanation:'Program tampering',recommendation:'Constrain programming',instance_keys:['PLC'],interface_keys:[],zone_keys:[],boundary_keys:[],rule:'component-risk-1',analysis_version:'component-risk-1',source_assessment_id:'source',source_risk_id:'risk'};wrapper.findComponent(SystemModelAnalysis).vm.$emit('exclude',finding);await nextTick();await wrapper.get('.risk-dialog textarea').setValue('The device has no applicable programming interface in this documented configuration.');await wrapper.get('.risk-dialog form').trigger('submit');await flushPromises();vi.mocked(systemRiskService.save).mockRejectedValue(new Error('Inspect payload'));await button(wrapper,'Save model').trigger('click');await flushPromises();expect(systemRiskService.save).toHaveBeenCalledWith('assessment',expect.objectContaining({coverage:expect.arrayContaining([expect.objectContaining({key:'assessment:PLC:risk'})])}),'saved');wrapper.unmount();});
});

describe('diagram navigation',()=>{
  it('focuses an asset without changing its model or security properties',async()=>{const model=sortingStation(),before=JSON.stringify(model);const wrapper=mount(SystemModelCanvas,{props:{model,selection:null,tool:'select',readonly:false,highlightedNodes:[],highlightedInterfaces:[],disabledInterfaces:[],mode:null,riskOverlay:'none',riskMap:{}}});const previous=wrapper.get('svg.diagram').attributes('viewBox');(wrapper.vm as any).focusNode('PLC');await flushPromises();expect(wrapper.get('svg.diagram').attributes('viewBox')).not.toBe(previous);expect(JSON.stringify(model)).toBe(before);wrapper.unmount();});
});

describe('review verification status', () => {
  it.each([
    { evidence: [], changed: false, sourcesChanged: false, residual: 'Unverified', status: 'Needs evidence' },
    { evidence: ['proof'], changed: true, sourcesChanged: false, residual: 'Unverified', status: 'Needs evidence' },
    { evidence: ['proof'], changed: false, sourcesChanged: false, residual: 'low', status: 'Verified' },
    { evidence: ['proof'], changed: false, sourcesChanged: true, residual: 'Unverified', status: 'Needs evidence' },
  ])('shows $status for evidence=$evidence, baseline changed=$changed, sources changed=$sourcesChanged', async ({ evidence, changed, sourcesChanged, residual, status }) => {
    vi.mocked(systemRiskService.get).mockResolvedValue({ composition: sortingStation(), digest: 'saved', catalog_version: 'system-architecture-2', candidates: [], blockers: [], sources_stale: false, sources: null, approved_snapshot: null });
    vi.mocked(riskItemService.listByAssessment).mockResolvedValue([{
      id: 'risk', title: 'Unexpected motion', risk_level: 'high', residual_risk_level: 'low',
      system_review: { instance_keys: ['PLC'], controls_verified: true, verification_revision_ids: evidence },
    } as any]);
    vi.mocked(systemRiskService.analyze).mockResolvedValue({ baseline_changed: changed, sources_changed: sourcesChanged, simulation: false, metrics: { exposure_paths: 0 }, findings: [], limits: [], paths: [], influences: [], crossings: [] } as any);
    const wrapper = await mountStudio();
    await button(wrapper, 'Analyze system →').trigger('click');
    await flushPromises();
    await button(wrapper, 'Review risks →').trigger('click');
    const cells = wrapper.findAll('.review-panel tbody td');
    expect(cells[2].text()).toBe(residual);
    expect(cells[3].text()).toBe(status);
    expect(wrapper.findComponent(SystemModelCanvas).props('verificationCurrent')).toBe(!changed && !sourcesChanged);
    wrapper.unmount();
  });
});

async function fillOwnRisk(wrapper: ReturnType<typeof mount>) {
  const dialog = wrapper.get('.risk-dialog');
  await dialog.get('input').setValue('Unexpected motion after restore');
  const textareas = dialog.findAll('textarea');
  for (const [index, value] of ['A stale backup changes drive limits.', 'Unexpected motion may injure an operator.', 'Restore controls are unconfirmed.', 'Block restart until configuration checks pass; test a stale restore.'].entries()) {
    await textareas[index].setValue(value);
  }
  for (const select of dialog.findAll('select')) await select.setValue('high');
}
function savedStudio() {
  const model = sortingStation();
  vi.mocked(systemRiskService.get).mockResolvedValue({ composition: model, digest: 'saved', catalog_version: 'system-architecture-2', candidates: [], blockers: [], sources_stale: false, sources: null, approved_snapshot: null });
  return model;
}

describe('practical model-to-risk workflow', () => {
  it('starts with real scope inputs and basic components rather than saved example text', async () => {
    const wrapper = await mountStudio();
    expect(emptyModel().intended_purpose).toBe('');
    expect(wrapper.get('.scope-reminder').text()).toContain('Define system');
    expect(wrapper.get('.library nav .active').text()).toBe('Basic');
    wrapper.findComponent(ComponentLibraryPanel).vm.$emit('add', 'plc');
    await nextTick();
    expect(button(wrapper, 'Analyze system →').attributes('disabled')).toBeDefined();
    expect(button(wrapper, 'Save model').attributes('disabled')).toBeDefined();
    await button(wrapper, 'Define system').trigger('click');
    const purpose = wrapper.get('textarea[placeholder="What does this product do, and what must it protect?"]');
    expect((purpose.element as HTMLTextAreaElement).value).toBe('');
    await purpose.setValue('Package products while protecting motion control.');
    await wrapper.get('textarea[placeholder="What is included, what is external, and who integrates it?"]').setValue('Integrator supplies controller and drive; enterprise network is external.');
    await wrapper.get('textarea[placeholder="Where is it used? Include access, dependencies and expected service life."]').setValue('Factory, authorised onsite service, support duration to be confirmed.');
    expect(wrapper.find('.scope-reminder').exists()).toBe(false);
    expect(button(wrapper, 'Analyze system →').attributes('disabled')).toBeUndefined();
    expect(systemRiskService.save).not.toHaveBeenCalled();
    wrapper.unmount();
  });

  it('keeps new exposure declarations unknown and preserves existing declarations', () => {
    expect(newComponent('external', 'EXT', 'zone', { x: 0, y: 0 }).internet_exposed).toBe('unknown');
    const model = sortingStation();
    model.components[0].internet_exposed = 'yes';
    expect(normalizeModel(model).components[0].internet_exposed).toBe('yes');
  });

  it.each(['component', 'interface', 'system'])('saves a user-authored %s risk without creating a fake analysis decision', async scope => {
    const model = savedStudio();
    const wrapper = await mountStudio();
    if (scope !== 'system') {
      wrapper.findComponent(SystemModelCanvas).vm.$emit('select', scope, scope === 'component' ? 'PLC' : 'motion');
      await nextTick();
    }
    await button(wrapper, 'Add risk').trigger('click');
    expect((wrapper.get('.risk-dialog input').element as HTMLInputElement).value).toBe('');
    expect(wrapper.findAll('.risk-dialog select').every(select => (select.element as HTMLSelectElement).value === '')).toBe(true);
    expect((wrapper.get('.risk-dialog textarea').element as HTMLTextAreaElement).value).toBe('');
    await fillOwnRisk(wrapper);
    vi.mocked(riskItemService.create).mockResolvedValue({ id: 'manual-risk' } as any);
    await wrapper.get('.risk-dialog form').trigger('submit');
    await flushPromises();
    const payload = vi.mocked(riskItemService.create).mock.calls[0][0];
    expect(payload.description).toBe('User-authored system risk scoped to the saved model.');
    expect(payload.system_review).toMatchObject({
      instance_keys: scope === 'component' ? ['PLC'] : scope === 'interface' ? ['PLC', 'DRIVE'] : model.components.map(c => c.key),
      interface_keys: scope === 'interface' ? ['motion'] : [], controls_verified: false, verification_revision_ids: [],
    });
    expect(payload.residual_risk_level).toBeUndefined();
    expect(systemRiskService.save).not.toHaveBeenCalled();
    expect(wrapper.findComponent(SystemModelCanvas).props('model').coverage).toEqual(model.coverage);
    expect(wrapper.text()).toContain('Risk saved.');
    wrapper.unmount();
  });

  it('keeps the risk form when saving the edited model fails', async () => {
    savedStudio();
    const wrapper = await mountStudio();
    wrapper.findComponent(SystemModelCanvas).props('model').components[0].name = 'Edited component';
    await nextTick();
    await button(wrapper, 'Add risk').trigger('click');
    await fillOwnRisk(wrapper);
    vi.mocked(systemRiskService.save).mockRejectedValue(new Error('Baseline conflict'));
    await wrapper.get('.risk-dialog form').trigger('submit');
    await flushPromises();
    expect(riskItemService.create).not.toHaveBeenCalled();
    expect(wrapper.get('.risk-dialog [role="alert"]').text()).toContain('Save the current design');
    expect((wrapper.get('.risk-dialog input').element as HTMLInputElement).value).toBe('Unexpected motion after restore');
    wrapper.unmount();
  });
});

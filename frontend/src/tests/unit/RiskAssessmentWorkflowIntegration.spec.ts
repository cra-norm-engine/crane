import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { flushPromises, mount } from '@vue/test-utils';
import RiskAssessmentDetailView from '@/views/RiskAssessmentDetailView.vue';
import RiskAssessmentWorkflow from '@/components/RiskAssessmentWorkflow.vue';
import { riskAssessmentService } from '@/services/risk-assessment-service';
import { riskItemService } from '@/services/risk-item-service';
import type { RiskAssessmentDetailRead } from '@/types/risk-assessment';
import type { RiskItemRead } from '@/types/risk-item';

vi.mock('vue-router', async importOriginal => ({ ...await importOriginal<typeof import('vue-router')>(), useRoute: () => ({ params: { assessmentId: 'assessment' } }), useRouter: () => ({ push: vi.fn() }) }));
vi.mock('@/services/product-release-service', () => ({ productReleaseService: { list: async () => [] } }));
vi.mock('@/services/system-risk-service', () => ({ systemRiskService: { get: async () => ({ composition: null, candidates: [], blockers: [], sources_stale: false }) } }));
vi.mock('@/services/requirement-mapping-service', () => ({ requirementMappingService: { releaseMatrix: async () => [] } }));
vi.mock('@/services/user-service', () => ({ userService: { listSummary: async () => [] } }));
vi.mock('@/services/product-service', () => ({ productService: { list: async () => [] } }));
vi.mock('@/services/risk-item-service', () => ({ riskItemService: { listByAssessment: vi.fn(), update: vi.fn() } }));
vi.mock('@/services/risk-assessment-service', () => ({ riskAssessmentService: { get: vi.fn(), update: vi.fn() } }));
const assessment = { id: 'assessment', product_id: 'product', product_release_id: null, status: 'draft', title: 'Assessment', methodology: 'STRIDE', summary: 'Existing evidence', created_at: '2026-12-14', updated_at: '2026-12-14' } as RiskAssessmentDetailRead;
const risk = { id: 'risk', risk_assessment_id: 'assessment', title: 'Replay', description: 'Risk context', threat_scenario: 'Replay without nonce', asset_affected: 'Unlock command', likelihood: 'high', impact: 'high', risk_level: 'high', mitigation_plan: 'Challenge response', residual_risk_level: null, status: 'open', owner_user_id: null } as RiskItemRead;
beforeEach(() => {
  vi.resetAllMocks();
  vi.mocked(riskAssessmentService.get).mockResolvedValue(assessment);
  vi.mocked(riskAssessmentService.update).mockResolvedValue(assessment);
  vi.mocked(riskItemService.listByAssessment).mockResolvedValue([risk]);
  vi.mocked(riskItemService.update).mockResolvedValue(risk);
  vi.spyOn(Element.prototype, 'scrollIntoView').mockImplementation(() => {});
  vi.stubGlobal('matchMedia', () => ({ matches: true }));
});
afterEach(() => { vi.restoreAllMocks(); vi.unstubAllGlobals(); document.body.innerHTML = ''; });
async function render() {
  const wrapper = mount(RiskAssessmentDetailView, { attachTo: document.body, global: { stubs: { SystemRiskAssessment: { template: '<details data-risk-verification="risk"><summary>Verify replay</summary></details>' }, RouterLink: { template: '<a><slot /></a>' } } } });
  await flushPromises(); return wrapper;
}

describe('practical workflow tool shortcuts', () => {
  it('reveals records and opens the specific risk verification', async () => {
    const wrapper = await render();
    const guide = wrapper.getComponent(RiskAssessmentWorkflow);
    const details = wrapper.get('#assessment-methodology').element as HTMLDetailsElement;
    guide.vm.$emit('open-tool', 'methodology'); await flushPromises();
    expect(details.open).toBe(true);
    expect(document.activeElement).toBe(details.querySelector('summary'));
    guide.vm.$emit('verify-risk', 'risk'); await flushPromises();
    expect((wrapper.get('[data-risk-verification="risk"]').element as HTMLDetailsElement).open).toBe(true);
    expect(document.activeElement?.textContent).toBe('Verify replay');
    wrapper.unmount();
  });
  it('opens the actual methodology editor and persists its change', async () => {
    const wrapper = await render();
    wrapper.getComponent(RiskAssessmentWorkflow).vm.$emit('open-tool', 'edit-methodology'); await flushPromises();
    expect(document.activeElement?.id).toBe('assessment-method-input');
    await wrapper.get('#assessment-method-input').setValue('Defined qualitative method');
    await wrapper.get('.modal-form').trigger('submit'); await flushPromises();
    expect(riskAssessmentService.update).toHaveBeenCalledWith('assessment', expect.objectContaining({ methodology: 'Defined qualitative method' }));
    expect(wrapper.find('.modal-form').exists()).toBe(false);
    wrapper.unmount();
  });
  it('edits the selected saved risk instead of creating a second risk', async () => {
    const wrapper = await render();
    wrapper.getComponent(RiskAssessmentWorkflow).vm.$emit('edit-risk', 'risk'); await flushPromises();
    const selects = wrapper.findAll('#assessment-risk-register .form-grid select');
    await selects[0].setValue('critical');
    await wrapper.get('#assessment-risk-register .form-grid').trigger('submit'); await flushPromises();
    expect(riskItemService.update).toHaveBeenCalledWith('risk', expect.objectContaining({ likelihood: 'critical', title: 'Replay' }));
    wrapper.unmount();
  });
  it('keeps approved assessment records locked', async () => {
    vi.mocked(riskAssessmentService.get).mockResolvedValue({ ...assessment, status: 'approved' });
    const wrapper = await render();
    const guide = wrapper.getComponent(RiskAssessmentWorkflow);
    guide.vm.$emit('edit-risk', 'risk'); guide.vm.$emit('open-tool', 'edit-methodology'); await flushPromises();
    expect(wrapper.find('.modal-form').exists()).toBe(false);
    expect(wrapper.find('#assessment-risk-register .form-grid').exists()).toBe(false);
    expect(guide.get('.stage-records fieldset').attributes('disabled')).toBeDefined();
    wrapper.unmount();
  });
});

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { enableAutoUnmount, mount } from '@vue/test-utils';
import { createMemoryHistory, createRouter } from 'vue-router';
import RiskAssessmentWorkflow from '@/components/RiskAssessmentWorkflow.vue';
import { riskWorkflowSteps, riskTreatmentOptions } from '@/data/risk-workflow';
import { riskAssessmentService } from '@/services/risk-assessment-service';
import { emptyRiskWorkflow } from '@/types/risk-workflow';
import type { RiskAssessmentDetailRead } from '@/types/risk-assessment';


vi.mock('@/services/risk-assessment-service', () => ({ riskAssessmentService: { update: vi.fn(), get: vi.fn() } }));
beforeEach(() => vi.clearAllMocks());
enableAutoUnmount(afterEach);

const assessment = { id: 'assessment', product_id: 'product', product_release_id: 'release', status: 'draft' } as RiskAssessmentDetailRead;
function render(props = assessment) {
  const router = createRouter({ history: createMemoryHistory(), routes: [
    { name: 'system-modeler', path: '/risk-assessments/:assessmentId/model', component: {} },
    { name: 'product-detail', path: '/products/:productId', component: {} },
    { name: 'annex-matrix', path: '/annex-matrix', component: {} },
    { name: 'vulnerability-handling', path: '/vulnerability-handling', component: {} },
  ] });
  return mount(RiskAssessmentWorkflow, { props: { assessment: props }, global: { plugins: [router] } });
}
const button = (wrapper: ReturnType<typeof render>, label: string) => wrapper.findAll('button').find(b => b.text() === label)!;
const stage = (wrapper: ReturnType<typeof render>, key: string) => wrapper.get(`[data-stage="${key}"]`);
const heading = (wrapper: ReturnType<typeof render>) => wrapper.get('.step-content h2').text();
afterEach(() => vi.restoreAllMocks());

describe('risk management flowchart', () => {
  it('renders the complete twelve-node flowchart, assessment group and both feedback loops', () => {
    const wrapper = render();
    expect(wrapper.text()).toContain('October 2025 draft');
    expect(wrapper.get('svg[role="group"]').attributes('viewBox')).toBe('0 0 450 830');
    expect(wrapper.findAll('.flow-node[role="button"]')).toHaveLength(12);
    expect(wrapper.get('.assessment-group').element.tagName).toBe('rect');
    expect(wrapper.findAll('.flow').length).toBeGreaterThan(10);
    expect(wrapper.findAll('.feedback-loop').map(p => p.attributes('d'))).toEqual(['M70 630H42Q30 630 30 618V485Q30 473 42 473H56', 'M370 782H396Q410 782 410 768V182Q410 168 396 168H370']);
    expect(wrapper.text()).toContain('Reassess');
    expect(wrapper.text()).toContain('Review & update');
    expect(heading(wrapper)).toBe('Product context');
    expect(wrapper.get('[aria-current="step"]').attributes('data-stage')).toBe('context');
    for (const details of wrapper.findAll('.guidance-details, .source-details')) expect((details.element as HTMLDetailsElement).open).toBe(false);
  });

  it('shows all source content for every node, including the three opening nodes and assessment guidance', async () => {
    const wrapper = render();
    expect(riskWorkflowSteps.map(s => s.key).slice(0, 3)).toEqual(['cra', 'requirements', 'elements']);
    for (const step of riskWorkflowSteps) {
      await stage(wrapper, step.key).trigger('click');
      expect(heading(wrapper)).toBe(step.graph.labels[0]);
      const content = wrapper.get('.step-content').text();
      for (const text of [step.description, ...step.inputs, ...step.requirements, ...step.outputs, step.example, ...step.mistakes, step.assessment]) expect(content).toContain(text);
      expect(wrapper.get('[aria-current="step"]').attributes('data-stage')).toBe(step.key);
    }
    await wrapper.get('[aria-label="Next stage"]').trigger('click');
    expect(heading(wrapper)).toBe('CRA requirements');
    await wrapper.get('[aria-label="Previous stage"]').trigger('click');
    expect(heading(wrapper)).toBe('Monitoring & review');
  });

  it('keeps reference content optional and collapses it when changing stages', async () => {
    const wrapper = render();
    const reference = wrapper.get('.guidance-details').element as HTMLDetailsElement;
    reference.open = true;
    expect(reference.open).toBe(true);
    await stage(wrapper, 'criteria').trigger('click');
    expect((wrapper.get('.guidance-details').element as HTMLDetailsElement).open).toBe(false);
    expect(wrapper.get('.step-summary').text()).toBe('Set the method and acceptance criteria before scoring.');
    expect(wrapper.get('.deliverable').text()).toContain('Methodology and acceptance criteria');
  });

  it('supports Enter, Space and arrow-key traversal of the actual SVG nodes', async () => {
    const wrapper = render();
    await stage(wrapper, 'criteria').trigger('keydown', { key: 'Enter' });
    expect(heading(wrapper)).toBe('Acceptance criteria');
    await stage(wrapper, 'assets').trigger('keydown', { key: ' ' });
    expect(heading(wrapper)).toBe('Assets & objectives');
    await stage(wrapper, 'assets').trigger('keydown', { key: 'ArrowRight' });
    expect(heading(wrapper)).toBe('Threat identification');
    await stage(wrapper, 'cra').trigger('keydown', { key: 'ArrowLeft' });
    expect(heading(wrapper)).toBe('Monitoring & review');
  });

  it('opens the existing tools and maintains assessment and release scope', async () => {
    const wrapper = render();
    await stage(wrapper, 'requirements').trigger('click');
    expect(wrapper.get('a[href^="/annex-matrix"]').attributes('href')).toBe('/annex-matrix?product_id=product&release_id=release');
    await stage(wrapper, 'context').trigger('click');
    expect(wrapper.find('a[href="/risk-assessments/assessment/model"]').exists()).toBe(true);
    await stage(wrapper, 'criteria').trigger('click');
    await button(wrapper, 'Edit methodology').trigger('click');
    await stage(wrapper, 'threats').trigger('click');
    await button(wrapper, 'Risk register').trigger('click');
    await stage(wrapper, 'treatment').trigger('click');
    await button(wrapper, 'Review controls').trigger('click');
    expect(wrapper.emitted('open-tool')).toEqual([['edit-methodology'], ['register'], ['review']]);
    await stage(wrapper, 'communication').trigger('click');
    expect(wrapper.get('a[href="/products/product"]').text()).toBe('Product docs');
    await stage(wrapper, 'requirements').trigger('click');
    expect(wrapper.find('a[href="/vulnerability-handling"]').exists()).toBe(true);
  });

  it('supports feedback loops on approved assessments without editing them', async () => {
    const wrapper = render({ ...assessment, status: 'approved', product_release_id: null });
    await stage(wrapper, 'requirements').trigger('click');
    expect(wrapper.get('a[href^="/annex-matrix"]').attributes('href')).toBe('/annex-matrix?product_id=product');
    await stage(wrapper, 'context').trigger('click');
    expect(heading(wrapper)).toBe('Product context');
    await stage(wrapper, 'treatment').trigger('click');
    await button(wrapper, '↶ Reassess').trigger('click');
    expect(heading(wrapper)).toBe('Risk estimation');
    await stage(wrapper, 'monitoring').trigger('click');
    await button(wrapper, '↶ Revisit context').trigger('click');
    expect(heading(wrapper)).toBe('Product context');
    expect(wrapper.emitted('open-tool')).toBeUndefined();
  });

  it('restores interactive estimation and evaluation matrices without changing saved ratings', async () => {
    const wrapper = render();
    await stage(wrapper, 'estimation').trigger('click');
    expect(wrapper.findAll('.matrix-cell')).toHaveLength(16);
    expect(wrapper.get('.visual-result').text()).toContain('9 · High');
    await wrapper.get('button[aria-label="Rare (1) × Minor (1) = 1"]').trigger('click');
    expect(wrapper.get('.visual-result').text()).toContain('1 · Low');
    await wrapper.get('button[aria-label="Almost certain (4) × Severe (4) = 16"]').trigger('click');
    expect(wrapper.get('.visual-result').text()).toContain('16 · Critical');
    await stage(wrapper, 'evaluation').trigger('click');
    expect(wrapper.get('.visual-result').text()).toContain('6 / 16 need treatment');
    expect(wrapper.get('.visual-result').text()).toContain('Score 9 · Treat');
    await wrapper.get('input[type="range"]').setValue(9);
    expect(wrapper.get('.visual-result').text()).toContain('3 / 16 need treatment');
    expect(wrapper.get('.visual-result').text()).toContain('Accept with rationale');
    expect(wrapper.findAll('.needs-treatment')).toHaveLength(3);
    await wrapper.get('input[type="range"]').setValue(15);
    expect(wrapper.findAll('.needs-treatment')).toHaveLength(1);
    expect(wrapper.text()).toContain('Demo');
    // Returning to a node resets its educational controls, as in the supplied explorer.
    await stage(wrapper, 'estimation').trigger('click');
    expect(wrapper.get('.visual-result').text()).toContain('9 · High');
    expect(wrapper.props('assessment')).toEqual(assessment);
  });

  it('restores every treatment option and the visual chains', async () => {
    const wrapper = render();
    await stage(wrapper, 'context').trigger('click');
    expect(wrapper.findAll('.visual-chain li').map(li => li.text())).toEqual(['IPRFU', 'Functions', 'Operational environment', 'Architecture overview', 'User description']);
    await stage(wrapper, 'treatment').trigger('click');
    const options = wrapper.findAll('.treatment-ladder button');
    expect(options.map(b => b.text())).toEqual(['1 · Avoid', '2 · Mitigate', '3 · Accept', '4 · Transfer']);
    for (let index = 0; index < options.length; index++) {
      await options[index].trigger('click');
      expect(wrapper.get('.visual-details p').text()).toBe(riskTreatmentOptions[index].description);
      expect((wrapper.get('.visual-details').element as HTMLDetailsElement).open).toBe(false);
      expect(options[index].attributes('aria-pressed')).toBe('true');
    }
  });

  it('saves process records across stages using the current digest', async () => {
    const wrapper = render();
    await wrapper.get('textarea[placeholder^="Use beyond"]').setValue('Shared credentials');
    await stage(wrapper, 'criteria').trigger('click');
    await wrapper.get('textarea[placeholder^="Which risks"]').setValue('High risks require treatment.');
    const record = { ...emptyRiskWorkflow(), foreseeable_use: 'Shared credentials', acceptance_criteria: 'High risks require treatment.' };
    vi.mocked(riskAssessmentService.update).mockResolvedValue({ ...assessment, workflow_json: record, workflow_digest: 'a'.repeat(64) });
    await wrapper.get('.stage-records').trigger('submit');
    await import('@vue/test-utils').then(module => module.flushPromises());
    expect(riskAssessmentService.update).toHaveBeenCalledWith('assessment', { workflow_json: record, workflow_expected_digest: null });
    expect(wrapper.emitted('saved')).toEqual([[]]);
    expect(wrapper.text()).toContain('Records saved.');
  });

  it('preserves edits on conflicts and leaves approved process records locked', async () => {
    const wrapper = render();
    await wrapper.get('textarea[placeholder^="Use beyond"]').setValue('Keep this edit');
    vi.mocked(riskAssessmentService.update).mockRejectedValue(new Error('Workflow records changed. Reload before saving.'));
    await wrapper.get('.stage-records').trigger('submit');
    await import('@vue/test-utils').then(module => module.flushPromises());
    expect(wrapper.get('[role="alert"]').text()).toContain('Workflow records changed');
    expect((wrapper.get('textarea[placeholder^="Use beyond"]').element as HTMLTextAreaElement).value).toBe('Keep this edit');
    const locked = render({ ...assessment, status: 'approved' });
    expect(locked.get('.stage-records fieldset').attributes('disabled')).toBeDefined();
    expect(locked.find('.record-actions button[type="submit"]').exists()).toBe(false);
  });

  it('brings details into view on mobile and respects reduced motion', async () => {
    const scroll = vi.spyOn(Element.prototype, 'scrollIntoView').mockImplementation(() => {});
    vi.spyOn(window, 'matchMedia').mockImplementation(query => ({ matches: ['(max-width: 1100px)', '(prefers-reduced-motion: reduce)'].includes(query) } as MediaQueryList));
    const wrapper = render();
    await stage(wrapper, 'context').trigger('click');
    expect(scroll).toHaveBeenCalledWith({ behavior: 'instant', block: 'start' });
  });
});

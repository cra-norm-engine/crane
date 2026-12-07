import { describe, expect, it } from 'vitest';
import { mount } from '@vue/test-utils';
import SystemModelAnalysis from '@/components/SystemModelAnalysis.vue';
import { sortingStation } from '@/utils/system-modeler';

function setup() {
  const model = sortingStation();
  model.coverage = [{ key: 'risk-0', disposition: 'assessed', rationale: 'Linked to system risk', risk_item_ids: ['system-risk'] }];
  const suggestions = Array.from({ length: 7 }, (_, index) => ({
    key: `risk-${index}`, title: `Risk ${index}`, scenario: 'Detailed source scenario',
    instance_keys: ['PLC', 'DRIVE'], interface_keys: ['motion'], path: ['PLC', 'DRIVE'],
    mode: 'normal', priority: index === 0 || index === 6 ? 'high' : 'medium',
    origin: 'component_propagation', mitigation_suggestion: 'Restrict commands',
    source_assessment_id: 'source', source_assessment_title: 'Controller assessment',
    source_assessment_status: 'draft', source_risk_id: `source-${index}`, rule_version: 'component-risk-1',
  }));
  const analysis = {
    simulation: false, metrics: { exposure_paths: 1 }, limits: [], candidates: [],
    paths: [{ source: 'PLC', target: 'DRIVE', instance_keys: ['PLC', 'DRIVE'], interface_keys: ['motion'] }],
    influences: [], crossings: [], reachability: {},
    component_risks: { suggestions, propagation_returned: 7, propagation_total: 7, truncated: false },
    findings: ['info', 'medium', 'high'].map(severity => ({
      key: severity, title: `${severity} check`, severity, explanation: 'Supporting reason',
      recommendation: 'Verify the control', instance_keys: ['PLC'], interface_keys: ['motion'],
      rule: 'ARC-07', analysis_version: 'architecture-1',
    })),
  } as any;
  return mount(SystemModelAnalysis, {
    props: { model, analysis, busy: false, stale: false, error: '', readonly: false, mode: null, disabledInterfaces: [], baselinePaths: null },
    global: { stubs: { RouterLink: { template: '<a><slot/></a>' } } },
  });
}

const tab = (wrapper: ReturnType<typeof setup>, label: string) => wrapper.findAll('[role="tab"]').find(button => button.text().startsWith(label))!;

describe('focused Analyze workspace', () => {
  it('keeps three primary views and shows five prioritized risks with supporting details collapsed', async () => {
    const wrapper = setup();
    expect(wrapper.findAll('[role="tab"]').map(button => button.text())).toEqual(['Risks 7', 'Key checks 2', 'Paths 1']);
    expect(wrapper.get('.advanced-analysis').attributes('open')).toBeUndefined();
    expect(wrapper.find('.matrix-wrap').exists()).toBe(false);
    expect(wrapper.findAll('.suggestion')).toHaveLength(5);
    expect(wrapper.get('.suggestion .finding-title').text()).toContain('Risk 6');
    const first = wrapper.get('.suggestion');
    expect(first.get('.finding-details').attributes('open')).toBeUndefined();
    expect(first.findAll('.card-actions button').map(button => button.text())).toEqual(['Show path', 'Assess risk']);
    await first.get('.card-actions .text-button').trigger('click');
    expect(wrapper.emitted('highlight')?.[0]).toEqual([['PLC', 'DRIVE'], ['motion']]);
    await first.get('.risk-button').trigger('click');
    expect(wrapper.emitted('draft')?.[0][0]).toMatchObject({ coverage_key: 'risk-6', source_assessment_id: 'source' });
    await wrapper.findAll('button').find(button => button.text() === 'Show more risks')!.trigger('click');
    expect(wrapper.findAll('.suggestion')).toHaveLength(7);
    await wrapper.get('.pending-filter input').setValue(true);
    expect(wrapper.findAll('.suggestion')).toHaveLength(6);
    expect(wrapper.findAll('.suggestion').every(card => !card.get('.finding-title').text().includes('Risk 0'))).toBe(true);
    await wrapper.get('[aria-label="Search suggested risks"]').setValue('Risk 3');
    expect(wrapper.findAll('.suggestion')).toHaveLength(1);
    const matrix = wrapper.findAll('.diagnostic')[1];
    (matrix.element as HTMLDetailsElement).open = true;
    await matrix.trigger('toggle');
    expect(wrapper.find('.matrix-wrap').exists()).toBe(true);
    wrapper.unmount();
  });

  it('shows important checks first and keeps informational checks available', async () => {
    const wrapper = setup();
    await tab(wrapper, 'Key checks').trigger('click');
    expect(wrapper.findAll('.finding .finding-title').map(title => title.text())).toEqual(['high checkhigh priority', 'medium checkmedium priority']);
    expect(wrapper.find('.metrics').exists()).toBe(false);
    await wrapper.get('[aria-label="Finding priority"]').setValue('all');
    expect(wrapper.findAll('.finding')).toHaveLength(3);
    await wrapper.setProps({ stale: true });
    expect(wrapper.findAll('.risk-button, .secondary-actions button').every(button => button.attributes('disabled') !== undefined)).toBe(true);
    await wrapper.setProps({ readonly: true });
    expect(wrapper.find('.risk-button').exists()).toBe(false);
    wrapper.unmount();
  });

  it('keeps source-change warnings and simulation reset visible outside advanced analysis', async () => {
    const wrapper = setup();
    await wrapper.setProps({ analysis: { ...wrapper.props('analysis'), simulation: true, sources_changed: true } as any });
    expect(wrapper.findAll('.simulation-note').map(note => note.text()).join(' ')).toContain('Source evidence changed');
    expect(wrapper.find('.risk-button').exists()).toBe(false);
    const reset = wrapper.get('.simulation-note .text-button');
    await reset.trigger('click');
    expect(wrapper.emitted('mode')?.[0]).toEqual([null]);
    expect(wrapper.emitted('isolate')?.[0]).toEqual([[]]);
    await tab(wrapper, 'Paths').trigger('click');
    await wrapper.get('.path-row').trigger('click');
    expect(wrapper.emitted('highlight')?.[0]).toEqual([['PLC', 'DRIVE'], ['motion']]);
    wrapper.unmount();
  });
});

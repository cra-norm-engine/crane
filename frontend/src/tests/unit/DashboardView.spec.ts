import { beforeEach, describe, expect, it, vi } from 'vitest';
import { flushPromises, mount } from '@vue/test-utils';
import { createMemoryHistory, createRouter } from 'vue-router';
import DashboardView from '@/views/DashboardView.vue';
import { dashboardService } from '@/services/dashboard-service';
import { maturityService } from '@/services/maturity-service';
import { useAuthStore } from '@/stores/auth';
import type { DashboardRead } from '@/types/dashboard';

vi.mock('@/services/dashboard-service', () => ({ dashboardService: { get: vi.fn() } }));
vi.mock('@/services/maturity-service', () => ({ maturityService: { list: vi.fn(), get: vi.fn() } }));
function fixture(): DashboardRead {
  return {
    product_summary: { total: 4, in_scope: 3, released: 1 },
    vulnerability_summary: { critical: 0, high: 0, medium: 0, low: 0, total_open: 0, overdue: 0 },
    risk_summary: { total: 0, draft: 0, in_review: 0, approved: 0, archived: 0 },
    task_summary: { total_open: 0, overdue: 0, due_this_week: 0 },
    change_summary: { total_open: 0, action_required: 0, substantial_open: 0 },
    lifecycle_summary: { total_active: 0, expired: 0, expiring_90d: 0, expiring_180d: 0, pending_alerts: 0 },
    upcoming_releases: [], recent_activity: [], compliance_score: 0,
  };
}
async function render() {
  const router = createRouter({ history: createMemoryHistory(), routes: [
    { path: '/', name: 'dashboard', component: DashboardView },
    ...['products', 'vulnerability-handling', 'risk-assessments', 'my-tasks', 'changes', 'lifecycle-notifications', 'maturity'].map(name => ({ path: `/${name}`, name, component: { template: '<div />' } })),
    { path: '/releases/:releaseId', name: 'release-gate', component: { template: '<div />' } },
  ] });
  await router.push('/');
  const wrapper = mount(DashboardView, { attachTo: document.body, global: { plugins: [router] } });
  await flushPromises();
  return { wrapper, router };
}
beforeEach(() => {
  vi.clearAllMocks();
  vi.spyOn(useAuthStore(), 'hasPermission').mockReturnValue(false);
  vi.mocked(dashboardService.get).mockResolvedValue(fixture());
});
describe('Dashboard', () => {
  it('shows actionable priorities only and links directly to a release', async () => {
    const data = fixture();
    data.vulnerability_summary.critical = 2;
    data.task_summary.overdue = 3;
    data.upcoming_releases = [{ id: 'release-1', product_name: 'Example product', display_version: '1.0', system_version: 1, user_version: '1.0', planned_date: '2026-12-15', days_until: 15, release_status: 'draft' }];
    vi.mocked(dashboardService.get).mockResolvedValue(data);
    const { wrapper, router } = await render();
    expect(wrapper.get('h1').text()).toBe('Dashboard');
    expect(wrapper.findAll('.attention-item')).toHaveLength(2);
    expect(wrapper.get('.attention-panel').text()).toContain('Critical vulnerabilities');
    expect(wrapper.get('.attention-panel').text()).not.toContain('Changes awaiting action');
    expect(wrapper.get('a.kpi-card').attributes('href')).toBe('/products');
    await wrapper.get('.release-link').trigger('click');
    await flushPromises();
    expect(router.currentRoute.value.params.releaseId).toBe('release-1');
    wrapper.unmount();
  });
  it('keeps previously loaded data visible when refresh fails, then retries', async () => {
    const { wrapper } = await render();
    expect(wrapper.get('.attention-empty').text()).toContain('No critical or overdue');
    vi.mocked(dashboardService.get).mockRejectedValueOnce(new Error('Offline'));
    await wrapper.findAll('button').find(button => button.text() === 'Refresh')!.trigger('click');
    await flushPromises();
    expect(wrapper.get('[role="alert"]').text()).toContain('Showing the last loaded data');
    expect(wrapper.findAll('a.kpi-card')).toHaveLength(4);
    await wrapper.get('[role="alert"] button').trigger('click');
    await flushPromises();
    expect(wrapper.find('[role="alert"]').exists()).toBe(false);
    wrapper.unmount();
  });
  it('shows a readable maturity score, expandable domains and a direct assessment action', async () => {
    vi.mocked(useAuthStore().hasPermission).mockReturnValue(true);
    const assessment = {
      id: 'assessment-1', title: 'Security review', scope: 'Organization', status: 'in_progress', created_at: '2026-11-30T10:00:00Z',
      results: { overall_score: 2.5, profile: 'Developing', evidence_coverage: 40, domain_scores: { governance: 3 }, complete: false, weak_domains: [], contradictions: [], disclaimer: '' },
      catalog: [{ code: 'G1', domain_code: 'governance', domain: 'Governance and security management', question: 'Question', levels: {} }],
      responses: [], actions: [], evidence_suggestions: {}, history: [],
      attribution: { title: '', creator: '', copyright: '', source_url: '', license: '', license_url: '', changes: '', endorsement: '' },
    };
    vi.mocked(maturityService.list).mockResolvedValue([assessment]);
    vi.mocked(maturityService.get).mockResolvedValue(assessment);
    const { wrapper, router } = await render();
    const card = wrapper.get('.conformance-panel');
    expect(card.get('.maturity-score').text()).toBe('2.5');
    expect(card.get('[role="progressbar"]').attributes('aria-valuenow')).toBe('2.5');
    expect(card.get('.maturity-metrics').text()).toContain('40%');
    expect(card.get('.maturity-profile').text()).toBe('Developing');
    expect(card.get('details').attributes('open')).toBeUndefined();
    expect(card.get('.maturity-domains').text()).toContain('Governance and security management');
    await card.get('.maturity-footer button').trigger('click');
    await flushPromises();
    expect(router.currentRoute.value.query.assessment).toBe('assessment-1');
    wrapper.unmount();
  });
  it('shows an inviting empty state without an empty score graphic', async () => {
    vi.mocked(useAuthStore().hasPermission).mockReturnValue(true);
    vi.mocked(maturityService.list).mockResolvedValue([]);
    const { wrapper } = await render();
    const card = wrapper.get('.conformance-panel');
    expect(card.text()).toContain('Establish your starting point');
    expect(card.find('[role="progressbar"]').exists()).toBe(false);
    expect(card.get('.maturity-footer button').text()).toContain('Start assessment');
    wrapper.unmount();
  });
  it('distinguishes failed maturity loading from an absent assessment', async () => {
    vi.mocked(useAuthStore().hasPermission).mockReturnValue(true);
    vi.mocked(maturityService.list).mockRejectedValue(new Error('Offline'));
    const { wrapper } = await render();
    expect(wrapper.get('.conformance-panel').text()).toContain('Assessment data could not be loaded');
    expect(wrapper.get('.conformance-panel').text()).not.toContain('No maturity assessment');
    wrapper.unmount();
  });
});

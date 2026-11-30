import { beforeEach, describe, expect, it, vi } from 'vitest';
import { flushPromises, mount } from '@vue/test-utils';
import { createMemoryHistory, createRouter } from 'vue-router';
import DeclarationsListView from '@/views/DeclarationsListView.vue';
import { euDeclarationService } from '@/services/eu-declaration-service';
import type { DeclarationSummary, DocStatus } from '@/types/declaration';
vi.mock('@/services/eu-declaration-service', () => ({ euDeclarationService: { list: vi.fn() } }));
function row(id: string, name: string, status: DocStatus): DeclarationSummary {
  return { release_id: id, product_id: `product-${id}`, product_name: name, product_code: `CODE-${id}`, system_version: 1, version_label: '1.0', doc_status: status,
    doc_number: status === 'draft' ? null : `DOC-${id}`, doc_date: null, signatory: status === 'signed' ? 'Alex Reviewer' : null, approved_by: null, approved_at: null, signed_at: status === 'signed' ? '2026-11-30T10:00:00Z' : null };
}
const rows = () => [row('a', 'Zebra device', 'draft'), row('b', 'Alpha software', 'signed'), row('c', 'Beta controller', 'approved')];
async function render() {
  const router = createRouter({ history: createMemoryHistory(), routes: [
    { path: '/', name: 'declarations', component: DeclarationsListView },
    { path: '/release/:releaseId/declaration', name: 'release-declaration', component: { template: '<div />' } },
    { path: '/products', name: 'products', component: { template: '<div />' } },
  ] });
  await router.push('/');
  const wrapper = mount(DeclarationsListView, { attachTo: document.body, global: { plugins: [router] } });
  await flushPromises();
  return { wrapper, router };
}
beforeEach(() => { vi.clearAllMocks(); vi.mocked(euDeclarationService.list).mockResolvedValue(rows()); });
describe('Declarations register', () => {
  it('filters by lifecycle state and search, then restores the full register', async () => {
    const { wrapper } = await render();
    expect(wrapper.findAll('tbody tr')).toHaveLength(3);
    expect(wrapper.get('tbody tr').text()).toContain('Alpha software');
    await wrapper.findAll('.doc-stat')[2].trigger('click');
    expect(wrapper.findAll('tbody tr')).toHaveLength(1);
    expect(wrapper.get('tbody tr').text()).toContain('Beta controller');
    await wrapper.get('[aria-label="Search declarations"]').setValue('does not exist');
    expect(wrapper.text()).toContain('No matching declarations');
    expect(wrapper.find('table').exists()).toBe(false);
    await wrapper.get('.empty-state button').trigger('click');
    expect(wrapper.findAll('tbody tr')).toHaveLength(3);
    await wrapper.get('[aria-label="Search declarations"]').setValue('Alex Reviewer');
    expect(wrapper.findAll('tbody tr')).toHaveLength(1);
    expect(wrapper.get('tbody tr').text()).toContain('DOC-b');
    wrapper.unmount();
  });
  it('sorts without modifying source records and opens the correct release', async () => {
    const data = rows();
    vi.mocked(euDeclarationService.list).mockResolvedValue(data);
    const { wrapper, router } = await render();
    await wrapper.get('[aria-label="Sort declarations"]').setValue('status');
    expect(wrapper.get('tbody tr').text()).toContain('Zebra device');
    expect(data.map(item => item.release_id)).toEqual(['a', 'b', 'c']);
    await wrapper.get('.doc-action-cell a').trigger('click');
    await flushPromises();
    expect(router.currentRoute.value.params.releaseId).toBe('a');
    wrapper.unmount();
  });
  it('shows a persistent error instead of a misleading empty state, then recovers', async () => {
    vi.mocked(euDeclarationService.list).mockRejectedValueOnce(new Error('Offline')).mockResolvedValue(rows());
    const { wrapper } = await render();
    expect(wrapper.get('[role="alert"]').text()).toContain('Could not load');
    expect(wrapper.find('.empty-state').exists()).toBe(false);
    await wrapper.get('[role="alert"] button').trigger('click');
    await flushPromises();
    expect(wrapper.find('[role="alert"]').exists()).toBe(false);
    expect(wrapper.findAll('tbody tr')).toHaveLength(3);
    wrapper.unmount();
  });
  it('offers product inventory navigation when no releases exist', async () => {
    vi.mocked(euDeclarationService.list).mockResolvedValue([]);
    const { wrapper } = await render();
    expect(wrapper.get('.empty-state').text()).toContain('Start with a product release');
    expect(wrapper.get('.empty-state a').attributes('href')).toBe('/products');
    wrapper.unmount();
  });
});

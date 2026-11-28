import { beforeEach, describe, expect, it, vi } from 'vitest';
import { flushPromises, mount } from '@vue/test-utils';
import { reactive } from 'vue';
import ProductDetailView from '@/views/ProductDetailView.vue';
import { apiClient } from '@/services/api';
import { useAuthStore } from '@/stores/auth';
const route = reactive({ hash: '' });
vi.mock('vue-router', async original => ({ ...await original<typeof import('vue-router')>(), useRoute: () => route, useRouter: () => ({ push: vi.fn() }) }));
vi.mock('@/services/api', () => ({ apiClient: { get: vi.fn() } }));
beforeEach(() => {
  route.hash = '';
  vi.spyOn(useAuthStore(), 'hasPermission').mockReturnValue(false);
  HTMLElement.prototype.scrollIntoView = vi.fn();
  vi.mocked(apiClient.get).mockImplementation(async url => ({ data: url === '/products/demo' ? {
    id: 'demo', name: 'Demo product', product_code: 'DEMO', manufacturer_name: 'Example', product_type: 'Software',
    scope_status: 'undecided', current_classification: 'normal', lifecycle_status: 'active', product_type_class: 'type1_software', conformity_route: 'undecided',
    intended_use: 'Intended purpose. '.repeat(40), description: 'Description', updated_at: '2026-11-28T10:00:00Z', releases: [], child_products: [], remote_processing_elements: [],
  } : [] }));
});
const options = { attachTo: document.body, props: { productId: 'demo' }, global: { stubs: { RouterLink: { template: '<a><slot /></a>' }, RelatedTasksPanel: true, AuditTimeline: true } } };
describe('Product workspace navigation', () => {
  it('shows a focused overview and switches sections while preserving product context', async () => {
    const wrapper = mount(ProductDetailView, options);
    await flushPromises();
    expect(wrapper.get('[data-guide="product-information"]').isVisible()).toBe(true);
    expect(wrapper.get('#releases').isVisible()).toBe(false);
    const nav = wrapper.get('nav[aria-label="Product sections"]');
    expect(nav.text()).not.toContain('Activity');
    await nav.findAll('button')[1].trigger('click');
    expect(wrapper.get('#releases').isVisible()).toBe(true);
    expect(wrapper.get('#support-periods').isVisible()).toBe(true);
    expect(wrapper.get('[data-guide="product-information"]').isVisible()).toBe(false);
    expect(wrapper.get('.pd-title').text()).toBe('Demo product');
    await nav.findAll('button')[2].trigger('click');
    expect(wrapper.get('#remote-processing').isVisible()).toBe(true);
    wrapper.unmount();
  });
  it('reveals deep-linked sections', async () => {
    route.hash = '#support-periods';
    const wrapper = mount(ProductDetailView, options);
    await flushPromises();
    expect(wrapper.get('#support-periods').isVisible()).toBe(true);
    route.hash = '#remote-processing';
    await flushPromises();
    expect(wrapper.get('#remote-processing').isVisible()).toBe(true);
    expect(wrapper.get('#support-periods').isVisible()).toBe(false);
    wrapper.unmount();
  });
});

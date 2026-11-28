import { describe, expect, it, vi } from 'vitest';
import { flushPromises, mount } from '@vue/test-utils';
import ProductsView from '@/views/ProductsView.vue';
import { productService } from '@/services/product-service';

vi.mock('vue-router', () => ({ useRouter: () => ({ push: vi.fn() }) }));
vi.mock('@/services/product-service', () => ({ productService: { list: vi.fn() } }));
vi.mock('@/services/support-period-service', () => ({ supportPeriodService: {} }));

describe('Product inventory controls', () => {
  it('recovers from a failed load using the retry action', async () => {
    vi.mocked(productService.list).mockRejectedValueOnce(new Error('Connection failed')).mockResolvedValueOnce([]);
    const wrapper = mount(ProductsView);
    await flushPromises();
    expect(wrapper.get('[role="alert"]').text()).toContain('Connection failed');
    await wrapper.get('[role="alert"] button').trigger('click');
    await flushPromises();
    expect(wrapper.find('[role="alert"]').exists()).toBe(false);
    expect(wrapper.text()).toContain('Your CRA register is empty');
    wrapper.unmount();
  });

  it('dismisses filters with Escape and announces the result count', async () => {
    vi.mocked(productService.list).mockResolvedValue([]);
    const wrapper = mount(ProductsView);
    await flushPromises();
    const trigger = wrapper.get('[aria-controls="inventory-filters"]');
    await trigger.trigger('click');
    expect(trigger.attributes('aria-expanded')).toBe('true');
    await wrapper.get('#inventory-filters select').trigger('keydown', { key: 'Escape' });
    expect(trigger.attributes('aria-expanded')).toBe('false');
    expect(wrapper.get('[role="status"]').text()).toBe('0 results');
    expect(wrapper.get('[aria-label="Search products"]').attributes('type')).toBe('search');
    wrapper.unmount();
  });
});

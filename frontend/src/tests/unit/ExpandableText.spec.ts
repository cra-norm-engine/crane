import { describe, expect, it } from 'vitest';
import { mount } from '@vue/test-utils';
import ExpandableText from '@/components/ExpandableText.vue';

describe('ExpandableText', () => {
  it('previews long text and allows expanding and collapsing the full value', async () => {
    const text = 'Product purpose and technical context. '.repeat(20);
    const wrapper = mount(ExpandableText, { props: { text, label: 'Intended use' } });
    const button = wrapper.get('button');
    expect(wrapper.get('p').text().length).toBeLessThan(text.trim().length);
    expect(button.attributes('aria-expanded')).toBe('false');
    expect(button.attributes('aria-controls')).toBe(wrapper.get('p').attributes('id'));
    await button.trigger('click');
    expect(wrapper.get('p').text()).toBe(text.trim());
    expect(button.text()).toBe('See less');
    await button.trigger('click');
    expect(button.attributes('aria-expanded')).toBe('false');
  });

  it('shows short and missing values without an unnecessary control and resets for new text', async () => {
    const wrapper = mount(ExpandableText, { props: { text: 'Brief purpose', label: 'Intended use' } });
    expect(wrapper.find('button').exists()).toBe(false);
    await wrapper.setProps({ text: 'Long purpose '.repeat(30) });
    await wrapper.get('button').trigger('click');
    await wrapper.setProps({ text: 'Different purpose '.repeat(30) });
    expect(wrapper.get('button').attributes('aria-expanded')).toBe('false');
    await wrapper.setProps({ text: null });
    expect(wrapper.get('p').text()).toBe('—');
    expect(wrapper.find('button').exists()).toBe(false);
  });
});

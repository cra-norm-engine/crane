import { afterEach, describe, expect, it } from 'vitest';
import { mount } from '@vue/test-utils';
import { defineComponent } from 'vue';
import AppModal from '@/components/AppModal.vue';
import sidebar from '@/components/AppSidebar.vue?raw';
import library from '@/components/ComponentLibraryPanel.vue?raw';
import editor from '@/components/ComponentProfileEditor.vue?raw';
import analysis from '@/components/SystemModelAnalysis.vue?raw';
import inspector from '@/components/SystemModelInspector.vue?raw';
import components from '@/views/ComponentLibraryView.vue?raw';
import studio from '@/views/SystemModelerView.vue?raw';

afterEach(() => { document.body.style.overflow = ''; });
describe('shared risk workspace conventions', () => {
  it('uses shared density tokens and keeps the component manager out of the sidebar', () => {
    expect(sidebar).not.toContain('label: "My components"');
    for (const source of [library, editor, analysis, inspector, components, studio]) {
      const styles = source.match(/<style scoped>([\s\S]*?)<\/style>/)?.[1] ?? '';
      expect(styles).not.toMatch(/#(?:6366f1|4f46e5|64748b)\b/i);
    }
  });
  it('gives dialogs in the same workspace unique heading IDs and locks initial-open dialogs', async () => {
    const host = defineComponent({ components: { AppModal }, template: '<AppModal :model-value="true" title="Assess system risk"/><AppModal :model-value="true" title="Reusable component"/>' });
    const wrapper = mount(host, { global: { stubs: { Teleport: true } } });
    const [first, second] = wrapper.findAllComponents(AppModal);
    expect(first.get('[role="dialog"]').attributes('aria-labelledby')).not.toBe(second.get('[role="dialog"]').attributes('aria-labelledby'));
    expect(document.body.style.overflow).toBe('hidden');
    await first.get('.modal-panel').trigger('keydown', { key: 'Escape' });
    expect(first.emitted('update:modelValue')).toEqual([[false]]);
    wrapper.unmount();
    expect(document.body.style.overflow).toBe('');
  });
});

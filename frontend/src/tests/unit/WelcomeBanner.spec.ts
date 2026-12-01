import { beforeEach, describe, expect, it } from 'vitest';
import { flushPromises, mount } from '@vue/test-utils';
import { createPinia, setActivePinia } from 'pinia';
import WelcomeBanner from '@/components/WelcomeBanner.vue';
import { useAuthStore } from '@/stores/auth';
import { craneInfo } from '@/config/crane-info';

const options = { attachTo: document.body, global: { stubs: { RouterLink: { template: '<a><slot /></a>' } } } };
beforeEach(() => {
  const values = new Map<string, string>();
  Object.defineProperty(window, 'localStorage', { configurable: true, value: {
    getItem: (key: string) => values.get(key) ?? null,
    setItem: (key: string, value: string) => values.set(key, value),
    removeItem: (key: string) => values.delete(key),
  } });
});

describe('Login welcome banner', () => {
  it('shows project identity and contact links once after login, with a dismiss action', async () => {
    const auth = useAuthStore();
    auth.login('access', 'refresh', null);
    const wrapper = mount(WelcomeBanner, options);
    expect(wrapper.get('h2').text()).toBe('Welcome to CRANE');
    expect((wrapper.get('dialog').element as HTMLDialogElement).open).toBe(true);
    expect(document.body.style.overflow).toBe('hidden');
    expect(wrapper.text()).toContain(craneInfo.copyrightHolder);
    expect(wrapper.text()).toContain(craneInfo.license);
    expect(wrapper.find('.crane-logo').exists()).toBe(true);
    const contact = wrapper.get(`a[href="${craneInfo.linkedinUrl}"]`);
    expect(contact.attributes('target')).toBe('_blank');
    expect(contact.attributes('rel')).toContain('noopener');
    expect(wrapper.get(`a[href="${craneInfo.sourceUrl}"]`).text()).toContain('Source code');
    expect(auth.welcomePending).toBe(false);
    await wrapper.get('.welcome-footer button').trigger('click');
    expect(wrapper.find('section').exists()).toBe(false);
    expect((wrapper.get('dialog').element as HTMLDialogElement).open).toBe(false);
    expect(document.body.style.overflow).not.toBe('hidden');
    wrapper.unmount();
    const remount = mount(WelcomeBanner, options);
    expect(remount.find('section').exists()).toBe(false);
    remount.unmount();
  });

  it('shows again on the next login but not on token renewal or session restoration', async () => {
    const auth = useAuthStore();
    const wrapper = mount(WelcomeBanner, options);
    expect(wrapper.find('section').exists()).toBe(false);
    auth.login('access', 'refresh', null);
    await flushPromises();
    expect(wrapper.find('section').exists()).toBe(true);
    await wrapper.get('[aria-label="Dismiss welcome banner"]').trigger('click');
    auth.setTokens('renewed-access', 'renewed-refresh');
    await flushPromises();
    expect(wrapper.find('section').exists()).toBe(false);
    auth.logout();
    auth.login('next-access', 'next-refresh', null);
    await flushPromises();
    expect(wrapper.find('section').exists()).toBe(true);
    wrapper.unmount();
    // A page reload restores authentication, but does not count as another login.
    setActivePinia(createPinia());
    useAuthStore().initializeFromStorage();
    const restored = mount(WelcomeBanner, options);
    expect(useAuthStore().isAuthenticated).toBe(true);
    expect(restored.find('section').exists()).toBe(false);
    restored.unmount();
  });

  it('closes on Escape cancellation and restores the existing scroll state', async () => {
    document.body.style.overflow = 'auto';
    useAuthStore().login('access', 'refresh', null);
    const wrapper = mount(WelcomeBanner, options);
    expect(document.body.style.overflow).toBe('hidden');
    await wrapper.get('dialog').trigger('cancel');
    expect((wrapper.get('dialog').element as HTMLDialogElement).open).toBe(false);
    expect(document.body.style.overflow).toBe('auto');
    expect(wrapper.find('section').exists()).toBe(false);
    wrapper.unmount();
    document.body.style.overflow = '';
  });

  it('clears an unconsumed welcome when the session is logged out', () => {
    const auth = useAuthStore();
    auth.login('access', 'refresh', null);
    auth.logout();
    expect(auth.welcomePending).toBe(false);
    const wrapper = mount(WelcomeBanner, options);
    expect(wrapper.find('section').exists()).toBe(false);
    wrapper.unmount();
  });
});

<template>
  <dialog ref="dialog" class="welcome-dialog" aria-labelledby="crane-welcome-title" @close="visible = false" @cancel="visible = false">
  <section v-if="visible && auth.isAuthenticated" class="welcome-banner" aria-labelledby="crane-welcome-title">
    <div class="welcome-top">
      <AppLogo :scale="1.15" />
      <div class="welcome-meta"><span>{{ version === 'dev' ? 'Development build' : `Version ${version}` }}</span><span>{{ environment }}</span></div>
      <button type="button" class="welcome-close" aria-label="Dismiss welcome banner" @click="visible = false">×</button>
    </div>
    <div class="welcome-content">
      <div class="welcome-intro">
        <p class="welcome-eyebrow">Cyber Resilience Act Norm Engine</p>
        <h2 id="crane-welcome-title">Welcome to CRANE</h2>
        <p>Open-source compliance management for the EU Cyber Resilience Act. Connect your products, security work and release evidence in one workspace.</p>
        <div class="welcome-license"><a :href="craneInfo.licenseUrl" target="_blank" rel="noopener noreferrer">{{ craneInfo.license }} · Free and open source ↗</a><span>© {{ year }} {{ craneInfo.copyrightHolder }}</span></div>
      </div>
      <aside class="welcome-contact" aria-label="Project creator and contact">
        <span class="welcome-contact-label">Created by</span>
        <strong>{{ craneInfo.copyrightHolder }}</strong>
        <p>Questions, feedback or collaboration?</p>
        <a :href="craneInfo.linkedinUrl" target="_blank" rel="noopener noreferrer">Contact me on LinkedIn <span aria-hidden="true">↗</span></a>
      </aside>
    </div>
    <footer class="welcome-footer">
      <nav aria-label="CRANE resources">
        <a :href="craneInfo.sourceUrl" target="_blank" rel="noopener noreferrer">Source code ↗</a>
        <a :href="craneInfo.docsUrl" target="_blank" rel="noopener noreferrer">Documentation ↗</a>
        <a :href="craneInfo.issuesUrl" target="_blank" rel="noopener noreferrer">Report an issue ↗</a>
        <a :href="craneInfo.securityUrl" target="_blank" rel="noopener noreferrer">Security policy ↗</a>
      </nav>
      <AppButton variant="primary" @click="visible = false">Continue to workspace</AppButton>
    </footer>
    <p class="welcome-note">You can find these details anytime in <RouterLink :to="{ name: 'settings', hash: '#about' }" @click="visible = false">Settings → About CRANE</RouterLink>.</p>
  </section>
  </dialog>
</template>

<script setup lang="ts">
import { computed, onMounted, onBeforeUnmount, ref, watch } from 'vue';
import AppLogo from '@/components/AppLogo.vue';
import AppButton from '@/components/AppButton.vue';
import { useAuthStore } from '@/stores/auth';
import { craneInfo } from '@/config/crane-info';

const auth = useAuthStore();
const visible = ref(false);
const dialog = ref<HTMLDialogElement | null>(null);
const open = computed(() => visible.value && auth.isAuthenticated);
let previousOverflow: string | null = null;
function syncDialog(): void {
  if (!dialog.value) return;
  if (open.value) {
    if (!dialog.value.open) {
      previousOverflow = document.body.style.overflow;
      document.body.style.overflow = 'hidden';
      dialog.value.showModal();
    }
  } else {
    dialog.value.close();
    restoreScroll();
  }
}
function restoreScroll(): void {
  if (previousOverflow === null) return;
  document.body.style.overflow = previousOverflow;
  previousOverflow = null;
}
watch(open, syncDialog, { flush: 'post' });
onMounted(syncDialog);
onBeforeUnmount(() => { dialog.value?.close(); restoreScroll(); });
const version = import.meta.env.VITE_APP_VERSION || 'dev';
const environment = import.meta.env.MODE === 'production' ? 'Production' : 'Development';
const year = new Date().getFullYear();
watch(() => auth.welcomePending, pending => {
  if (!pending) return;
  visible.value = true;
  // Consume on display so layout remounts cannot show it again within this login.
  auth.dismissWelcome();
}, { immediate: true });
</script>

<style scoped>
.welcome-dialog { box-sizing: border-box; width: min(820px, calc(100vw - 32px)); max-height: calc(100dvh - 48px); padding: 0; border: 0; border-radius: 16px; background: var(--color-surface); color: var(--color-text); overflow-y: auto; box-shadow: 0 24px 80px rgb(0 0 0 / .3); }
.welcome-dialog[open] { animation: welcome-enter .22s ease-out; }
.welcome-dialog::backdrop { background: rgb(8 15 12 / .6); backdrop-filter: blur(4px); animation: welcome-dim .22s ease-out; }
@keyframes welcome-enter { from { opacity: 0; transform: translateY(12px) scale(.98); } to { opacity: 1; transform: translateY(0) scale(1); } }
@keyframes welcome-dim { from { opacity: 0; } to { opacity: 1; } }
@media (prefers-reduced-motion: reduce) { .welcome-dialog[open], .welcome-dialog::backdrop { animation: none; } }
.welcome-banner { margin: 0; border: 1px solid var(--color-border); border-top: 3px solid var(--color-primary); border-radius: 14px; background: var(--color-surface); color: var(--color-text); overflow: hidden; box-shadow: 0 4px 20px rgb(0 0 0 / .05); }
.welcome-top { display: flex; align-items: center; gap: 16px; padding: 20px 24px 0; }
.welcome-meta { display: flex; flex-wrap: wrap; gap: 8px; margin-left: auto; font-size: 11px; color: var(--color-text-muted); }
.welcome-meta span { padding: 4px 8px; background: var(--color-surface-elevated); border-radius: 5px; }
.welcome-close { width: 32px; height: 32px; border: 0; background: none; color: var(--color-text-muted); border-radius: 6px; cursor: pointer; font-size: 24px; flex-shrink: 0; }
.welcome-close:hover { background: var(--color-surface-elevated); color: var(--color-text); }
.welcome-content { display: grid; grid-template-columns: minmax(0, 1fr) minmax(220px, .55fr); gap: 28px; padding: 24px; }
.welcome-eyebrow { margin: 0 0 6px; color: var(--color-primary); font-size: 11px; font-weight: 600; letter-spacing: .08em; text-transform: uppercase; }
.welcome-intro h2 { margin: 0 0 10px; font-size: 24px; letter-spacing: -.025em; }
.welcome-intro > p:last-of-type { margin: 0; color: var(--color-text-muted); font-size: 13px; line-height: 1.65; max-width: 65ch; }
.welcome-license { display: flex; flex-direction: column; gap: 8px; margin-top: 16px; font-size: 11px; color: var(--color-text-muted); }
.welcome-banner a { color: var(--color-primary); text-decoration: none; }
.welcome-banner a:hover { text-decoration: underline; }
.welcome-contact { display: flex; flex-direction: column; align-items: flex-start; justify-content: center; background: var(--color-surface-elevated); border: 1px solid var(--color-border); border-radius: 10px; padding: 18px; }
.welcome-contact-label { color: var(--color-text-muted); font-size: 11px; margin-bottom: 7px; }
.welcome-contact strong { font-size: 16px; overflow-wrap: anywhere; }
.welcome-contact p { margin: 10px 0 14px; color: var(--color-text-muted); font-size: 12px; line-height: 1.5; }
.welcome-contact a { font-size: 12px; font-weight: 600; }
.welcome-footer { display: flex; align-items: center; justify-content: space-between; gap: 20px; padding: 16px 24px; border-top: 1px solid var(--color-border); flex-wrap: wrap; }
.welcome-footer nav { display: flex; flex-wrap: wrap; gap: 12px 18px; font-size: 12px; }
.welcome-note { margin: 0; padding: 0 24px 16px; color: var(--color-text-muted); font-size: 11px; line-height: 1.5; }
.welcome-banner :is(a, button):focus-visible { outline: 2px solid var(--color-primary); outline-offset: 3px; border-radius: 3px; }
@media (max-width: 700px) { .welcome-content { grid-template-columns: 1fr; gap: 18px; padding: 20px; } .welcome-top { padding: 16px 20px 0; gap: 10px; flex-wrap: wrap; } .welcome-meta { order: 2; width: 100%; } .welcome-close { margin-left: auto; } .welcome-footer { padding: 16px 20px; } .welcome-note { padding: 0 20px 16px; } }
</style>

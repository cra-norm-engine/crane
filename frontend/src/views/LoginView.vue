<!--
  CRANE — CRA Norm Engine
  Copyright (C) 2026 Ali Mohammad Hosseini
  SPDX-License-Identifier: AGPL-3.0-or-later
  This file is part of CRANE, free software under the GNU AGPL v3.0 or later.
  See <https://www.gnu.org/licenses/>.
-->
<template>
  <main class="auth-layout">
    <LoginBackground />
    <div class="login-wrap">
      <header class="login-brand">
        <AppLogo compact :scale="1.3" />
        <p>Cyber Resilience Act Norm Engine</p>
      </header>
      <section class="auth-card" aria-labelledby="login-heading">
        <div class="form-head">
          <h1 id="login-heading">Sign in</h1>
          <p>{{ isPublicDemo ? 'Use the prefilled account to explore CRANE.' : 'Enter your credentials to access your workspace.' }}</p>
        </div>
        <p v-if="error" id="login-error" class="login-error" role="alert">{{ error }}</p>
          <form class="login-form" @submit.prevent="handleLogin">
            <div class="f-field">
              <label for="email">Email address</label>
              <div class="inp-wrap">
                <input id="email" v-model.trim="email" class="inp" type="email" placeholder="you@company.com" required autocomplete="username" autocapitalize="none" spellcheck="false" :disabled="loading" :aria-invalid="!!error" :aria-describedby="error ? 'login-error' : undefined" @input="error = null" />
              </div>
            </div>
            <div class="f-field">
              <label for="password">Password</label>
              <div class="inp-wrap">
                <input id="password" v-model="password" class="inp inp--has-toggle" :type="showPassword ? 'text' : 'password'" placeholder="Enter your password" required autocomplete="current-password" :disabled="loading" :aria-invalid="!!error" :aria-describedby="error ? 'login-error' : undefined" @input="error = null" />
                <button class="pw-toggle" type="button" :disabled="loading" :aria-label="showPassword ? 'Hide password' : 'Show password'" :aria-pressed="showPassword" @click="showPassword = !showPassword">
                  <svg v-if="!showPassword" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true"><path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7-10-7-10-7Z"/><circle cx="12" cy="12" r="3"/></svg>
                  <svg v-else viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true"><path d="M3 3l18 18M10 5a12 12 0 0 1 2 0c6.5 0 10 7 10 7a17 17 0 0 1-3 4M6 6a20 20 0 0 0-4 6s3.5 7 10 7c2 0 4-.7 5-1.5"/></svg>
                </button>
              </div>
            </div>
            <button class="btn btn-primary" type="submit" :disabled="loading" :aria-busy="loading">
              <template v-if="loading"><span class="spinner spinner-sm" aria-hidden="true" />Signing in…</template>
              <template v-else>{{ isPublicDemo ? 'Sign in to demo' : 'Sign in' }}</template>
            </button>
          </form>
        <aside v-if="isPublicDemo" class="demo-account" aria-label="Public demo access">
          <p class="demo-notice">Shared public workspace. Please use sample data only.</p>
          <details class="demo-details">
            <summary>Demo account details</summary>
            <dl class="demo-credentials"><div><dt>Email</dt><dd>{{ demoEmail }}</dd></div><div><dt>Password</dt><dd>{{ demoPassword }}</dd></div></dl>
            <button type="button" class="demo-fill" :disabled="loading" @click="useDemoAccount">Use demo account</button>
          </details>
        </aside>
        <template v-else>
          <div class="divider"><span>or</span></div>
          <button class="btn btn-ghost" type="button" :disabled="loading" @click="handleSso">Continue with SSO / LDAP</button>
          <p class="admin-note">Need access? Contact your administrator.</p>
        </template>
      </section>
      <footer class="form-footer">
        <nav aria-label="Project information"><a :href="craneInfo.sourceUrl" target="_blank" rel="noopener noreferrer">Source code</a><span aria-hidden="true">·</span><a :href="craneInfo.licenseUrl" target="_blank" rel="noopener noreferrer">{{ craneInfo.license }}</a></nav>
        <p>© {{ new Date().getFullYear() }} <a :href="craneInfo.linkedinUrl" target="_blank" rel="noopener noreferrer">{{ craneInfo.copyrightHolder }}</a></p>
      </footer>
    </div>
  </main>
</template>

<script setup lang="ts">
import { ref } from "vue";
import { useRoute, useRouter } from "vue-router";

import { fetchCurrentUser, loginRequest } from "@/services/auth-service";
import { useAuthStore } from "@/stores/auth";
import { useAppStore } from "@/stores/app";
import { useToast } from "@/composables/useToast";
import type { ApiError } from "@/services/error-handler";
import AppLogo from "@/components/AppLogo.vue";
import LoginBackground from "@/components/LoginBackground.vue";
import { craneInfo } from "@/config/crane-info";

// Public credentials published in the project's GitHub README.
const demoEmail = "crane@cra-norm-engine.com";
const demoPassword = "8hARz]9$]>r3Tn";
const isPublicDemo = import.meta.env.VITE_PUBLIC_DEMO === "true";

/* ── Reactive form state ─────────────────────── */
const email        = ref(isPublicDemo ? demoEmail : "");
const password     = ref(isPublicDemo ? demoPassword : "");
const loading      = ref(false);
const error        = ref<string | null>(null);
const showPassword = ref(false);

/* ── Composables ─────────────────────────────── */
const authStore = useAuthStore();
const appStore  = useAppStore();
const router    = useRouter();
const route     = useRoute();
const { showToast } = useToast();

/* ── Login handler ───────────────────────────── */
async function handleLogin(): Promise<void> {
  if (loading.value) return;
  loading.value = true;
  error.value   = null;

  try {
    const tokenResponse = await loginRequest({ email: email.value, password: password.value });
    const user = await fetchCurrentUser(tokenResponse.access_token);
    authStore.login(tokenResponse.access_token, tokenResponse.refresh_token, user);

    // Apply the user's server-synced theme so the choice follows them across devices.
    if (user.preferences?.theme === "dark" || user.preferences?.theme === "light") {
      appStore.setTheme(user.preferences.theme);
    }

    // Honour an explicit deep-link redirect; otherwise use the user's preferred
    // landing page. Lazy import avoids a router <-> view circular import.
    if (typeof route.query.redirect === "string") {
      await router.push(route.query.redirect);
    } else {
      const { resolveLandingRouteName } = await import("@/router");
      await router.push({ name: resolveLandingRouteName() });
    }
    setTimeout(() => window.dispatchEvent(new Event("crane-guide-hint")), 200);
  } catch (err: unknown) {
    if (err instanceof Error && "userMessage" in err) {
      error.value = (err as ApiError).userMessage || err.message;
    } else if (err instanceof Error) {
      error.value = err.message;
    } else {
      error.value = "Login failed. Please try again.";
    }
  } finally {
    loading.value = false;
  }
}

function useDemoAccount(): void {
  email.value = demoEmail;
  password.value = demoPassword;
  error.value = null;
}

function handleSso(): void {
  showToast({ type: "info", message: "SSO / LDAP sign-in is disabled by your administrator." });
}
</script>

<style scoped>
.auth-layout { position: relative; isolation: isolate; overflow: hidden; min-height: 100dvh; display: grid; place-items: center; padding: 48px 24px; box-sizing: border-box; background: var(--color-bg-secondary); }
.auth-layout::before { content: ''; position: absolute; inset: 0; z-index: -1; pointer-events: none; background: radial-gradient(ellipse at 50% 30%, color-mix(in srgb, var(--color-primary) 9%, transparent), transparent 55%); }
.login-wrap { width: 100%; max-width: 420px; min-width: 0; }
.login-brand { display: flex; flex-direction: column; align-items: center; gap: 12px; margin-bottom: 28px; }
.login-brand p { margin: 0; color: var(--color-text-muted); font-size: 12px; }
.auth-card { padding: 32px; border: 1px solid var(--color-border); border-radius: 12px; background: var(--color-surface); box-shadow: 0 16px 48px rgb(0 0 0 / .09), 0 0 0 1px color-mix(in srgb, var(--color-primary) 8%, transparent); position: relative; }
.auth-card::before { content: ''; position: absolute; top: -1px; left: 15%; right: 15%; height: 2px; background: linear-gradient(90deg, transparent, var(--color-primary), transparent); border-radius: 2px; }
.login-brand :deep(.crane-logo) { filter: drop-shadow(0 0 16px color-mix(in srgb, var(--color-primary) 18%, transparent)); }
.form-head h1 { margin: 0 0 8px; color: var(--color-text); font-size: 24px; font-weight: 600; letter-spacing: -.025em; }
.form-head p { margin: 0 0 26px; font-size: 13px; line-height: 1.6; color: var(--color-text-muted); }
.login-form { display: grid; gap: 20px; }
.f-field { display: grid; gap: 8px; }
.f-field label { color: var(--color-text); font-size: 13px; font-weight: 500; }
.inp-wrap { position: relative; display: flex; align-items: center; min-width: 0; }
.inp { box-sizing: border-box; width: 100%; min-width: 0; height: 46px; padding: 0 12px; border: 1px solid var(--color-border-strong); border-radius: 7px; background: var(--color-surface-soft); color: var(--color-text); font: inherit; font-size: 14px; }
.inp::placeholder { color: var(--color-text-muted); }
.inp:focus { outline: 2px solid var(--color-primary); outline-offset: 2px; border-color: var(--color-primary); }
.inp[aria-invalid="true"] { border-color: var(--color-danger); }
.inp--has-toggle { padding-right: 48px; }
.pw-toggle { position: absolute; right: 3px; display: grid; place-items: center; width: 40px; height: 40px; border: 0; border-radius: 5px; background: transparent; color: var(--color-text-muted); cursor: pointer; }
.pw-toggle svg { width: 18px; height: 18px; }
.pw-toggle:hover:not(:disabled) { color: var(--color-text); background: var(--color-surface-elevated); }
.btn { box-sizing: border-box; width: 100%; min-height: 46px; display: inline-flex; align-items: center; justify-content: center; gap: 8px; padding: 11px 16px; border: 1px solid transparent; border-radius: 7px; font: inherit; font-size: 14px; font-weight: 600; cursor: pointer; }
.btn-primary { margin-top: 4px; color: #13210a; background: #c3f26a; }
.btn-primary:hover:not(:disabled) { background: #b6e65d; }
.btn-ghost { background: transparent; border-color: var(--color-border-strong); color: var(--color-text); font-weight: 500; }
.btn-ghost:hover:not(:disabled) { background: var(--color-surface-elevated); }
button:disabled, .inp:disabled { opacity: .65; cursor: wait; }
button:focus-visible, a:focus-visible, summary:focus-visible { outline: 2px solid var(--color-primary); outline-offset: 3px; border-radius: 3px; }
.login-error { margin: 0 0 20px; padding: 12px; border: 1px solid var(--color-danger-border); border-radius: 7px; background: var(--color-danger-bg); color: var(--color-danger-text); font-size: 13px; line-height: 1.5; }
.divider { display: flex; align-items: center; gap: 12px; margin: 20px 0; font-size: 11px; color: var(--color-text-muted); }
.divider::before, .divider::after { content: ''; flex: 1; height: 1px; background: var(--color-border); }
.admin-note { margin: 18px 0 0; text-align: center; font-size: 11px; line-height: 1.5; color: var(--color-text-muted); }
.demo-account { margin-top: 20px; }
.demo-notice { margin: 0; font-size: 11px; line-height: 1.6; color: var(--color-text-muted); }
.demo-details { margin-top: 12px; border-top: 1px solid var(--color-border); padding-top: 12px; }
.demo-details summary { font-size: 12px; color: var(--color-text-muted); cursor: pointer; }
.demo-credentials { margin: 16px 0 12px; display: grid; gap: 10px; }
.demo-credentials dt { font-size: 11px; color: var(--color-text-muted); margin-bottom: 4px; }
.demo-credentials dd { margin: 0; color: var(--color-text); font: 12px/1.5 ui-monospace, monospace; overflow-wrap: anywhere; user-select: all; }
.demo-fill { min-height: 36px; border: 1px solid var(--color-border); border-radius: 6px; background: transparent; color: var(--color-text); padding: 6px 10px; font: inherit; font-size: 12px; cursor: pointer; }
.form-footer { text-align: center; margin-top: 24px; font-size: 11px; color: var(--color-text-muted); line-height: 1.6; }
.form-footer nav { display: flex; align-items: center; justify-content: center; gap: 10px; }
.form-footer p { margin: 7px 0 0; }
.form-footer a { color: inherit; text-decoration: none; }
.form-footer a:hover { color: var(--color-text); text-decoration: underline; }
@media (max-width: 480px) { .auth-layout { padding: 28px 16px; } .auth-card { padding: 24px; } .inp { font-size: 16px; } .login-brand { margin-bottom: 24px; } }
</style>

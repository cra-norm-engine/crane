<!--
  CRANE — CRA Norm Engine
  Copyright (C) 2026 Ali Mohammad Hosseini
  SPDX-License-Identifier: AGPL-3.0-or-later
  This file is part of CRANE, free software under the GNU AGPL v3.0 or later.
  See <https://www.gnu.org/licenses/>.
-->
<template>
  <section class="page declarations-page">
    <header class="page-header" data-guide="declarations-header">
      <div>
        <p class="doc-eyebrow">Release documentation</p>
        <h1 class="page-title">Declarations of Conformity</h1>
        <p class="muted page-subtitle">Prepare, approve and sign the EU declaration for each release.</p>
      </div>
      <div class="doc-head-actions">
        <AppButton variant="secondary" :disabled="isLoading" @click="load">{{ isLoading ? 'Refreshing…' : 'Refresh' }}</AppButton>
        <AppButton variant="secondary" @click="startGuide"><span aria-hidden="true">?</span> Guide</AppButton>
      </div>
    </header>

    <div v-if="errorMessage" class="doc-error" role="alert">
      <div><strong>Could not load declarations</strong><p>{{ rows.length ? 'Showing the last loaded records. Refresh to try again.' : 'Please try again to retrieve your release declarations.' }}</p></div>
      <AppButton :disabled="isLoading" @click="load">Try again</AppButton>
    </div>

    <div class="doc-summary" role="group" aria-label="Filter declarations by status">
      <button v-for="item in statusCards" :key="item.value" type="button" class="doc-stat" :class="{ selected: statusFilter === item.value }" :aria-pressed="statusFilter === item.value" @click="statusFilter = item.value">
        <span class="doc-stat-label"><span class="doc-dot" :class="`doc-dot-${item.value || 'all'}`"></span>{{ item.label }}</span>
        <strong>{{ isLoading && !rows.length ? '—' : item.count }}</strong>
        <small>{{ item.hint }}</small>
      </button>
    </div>

    <section class="panel" data-guide="declarations-list" aria-labelledby="declarations-list-title" :aria-busy="isLoading">
      <div class="panel-header">
        <div><h2 id="declarations-list-title" class="section-title">Release declarations</h2><p class="muted section-subtitle">Each declaration belongs to one product version.</p></div>
        <span v-if="!isLoading" class="doc-result-count" role="status">{{ filteredRows.length }} of {{ rows.length }} releases</span>
      </div>
      <div class="doc-toolbar">
        <label class="doc-search">
          <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m16 16 5 5"/></svg>
          <input v-model.trim="search" type="search" aria-label="Search declarations" placeholder="Search product, version, reference or signatory…" />
        </label>
        <label class="doc-sort"><span>Sort by</span><select v-model="sortBy" aria-label="Sort declarations"><option value="name_asc">Product A–Z</option><option value="name_desc">Product Z–A</option><option value="status">Declaration status</option></select></label>
        <button v-if="search || statusFilter" class="doc-clear" type="button" @click="clearFilters">Clear filters</button>
      </div>

      <div v-if="isLoading && !rows.length" class="doc-loading" role="status" aria-label="Loading declarations"><div v-for="n in 4" :key="n" class="doc-skeleton"></div></div>
      <EmptyState v-else-if="!rows.length && !errorMessage" title="Start with a product release" description="Create a release in your product workspace, then return here to prepare its declaration.">
        <template #action><RouterLink :to="{ name: 'products' }" class="doc-link">Open product inventory →</RouterLink></template>
      </EmptyState>
      <EmptyState v-else-if="rows.length && !filteredRows.length" title="No matching declarations" description="Try another product, reference or signatory, or clear the status filter.">
        <template #action><AppButton @click="clearFilters">Clear search &amp; filters</AppButton></template>
      </EmptyState>
      <div v-else-if="filteredRows.length" class="table-wrapper">
        <table class="data-table" aria-label="Release declarations">
          <thead><tr><th scope="col">Product / release</th><th scope="col">DoC reference</th><th scope="col">Status</th><th scope="col">Signatory</th><th scope="col"><span class="doc-sr-only">Open declaration</span></th></tr></thead>
          <tbody>
            <tr v-for="row in filteredRows" :key="row.release_id" class="table-row-clickable" @click="openDeclaration(row.release_id)">
              <td class="doc-product-cell"><span class="cell-primary">{{ row.product_name }}</span><span class="product-code">{{ row.product_code }} <span aria-hidden="true">·</span> {{ row.version_label }}</span></td>
              <td data-label="DoC reference"><span :class="row.doc_number ? 'doc-reference' : 'muted'">{{ row.doc_number || 'Not assigned' }}</span><span v-if="row.doc_date" class="doc-meta">{{ formatDate(row.doc_date) }}</span></td>
              <td data-label="Status"><StatusBadge :label="statusLabel(row.doc_status)" :variant="statusVariant(row.doc_status)" /><span class="doc-meta">{{ statusHint(row.doc_status) }}</span></td>
              <td data-label="Signatory"><span :class="{ muted: !row.signatory }">{{ row.signatory || 'Not recorded' }}</span><span v-if="row.signed_at" class="doc-meta">Signed {{ formatDate(row.signed_at) }}</span></td>
              <td class="doc-action-cell"><RouterLink :to="{ name: 'release-declaration', params: { releaseId: row.release_id } }" class="doc-link" :aria-label="`Open declaration for ${row.product_name}, ${row.version_label}`" @click.stop>Open declaration <span aria-hidden="true">→</span></RouterLink></td>
            </tr>
          </tbody>
        </table>
      </div>
      <footer v-if="rows.length" class="doc-footer">Draft → Approved → Signed <span>Open a release to preview its declaration and package label.</span></footer>
    </section>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';
import { useRouter } from 'vue-router';
import EmptyState from '@/components/EmptyState.vue';
import AppButton from '@/components/AppButton.vue';
import StatusBadge from '@/components/StatusBadge.vue';
import type { BadgeVariant } from '@/components/StatusBadge.vue';
import { euDeclarationService } from '@/services/eu-declaration-service';
import type { DeclarationSummary, DocStatus } from '@/types/declaration';

const router = useRouter();
const rows = ref<DeclarationSummary[]>([]);
const isLoading = ref(false);
const errorMessage = ref(false);
const search = ref('');
const statusFilter = ref<DocStatus | ''>('');
const sortBy = ref('name_asc');
const statusCards = computed(() => [
  { value: '' as const, label: 'All releases', hint: 'Declaration register', count: rows.value.length },
  { value: 'draft' as const, label: 'Draft', hint: 'Preparation in progress', count: rows.value.filter(row => row.doc_status === 'draft').length },
  { value: 'approved' as const, label: 'Approved', hint: 'Awaiting signature', count: rows.value.filter(row => row.doc_status === 'approved').length },
  { value: 'signed' as const, label: 'Signed', hint: 'Signature recorded', count: rows.value.filter(row => row.doc_status === 'signed').length },
]);
const filteredRows = computed(() => {
  const query = search.value.toLowerCase();
  const statusOrder = { draft: 0, approved: 1, signed: 2 };
  return rows.value.filter(row => (!statusFilter.value || row.doc_status === statusFilter.value)
    && [row.product_name, row.product_code, row.version_label, row.doc_number, row.signatory].filter(Boolean).join(' ').toLowerCase().includes(query))
    .sort((a, b) => {
      if (sortBy.value === 'status') {
        const difference = statusOrder[a.doc_status] - statusOrder[b.doc_status];
        if (difference) return difference;
      }
      const nameOrder = a.product_name.localeCompare(b.product_name);
      return (sortBy.value === 'name_desc' ? -nameOrder : nameOrder) || a.version_label.localeCompare(b.version_label, undefined, { numeric: true });
    });
});
function startGuide(): void { window.dispatchEvent(new Event('crane-guide-start')); }
function openDeclaration(releaseId: string): void { void router.push({ name: 'release-declaration', params: { releaseId } }); }
function clearFilters(): void { search.value = ''; statusFilter.value = ''; }
function statusLabel(status: DocStatus): string { return status.charAt(0).toUpperCase() + status.slice(1); }
function statusHint(status: DocStatus): string { return status === 'signed' ? 'Signature recorded' : status === 'approved' ? 'Awaiting signature' : 'Prepare and review'; }
function statusVariant(status: DocStatus): BadgeVariant { return status === 'signed' ? 'success' : status === 'approved' ? 'info' : 'neutral'; }
function formatDate(value: string): string { return new Date(value).toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' }); }
async function load(): Promise<void> {
  isLoading.value = true;
  errorMessage.value = false;
  try { rows.value = await euDeclarationService.list(); }
  catch { errorMessage.value = true; }
  finally { isLoading.value = false; }
}
onMounted(load);
</script>

<style scoped>
.declarations-page { display: flex; flex-direction: column; gap: 20px; min-width: 0; }
.page-header { display: flex; justify-content: space-between; align-items: center; gap: 20px; flex-wrap: wrap; }
.doc-eyebrow { margin: 0 0 5px; font-size: 11px; font-weight: 600; letter-spacing: .06em; text-transform: uppercase; color: var(--color-text-muted); }
.page-title { margin: 0; }
.page-subtitle { margin: 8px 0 0; font-size: 13px; }
.doc-head-actions { display: flex; align-items: center; gap: 8px; }
.doc-summary { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; }
.doc-stat { display: flex; flex-direction: column; align-items: flex-start; gap: 10px; padding: 16px 18px; border: 1px solid var(--color-border); border-radius: 12px; background: var(--color-surface); color: var(--color-text); text-align: left; font: inherit; cursor: pointer; }
.doc-stat:hover { border-color: var(--color-primary); }
.doc-stat.selected { border-color: var(--color-primary); box-shadow: inset 0 3px var(--color-primary); }
.doc-stat-label { display: inline-flex; align-items: center; gap: 7px; color: var(--color-text-muted); font-size: 12px; }
.doc-stat strong { font-size: 28px; font-weight: 600; line-height: 1; font-variant-numeric: tabular-nums; }
.doc-stat small { color: var(--color-text-muted); font-size: 11px; }
.doc-dot { width: 7px; height: 7px; border-radius: 50%; background: var(--color-text-muted); }
.doc-dot-approved { background: var(--color-info); }
.doc-dot-signed { background: var(--color-success); }
.doc-dot-all { background: var(--color-primary); }
.panel { background: var(--color-surface); border: 1px solid var(--color-border); border-radius: 14px; overflow: hidden; }
.panel-header { display: flex; justify-content: space-between; align-items: center; gap: 16px; padding: 20px; flex-wrap: wrap; }
.section-title { margin: 0; font-size: 16px; color: var(--color-text); }
.section-subtitle { margin: 5px 0 0; font-size: 12px; }
.doc-result-count { font-size: 12px; color: var(--color-text-muted); }
.doc-toolbar { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; padding: 0 20px 20px; }
.doc-search { flex: 1; min-width: 240px; display: flex; align-items: center; gap: 8px; padding: 10px 12px; border: 1px solid var(--color-border); border-radius: 8px; color: var(--color-text-muted); background: var(--color-surface-elevated); }
.doc-search input { width: 100%; min-width: 0; border: 0; background: none; font: inherit; font-size: 13px; color: var(--color-text); }
.doc-search:focus-within { outline: 2px solid var(--color-primary); outline-offset: 2px; }
.doc-search input:focus { outline: none; }
.doc-search svg { flex-shrink: 0; }
.doc-sort { display: flex; align-items: center; gap: 8px; font-size: 12px; color: var(--color-text-muted); }
.doc-sort select { border: 1px solid var(--color-border); border-radius: 8px; background: var(--color-surface); color: var(--color-text); padding: 10px; font: inherit; }
.doc-clear { border: 0; background: none; color: var(--color-primary); font: inherit; font-size: 12px; cursor: pointer; padding: 8px; }
.doc-error { display: flex; justify-content: space-between; align-items: center; gap: 16px; padding: 16px; border: 1px solid var(--color-danger-border); border-radius: 10px; color: var(--color-danger-text); background: var(--color-danger-bg); font-size: 13px; }
.doc-error p { margin: 5px 0 0; line-height: 1.5; }
.table-wrapper { overflow-x: auto; }
.data-table { width: 100%; border-collapse: collapse; font-size: 13px; }
.data-table th, .data-table td { padding: 16px 20px; border-top: 1px solid var(--color-border); text-align: left; vertical-align: middle; }
.data-table th { background: var(--color-surface-elevated); color: var(--color-text-muted); font-size: 10px; text-transform: uppercase; letter-spacing: .06em; }
.table-row-clickable { cursor: pointer; }
.table-row-clickable:hover, .table-row-clickable:focus-within { background: var(--color-surface-elevated); }
.cell-primary { display: block; font-weight: 600; color: var(--color-text); overflow-wrap: anywhere; }
.product-code { display: block; font-size: 11px; color: var(--color-text-muted); margin-top: 6px; overflow-wrap: anywhere; }
.doc-reference { font-family: monospace; font-size: 12px; overflow-wrap: anywhere; }
.doc-meta { display: block; margin-top: 5px; font-size: 11px; color: var(--color-text-muted); }
.doc-action-cell { text-align: right !important; }
.doc-link { display: inline-flex; align-items: center; gap: 8px; color: var(--color-primary); font-size: 12px; font-weight: 500; text-decoration: none; }
.doc-link:hover { text-decoration: underline; }
.doc-footer { display: flex; justify-content: space-between; flex-wrap: wrap; gap: 8px; padding: 14px 20px; border-top: 1px solid var(--color-border); font-size: 11px; color: var(--color-text-muted); }
.declarations-page :is(button, a, select):focus-visible { outline: 2px solid var(--color-primary); outline-offset: 3px; }
.doc-sr-only { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
.doc-loading { padding: 0 20px 20px; display: grid; gap: 12px; }
.doc-skeleton { height: 55px; border-radius: 8px; background: var(--color-surface-elevated); }
@media (max-width: 800px) {
  .doc-summary { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .doc-stat { padding: 14px; }
  .doc-search { flex-basis: 100%; min-width: 0; }
  .data-table, .data-table tbody { display: block; }
  .data-table thead { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
  .data-table tbody { padding: 0 14px 14px; display: grid; gap: 14px; }
  .data-table tr { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); border: 1px solid var(--color-border); border-radius: 10px; overflow: hidden; }
  .data-table td { display: block; padding: 12px; border: 0; min-width: 0; overflow-wrap: anywhere; }
  .data-table td[data-label]::before { content: attr(data-label); display: block; margin-bottom: 7px; font-size: 10px; color: var(--color-text-muted); }
  .data-table .doc-product-cell { grid-column: 1 / -1; border-bottom: 1px solid var(--color-border); }
  .data-table .doc-action-cell { grid-column: 1 / -1; border-top: 1px solid var(--color-border); text-align: left !important; }
  .doc-error { flex-wrap: wrap; }
}
</style>

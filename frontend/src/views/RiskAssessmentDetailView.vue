<!--
  CRANE — CRA Norm Engine
  Copyright (C) 2026 Ali Mohammad Hosseini
  SPDX-License-Identifier: AGPL-3.0-or-later
  This file is part of CRANE, free software under the GNU AGPL v3.0 or later.
  See <https://www.gnu.org/licenses/>.
-->
<template>
  <!-- Edit Assessment Modal -->
  <div v-if="showEditModal" class="modal-overlay" @click="showEditModal = false">
    <div class="modal-content" @click.stop>
      <div class="modal-header">
        <h2>Edit Assessment</h2>
        <button class="modal-close" @click="showEditModal = false">✕</button>
      </div>

      <form class="modal-form" @submit.prevent="updateAssessment">
        <div class="form-row">
          <label class="field">
            <span class="field-label">Title</span>
            <input v-model="editForm.title" class="input" type="text" maxlength="255" required />
          </label>

          <label class="field">
            <span class="field-label">Version Name (Optional)</span>
            <input v-model="editForm.user_version" class="input" type="text" maxlength="100" placeholder="e.g., Q2 Assessment, Annual Review" />
          </label>
        </div>

        <div class="form-row">
          <label class="field">
            <span class="field-label">Status</span>
            <select v-model="editForm.status" class="select" disabled>
              <option value="">No change</option>
              <option v-for="option in assessmentStatuses" :key="option" :value="option">
                {{ option }}
              </option>
            </select>
          </label>

          <label class="field">
            <span class="field-label">Owner</span>
            <select v-model="editForm.owner_user_id" class="select">
              <option value="">No owner</option>
              <option v-for="user in users" :key="user.id" :value="user.id">
                {{ getUserDisplay(user.id) }}
              </option>
            </select>
          </label>
        </div>

        <div class="form-row">
          <label class="field">
            <span class="field-label">Methodology</span>
            <textarea id="assessment-method-input" v-model="editForm.methodology" class="textarea" rows="4" placeholder="Name the method. Define scales and acceptance criteria in the workflow." />
          </label>

          <label class="field">
            <span class="field-label">Product Release</span>
            <select id="assessment-release-input" v-model="editForm.product_release_id" class="select"><option value="">No release linked</option><option v-if="editForm.product_release_id && !productReleases.some(release => release.id === editForm.product_release_id)" :value="editForm.product_release_id">Current release</option><option v-for="release in productReleases" :key="release.id" :value="release.id">{{ release.display_version }}</option></select>
          </label>
        </div>

        <label class="field field-full">
          <span class="field-label">Summary</span>
          <textarea v-model="editForm.summary" class="textarea" rows="3" placeholder="Summary of findings and recommendations" />
        </label>

        <div class="modal-actions">
          <button class="button secondary" type="button" @click="showEditModal = false">Cancel</button>
          <button class="button" type="submit" :disabled="savingAssessment">
            {{ savingAssessment ? "Saving..." : "Save Changes" }}
          </button>
        </div>
      </form>
    </div>
  </div>

  <!-- Duplicate Modal -->
  <div v-if="showDuplicateModal" class="modal-overlay" @click="showDuplicateModal = false">
    <div class="modal-content" @click.stop>
      <div class="modal-header">
        <h2>Duplicate Assessment Version</h2>
        <button class="modal-close" @click="showDuplicateModal = false">✕</button>
      </div>

      <form class="modal-form" @submit.prevent="duplicateAssessment">
        <div class="form-row">
          <label class="field">
            <span class="field-label">Version Name (Optional)</span>
            <input v-model="duplicateForm.user_version" class="input" type="text" maxlength="100" placeholder="e.g., Q2 Assessment, Annual Review" />
          </label>

          <label class="field">
            <span class="field-label">New Title</span>
            <input v-model="duplicateForm.title" class="input" type="text" maxlength="255" placeholder="Leave blank to keep current" />
          </label>
        </div>

        <div class="form-row">
          <label class="field">
            <span class="field-label">Product Release</span>
            <input v-model="duplicateForm.product_release_id" class="input" type="text" placeholder="Optional" />
          </label>

          <label class="field">
            <span class="field-label">Owner</span>
            <select v-model="duplicateForm.owner_user_id" class="select">
              <option value="">Keep current owner</option>
              <option v-for="user in users" :key="user.id" :value="user.id">
                {{ getUserDisplay(user.id) }}
              </option>
            </select>
          </label>
        </div>

        <label class="field field-full">
          <span class="field-label">Summary Override</span>
          <textarea v-model="duplicateForm.summary" class="textarea" rows="2" placeholder="Leave blank to keep current" />
        </label>

        <div class="checkbox-group">
          <p>New versions start as drafts and require review.</p>

          <label class="checkbox-field">
            <input v-model="duplicateForm.copy_risk_items" type="checkbox" />
            <span>Copy risk items</span>
          </label>

          <label class="checkbox-field">
            <input v-model="duplicateForm.copy_requirement_mappings" type="checkbox" />
            <span>Copy requirement mappings</span>
          </label>

          <label class="checkbox-field">
            <input v-model="duplicateForm.copy_evidence_links" type="checkbox" />
            <span>Copy evidence links</span>
          </label>
        </div>

        <div class="modal-actions">
          <button class="button secondary" type="button" @click="showDuplicateModal = false">Cancel</button>
          <button class="button" type="submit" :disabled="duplicatingAssessment">
            {{ duplicatingAssessment ? "Duplicating..." : "Create New Version" }}
          </button>
        </div>
      </form>
    </div>
  </div>

  <section class="page">
    <header class="page-header" data-guide="risk-detail-header">
      <div>
        <p class="eyebrow">Risk Assessment</p>
        <h1 class="page-title">{{ assessment?.title ?? "Risk Assessment Detail" }}</h1>
      </div>
      <div class="header-actions">
        <button class="button secondary" type="button" @click="startGuide"><span aria-hidden="true">?</span> Guide</button>
        <button class="button secondary" type="button" @click="goBack">← Back</button>
        <button class="button" type="button" @click="refreshWorkflow" :disabled="loading">
          {{ loading ? "Refreshing…" : "Refresh" }}
        </button>
      </div>
    </header>

    <div v-if="errorMessage" class="feedback feedback-error">{{ errorMessage }}</div>
    <div v-if="successMessage" class="feedback feedback-success">{{ successMessage }}</div>

    <section v-if="loading && !assessment" class="panel">
      <div class="loading-state">Loading assessment...</div>
    </section>

    <template v-else-if="assessment">
      <!-- Assessment Overview Card -->
      <article class="panel" data-guide="risk-approval">
        <div class="panel-header assessment-overview-header">
          <div class="overview-heading">
            <h2>Overview</h2>
          </div>
          <div class="assessment-version">
            <span>Current version</span>
            <strong>{{ assessment.display_version }}</strong>
          </div>
        </div>

        <div class="assessment-toolbar" aria-label="Review workflow">
          <button v-if="assessment.status === 'draft'" class="button" @click="reviewAction('submit')">Submit for review</button>
          <template v-if="assessment.status === 'in_review'">
            <button class="button" :disabled="approvingAssessment" @click="approveAssessment">{{ approvingAssessment ? "Approving…" : "Approve assessment" }}</button>
            <button class="button secondary" @click="reviewAction('reject')">Return to draft</button>
          </template>
        </div>
        <div class="assessment-toolbar" aria-label="Assessment actions">
          <div class="assessment-toolbar-copy">
            <strong>Assessment actions</strong>
          </div>
          <div class="assessment-toolbar-buttons">
            <button class="button secondary" type="button" :disabled="assessment.status !== 'draft'" @click="showEditModal = true">Edit assessment</button>
            <button class="button danger" type="button" :disabled="deletingAssessment || assessment.status !== 'draft'" @click="deleteAssessment">{{ deletingAssessment ? "Deleting…" : "Delete assessment" }}</button>
          </div>
        </div>

        <!-- Modern overview grid -->
        <div class="overview-grid">
          <div class="overview-card">
            <div class="overview-label">Product</div>
            <div class="overview-value">{{ getProductName(assessment.product_id) }}</div>
          </div>

          <div class="overview-card">
            <div class="overview-label">Release Version</div>
            <div class="overview-value">
              {{ productRelease?.display_version ?? assessment.product_release_id ?? "—" }}
            </div>
          </div>

          <div class="overview-card">
            <div class="overview-label">Status</div>
            <div class="overview-value">
              <span class="status-pill">{{ assessment.status.replaceAll("_", " ") }}</span>
            </div>
          </div>

        </div>
        <details id="assessment-methodology" class="assessment-details">
          <summary>Assessment details</summary>
          <div class="overview-grid">
          <div class="overview-card">
            <div class="overview-label">Methodology</div>
            <div class="overview-value">{{ assessment.methodology }}</div>
          </div>

          <div class="overview-card">
            <div class="overview-label">Owner</div>
            <div class="overview-value">{{ getUserDisplay(assessment.owner_user_id) }}</div>
          </div>

          <div class="overview-card">
            <div class="overview-label">Created</div>
            <div class="overview-value">{{ formatDate(assessment.created_at) }}</div>
          </div>

          <div class="overview-card">
            <div class="overview-label">Updated</div>
            <div class="overview-value">{{ formatDate(assessment.updated_at) }}</div>
          </div>

          <div class="overview-card">
            <div class="overview-label">Approved</div>
            <div class="overview-value">{{ assessment.approved_at ? formatDate(assessment.approved_at) : "—" }}</div>
          </div>
        </div>

        <!-- Summary section -->
        <div v-if="assessment.summary" class="summary-section">
          <h3 class="summary-title">Summary</h3>
          <p class="summary-text">{{ assessment.summary }}</p>
        </div>
        </details>
      </article>

<!-- Quick Actions Bar -->
      <div class="actions-bar">
        <div class="action-group">
          <div class="action-content">
            <h3 class="action-title">Release Workflow</h3>
          </div>
          <RouterLink
            v-if="assessment.product_release_id"
            class="button"
            :to="{ name: 'release-gate', params: { releaseId: assessment.product_release_id } }"
          >
            Open Workflow →
          </RouterLink>
          <button v-else class="button" disabled title="Link this assessment to a product release first">
            No Release Linked
          </button>
        </div>

        <div class="action-group">
          <div class="action-content">
            <h3 class="action-title">Create New Version</h3>
          </div>
          <button class="button secondary" @click="showDuplicateModal = true">
            Duplicate Version →
          </button>
        </div>
      </div>

      <RiskAssessmentWorkflow :key="assessment.id" :assessment="assessment" :risks="riskItemsLoading || riskItemsError ? null : riskItems" :system="workflowSystem" :matrix="workflowMatrix" :load-error="workflowLoadError" @open-tool="openWorkflowTool" @saved="refreshWorkflow" @refresh="refreshWorkflow" @edit-risk="editRisk" @verify-risk="openRiskVerification" @draft-scenario="draftSystemScenario" />

      <section class="panel diagram-entry">
        <div>
          <h2>System diagram</h2>
          <p>Model components → analyze risks → review.</p>
        </div>
        <RouterLink class="button" :to="{name: 'system-modeler', params: {assessmentId}}">Open diagram →</RouterLink>
        <RouterLink class="button secondary" :to="{name:'component-library',query:{assessment:assessmentId}}">Save as component</RouterLink>
      </section>
      <div id="assessment-system-review" tabindex="-1">
        <SystemRiskAssessment :assessment="assessment" :risks="riskItems" @changed="loadRiskItems" @draft-scenario="draftSystemScenario" />
      </div>

      <section id="assessment-risk-register" class="panel" data-guide="risk-items" tabindex="-1">
        <div class="panel-header">
          <h2>Risk register</h2>
          <div class="risk-items-actions">
            <span class="count-badge">{{ riskItems.length }}</span>
            <button class="button" type="button" :disabled="assessment.status !== 'draft'" @click="resetRiskForm(); showRiskItemForm = !showRiskItemForm">
              {{ showRiskItemForm ? "Close" : "Add risk" }}
            </button>
          </div>
        </div>

        <div v-if="showRiskItemForm" class="editor-block">
          <h3>{{ editingRiskId ? "Edit risk" : "New risk scenario" }}</h3>
          <form class="form-grid" @submit.prevent="createRiskItem">
            <label class="field">
              <span class="field-label">Title</span>
              <input v-model="riskItemForm.title" class="input" type="text" required maxlength="255" />
            </label>

            <label class="field">
              <span class="field-label">Asset Affected</span>
              <input v-model="riskItemForm.asset_affected" class="input" type="text" required maxlength="255" />
            </label>

            <label class="field">
              <span class="field-label">Likelihood</span>
              <select v-model="riskItemForm.likelihood" class="select" required>
                <option value="" disabled>Assess in this system</option>
                <option v-for="level in riskLevels" :key="level" :value="level">{{ level }}</option>
              </select>
            </label>

            <label class="field">
              <span class="field-label">Impact</span>
              <select v-model="riskItemForm.impact" class="select" required>
                <option value="" disabled>Assess in this system</option>
                <option v-for="level in riskLevels" :key="level" :value="level">{{ level }}</option>
              </select>
            </label>

            <label class="field">
              <span class="field-label">Risk Level</span>
              <select v-model="riskItemForm.risk_level" class="select" required>
                <option value="" disabled>Assess in this system</option>
                <option v-for="level in riskLevels" :key="level" :value="level">{{ level }}</option>
              </select>
            </label>

            <label class="field">
              <span class="field-label">Status</span>
              <select v-model="riskItemForm.status" class="select">
                <option v-for="statusOption in riskItemStatuses" :key="statusOption" :value="statusOption">
                  {{ statusOption }}
                </option>
              </select>
            </label>

            <label class="field">
              <span class="field-label">Residual Risk Level</span>
              <select v-model="riskItemForm.residual_risk_level" class="select">
                <option value="">None</option>
                <option v-for="level in riskLevels" :key="level" :value="level">{{ level }}</option>
              </select>
            </label>

            <label class="field">
              <span class="field-label">Owner</span>
              <select v-model="riskItemForm.owner_user_id" class="select">
                <option value="">No owner</option>
                <option v-for="user in users" :key="user.id" :value="user.id">
                  {{ getUserDisplay(user.id) }}
                </option>
              </select>
            </label>

            <label class="field field-full">
              <span class="field-label">Description</span>
              <textarea v-model="riskItemForm.description" class="textarea" rows="3" required />
            </label>

            <label class="field field-full">
              <span class="field-label">Threat Scenario</span>
              <textarea v-model="riskItemForm.threat_scenario" class="textarea" rows="3" required placeholder="Describe the threat actor/action, compromised objective and cause." />
            </label>

            <label class="field field-full">
              <span class="field-label">Mitigation Plan</span>
              <textarea v-model="riskItemForm.mitigation_plan" class="textarea" rows="3" required />
            </label>

            <div class="form-actions field-full">
              <button class="button" type="submit" :disabled="creatingRiskItem">
                {{ creatingRiskItem ? "Saving..." : editingRiskId ? "Save risk changes" : "Create Risk Item" }}
              </button>
            </div>
          </form>
        </div>

        <div v-if="riskItemsLoading" class="loading-state">Loading risk items...</div>

        <div v-else-if="riskItems.length === 0" class="empty-state">
          No risk items recorded for this assessment yet.
        </div>

        <div v-else class="risk-items-grid">
          <article v-for="item in riskItems" :key="item.id" class="risk-card">
            <div class="risk-card-header">
              <div>
                <h3>{{ item.title }}</h3>
                <p class="risk-meta">
                  Asset: {{ item.asset_affected }} · Status: {{ item.status }}
                </p>
              </div>
              <div class="risk-card-actions">
                <span class="risk-level-pill">{{ item.risk_level }}</span>
                <button
                  class="button danger"
                  type="button"
                  :disabled="deletingRiskItemId === item.id || assessment.status !== 'draft'"
                  @click="deleteRiskItem(item)"
                >
                  {{ deletingRiskItemId === item.id ? "Deleting..." : "Delete" }}
                </button>
              </div>
            </div>

            <div class="risk-copy">
              <p>{{ item.threat_scenario }}</p>
            </div>

            <div class="risk-card-grid">
              <div><strong>Likelihood:</strong> {{ item.likelihood }}</div>
              <div><strong>Impact:</strong> {{ item.impact }}</div>
              <div><strong>Residual:</strong> {{ item.residual_risk_level ?? "—" }}</div>
              <div><strong>Owner:</strong> {{ getUserDisplay(item.owner_user_id) }}</div>
            </div>

            <details class="risk-details">
              <summary>Treatment and assignment</summary>
              <p>{{ item.description }}</p>
              <p><strong>Treatment:</strong> {{ item.mitigation_plan || 'Not recorded' }}</p>
            <!-- Task assignment for this risk item -->
            <div style="margin-top: 0.75rem; padding-top: 0.75rem; border-top: 1px solid var(--color-border, #e2e8f0);">
              <AssigneeSelector v-if="assessment.status === 'draft'"
                :assigned-to-user-id="item.owner_user_id ?? null"
                :model-due-date="item.due_date ?? null"
                @update:assigned-to-user-id="(id: string | null) => updateRiskItemAssignment(item.id, { owner_user_id: id })"
                @update:model-due-date="(d: string | null) => updateRiskItemAssignment(item.id, { due_date: d })"
              />
            </div>
            </details>
          </article>
        </div>
      </section>
    </template>
  </section>
</template>

<script setup lang="ts">
import { computed, nextTick, onMounted, reactive, ref } from "vue";
import { useRoute, useRouter } from "vue-router";

import RiskAssessmentWorkflow from "@/components/RiskAssessmentWorkflow.vue";
import SystemRiskAssessment from "@/components/SystemRiskAssessment.vue";
import { systemRiskService } from '@/services/system-risk-service';
import { requirementMappingService } from '@/services/requirement-mapping-service';
import type { SystemAssessmentState } from '@/types/system-risk';
import type { ProductRequirementMatrixRowRead } from '@/types/requirement-mapping';
import type { Candidate } from "@/types/system-risk";
import AssigneeSelector from "@/components/AssigneeSelector.vue";
import { userService, type UserSummary } from "@/services/user-service";
import { productService } from "@/services/product-service";
import { productReleaseService } from "@/services/product-release-service";
import { riskAssessmentService } from "@/services/risk-assessment-service";
import { riskItemService } from "@/services/risk-item-service";
import type { ProductReleaseRead } from "@/types/release-gate";
import type { ProductSummaryRead } from "@/types/product";
import type {
  RiskAssessmentDetailRead,
  RiskAssessmentDuplicateRequest,
  RiskAssessmentStatus,
  RiskAssessmentUpdate,
} from "@/types/risk-assessment";
import type { RiskItemCreate, RiskItemRead, RiskItemStatus, RiskLevel } from "@/types/risk-item";

const route = useRoute();
const router = useRouter();
async function openWorkflowTool(tool: 'methodology' | 'register' | 'review' | 'edit-assessment' | 'edit-methodology' | 'link-release' | 'add-risk' | 'duplicate' | 'setup'): Promise<void> {
  if (tool === 'edit-assessment' || tool === 'edit-methodology' || tool === 'link-release') {
    if (assessment.value?.status !== 'draft') return;
    syncEditForm(); showEditModal.value = true; await nextTick();
    document.querySelector<HTMLElement>(tool === 'edit-methodology' ? '#assessment-method-input' : tool === 'link-release' ? '#assessment-release-input' : '.modal-form input')?.focus(); return;
  }
  if (tool === 'duplicate') { showDuplicateModal.value = true; return; }
  if (tool === 'add-risk') { if (assessment.value?.status !== 'draft') return; resetRiskForm(); showRiskItemForm.value = true; await nextTick(); }
  if (tool === 'setup') { const setup = document.querySelector<HTMLDetailsElement>('#assessment-system-review .setup-details'); if (setup) setup.open = true; }
  const id = { setup: 'assessment-system-review', 'add-risk': 'assessment-risk-register', methodology: 'assessment-methodology', register: 'assessment-risk-register', review: 'assessment-system-review' }[tool];
  const target = document.getElementById(id);
  if (!target) return;
  if (target instanceof HTMLDetailsElement) target.open = true;
  target.scrollIntoView({ behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth', block: 'start' });
  (target.querySelector('summary') ?? target).focus();
}
function startGuide(): void { window.dispatchEvent(new Event("crane-guide-start")); }

const assessment = ref<RiskAssessmentDetailRead | null>(null);
const riskItems = ref<RiskItemRead[]>([]);
const riskItemsError = ref(false);
const workflowSystem = ref<SystemAssessmentState | null>(null);
const workflowMatrix = ref<ProductRequirementMatrixRowRead[] | null>(null);
const workflowLoadError = ref('');
async function loadWorkflowInputs(): Promise<void> {
  const current = assessment.value; if (!current) return;
  workflowSystem.value = null; workflowMatrix.value = null; workflowLoadError.value = '';
  const results = await Promise.allSettled([systemRiskService.get(current.id), current.product_release_id ? requirementMappingService.releaseMatrix(current.product_release_id) : Promise.resolve(null)]);
  if (assessment.value?.id !== current.id) return;
  if (results[0].status === 'fulfilled') workflowSystem.value = results[0].value;
  if (results[1].status === 'fulfilled') workflowMatrix.value = results[1].value;
  if (results.some(result => result.status === 'rejected')) workflowLoadError.value = 'Some saved inputs could not be loaded. Refresh before making review decisions.';
}
async function refreshWorkflow(): Promise<void> { await loadAssessment(); await loadRiskItems(); }

const users = ref<UserSummary[]>([]);
const products = ref<ProductSummaryRead[]>([]);
const productRelease = ref<any>(null);
const productReleases = ref<ProductReleaseRead[]>([]);
const loading = ref(false);
const riskItemsLoading = ref(false);
const savingAssessment = ref(false);
const approvingAssessment = ref(false);
const duplicatingAssessment = ref(false);
const creatingRiskItem = ref(false);
const editingRiskId = ref<string | null>(null);
const deletingAssessment = ref(false);
const deletingRiskItemId = ref<string | null>(null);
const showRiskItemForm = ref(false);
const showDuplicateModal = ref(false);
const showEditModal = ref(false);

const errorMessage = ref("");
const successMessage = ref("");

const assessmentStatuses: RiskAssessmentStatus[] = ["draft", "in_review", "approved", "archived"];
const riskLevels: RiskLevel[] = ["low", "medium", "high", "critical"];
const riskItemStatuses: RiskItemStatus[] = ["open", "in_progress", "mitigated", "accepted", "closed"];

const assessmentId = computed(() => String(route.params.assessmentId));

const editForm = reactive({
  title: "",
  user_version: "",
  status: "" as RiskAssessmentStatus | "",
  methodology: "",
  summary: "",
  owner_user_id: "",
  product_release_id: "",
});

const duplicateForm = reactive({
  user_version: "",
  title: "",
  product_release_id: "",
  summary: "",
  owner_user_id: "",
  reset_status_to_draft: true,
  copy_risk_items: true,
  copy_requirement_mappings: true,
  copy_evidence_links: false,
});

const riskItemForm = reactive({
  title: "",
  description: "",
  threat_scenario: "",
  asset_affected: "",
  likelihood: "medium" as RiskLevel,
  impact: "medium" as RiskLevel,
  risk_level: "medium" as RiskLevel,
  mitigation_plan: "",
  residual_risk_level: "" as RiskLevel | "",
  status: "open" as RiskItemStatus,
  owner_user_id: "",
});

function normalizeOptional(value: string | null | undefined): string | null {
  const trimmed = (value ?? "").trim();
  return trimmed.length > 0 ? trimmed : null;
}

function formatDate(value: string | null): string {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString();
}

function getUserDisplay(userId: string | null | undefined): string {
  if (!userId) return "—";

  const user = users.value.find((item: UserSummary) => item.id === userId);
  if (!user) return userId;

  const fullName = user.full_name?.trim();
  return fullName ? `${fullName} (${user.email})` : user.email;
}

function getProductName(productId: string | null | undefined): string {
  if (!productId) return "—";

  const product = products.value.find((item: ProductSummaryRead) => item.id === productId);
  if (!product) return productId;

  return "name" in product && product.name ? product.name : product.id;
}

function resetRiskForm(): void {
  editingRiskId.value = null;
  Object.assign(riskItemForm, { title: '', description: '', threat_scenario: '', asset_affected: '', likelihood: '', impact: '', risk_level: '', mitigation_plan: '', residual_risk_level: '', status: 'open', owner_user_id: '' });
}
async function editRisk(id: string): Promise<void> {
  if (assessment.value?.status !== 'draft') return;
  const risk = riskItems.value.find(item => item.id === id); if (!risk) return;
  editingRiskId.value = id;
  Object.assign(riskItemForm, { title: risk.title, description: risk.description, threat_scenario: risk.threat_scenario, asset_affected: risk.asset_affected, likelihood: risk.likelihood, impact: risk.impact, risk_level: risk.risk_level, mitigation_plan: risk.mitigation_plan, residual_risk_level: risk.residual_risk_level ?? '', status: risk.status, owner_user_id: risk.owner_user_id ?? '' });
  showRiskItemForm.value = true; await nextTick();
  await openWorkflowTool('register'); document.querySelector<HTMLElement>('#assessment-risk-register .form-grid input')?.focus();
}
async function openRiskVerification(id: string): Promise<void> {
  await openWorkflowTool('review');
  const detail = Array.from(document.querySelectorAll<HTMLDetailsElement>('[data-risk-verification]')).find(item => item.dataset.riskVerification === id);
  if (detail) { detail.open = true; detail.scrollIntoView({ block: 'start', behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth' }); detail.querySelector('summary')?.focus(); }
}

function draftSystemScenario(candidate: Candidate): void {
  resetRiskForm();
  riskItemForm.title = candidate.title.slice(0, 255);
  riskItemForm.description = `Integration scenario suggested by ${candidate.rule_version}. Assess likelihood and impact in this system.`;
  riskItemForm.threat_scenario = candidate.scenario;
  riskItemForm.asset_affected = candidate.instance_keys.join(", ") || "Whole system";
  riskItemForm.mitigation_plan = candidate.mitigation_suggestion ?? "";
  riskItemForm.likelihood = "" as RiskLevel;
  riskItemForm.impact = "" as RiskLevel;
  riskItemForm.risk_level = "" as RiskLevel;
  riskItemForm.residual_risk_level = "";
  riskItemForm.status = "open";
  showRiskItemForm.value = true;
  nextTick(() => openWorkflowTool('register'));
}

async function reviewAction(action: "submit" | "reject"): Promise<void> {
  try {
    if (action === "reject") {
      const reason = window.prompt("Reason for returning this assessment to draft (at least 5 characters):");
      if (!reason) return;
      await riskAssessmentService.reject(assessmentId.value, reason);
    } else await riskAssessmentService.submit(assessmentId.value);
    await loadAssessment();
  } catch (error: any) { errorMessage.value = error?.message ?? "Could not change review status."; }
}

async function loadUsers(): Promise<void> {
  try {
    users.value = await userService.listSummary();
  } catch (error: any) {
    console.error("Failed to load users.", error);
  }
}

async function loadProducts(): Promise<void> {
  try {
    products.value = await productService.list();
  } catch (error: any) {
    console.error("Failed to load products.", error);
  }
}

async function loadProductRelease(releaseId: string): Promise<void> {
  try {
    productRelease.value = await productReleaseService.get(releaseId);
  } catch (error: any) {
    console.error("Failed to load product release.", error);
  }
}

function syncEditForm(): void {
  if (!assessment.value) return;
  editForm.title = assessment.value.title;
  editForm.user_version = assessment.value.user_version ?? "";
  editForm.status = assessment.value.status;
  editForm.methodology = assessment.value.methodology;
  editForm.summary = assessment.value.summary ?? "";
  editForm.owner_user_id = assessment.value.owner_user_id ?? "";
  editForm.product_release_id = assessment.value.product_release_id ?? "";
}

async function loadAssessment(): Promise<void> {
  loading.value = true;
  errorMessage.value = "";

  try {
    assessment.value = await riskAssessmentService.get(assessmentId.value);
    syncEditForm();
    productReleases.value = await productReleaseService.list(assessment.value.product_id);
    // Load product release if linked
    if (assessment.value?.product_release_id) {
      await loadProductRelease(assessment.value.product_release_id);
    }
  } catch (error: any) {
    errorMessage.value = error?.message ?? "Failed to load assessment.";
  } finally {
    loading.value = false;
  }
}

async function loadRiskItems(): Promise<void> {
  riskItemsLoading.value = true; riskItemsError.value = false;

  try {
    riskItems.value = await riskItemService.listByAssessment(assessmentId.value);
  } catch (error: any) {
    riskItemsError.value = true;
    errorMessage.value = error?.message ?? "Failed to load risk items.";
  } finally {
    riskItemsLoading.value = false;
  }
  await loadWorkflowInputs();
}

async function updateAssessment(): Promise<void> {
  savingAssessment.value = true;
  errorMessage.value = "";
  successMessage.value = "";

  try {
    const payload: RiskAssessmentUpdate = {
      title: editForm.title.trim() || undefined,
      user_version: normalizeOptional(editForm.user_version),

      methodology: editForm.methodology.trim() || undefined,
      summary: editForm.summary.trim() || undefined,
      owner_user_id: normalizeOptional(editForm.owner_user_id) ?? undefined,
      product_release_id: normalizeOptional(editForm.product_release_id),
    };

    await riskAssessmentService.update(assessmentId.value, payload);
    successMessage.value = "Assessment updated.";
    showEditModal.value = false;
    await loadWorkflowInputs();
    await loadAssessment();
  } catch (error: any) {
    errorMessage.value = error?.message ?? "Failed to update assessment.";
  } finally {
    savingAssessment.value = false;
  }
}

async function approveAssessment(): Promise<void> {
  approvingAssessment.value = true;
  errorMessage.value = "";
  successMessage.value = "";

  try {
    await riskAssessmentService.approve(assessmentId.value, {});
    successMessage.value = "Assessment approved.";
    await loadAssessment();
  } catch (error: any) {
    errorMessage.value = error?.message ?? "Failed to approve assessment.";
  } finally {
    approvingAssessment.value = false;
  }
}

async function duplicateAssessment(): Promise<void> {
  duplicatingAssessment.value = true;
  errorMessage.value = "";
  successMessage.value = "";

  try {
    const payload: RiskAssessmentDuplicateRequest = {
      user_version: normalizeOptional(duplicateForm.user_version),
      title: normalizeOptional(duplicateForm.title),
      product_release_id: normalizeOptional(duplicateForm.product_release_id),
      summary: normalizeOptional(duplicateForm.summary),
      owner_user_id: normalizeOptional(duplicateForm.owner_user_id),
      reset_status_to_draft: duplicateForm.reset_status_to_draft,
      copy_risk_items: duplicateForm.copy_risk_items,
      copy_requirement_mappings: duplicateForm.copy_requirement_mappings,
      copy_evidence_links: duplicateForm.copy_evidence_links,
    };

    const duplicated = await riskAssessmentService.duplicateVersion(assessmentId.value, payload);

    successMessage.value = "Assessment display_version duplicated.";
    router.push({
      name: "risk-assessment-detail",
      params: { assessmentId: duplicated.id },
    });
  } catch (error: any) {
    errorMessage.value = error?.message ?? "Failed to duplicate assessment.";
  } finally {
    duplicatingAssessment.value = false;
  }
}

async function createRiskItem(): Promise<void> {
  creatingRiskItem.value = true;
  errorMessage.value = "";
  successMessage.value = "";

  try {
    const fields = {
      title: riskItemForm.title.trim(),
      description: riskItemForm.description.trim(),
      threat_scenario: riskItemForm.threat_scenario.trim(),
      asset_affected: riskItemForm.asset_affected.trim(),
      likelihood: riskItemForm.likelihood,
      impact: riskItemForm.impact,
      risk_level: riskItemForm.risk_level,
      mitigation_plan: riskItemForm.mitigation_plan.trim(),
      residual_risk_level: riskItemForm.residual_risk_level || null,
      status: riskItemForm.status,
      owner_user_id: normalizeOptional(riskItemForm.owner_user_id),
    };

    if (editingRiskId.value) await riskItemService.update(editingRiskId.value, fields);
    else await riskItemService.create({ risk_assessment_id: assessmentId.value, ...fields });

    successMessage.value = editingRiskId.value ? 'Risk item updated.' : 'Risk item created.';
    editingRiskId.value = null;
    showRiskItemForm.value = false;

    riskItemForm.title = "";
    riskItemForm.description = "";
    riskItemForm.threat_scenario = "";
    riskItemForm.asset_affected = "";
    riskItemForm.likelihood = "medium";
    riskItemForm.impact = "medium";
    riskItemForm.risk_level = "medium";
    riskItemForm.mitigation_plan = "";
    riskItemForm.residual_risk_level = "";
    riskItemForm.status = "open";
    riskItemForm.owner_user_id = "";

    await loadAssessment();
    await loadRiskItems();
  } catch (error: any) {
    errorMessage.value = error?.message ?? "Could not save the risk item.";
  } finally {
    creatingRiskItem.value = false;
  }
}

async function deleteAssessment(): Promise<void> {
  if (!assessment.value) return;
  if (!window.confirm(`Delete the risk assessment "${assessment.value.title}" and all of its risk items? This cannot be undone.`)) return;

  deletingAssessment.value = true;
  errorMessage.value = "";

  try {
    await riskAssessmentService.remove(assessmentId.value);
    router.push({ name: "risk-assessments" });
  } catch (error: any) {
    errorMessage.value = error?.message ?? "Failed to delete assessment.";
    deletingAssessment.value = false;
  }
}

async function deleteRiskItem(item: RiskItemRead): Promise<void> {
  if (!window.confirm(`Delete the risk item "${item.title}"? This cannot be undone.`)) return;

  deletingRiskItemId.value = item.id;
  errorMessage.value = "";
  successMessage.value = "";

  try {
    await riskItemService.remove(item.id);
    riskItems.value = riskItems.value.filter((riskItem) => riskItem.id !== item.id);
    successMessage.value = "Risk item deleted.";
  } catch (error: any) {
    errorMessage.value = error?.message ?? "Failed to delete risk item.";
  } finally {
    deletingRiskItemId.value = null;
  }
}

async function updateRiskItemAssignment(
  itemId: string,
  patch: { owner_user_id?: string | null; due_date?: string | null },
): Promise<void> {
  try {
    const updated = await riskItemService.update(itemId, patch);
    const idx = riskItems.value.findIndex((r: RiskItemRead) => r.id === itemId);
    if (idx !== -1) riskItems.value[idx] = updated;
  } catch {
    // Silent — the UI stays unchanged if the patch fails.
  }
}

function goBack(): void {
  router.push({ name: "risk-assessments" });
}

onMounted(async () => {
  await loadUsers();
  await loadProducts();
  await loadAssessment();
  await loadRiskItems();
});
</script>

<style scoped>
.assessment-details{margin-top:16px}.assessment-details>summary,.risk-details>summary{cursor:pointer;font-size:var(--text-sm);font-weight:600;color:var(--color-text-muted);padding:10px 0}.assessment-details .overview-grid{margin-top:12px}.diagram-entry{display:flex;align-items:center;gap:12px;flex-wrap:wrap}.diagram-entry>div{flex:1;min-width:220px}.diagram-entry h2{margin:0}.diagram-entry p{margin:6px 0 0;color:var(--color-text-muted);font-size:var(--text-sm)}.risk-details{margin-top:12px;border-top:1px solid var(--color-border)}.risk-details p{font-size:var(--text-sm);line-height:1.6}

/* ── Modal ───────────────────────────────────────────────────────────────────── */
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  backdrop-filter: blur(4px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
  padding: 1rem;
  animation: fadeIn 0.15s ease;
}

@keyframes fadeIn {
  from {
    opacity: 0;
  }
  to {
    opacity: 1;
  }
}

.modal-content {
  background: linear-gradient(180deg, var(--color-card-start), var(--color-card-end));
  border: 1px solid var(--color-border);
  border-radius: var(--radius-lg);
  max-width: 600px;
  width: 100%;
  max-height: 90vh;
  overflow-y: auto;
  box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.3);
  animation: slideUp 0.2s ease;
}

@keyframes slideUp {
  from {
    transform: translateY(20px);
    opacity: 0;
  }
  to {
    transform: translateY(0);
    opacity: 1;
  }
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1.5rem;
  border-bottom: 1px solid var(--color-border);
}

.modal-header h2 {
  margin: 0;
  font-size: var(--text-xl);
}

.modal-close {
  background: none;
  border: none;
  font-size: var(--text-xl);
  cursor: pointer;
  color: var(--color-text-muted);
  transition: color 0.2s;
  padding: 0;
  width: 2rem;
  height: 2rem;
  display: flex;
  align-items: center;
  justify-content: center;
}

.modal-close:hover {
  color: var(--color-text);
}

.modal-form {
  padding: 1.5rem;
  display: flex;
  flex-direction: column;
  gap: 1.2rem;
}

.form-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 1rem;
}

.checkbox-group {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.modal-actions {
  display: flex;
  gap: 1rem;
  justify-content: flex-end;
  padding-top: 1rem;
  border-top: 1px solid var(--color-border);
  margin-top: 1rem;
}

/* ── Page Layout ─────────────────────────────────────────────────────────────── */
.page {
  display: flex;
  flex-direction: column;
  gap: 1.2rem;
  font-size: var(--text-sm);
}

.eyebrow {
  margin: 0 0 0.25rem;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  font-size: var(--text-xs);
  color: var(--color-text-muted);
}

.page-header,
.panel-header,
.risk-card-header {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
  align-items: flex-start;
}

.page-header h1,
.panel-header h2,
.risk-card-header h3 {
  margin: 0;
}

.page-header h1 { font-size: var(--text-3xl); }
.panel-header h2 { font-size: var(--text-xl); }
.risk-card-header h3 { font-size: var(--text-lg); }
.button, .input, .select, .textarea { font-size: var(--text-sm); }

.page-subtitle {
  margin: 0.4rem 0 0;
}

.header-actions,
.form-actions {
  display: flex;
  gap: 0.75rem;
}

.risk-items-actions {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

/* ── Actions Bar ─────────────────────────────────────────────────────────────── */
.actions-bar {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 1.25rem;
}

.action-group {
  display: flex;
  align-items: center;
  gap: 1rem;
  padding: 1.2rem;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  background: var(--color-surface-soft);
  transition: all 0.2s ease;
}

.action-group:hover {
  border-color: var(--color-primary);
  background: var(--color-surface-elevated);
}

.action-content {
  flex: 1;
}

.action-title {
  margin: 0 0 0.3rem;
  font-size: var(--text-sm);
  font-weight: 700;
  color: var(--color-text);
}

.action-description {
  margin: 0;
  font-size: var(--text-xs);
  color: var(--color-text-muted);
  line-height: 1.4;
}

/* ── Edit Form ───────────────────────────────────────────────────────────────── */
.edit-form {
  display: flex;
  flex-direction: column;
  gap: 1.2rem;
}

.form-grid-2 {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 1rem;
}

.panel-description {
  margin: 0.4rem 0 0;
  font-size: var(--text-xs);
  color: var(--color-text-muted);
}

/* ── Responsive ──────────────────────────────────────────────────────────────── */
@media (max-width: 1200px) {
  .form-grid-2 {
    grid-template-columns: repeat(2, 1fr);
  }

  .actions-bar {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 768px) {
  .form-grid-2,
  .form-row {
    grid-template-columns: 1fr;
  }

  .modal-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 1rem;
  }

  .modal-close {
    align-self: flex-end;
    margin-top: -0.5rem;
  }

  .action-group {
    flex-direction: column;
    text-align: center;
  }

  .action-content {
    width: 100%;
  }

}

.details-grid {
  display: grid;
  grid-template-columns: 1.2fr 1fr;
  gap: 1.25rem;
}

.panel {
  background: linear-gradient(180deg, var(--color-card-start), var(--color-card-end));
  border: 1px solid var(--color-border);
  border-radius: var(--radius-lg);
  padding: 1rem;
  color: var(--color-text);
  box-shadow: var(--shadow-lg);
  backdrop-filter: blur(14px);
}

/* ── Modern Overview Grid ──────────────────────────────────────────────────── */
.overview-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 1rem;
  margin-bottom: 1.5rem;
}

.overview-card {
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
  padding: 0.9rem 1rem;
  border-radius: var(--radius-md);
  background: var(--color-surface-soft);
  border: 1px solid var(--color-border);
  transition: all 0.2s ease;
}

.overview-card:hover {
  border-color: var(--color-primary);
  background: var(--color-surface-elevated);
}

.overview-label {
  font-size: var(--text-xs);
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--color-text-muted);
}

.overview-value {
  font-size: var(--text-sm);
  font-weight: 600;
  color: var(--color-text);
  word-break: break-word;
}

.summary-section {
  padding: 1rem;
  border-radius: var(--radius-md);
  background: var(--color-surface-soft);
  border: 1px solid var(--color-border);
}

.summary-title {
  margin: 0 0 0.5rem;
  font-size: var(--text-sm);
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--color-text-muted);
}

.summary-text {
  margin: 0;
  font-size: var(--text-sm);
  line-height: 1.5;
  color: var(--color-text);
}

/* ── Overview Actions ────────────────────────────────────────────────────────── */
.assessment-overview-header {
  align-items: flex-start;
}

.overview-heading {
  min-width: 0;
}

.overview-kicker,
.overview-description {
  margin: 0;
}

.overview-kicker {
  color: var(--color-primary);
  font-size: var(--text-xs);
  font-weight: 700;
  letter-spacing: 0.06em;
  text-transform: uppercase;
}

.overview-description {
  margin-top: 0.3rem;
  color: var(--color-text-muted);
  font-size: var(--text-xs);
}

.assessment-version {
  display: grid;
  gap: 0.15rem;
  max-width: min(24rem, 100%);
  padding: 0.6rem 0.75rem;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  background: var(--color-surface-elevated);
  text-align: right;
}

.assessment-version span,
.assessment-toolbar-copy small {
  color: var(--color-text-muted);
  font-size: var(--text-xs);
}

.assessment-version strong {
  overflow-wrap: anywhere;
}

.assessment-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  margin: 1rem 0 1.25rem;
  padding: 0.75rem;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  background: var(--color-surface-soft);
}

.assessment-toolbar-copy {
  display: grid;
  gap: 0.15rem;
}

.assessment-toolbar-buttons {
  display: flex;
  gap: 0.5rem;
  flex-shrink: 0;
}

.assessment-toolbar-buttons .button {
  min-height: 38px;
  white-space: nowrap;
}

.detail-full {
  grid-column: 1 / -1;
}

/* ── Form Styling ────────────────────────────────────────────────────────────── */
.form-grid,
.form-grid-2 {
  display: grid;
  gap: 1rem;
}

.form-grid {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.field,
.checkbox-field {
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
}

.form-actions {
  display: flex;
  gap: 0.75rem;
  padding-top: 1rem;
  border-top: 1px solid var(--color-border);
}

.checkbox-field {
  flex-direction: row;
  align-items: center;
  gap: 0.65rem;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  padding: 0.85rem 0.95rem;
  background: var(--color-surface-soft);
}

.field-label,
.checkbox-field span {
  font-size: var(--text-xs);
  font-weight: 700;
  color: var(--color-text-muted);
  text-transform: uppercase;
  letter-spacing: 0.06em;
}

.checkbox-field input {
  accent-color: var(--color-primary);
}

.field-full {
  grid-column: 1 / -1;
}

.status-pill,
.risk-level-pill {
  display: inline-flex;
  align-items: center;
  border-radius: 999px;
  background: var(--color-status-bg);
  color: var(--color-status-text);
  border: 1px solid var(--color-status-border);
  padding: 0.28rem 0.62rem;
  font-size: var(--text-xs);
  font-weight: 600;
  text-transform: capitalize;
}

.count-badge {
  min-width: 2rem;
  text-align: center;
  padding: 0.35rem 0.65rem;
  border-radius: 999px;
  background: var(--color-surface-elevated);
  border: 1px solid var(--color-border);
  color: var(--color-text);
  font-weight: 700;
}

.accent-badge {
  background: var(--color-success-bg);
  color: var(--color-success-text);
}

.placeholder-box {
  border: 1px dashed var(--color-border);
  border-radius: var(--radius-md);
  padding: 1rem;
  background: var(--color-surface-soft);
}

.placeholder-title {
  margin: 0 0 0.4rem;
  font-weight: 700;
}

.placeholder-text {
  margin: 0 0 0.8rem;
  color: var(--color-text-muted);
}

.placeholder-actions {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  flex-wrap: wrap;
  margin-bottom: 0.9rem;
}

.workflow-link {
  text-decoration: none;
}

.placeholder-note {
  margin: 0;
  color: var(--color-text-muted);
}

.placeholder-list {
  margin: 0;
  padding-left: 1.25rem;
  color: var(--color-text);
}

.editor-block {
  margin-bottom: 1rem;
  padding: 1rem;
  border-radius: var(--radius-md);
  border: 1px solid var(--color-border);
  background: var(--color-surface-soft);
}

.risk-items-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 1rem;
}

.risk-card {
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  padding: 1rem;
  background: linear-gradient(180deg, var(--color-card-start), var(--color-card-end));
  color: var(--color-text);
  box-shadow: inset 0 1px 0 var(--color-surface-elevated);
}

.risk-card-actions {
  display: flex;
  align-items: center;
  gap: 0.65rem;
}

.risk-meta {
  margin: 0.35rem 0 0;
  color: var(--color-text-muted);
  text-transform: capitalize;
}

.risk-copy {
  display: grid;
  gap: 0.7rem;
  margin-top: 0.9rem;
}

.risk-copy p {
  margin: 0;
}

.risk-card-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.75rem;
  margin-top: 0.9rem;
}

.risk-card-grid > div {
  border: 1px solid var(--color-border);
  border-radius: 10px;
  padding: 0.8rem 0.9rem;
  background: var(--color-surface-soft);
}

.mono {
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  word-break: break-all;
}

.feedback,
.loading-state,
.empty-state {
  border-radius: var(--radius-md);
  padding: 0.9rem 1rem;
}

.feedback {
  margin-bottom: 0.9rem;
}

.loading-state,
.empty-state {
  background: var(--color-surface-soft);
  border: 1px dashed var(--color-border);
  color: var(--color-text-muted);
}

.feedback-error {
  background: var(--color-danger-bg);
  border: 1px solid var(--color-danger-border);
  color: var(--color-danger-text);
}

.feedback-success {
  background: var(--color-success-bg);
  border: 1px solid var(--color-success-border);
  color: var(--color-success-text);
}

@media (max-width: 1200px) {
  .overview-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 768px) {
  .assessment-version {
    max-width: none;
    text-align: left;
  }

  .assessment-toolbar {
    align-items: stretch;
    flex-direction: column;
  }

  .assessment-toolbar-buttons {
    display: grid;
    grid-template-columns: 1fr;
  }

  .assessment-toolbar-buttons .button {
    width: 100%;
  }

  .overview-grid,
  .details-grid,
  .form-grid,
  .risk-card-grid {
    grid-template-columns: 1fr;
  }

  .page-header,
  .panel-header,
  .header-actions,
  .form-actions,
  .risk-card-header,
  .risk-items-actions {
    flex-direction: column;
    align-items: stretch;
  }
}
</style>

<style>
/* ── Card border visibility in light mode ── */
[data-theme="light"] .page .panel {
  box-shadow: 0 2px 6px rgba(0,0,0,0.09), 0 0 0 1px rgba(0,0,0,0.16);
  border-color: transparent;
}
[data-theme="light"] .page .overview-card {
  box-shadow: 0 1px 4px rgba(0,0,0,0.08), 0 0 0 1px rgba(0,0,0,0.14);
  border-color: transparent;
}
[data-theme="light"] .page .risk-card {
  box-shadow: 0 1px 4px rgba(0,0,0,0.08), 0 0 0 1px rgba(0,0,0,0.14);
  border-color: transparent;
}
</style>

<template>
  <details class="panel risk-workspace-panel workflow" open>
    <summary class="workflow-title">Risk workflow <span>prEN 40000-1-2</span></summary>
    <div class="workflow-layout">
      <div :id="`${id}-map`" class="workflow-map" tabindex="-1">
        <div class="map-toolbar"><span>Process</span><span>Select a stage</span></div>
        <svg viewBox="0 0 450 830" role="group" :aria-labelledby="`${id}-map-title ${id}-map-description`" @keydown="onMapKeydown">
          <title :id="`${id}-map-title`">Risk management flowchart</title>
          <desc :id="`${id}-map-description`">CRA requirements lead to context, acceptance criteria, risk assessment, treatment, communication and monitoring. Treatment can repeat assessment; monitoring can update earlier elements.</desc>
          <defs>
            <marker :id="`${id}-arrow`" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="currentColor" /></marker>
          </defs>
          <g class="connectors" aria-hidden="true">
            <rect x="56" y="366" width="328" height="214" rx="16" class="assessment-group" />
            <text x="220" y="384" class="map-label">Risk assessment · 6.4</text>
            <path v-for="(line, index) in flowLines" :key="index" :d="line" class="flow" :marker-end="`url(#${id}-arrow)`" />
            <path d="M70 630H42Q30 630 30 618V485Q30 473 42 473H56" class="feedback-loop" :marker-end="`url(#${id}-arrow)`" />
            <text transform="translate(17 545) rotate(-90)" class="map-label">Reassess</text>
            <path d="M370 782H396Q410 782 410 768V182Q410 168 396 168H370" class="feedback-loop" :marker-end="`url(#${id}-arrow)`" />
            <text transform="translate(435 480) rotate(90)" class="map-label">Review & update</text>
          </g>
          <g
            v-for="(item, index) in riskWorkflowSteps" :key="item.key"
            :ref="element => { nodeElements[index] = element as SVGElement | null; }"
            class="flow-node" :class="{ selected: selected === index }" :style="{ '--node-color': item.graph.color }"
            role="button" tabindex="0" :aria-label="`${item.title}: ${progress[item.key].label}`" :aria-current="selected === index ? 'step' : undefined"
            :aria-pressed="selected === index" :aria-controls="`${id}-content`" :data-stage="item.key"
            @click="selectStage(index)" @keydown.enter.prevent="selectStage(index)" @keydown.space.prevent="selectStage(index)"
          >
            <title>{{ item.title }} · {{ progress[item.key].label }}</title>
            <rect :x="item.graph.x" :y="item.graph.y" :width="item.graph.width" :height="item.graph.height" rx="12" />
            <circle class="node-index-disc" :cx="item.graph.x + 21" :cy="item.graph.y + item.graph.height / 2" r="11" aria-hidden="true" />
            <text class="node-index" :x="item.graph.x + 21" :y="item.graph.y + item.graph.height / 2 + 3.5" aria-hidden="true">{{ String(index + 1).padStart(2, '0') }}</text>
            <text :x="item.graph.x + item.graph.width / 2 + 12" :y="item.graph.y + item.graph.height / 2 + (item.graph.labels.length === 1 ? 4 : -3)">{{ item.graph.labels[0] }}</text>
            <circle class="node-status" :class="progress[item.key].state" :cx="item.graph.x + item.graph.width - 14" :cy="item.graph.y + item.graph.height / 2" r="3.5" aria-hidden="true" />
            <text v-if="item.graph.labels[1]" class="node-subtitle" :x="item.graph.x + item.graph.width / 2 + 12" :y="item.graph.y + item.graph.height / 2 + 12">{{ item.graph.labels[1] }}</text>
          </g>
        </svg>
      </div>
      <section :id="`${id}-content`" ref="content" class="step-content" :style="{ '--step-color': step.graph.color }" aria-live="polite" aria-atomic="true" :aria-labelledby="`${id}-stage-heading`">
          <header class="step-heading">
            <div class="step-meta"><span class="progress-state" :class="currentProgress.state">{{ currentProgress.label }}</span><span>{{ String(selected + 1).padStart(2, '0') }} / {{ riskWorkflowSteps.length }}</span><span>{{ step.clause }}</span></div>
            <div class="step-title-row">
              <h2 :id="`${id}-stage-heading`">{{ step.graph.labels[0] }}</h2>
              <div class="step-navigation" aria-label="Stage navigation">
                <button type="button" aria-label="Previous stage" title="Previous stage" @click="move(-1)">←</button>
                <button type="button" aria-label="Next stage" title="Next stage" @click="move(1)">→</button>
              </div>
            </div>
            <p class="step-summary">{{ step.summary }}</p>
          </header>
          <div class="assessment-live">
            <div class="live-heading"><span>This assessment</span><button type="button" class="quiet-button" :disabled="dirty || saving" @click="$emit('refresh')">Refresh</button></div>
            <p v-if="loadError" class="record-error" role="alert">{{ loadError }}</p>
            <ul v-if="currentProgress.facts.length" class="live-facts"><li v-for="fact in currentProgress.facts" :key="fact">{{ fact }}</li></ul>
            <ul v-if="currentProgress.gaps.length" class="live-gaps"><li v-for="gap in currentProgress.gaps.slice(0, 4)" :key="gap">{{ gap }}</li></ul>
            <small v-if="currentProgress.gaps.length > 4">{{ currentProgress.gaps.length - 4 }} more fields need input.</small>
          </div>
          <div class="deliverable"><span>Deliverable</span><strong>{{ step.deliverable }}</strong></div>
          <div class="workflow-actions">
            <button v-if="!assessment.product_release_id && editable" type="button" class="button" @click="$emit('open-tool', 'link-release')">Link release</button>
            <button v-if="!editable" type="button" class="button secondary" @click="$emit('open-tool', 'duplicate')">Create draft version</button>
            <RouterLink v-if="step.key === 'cra'" class="button" :to="{ name: 'product-detail', params: { productId: assessment.product_id } }">Product scope</RouterLink>
            <RouterLink v-else-if="step.tool === 'annex'" class="button" :to="annexRoute">Annex matrix</RouterLink>
            <RouterLink v-else-if="step.tool === 'diagram'" class="button" :to="{ name: 'system-modeler', params: { assessmentId: assessment.id } }">Open diagram</RouterLink>
            <button v-else-if="step.tool === 'details'" class="button" type="button" @click="$emit('open-tool', editable ? 'edit-methodology' : 'methodology')">{{ editable ? 'Edit methodology' : 'Methodology' }}</button>
            <button v-else-if="step.tool === 'register'" class="button" type="button" @click="$emit('open-tool', 'register')">Risk register</button>
            <RouterLink v-else-if="step.tool === 'documentation'" class="button" :to="{ name: 'product-detail', params: { productId: assessment.product_id } }">Product docs</RouterLink>
            <RouterLink v-else-if="step.tool === 'monitoring'" class="button" :to="{ name: 'vulnerability-handling' }">Vulnerabilities</RouterLink>
            <button v-else class="button" type="button" @click="$emit('open-tool', 'review')">Review controls</button>
            <button v-if="step.key === 'context' || step.key === 'assets'" class="button secondary" type="button" @click="$emit('open-tool', 'setup')">System setup</button>
            <button v-if="step.key === 'threats' && editable" class="button secondary" type="button" @click="$emit('open-tool', 'add-risk')">Add risk scenario</button>
            <RouterLink v-if="step.key === 'requirements'" class="button secondary" :to="{ name: 'vulnerability-handling' }">Vulnerabilities</RouterLink>
            <button v-if="step.key === 'treatment'" class="button secondary" type="button" @click="selectByKey('estimation')">↶ Reassess</button>
            <button v-if="step.key === 'monitoring'" class="button secondary" type="button" @click="selectByKey('context')">↶ Revisit context</button>
          </div>
          <p v-if="!editable" class="record-note">This version is locked. Create a draft version to change its records.</p>
          <form v-if="recordFields.length || step.key === 'assets'" class="stage-records" @submit.prevent="saveRecords">
            <fieldset :disabled="!editable || saving">
              <legend>{{ step.key === 'assets' ? 'Assets and objectives' : 'Process record' }}</legend>
              <label v-for="field in recordFields" :key="field.key" class="record-field">
                <span>{{ field.label }}</span>
                <input v-if="field.date" v-model="draft[field.key]" type="date">
                <textarea v-else v-model="draft[field.key]" rows="3" maxlength="8000" :placeholder="field.hint" />
              </label>
              <template v-if="step.key === 'assets'">
                <div v-for="(asset, index) in draft.assets" :key="index" class="asset-record">
                  <label class="record-field"><span>Asset</span><input v-model="asset.name" maxlength="255" required placeholder="e.g. Unlock command"></label>
                  <label class="record-field"><span>Security objectives</span><textarea v-model="asset.objectives" rows="2" maxlength="2000" required placeholder="e.g. Authenticity and integrity; only authorised users may unlock." /></label>
                  <button type="button" class="quiet-button" @click="draft.assets.splice(index, 1)">Remove asset</button>
                </div>
                <button type="button" class="button secondary" :disabled="draft.assets.length >= 200" @click="draft.assets.push({ name: '', objectives: '' })">Add asset</button>
              </template>
            </fieldset>
            <div v-if="editable" class="record-actions"><button class="button" type="submit" :disabled="saving || !dirty">{{ saving ? 'Saving…' : 'Save records' }}</button><span v-if="dirty">Unsaved changes</span><span v-else>Saved records</span></div>
          </form>
          <div v-if="saveError" class="record-error" role="alert">{{ saveError }} <button type="button" class="quiet-button" @click="reloadRecords">Reload saved records</button></div><p v-if="saveMessage" role="status">{{ saveMessage }}</p>
          <p v-if="['estimation', 'evaluation'].includes(step.key) && !assessment.workflow_json?.acceptance_criteria?.trim()"><button type="button" class="quiet-button" @click="selectByKey('criteria')">Define acceptance criteria first →</button></p>
          <div v-if="step.key === 'threats' && pendingScenarios.length" class="scenario-list">
            <h3>Scenarios to review</h3>
            <article v-for="candidate in pendingScenarios" :key="candidate.key"><strong>{{ candidate.title }}</strong><p>{{ candidate.scenario }}</p><button class="button secondary" type="button" :disabled="!editable" @click="$emit('draft-scenario', candidate)">Assess scenario</button></article>
          </div>
          <div v-if="['estimation', 'evaluation', 'treatment'].includes(step.key) && visibleRisks.length" class="actual-risks">
            <h3>Saved risk register</h3>
            <article v-for="risk in visibleRisks" :key="risk.id"><strong>{{ risk.title }}</strong><p>{{ risk.likelihood }} likelihood · {{ risk.impact }} impact · {{ risk.risk_level }} risk</p><p>Residual: {{ risk.residual_risk_level || 'Not assessed' }} · {{ risk.status.replaceAll('_', ' ') }}</p><button v-if="step.key === 'estimation'" class="button secondary" type="button" :disabled="!editable" @click="$emit('edit-risk', risk.id)">Edit ratings</button><button v-else class="button secondary" type="button" @click="$emit('verify-risk', risk.id)">Review treatment and reasoning</button></article>
            <button v-if="(risks?.length ?? 0) > 5" type="button" class="quiet-button" @click="$emit('open-tool', 'register')">View all {{ risks?.length }} risks →</button>
          </div>
          <div :key="step.key" class="reference-details">
            <details class="guidance-details">
              <summary>Requirements &amp; evidence</summary>
              <div class="guidance-body">
                <p>{{ step.description }}</p>
                <div class="guidance-section"><h3>Inputs</h3><ul><li v-for="item in step.inputs" :key="item">{{ item }}</li></ul></div>
                <div class="guidance-section"><h3>Requirements</h3><ul><li v-for="item in step.requirements" :key="item">{{ item }}</li></ul></div>
                <div class="guidance-section"><h3>Outputs</h3><ul><li v-for="item in step.outputs" :key="item">{{ item }}</li></ul></div>
                <div class="guidance-section assessment-guidance"><h3>Review criteria</h3><p>{{ step.assessment }}</p></div>
                <RiskWorkflowVisual v-if="step.visual.kind === 'chain'" :visual="step.visual" />
              </div>
            </details>
            <details class="guidance-details">
              <summary>Worked example &amp; pitfalls</summary>
              <div class="guidance-body">
                <RiskWorkflowVisual v-if="step.visual.kind !== 'chain'" :key="step.key" :visual="step.visual" /><div class="guidance-section"><h3>Smart door lock</h3><p>{{ step.example }}</p></div>
                <div class="guidance-section"><h3>Watch out</h3><ul><li v-for="item in step.mistakes" :key="item">{{ item }}</li></ul></div>
              </div>
            </details>
          </div>
          <a class="back-to-map" :href="`#${id}-map`">↑ Flowchart</a>
      </section>
    </div>
    <details class="source-details">
      <summary>Draft standard · Guidance only</summary>
      <p>Source: supplied prEN 40000-1-2 explorer, Figure 1 (October 2025 draft). Check the applicable standard. Reference material does not assign PASS verdicts. Process records are saved with this assessment; example controls do not change risk ratings.</p>
      <p>Keyboard: Tab to a box; Enter or Space to select; ← / → to navigate. Dashed arrows show reassessment and review loops.</p>
    </details>
  </details>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, useId, watch } from 'vue';
import { onBeforeRouteLeave, RouterLink, useRoute } from 'vue-router';
import RiskWorkflowVisual from '@/components/RiskWorkflowVisual.vue';
import { riskWorkflowSteps } from '@/data/risk-workflow';
import { riskAssessmentService } from '@/services/risk-assessment-service';
import { emptyRiskWorkflow, type RiskWorkflowRecord } from '@/types/risk-workflow';
import { workflowRecordFields } from '@/data/risk-workflow-records';
import { workflowProgress } from '@/data/risk-workflow-progress';
import type { RiskItemRead } from '@/types/risk-item';
import type { Candidate, SystemAssessmentState } from '@/types/system-risk';
import type { ProductRequirementMatrixRowRead } from '@/types/requirement-mapping';
import type { RiskAssessmentDetailRead } from '@/types/risk-assessment';

const props = withDefaults(defineProps<{ assessment: RiskAssessmentDetailRead; risks?: RiskItemRead[] | null; system?: SystemAssessmentState | null; matrix?: ProductRequirementMatrixRowRead[] | null; loadError?: string }>(), { risks: null, system: null, matrix: null, loadError: '' });
const emit = defineEmits<{ 'open-tool': [tool: 'methodology' | 'register' | 'review' | 'edit-assessment' | 'edit-methodology' | 'link-release' | 'add-risk' | 'duplicate' | 'setup']; saved: []; refresh: []; 'edit-risk': [id: string]; 'verify-risk': [id: string]; 'draft-scenario': [candidate: Candidate] }>();
const cloneRecord = (value: RiskWorkflowRecord | null | undefined): RiskWorkflowRecord => JSON.parse(JSON.stringify({ ...emptyRiskWorkflow(), ...value }));
const savedRecord = ref(cloneRecord(props.assessment.workflow_json));
const draft = ref(cloneRecord(props.assessment.workflow_json));
const expectedDigest = ref(props.assessment.workflow_digest ?? null);
const dirty = computed(() => JSON.stringify(draft.value) !== JSON.stringify(savedRecord.value));
const saving = ref(false), saveError = ref(''), saveMessage = ref('');
const route = useRoute();
if (route.matched?.length) onBeforeRouteLeave(() => !dirty.value || window.confirm('Discard unsaved workflow records?'));
function protectUnsaved(event: BeforeUnloadEvent): void { if (dirty.value) { event.preventDefault(); event.returnValue = ''; } }
onMounted(() => window.addEventListener('beforeunload', protectUnsaved));
onBeforeUnmount(() => window.removeEventListener('beforeunload', protectUnsaved));
async function reloadRecords(): Promise<void> {
  if (dirty.value && !window.confirm('Discard unsaved workflow edits and reload the saved records?')) return;
  try { const fresh = await riskAssessmentService.get(props.assessment.id); savedRecord.value = cloneRecord(fresh.workflow_json); draft.value = cloneRecord(fresh.workflow_json); expectedDigest.value = fresh.workflow_digest ?? null; saveError.value = ''; emit('refresh'); }
  catch { saveError.value = 'Could not reload records. Your edits are retained.'; }
}
const editable = computed(() => props.assessment.status === 'draft');
const today = new Intl.DateTimeFormat('sv-SE').format(new Date());
const progress = computed(() => workflowProgress(props.assessment, props.risks, props.system, props.matrix, today));
watch(() => props.assessment.workflow_json, value => {
  if (!dirty.value) { savedRecord.value = cloneRecord(value); draft.value = cloneRecord(value); expectedDigest.value = props.assessment.workflow_digest ?? null; }
}, { deep: true });
async function saveRecords(): Promise<void> {
  if (!editable.value || saving.value) return;
  saving.value = true; saveError.value = ''; saveMessage.value = '';
  try {
    const record = { ...draft.value, next_review_on: draft.value.next_review_on || null };
    const updated = await riskAssessmentService.update(props.assessment.id, { workflow_json: record, workflow_expected_digest: expectedDigest.value });
    savedRecord.value = cloneRecord(updated.workflow_json); draft.value = cloneRecord(updated.workflow_json); expectedDigest.value = updated.workflow_digest ?? null;
    saveMessage.value = 'Records saved. Changed scope, objectives or criteria reopen risk and coverage review.'; emit('saved');
  } catch (error) { saveError.value = error instanceof Error ? error.message : 'Could not save process records. Your edits are retained.'; }
  finally { saving.value = false; }
}
const id = useId();
const selected = ref(3);
const content = ref<HTMLElement | null>(null);
const nodeElements: (SVGElement | null)[] = [];
const step = computed(() => riskWorkflowSteps[selected.value]!);
const currentProgress = computed(() => progress.value[step.value.key]);
const recordFields = computed(() => workflowRecordFields[step.value.key] ?? []);
const visibleRisks = computed(() => (props.risks ?? []).slice(0, 5));
const pendingScenarios = computed(() => (props.system?.candidates ?? []).filter(candidate => !props.system?.composition?.coverage.some(decision => decision.key === candidate.key && decision.rationale.trim() && (decision.disposition === 'excluded' || decision.disposition === 'assessed' && decision.risk_item_ids.length > 0 && decision.risk_item_ids.every(id => props.risks?.some(risk => risk.id === id))))).slice(0, 3));
const annexRoute = computed(() => ({ name: 'annex-matrix', query: { product_id: props.assessment.product_id, ...(props.assessment.product_release_id ? { release_id: props.assessment.product_release_id } : {}) } }));
const flowLines = [[56, 78], [124, 148], [188, 214], [270, 298], [342, 366], [388, 392], [564, 580], [580, 608], [652, 684], [728, 760], [426, 438], [472, 484], [518, 530]].map(([from, to]) => `M220 ${from}V${to}`);
function selectStage(index: number): void {
  selected.value = index; saveMessage.value = '';
  if (window.matchMedia('(max-width: 1100px)').matches) content.value?.scrollIntoView({ behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth', block: 'start' });
}
function selectByKey(key: string): void { selectStage(riskWorkflowSteps.findIndex(item => item.key === key)); }
function move(direction: number): void { selectStage((selected.value + direction + riskWorkflowSteps.length) % riskWorkflowSteps.length); }
function onMapKeydown(event: KeyboardEvent): void {
  if (event.key !== 'ArrowRight' && event.key !== 'ArrowLeft') return;
  event.preventDefault();
  // Start keyboard traversal at the focused box, even before it has been selected.
  const focused = nodeElements.indexOf(event.target as SVGElement);
  selected.value = focused >= 0 ? focused : selected.value;
  move(event.key === 'ArrowRight' ? 1 : -1);
  nodeElements[selected.value]?.focus({ preventScroll: true });
}
</script>

<style scoped>
.assessment-live { padding: .8rem 0; border-top: 1px solid var(--color-border); margin-bottom: .75rem; font-size: var(--ra-font-control); }
.live-heading, .record-actions { display: flex; justify-content: space-between; align-items: center; gap: .75rem; }
.live-heading { font-weight: 600; }
.live-facts li { display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }
.live-facts, .live-gaps { margin: .6rem 0; padding-left: 1.15rem; overflow-wrap: anywhere; }
.live-gaps { color: var(--color-warning-text); }
.quiet-button { background: none; border: 0; padding: .25rem 0; color: var(--color-status-text); cursor: pointer; font: inherit; text-align: left; }
.stage-records fieldset { border: 0; margin: 0; padding: 0; min-width: 0; }
.stage-records legend, .actual-risks h3, .scenario-list h3 { font-size: var(--ra-font-body); font-weight: 600; margin-bottom: .6rem; }
.record-field { display: grid; gap: .35rem; margin-bottom: .9rem; font-size: var(--ra-font-control); }
.record-field input, .record-field textarea { box-sizing: border-box; width: 100%; padding: .65rem; border: 1px solid var(--color-border); border-radius: .5rem; background: var(--color-bg-secondary); color: var(--color-text); font: inherit; resize: vertical; }
.record-actions { margin: 1rem 0; font-size: var(--ra-font-caption); color: var(--color-text-muted); }
.record-error { color: var(--color-danger-text); }
.record-note { color: var(--color-text-muted); font-size: var(--ra-font-caption); }
.asset-record, .actual-risks article, .scenario-list article { padding: .8rem; border: 1px solid var(--color-border); border-radius: .5rem; margin: .75rem 0; font-size: var(--ra-font-control); }
.progress-state { border-radius: 2rem; padding: .15rem .5rem; background: var(--color-bg-secondary); }
.progress-state.missing, .progress-state.attention { color: var(--color-warning-text); background: var(--color-warning-bg); }
.node-status { fill: var(--color-text-muted); }
.node-status.missing { fill: var(--color-warning); }
.node-status.attention { fill: var(--color-danger); }
.node-status.review { fill: var(--color-info); }

.workflow.panel { padding: 0; }
.workflow-title { display: flex; align-items: center; gap: .75rem; padding: 1.1rem 1.25rem; cursor: pointer; list-style: none; font-size: var(--ra-font-section); font-weight: 700; }
.workflow-title::-webkit-details-marker { display: none; }
.workflow-title::after { content: '⌄'; margin-left: auto; color: var(--color-text-muted); font-weight: 400; }
.workflow[open] > .workflow-title { border-bottom: 1px solid var(--color-border); }
.workflow[open] > .workflow-title::after { transform: rotate(180deg); }
.workflow-title span { padding: .2rem .5rem; border: 1px solid var(--color-border); border-radius: 2rem; color: var(--color-text-muted); font-size: var(--ra-font-caption); font-weight: 500; }
.workflow-layout { display: grid; grid-template-columns: minmax(0, 1.6fr) minmax(300px, 1fr); gap: 1.5rem; align-items: start; padding: 1.25rem; }
.workflow-map { padding: 1.25rem; border: 1px solid var(--color-border); border-radius: 1rem; background-color: var(--color-bg-secondary); background-image: radial-gradient(circle, color-mix(in srgb, var(--color-text-muted) 16%, transparent) .75px, transparent .75px); background-size: 20px 20px; scroll-margin-top: 1rem; }
.map-toolbar, .step-meta { display: flex; justify-content: space-between; gap: .75rem; font-size: var(--ra-font-caption); color: var(--color-text-muted); }
.map-toolbar { padding: 0 .25rem 1.25rem; }
.map-toolbar span:first-child { font-weight: 600; }
.workflow-map svg { width: 100%; height: auto; display: block; overflow: visible; }
.connectors { color: var(--color-text-muted); }
.assessment-group { fill: color-mix(in srgb, #14b8a6 5%, var(--color-bg-secondary)); stroke: color-mix(in srgb, #14b8a6 55%, var(--color-border)); stroke-width: 1.2; stroke-dasharray: 5 5; }
.map-label { fill: var(--color-text-muted); font-size: 11px; font-weight: 500; text-anchor: middle; }
.flow, .feedback-loop { fill: none; stroke: currentColor; stroke-width: 1.7; stroke-linecap: round; stroke-linejoin: round; }
.flow { opacity: .8; }
.feedback-loop { color: #c58a27; stroke-dasharray: 5 4; }
.flow-node { cursor: pointer; outline: none; }
.flow-node rect { fill: var(--color-surface); stroke: color-mix(in srgb, var(--node-color) 45%, var(--color-border)); stroke-width: 1.25; filter: drop-shadow(0 2px 3px rgb(0 0 0 / 5%)); transition: fill .15s, stroke .15s, filter .15s; }
.flow-node:hover rect { fill: color-mix(in srgb, var(--node-color) 6%, var(--color-surface)); stroke: var(--node-color); }
.flow-node:focus-visible rect { outline: 2px solid var(--color-text); outline-offset: 3px; }
.flow-node.selected rect { fill: color-mix(in srgb, var(--node-color) 12%, var(--color-surface)); stroke: var(--node-color); stroke-width: 2.5; filter: drop-shadow(0 3px 7px color-mix(in srgb, var(--node-color) 20%, transparent)); }
.flow-node text { fill: var(--color-text); font-size: 15px; font-weight: 600; text-anchor: middle; pointer-events: none; }
.flow-node .node-subtitle { fill: var(--color-text-muted); font-size: 11px; font-weight: 400; }
.flow-node .node-index-disc { fill: color-mix(in srgb, var(--node-color) 12%, var(--color-surface)); pointer-events: none; }
.flow-node .node-index { fill: var(--color-text-muted); font-size: 9px; font-weight: 600; }
.flow-node.selected .node-index-disc { fill: var(--color-text); }
.flow-node.selected .node-index { fill: var(--color-surface); }
.step-content { position: sticky; top: 1rem; min-width: 0; padding: 1.25rem; border: 1px solid var(--color-border); border-radius: .75rem; background: var(--color-surface); scroll-margin-top: 1rem; }
.step-meta span:last-child { color: var(--step-color); font-weight: 600; }
.step-title-row { display: flex; align-items: center; gap: 1rem; margin-top: .5rem; }
.step-title-row h2 { flex: 1; margin: 0; letter-spacing: -.025em; }
.step-navigation { display: flex; gap: .35rem; }
.step-navigation button { width: 36px; height: 36px; border: 1px solid var(--color-border); border-radius: .5rem; background: var(--color-surface); color: var(--color-text); font: inherit; cursor: pointer; }
.step-navigation button:hover { background: var(--color-bg-secondary); border-color: var(--color-text-muted); }
.step-summary { margin: .6rem 0 1.25rem; color: var(--color-text-muted); }
.deliverable { display: grid; gap: .3rem; padding: .85rem 1rem; border-left: 2px solid var(--step-color); border-radius: 0 .5rem .5rem 0; background: color-mix(in srgb, var(--step-color) 6%, var(--color-surface)); }
.deliverable span { color: var(--color-text-muted); font-size: var(--ra-font-caption); }
.deliverable strong { font-size: var(--ra-font-body); font-weight: 600; }
.workflow-actions { display: flex; flex-wrap: wrap; gap: .5rem; margin: 1rem 0 1.25rem; }
.workflow-actions .button { font-size: var(--ra-font-control); border-radius: .5rem; }
.interactive-visual { padding-top: 1rem; margin-bottom: 1rem; border-top: 1px solid var(--color-border); }
.guidance-details { border-top: 1px solid var(--color-border); }
.guidance-details > summary { display: flex; align-items: center; justify-content: space-between; gap: 1rem; padding: .85rem 0; list-style: none; cursor: pointer; font-size: var(--ra-font-body); font-weight: 500; }
.guidance-details > summary::-webkit-details-marker { display: none; }
.guidance-details > summary::after { content: '+'; color: var(--color-text-muted); font-size: 1.1rem; }
.guidance-details[open] > summary::after { content: '−'; }
.guidance-body { padding: 0 0 1rem; font-size: var(--ra-font-control); line-height: 1.65; }
.guidance-body > p:first-child { margin-top: 0; }
.guidance-section { margin-bottom: 1rem; }
.guidance-section h3 { margin: 0 0 .4rem; font-size: inherit; font-weight: 600; }
.guidance-section p { margin: 0; }
.guidance-section ul { margin: 0; padding-left: 1.2rem; }
.guidance-section li + li { margin-top: .3rem; }
.source-details { padding: .85rem 1.25rem; border-top: 1px solid var(--color-border); font-size: var(--ra-font-caption); color: var(--color-text-muted); }
.source-details summary { cursor: pointer; }
.source-details p { max-width: 80ch; margin-bottom: 0; }
.back-to-map { display: none; }
@media (max-width: 1100px) {
  .workflow-layout { grid-template-columns: 1fr; gap: 1.25rem; }
  .workflow-map, .step-content { width: 100%; max-width: 720px; justify-self: center; box-sizing: border-box; }
  .step-content { position: static; }
  .back-to-map { display: inline-block; margin-top: .75rem; color: var(--color-text-muted); font-size: var(--ra-font-caption); }
}
@media (max-width: 820px) {
  .workflow-layout { grid-template-columns: 1fr; padding: .875rem; }
  .workflow-map { padding: .875rem .5rem; }
  .step-content { position: static; }
  .workflow-title { flex-wrap: wrap; gap: .5rem; padding: 1rem; }
  .workflow-title span { font-size: .65rem; }
  .back-to-map { display: inline-block; margin-top: .75rem; color: var(--color-text-muted); font-size: var(--ra-font-caption); }
}
@media (prefers-reduced-motion: reduce) { .flow-node rect { transition: none; } }
</style>

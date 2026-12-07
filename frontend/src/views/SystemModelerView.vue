<template>
  <main class="studio risk-workspace">
    <header class="studio-header">
      <div>
        <RouterLink
          :to="{name: 'risk-assessment-detail', params: {assessmentId}}"
          class="back-link"
        >
          ← Risk assessment
        </RouterLink><div class="title-line">
          <span class="studio-icon">◇</span><h1>System risk assessment</h1><StatusBadge
            v-if="assessment"
            :label="assessment.status.replaceAll('_', ' ')"
            :variant="assessment.status==='approved'?'success':assessment.status==='in_review'?'info':'neutral'"
          />
        </div><p>
          {{ assessment?.title ?? 'Architecture, trust relationships and system risk' }} <span
            v-if="dirty"
            class="unsaved"
          >· Unsaved changes</span>
        </p>
      </div><div class="header-actions">
        <button
          class="button secondary"
          :disabled="loading || saving"
          @click="reload"
        >
          Reload saved
        </button><button
          v-if="assessment && assessment.status !== 'draft' && canWrite"
          class="button"
          @click="successor"
        >
          Create draft copy
        </button><button
          v-if="!readonly"
          class="button primary"
          :disabled="saving || !dirty || !model.components.length || scopeIncomplete"
          @click="save"
        >
          {{ saving ? 'Saving…' : 'Save model' }}
        </button>
      </div>
    </header>
    <p
      v-if="error"
      class="banner error"
      role="alert"
    >
      {{ error }}
    </p><p
      v-if="message"
      class="banner"
      role="status"
    >
      {{ message }}
    </p>
    <p
      v-if="state?.sources_stale"
      class="banner warning"
    >
      Saved source information has changed. Review the current evidence and affected risks before approval.
    </p>
    <p
      v-if="readonly && assessment"
      class="banner"
    >
      {{ assessment.status === 'draft' ? 'You have read-only access to this model.' : 'This assessment is locked. Explore the diagram and simulations, or create a draft copy to make changes.' }}
    </p>
    <p
      v-if="assessment && !assessment.product_release_id"
      class="banner warning"
    >
      Link this assessment to a product release in the assessment workspace before saving a system model.
    </p>
    <div
      v-if="loading"
      class="loading"
    >
      Loading the system workspace…
    </div>
    <template v-else-if="assessment">
      <nav
        class="workflow"
        aria-label="System risk assessment workflow"
      >
        <button
          v-for="(item,index) in workflowSteps"
          :key="item.key"
          :class="{active:step===item.key}"
          :aria-current="step===item.key?'step':undefined"
          @click="goStep(item.key)"
        >
          <span>{{ index+1 }}</span><div><strong>{{ item.label }}</strong></div>
        </button>
      </nav>
      <div class="step-heading">
        <div><h2>{{ stepContent.title }}</h2><p>{{ stepContent.description }}</p></div><button
          v-if="step==='model'"
          class="button primary"
          :disabled="!model.components.length || scopeIncomplete"
          @click="goStep('analyze')"
        >
          Analyze system →
        </button><button
          v-else-if="step==='analyze'"
          class="button primary"
          @click="goStep('review')"
        >
          Review risks →
        </button>
      </div>
      <div v-if="step==='model' && scopeIncomplete" class="scope-reminder">
        <span>Start with purpose, product boundary and operating context.</span>
        <button class="button secondary" @click="openContext">Define system</button>
      </div>
      <div
        class="studio-layout"
        :class="[`step-${step}`,{'has-inspector':!!selection||showContext}]"
      >
        <aside
          v-show="step==='model'"
          class="palette-panel"
        >
          <ComponentLibraryPanel
            ref="library"
            :readonly="readonly"
            :can-manage="canWrite"
            @add="addElement($event, {x: 100 + model.components.length % 4 * 50, y: 120 + model.components.length % 5 * 40})"
            @open="viewProfile"
            @new="newProfile"
            @import="importProfile"
            @loaded="profiles = $event"
          /><details class="advanced-tools">
            <summary>More tools</summary><div class="palette-section">
              <h3>Security architecture</h3><button
                :draggable="!readonly"
                :disabled="readonly"
                @dragstart="dragPalette($event, 'zone')"
                @click="addElement('zone', {x: 40, y: 40})"
              >
                ▧ Security zone
              </button><button
                :draggable="!readonly"
                :disabled="readonly"
                @dragstart="dragPalette($event, 'boundary')"
                @click="addElement('boundary', {x: 0, y: 0})"
              >
                ▱ Trust boundary
              </button><button
                :class="{selected: tool === 'conduit'}"
                :disabled="readonly || model.zones.length < 2"
                @click="tool = 'conduit'"
              >
                ⇢ Conduit between zones
              </button>
            </div><div class="palette-section">
              <h3>Connect assets</h3><button
                v-for="kind in connectionKinds"
                :key="kind"
                :disabled="readonly"
                :class="{selected: tool === `connect:${kind}`}"
                @click="tool = `connect:${kind}`"
              >
                {{ connectionSymbols[kind] }} {{ kind }} connection
              </button><p>Choose a source, then a destination.</p>
            </div><div class="palette-section">
              <h3>Reference architecture</h3><button
                :disabled="readonly"
                @click="loadExample"
              >
                Sorting station example
              </button><button @click="select('', '')">
                System context
              </button>
            </div>
          </details>
        </aside>
        <div
          v-show="step!=='review'"
          class="design-column"
        >
          <div class="model-toolbar">
            <div class="toolbar-group">
              <input
                v-model="focusAsset"
                list="system-asset-list"
                aria-label="Find asset in system"
                placeholder="Find an asset…"
                @change="focusSelectedAsset"
                @keydown.enter="focusSelectedAsset"
              ><datalist id="system-asset-list">
                <option
                  v-for="node in model.components"
                  :key="node.key"
                  :value="node.key"
                >
                  {{ node.name }}
                </option>
              </datalist><button
                :disabled="readonly || !undoStack.length"
                title="Undo · Ctrl/Cmd Z"
                @click="undo"
              >
                ↶ Undo
              </button><button
                :disabled="readonly || !redoStack.length"
                title="Redo · Ctrl/Cmd Shift Z"
                @click="redo"
              >
                ↷ Redo
              </button><button
                :disabled="readonly"
                @click="layout"
              >
                Auto layout
              </button>
            </div><div class="toolbar-group">
              <button v-if="!readonly" :disabled="!model.components.length || scopeIncomplete || !assessment.product_release_id" @click="addOwnRisk">Add risk</button>
              <button @click="selection || !showContext ? openContext() : showContext=false">
                System details
              </button><select
                v-model="riskOverlay"
                aria-label="Risk overlay"
              >
                <option value="none">
                  Asset types
                </option><option value="inherent">
                  Inherent risks
                </option><option value="residual">
                  Verified residual risks
                </option>
              </select><details class="export-menu">
                <summary>More</summary><div><button
                :disabled="readonly || selection?.type !== 'component'"
                @click="duplicateAsset"
              >
                Duplicate asset
              </button>
                  <button @click="canvas?.exportSvg()">
                    SVG
                  </button><button @click="exportModel">
                    JSON
                  </button><button
                    :disabled="readonly"
                    @click="importFile?.click()"
                  >
                    Import
                  </button><input
                    ref="importFile"
                    type="file"
                    accept=".json,application/json"
                    class="hidden"
                    @change="importModel"
                  >
                </div>
              </details>
            </div>
          </div>
          <SystemModelCanvas
            ref="canvas"
            :model="model"
            :risk-items="risks"
            :verification-current="verificationCurrent"
            :selection="selection"
            :tool="tool"
            :readonly="readonly"
            :highlighted-nodes="highlightedNodes"
            :highlighted-interfaces="highlightedInterfaces"
            :disabled-interfaces="disabledInterfaces"
            :mode="simulationMode"
            :risk-overlay="riskOverlay"
            :risk-map="riskMap"
            @overlay="riskOverlay=$event"
            @clear-focus="highlightedNodes=[];highlightedInterfaces=[]"
            @review-risk="reviewGraphRisk"
            @select="select"
            @tool="tool = $event"
            @add="addElement"
            @connect="connect"
            @conduit="addConduit"
            @before-edit="beginEdit"
            @edit="finishEdit"
            @delete="deleteSelection"
          />
          <div class="canvas-footer">
            <span>{{ model.components.length }} assets · {{ model.interfaces.length }} interfaces · {{ model.zones.length }} zones · {{ model.conduits.length }} conduits</span><button
              v-if="highlightedNodes.length || highlightedInterfaces.length"
              @click="highlightedNodes = []; highlightedInterfaces = []"
            >
              Clear highlight
            </button><span>Select a component to edit · use ports to connect</span>
          </div>
        </div>
        <SystemModelInspector
          v-show="step==='model'&&(selection||showContext)"
          :model="model"
          :selection="selection"
          :options="options"
          :product-id="assessment.product_id"
          :release-id="assessment.product_release_id"
          :readonly="readonly"
          :can-manage="canWrite"
          :assessment-choices="sourceAssessments"
          :assessment-id="assessmentId"
          @update-context="updateContext"
          @capture-profile="captureProfile"
          @profile-interface="useProfileInterface"
          @select="select"
          @before-edit="beginEdit"
          @edit="finishEdit"
          @delete="deleteSelection"
        />
        <SystemModelAnalysis
          v-show="step==='analyze'"
          class="analytics"
          :model="model"
          :analysis="analysis"
          :busy="analyzing"
          :stale="analysisStale"
          :error="analysisError"
          :readonly="readonly"
          :mode="simulationMode"
          :disabled-interfaces="disabledInterfaces"
          :baseline-paths="baselinePaths"
          @highlight="highlight"
          @draft="openRisk($event, 'create')"
          @link="openRisk($event, 'link')"
          @exclude="openRisk($event, 'exclude')"
          @mode="simulationMode = $event"
          @isolate="disabledInterfaces = $event"
        />
        <section
          v-if="step==='review'"
          class="review-panel"
        >
          <div class="review-metrics">
            <div><strong>{{ risks.length }}</strong><span>System risks</span></div><div><strong>{{ analysis?.coverage?.reviewed??0 }} / {{ analysis?.coverage?.candidates??0 }}</strong><span>Scenario decisions</span></div><div><strong>{{ reviewBlockers.length }}</strong><span>Approval gaps</span></div>
          </div><div class="review-top">
            <h2>Risk register</h2>
            <button v-if="!readonly" class="button secondary" :disabled="scopeIncomplete || !model.components.length || !assessment.product_release_id" @click="select('', '');addOwnRisk()">Add system risk</button>
            <RouterLink
              class="button primary"
              :to="{name:'risk-assessment-detail',params:{assessmentId}}"
            >
              Evidence and approval →
            </RouterLink>
          </div><p
            v-if="dirty"
            class="banner warning"
          >
            Save the model to retain local decisions before continuing to the assessment.
          </p><input
            v-model="reviewQuery"
            class="review-search"
            aria-label="Search system risks"
            placeholder="Find a risk…"
          ><div class="review-table">
            <table>
              <thead><tr><th>Risk</th><th>Inherent</th><th>Residual</th><th>Verification</th><th /></tr></thead><tbody>
                <tr
                  v-for="risk in reviewedRisks"
                  :key="risk.id"
                >
                  <td>{{ risk.title }}<small>{{ risk.system_review?.instance_keys.join(', ') }}</small></td><td>{{ risk.risk_level }}</td><td>{{ !risk.residual_risk_level?'Not assessed':riskVerified(risk)?risk.residual_risk_level:'Unverified' }}</td><td>{{ riskVerified(risk)?'Verified':'Needs evidence' }}</td><td>
                    <button @click="showRiskOnModel(risk)">
                      Show on diagram
                    </button>
                  </td>
                </tr>
              </tbody>
            </table><p v-if="!risks.length">
              Add a system risk or start with suggestions in Analyze.
            </p>
          </div><details class="review-gaps">
            <summary>{{ reviewBlockers.length }} items to resolve before approval</summary><ul>
              <li
                v-for="(blocker,index) in reviewBlockers.slice(0,blockersShown)"
                :key="index"
              >
                {{ blocker }}
              </li>
            </ul><button
              v-if="reviewBlockers.length>blockersShown"
              @click="blockersShown+=25"
            >
              Show more
            </button>
          </details>
        </section>
      </div>
    </template>
    <AppModal
      v-if="riskFinding"
      :model-value="true"
      :title="riskDialogMode==='create'?'Assess system risk':riskDialogMode==='link'?'Link existing risk':'Exclude suggestion'"
      size="md"
      @update:model-value="!$event&&(riskFinding=null)"
    >
      <section class="risk-dialog risk-workspace-dialog">
        <p v-if="riskFinding.rule!=='manual'" class="eyebrow">
          {{ riskFinding.rule }} · {{ riskFinding.analysis_version }}
        </p><p>{{ riskFinding.title }}</p>
        <form @submit.prevent="commitRisk">
          <template v-if="riskDialogMode === 'create'">
            <label>Risk title<input
              v-model="riskForm.title"
              placeholder="e.g. Unauthorised configuration change"
              required
              maxlength="255"
            ></label><label>Threat scenario<textarea
              v-model="riskForm.threat_scenario"
              required
              rows="3"
              placeholder="What could go wrong, and how?"
            /></label><label>System consequence<textarea
              v-model="riskForm.consequence"
              required
              rows="3"
              placeholder="Describe consequences for operation, data, recovery and health/safety."
            /></label><div class="rating-row">
              <label>Likelihood<select
                v-model="riskForm.likelihood"
                required
              ><option
                disabled
                value=""
              >Assess</option><option
                v-for="level in riskLevels"
                :key="level"
              >{{ level }}</option></select></label><label>Impact<select
                v-model="riskForm.impact"
                required
              ><option
                disabled
                value=""
              >Assess</option><option
                v-for="level in riskLevels"
                :key="level"
              >{{ level }}</option></select></label><label>Risk level<select
                v-model="riskForm.risk_level"
                required
              ><option
                disabled
                value=""
              >Assess</option><option
                v-for="level in riskLevels"
                :key="level"
              >{{ level }}</option></select></label>
            </div><label>Likelihood reasoning<textarea
              v-model="riskForm.likelihood_reason"
              required
              rows="2"
            /></label><label>Proposed treatment and verification<textarea
              v-model="riskForm.mitigation_plan"
              required
              rows="3"
            /></label><p class="dialog-note">
              The new risk starts open. Its controls and residual risk require verification. No source or architecture severity is copied into these ratings.
            </p>
          </template>
          <template v-else>
            <label v-if="riskDialogMode === 'link'">Existing risk<select
              v-model="linkedRisk"
              required
            ><option
              disabled
              value=""
            >Choose a risk in this assessment</option><option
              v-for="risk in risks"
              :key="risk.id"
              :value="risk.id"
            >{{ risk.title }}</option></select></label><label>{{ riskDialogMode === 'exclude' ? 'Explain why this finding does not apply to the actual system' : 'Explain how this risk addresses the finding' }}<textarea
              v-model="linkReason"
              required
              rows="4"
            /></label>
          </template>
          <p
            v-if="riskError"
            class="error"
            role="alert"
          >
            {{ riskError }}
          </p><footer>
            <button
              class="button secondary"
              type="button"
              @click="riskFinding = null"
            >
              Cancel
            </button><button
              class="button primary"
              :disabled="riskBusy"
            >
              {{ riskBusy ? 'Saving…' : riskDialogMode === 'create' ? 'Create scoped risk' : riskDialogMode === 'link' ? 'Link risk to finding' : 'Record exclusion' }}
            </button>
          </footer>
        </form>
      </section>
    </AppModal>
    <ComponentProfileEditor
      v-if="profileDraft"
      :initial="profileDraft"
      :profile="editingProfile"
      :can-manage="canWrite"
      :categories="profileCategories"
      @close="profileDraft = null; captureKey = null"
      @saved="profileSaved"
      @changed="library?.reload()"
    />
  </main>
</template>

<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, reactive, ref, watch } from 'vue';
import { onBeforeRouteLeave, useRoute, useRouter } from 'vue-router';
import StatusBadge from '@/components/StatusBadge.vue';
import AppModal from '@/components/AppModal.vue';
import ComponentLibraryPanel from '@/components/ComponentLibraryPanel.vue';
import ComponentProfileEditor from '@/components/ComponentProfileEditor.vue';
import { componentProfileService } from '@/services/component-profile-service';
import { captureComponentProfile, emptyProfile, instantiateProfile, snapshotProfile } from '@/utils/component-profiles';
import type { ComponentProfile, ComponentProfileWrite, ProfileInterface } from '@/types/component-profile';
import type { ComponentInstance } from '@/types/system-risk';
import SystemModelCanvas from '@/components/SystemModelCanvas.vue';
import SystemModelInspector from '@/components/SystemModelInspector.vue';
import SystemModelAnalysis from '@/components/SystemModelAnalysis.vue';
import { systemRiskService } from '@/services/system-risk-service';
import { riskAssessmentService } from '@/services/risk-assessment-service';
import { riskItemService } from '@/services/risk-item-service';
import { useAuthStore } from '@/stores/auth';
import type { RiskAssessmentDetailRead } from '@/types/risk-assessment';
import type { RiskItemRead, RiskLevel } from '@/types/risk-item';
import type { ArchitectureAnalysis, ArchitectureFinding, ModelPoint, SystemAssessmentState, SystemOptions, VisualComposition } from '@/types/system-risk';
import { autoLayout, cloneModel, emptyModel, hasVerifiedControls, newComponent, normalizeModel, removeElement, sortingStation, uniqueKey } from '@/utils/system-modeler';
const route = useRoute(), router = useRouter(), auth = useAuthStore();
const assessmentId = computed(() => String(route.params.assessmentId));
const assessment = ref<RiskAssessmentDetailRead | null>(null), state = ref<SystemAssessmentState | null>(null);
const model = ref<VisualComposition>(emptyModel()), savedText = ref('');
const options = ref<SystemOptions>({ releases: [], assessments: [], documents: [], supplier_components: [] });
const sourceAssessments=ref<import('@/types/risk-assessment').RiskAssessmentRead[]>([]);
const risks = ref<RiskItemRead[]>([]), analysis = ref<ArchitectureAnalysis | null>(null);
const canvas = ref<InstanceType<typeof SystemModelCanvas> | null>(null), importFile = ref<HTMLInputElement | null>(null);
const loading = ref(true), saving = ref(false), error = ref(''), message = ref(''), analyzing = ref(false), analysisError = ref(''), analysisStale = ref(true);
const verificationCurrent = computed(() => !state.value?.sources_stale && !analysis.value?.sources_changed && !analysis.value?.baseline_changed && !analysisStale.value);
function riskVerified(risk: RiskItemRead): boolean { return hasVerifiedControls(risk, verificationCurrent.value); }
const canWrite = computed(() => auth.hasPermission('risk_assessment_write'));
const readonly = computed(() => !canWrite.value || assessment.value?.status !== 'draft');
const dirty = computed(() => !loading.value && JSON.stringify(model.value) !== savedText.value);
const scopeIncomplete = computed(() => [model.value.intended_purpose, model.value.boundary, model.value.deployment_conditions].some(value => typeof value !== 'string' || !value.trim()));
const selection = ref<{
    type: string;
    key: string;
} | null>(null), tool = ref('select');
const highlightedNodes = ref<string[]>([]), highlightedInterfaces = ref<string[]>([]);
const simulationMode = ref<string | null>(null), disabledInterfaces = ref<string[]>([]), baselinePaths = ref<number | null>(null);
const undoStack = ref<VisualComposition[]>([]), redoStack = ref<VisualComposition[]>([]);
let beforeEdit: VisualComposition | null = null;
let timer: ReturnType<typeof setTimeout> | null = null;
let requestId = 0;
const library = ref<InstanceType<typeof ComponentLibraryPanel>|null>(null);
const profiles = ref<ComponentProfile[]>([]), profileDraft = ref<ComponentProfileWrite|null>(null), editingProfile = ref<ComponentProfile|null>(null), captureKey = ref<string|null>(null);
const profileCategories = computed(()=>[...new Set(profiles.value.map(p=>p.category))].sort());
const pendingInterface = ref<{source:string;template:ProfileInterface;ref:string}|null>(null);
function newProfile(){editingProfile.value=null;captureKey.value=null;profileDraft.value=emptyProfile();profileDraft.value.name='New component';profileDraft.value.definition.properties.name='New component';profileDraft.value.category='My components';}
function importProfile(payload:ComponentProfileWrite){editingProfile.value=null;captureKey.value=null;profileDraft.value=cloneModel(payload);}
function viewProfile(profile:ComponentProfile){editingProfile.value=profile;captureKey.value=null;profileDraft.value={name:profile.name,category:profile.category,description:profile.description,definition:cloneModel(profile.definition),source_assessment_id:profile.source_assessment_id};}
function captureProfile(node:ComponentInstance){editingProfile.value=null;captureKey.value=node.key;profileDraft.value=captureComponentProfile(node,risks.value,[...new Set([...(node.profile_snapshot?.definition.assumptions??[]),...model.value.claims.filter(c=>c.component_key===node.key).map(c=>c.assumptions)])],node.assessment_source_id??assessmentId.value);}
async function profileSaved(profile:ComponentProfile){const node=model.value.components.find(n=>n.key===captureKey.value);if(node&&!readonly.value)change(()=>{node.profile_snapshot=snapshotProfile(profile);});profileDraft.value=null;captureKey.value=null;message.value=`Profile ${profile.name} revision ${profile.revision} saved. Existing system instances retain their pinned revision.`;await library.value?.reload();}
function useProfileInterface(node:ComponentInstance,template:ProfileInterface){if(readonly.value)return;pendingInterface.value={source:node.key,template,ref:`${node.profile_snapshot?.profile_id}@${node.profile_snapshot?.revision}:${template.key}`};tool.value=`connect:${template.kind}`;nextTick(()=>canvas.value?.beginConnection(node.key));message.value=`Choose a destination for ${template.name}. Verify the actual protocol and protections.`;}

const connectionKinds = ['data', 'control', 'management', 'update', 'dependency'];
const connectionSymbols: Record<string, string> = { data: '→', control: '⇥', management: '⌘', update: '↥', dependency: '⤏' };
const focusAsset=ref('');
function focusSelectedAsset(){const node=model.value.components.find(item=>item.key===focusAsset.value||item.name.toLowerCase()===focusAsset.value.toLowerCase());if(node){select('component',node.key);highlightedNodes.value=[node.key];nextTick(()=>canvas.value?.focusNode(node.key));}}
const step=ref('model'),showContext=ref(false),reviewQuery=ref(''),blockersShown=ref(25);
const workflowSteps=[{key:'model',label:'Model'},{key:'analyze',label:'Analyze'},{key:'review',label:'Review'}];
const stepContent=computed(()=>step.value==='model'?{title:'Build your system',description:'Define the system → add components → connect and assess.'}:step.value==='analyze'?{title:'Find integration risks',description:'Assess risks and key checks. Select a path to inspect it.'}:{title:'Review the system decision',description:'Resolve evidence gaps, then submit for review.'});
const reviewBlockers=computed(()=>analysis.value?.coverage?.blockers??state.value?.blockers??[]);
const reviewedRisks=computed(()=>risks.value.filter(r=>`${r.title} ${r.system_review?.instance_keys.join(' ')}`.toLowerCase().includes(reviewQuery.value.toLowerCase())));
function goStep(value:string){step.value=value;if(value==='analyze')analyze();nextTick(()=>canvas.value?.fit());}
function openContext() { selection.value = null; showContext.value = true; step.value = 'model'; }
function addOwnRisk() {
    if (readonly.value || scopeIncomplete.value || !assessment.value?.product_release_id || !model.value.components.length) return;
    const node = selection.value?.type === 'component' ? model.value.components.find(c => c.key === selection.value!.key) : undefined;
    const edge = selection.value?.type === 'interface' ? model.value.interfaces.find(c => c.key === selection.value!.key) : undefined;
    const name = (key: string) => model.value.components.find(c => c.key === key)?.name ?? key;
    openRisk({ key: 'manual', rule: 'manual', analysis_version: 'user-authored', severity: 'info',
        title: node ? `Risk affecting ${node.name}` : edge ? `Risk on ${name(edge.source)} → ${name(edge.target)}` : 'New system risk',
        explanation: '', recommendation: '',
        instance_keys: node ? [node.key] : edge ? [...new Set([edge.source, edge.target])] : model.value.components.map(c => c.key),
        interface_keys: edge ? [edge.key] : [], zone_keys: [], boundary_keys: [],
    }, 'create');
}
function showRiskOnModel(risk:RiskItemRead){step.value='model';highlight(risk.system_review?.instance_keys??[],risk.system_review?.interface_keys??[]);}
function reviewGraphRisk(id:string){const risk=risks.value.find(r=>r.id===id);if(risk){step.value='review';reviewQuery.value=risk.title;}}
const riskOverlay = ref('none');
const riskFinding = ref<ArchitectureFinding | null>(null), riskDialogMode = ref<'create' | 'link' | 'exclude'>('create'), riskBusy = ref(false), riskError = ref(''), linkedRisk = ref(''), linkReason = ref('');
const riskLevels: RiskLevel[] = ['low', 'medium', 'high', 'critical'];
const riskForm = reactive({ title: '', threat_scenario: '', consequence: '', likelihood: '', impact: '', risk_level: '', likelihood_reason: '', mitigation_plan: '' });
const riskMap = computed(() => {
    const result: Record<string, {
        level: string;
        count: number;
    }> = {};
    const order: Record<string, number> = { low: 1, medium: 2, high: 3, critical: 4 };
    for (const [type, elements] of [['component', model.value.components], ['interface', model.value.interfaces]] as const) {
        for (const element of elements) {
            const linked = risks.value.filter(risk => (type === 'component' ? risk.system_review?.instance_keys : risk.system_review?.interface_keys)?.includes(element.key));
            if (!linked.length)
                continue;
            const unresolved = riskOverlay.value === 'residual' && linked.some(risk => !riskVerified(risk) || !risk.residual_risk_level);
            const levels = linked.map(risk => riskOverlay.value === 'residual' ? risk.residual_risk_level : risk.risk_level).filter(Boolean) as string[];
            result[`${type}:${element.key}`] = { level: unresolved ? 'unknown' : levels.sort((a, b) => order[b] - order[a])[0] ?? 'unknown', count: linked.length };
        }
    }
    return result;
});
function updateContext(field:'intended_purpose'|'boundary'|'deployment_conditions'|'modes',value:string|string[]){if(readonly.value)return;if(field==='modes'){if(Array.isArray(value)){model.value.modes=value;for(const edge of model.value.interfaces)edge.modes=edge.modes.filter(mode=>value.includes(mode));}}else if(typeof value==='string')model.value[field]=value;}
function select(type: string, key: string) { selection.value = type ? { type, key } : null; }
function beginEdit() { if (!readonly.value && !beforeEdit)
    beforeEdit = cloneModel(model.value); }
function finishEdit() { if (readonly.value)
    return; repairConduits(); if (beforeEdit && JSON.stringify(beforeEdit) !== JSON.stringify(model.value)) {
    undoStack.value.push(beforeEdit);
    if (undoStack.value.length > 50)
        undoStack.value.shift();
    redoStack.value = [];
} beforeEdit = null; }
function repairConduits() { for (const edge of model.value.interfaces) {
    if (!edge.conduit_key)
        continue;
    const conduit = model.value.conduits.find(c => c.key === edge.conduit_key);
    const a = model.value.components.find(c => c.key === edge.source)?.zone, b = model.value.components.find(c => c.key === edge.target)?.zone;
    if (!conduit || !((conduit.source_zone === a && conduit.target_zone === b) || (conduit.source_zone === b && conduit.target_zone === a)))
        edge.conduit_key = null;
} }
function change(action: () => void) { if (readonly.value)
    return; beginEdit(); action(); finishEdit(); }
function undo() { if (readonly.value || !undoStack.value.length)
    return; beforeEdit = null; redoStack.value.push(cloneModel(model.value)); model.value = undoStack.value.pop()!; selection.value = null; }
function redo() { if (readonly.value || !redoStack.value.length)
    return; beforeEdit = null; undoStack.value.push(cloneModel(model.value)); model.value = redoStack.value.pop()!; selection.value = null; }
function dragPalette(event: DragEvent, kind: string) { event.dataTransfer?.setData('application/crane-element', kind); if (event.dataTransfer)
    event.dataTransfer.effectAllowed = 'copy'; }
async function addElement(kind: string, point: ModelPoint) {
    let profile:ComponentProfile|undefined;
    if(kind.startsWith('profile:')){try{profile=await componentProfileService.get(kind.slice(8));if(profile.status!=='active')throw Error('Archived profile');if(profile.definition.reference_component_release_id===assessment.value?.product_release_id){error.value='This component represents the current system release. Choose a different component release to avoid a containment cycle.';return;}kind=profile.definition.properties.kind;}catch{error.value='Could not place this profile. Reload the library and retry.';return;}}

    change(() => {
        if (kind === 'zone') {
            const key = uniqueKey('ZONE', model.value.zones.map(z => z.key));
            model.value.zones.push({ key, name: 'New security zone', description: '', ...point, width: 500, height: 340, color: '#6366f1', target_security_level: 'unknown', trust_level: 'unknown' });
            select('zone', key);
        }
        else if (kind === 'boundary') {
            const key = uniqueKey('BOUNDARY', model.value.trust_boundaries.map(b => b.key));
            model.value.trust_boundaries.push({ key, name: 'New trust boundary', description: '', ...point, width: 700, height: 500, color: '#f59e0b', zone_keys: [], component_keys: [] });
            select('boundary', key);
        }
        else {
            if (!model.value.zones.length)
                model.value.zones.push({ key: 'ZONE1', name: 'System zone', description: '', x: 0, y: 0, width: 650, height: 500, color: '#6366f1', target_security_level: 'unknown', trust_level: 'unknown' });
            const containing = model.value.zones.filter(z => point.x >= z.x && point.x <= z.x + z.width && point.y >= z.y && point.y <= z.y + z.height).sort((a, b) => a.width * a.height - b.width * b.height)[0];
            const key = uniqueKey(kind.toUpperCase(), model.value.components.map(c => c.key));
            const zone=containing?.key??model.value.zones[0].key,position={x:Math.round(point.x/20)*20,y:Math.round(point.y/20)*20};
            model.value.components.push(profile?instantiateProfile(profile,key,zone,position):newComponent(kind,key,zone,position));
            if(model.value.components.at(-1)?.assessment_source_id===assessmentId.value)model.value.components.at(-1)!.assessment_source_id=null;
            select('component', key);
        }
    });
}
function connect(source: string, target: string, kind: string) { const preset=pendingInterface.value?.source===source&&pendingInterface.value.template.kind===kind?pendingInterface.value:null;pendingInterface.value=null;if(preset?.template.direction==='in'){[source,target]=[target,source];} if(!model.value.modes.length){error.value='Add at least one lifecycle mode before connecting assets.';return;} if(!model.value.components.some(node=>node.key===source)||!model.value.components.some(node=>node.key===target))return; change(() => { const key = uniqueKey('LINK', model.value.interfaces.map(e => e.key)); const a = model.value.components.find(c => c.key === source)!.zone, b = model.value.components.find(c => c.key === target)!.zone; const conduit = model.value.conduits.find(c => (c.source_zone === a && c.target_zone === b) || (c.source_zone === b && c.target_zone === a)); model.value.interfaces.push({ key, source, target, kind, protocol: preset?.template.protocol??'Unknown', purpose: preset?.template.purpose??'Describe data, privileges, timing and failure behavior', authenticated: 'unknown', encrypted: 'unknown', integrity_protected: 'unknown', authorized: 'unknown', bidirectional: preset?.template.direction==='bidirectional', conduit_key: conduit?.key ?? null, modes: [model.value.modes[0]], data_classification: 'unknown', security_notes: preset?.template.protection_requirements??'', profile_template_ref:preset?.ref??'' }); select('interface', key); }); }
function addConduit(source_zone: string, target_zone: string) { change(() => { const key = uniqueKey('CONDUIT', model.value.conduits.map(c => c.key)); model.value.conduits.push({ key, name: 'New security conduit', source_zone, target_zone, description: '', permitted_traffic: '', enforcement_keys: [], verification_revision_ids: [] }); select('conduit', key); }); tool.value = 'select'; }
function duplicateAsset() { if (selection.value?.type !== 'component')
    return; const original = model.value.components.find(c => c.key === selection.value!.key)!; change(() => { const node = cloneModel(original); node.key = uniqueKey(node.kind.toUpperCase(), model.value.components.map(c => c.key)); node.name += ' copy'; node.position = { x: (node.position?.x ?? 0) + 40, y: (node.position?.y ?? 0) + 40 }; model.value.components.push(node); select('component', node.key); }); }
function deleteSelection() { if (!selection.value || readonly.value)
    return; const { type, key } = selection.value; if (!window.confirm(`Delete ${type} ${key}? Related connections, membership and claims will be removed. You can undo this change.`))
    return; change(() => removeElement(model.value, type, key)); selection.value = null; }
function layout() { change(() => { model.value = autoLayout(model.value); }); nextTick(() => canvas.value?.fit()); }
function loadExample() { if (model.value.components.length && !window.confirm('Replace this draft design with the sorting-station example? You can undo this change.'))
    return; change(() => { model.value = sortingStation(); selection.value = null; }); message.value = 'Illustrative station loaded. Replace unknown properties and verify the actual architecture, maintenance paths and protective functions.'; nextTick(() => canvas.value?.fit()); }
async function reload() { if (dirty.value && !window.confirm('Discard unsaved model changes and reload the saved assessment?'))
    return; await load(); }
async function load() { loading.value = true; error.value = ''; requestId++; try {
    const [a, s, o, r, sourceChoices] = await Promise.all([riskAssessmentService.get(assessmentId.value), systemRiskService.get(assessmentId.value), systemRiskService.options(assessmentId.value), riskItemService.listByAssessment(assessmentId.value), riskAssessmentService.list()]);
    sourceAssessments.value=sourceChoices;
    assessment.value = a;
    state.value = s;
    options.value = o;
    risks.value = r;
    model.value = s.composition ? normalizeModel(s.composition) : emptyModel();
    savedText.value = JSON.stringify(model.value);
    undoStack.value = [];
    redoStack.value = [];
    beforeEdit = null;
    selection.value = null;
    showContext.value = scopeIncomplete.value;
    simulationMode.value = null;
    disabledInterfaces.value = [];
    if (s.composition && !s.composition.zones?.length)
        message.value = 'Zones have been arranged from the existing zone labels. Review their requirements before saving an explicit model.';
    await nextTick();
    canvas.value?.fit();
}
catch (e) {
    error.value = (e instanceof Error ? e.message : 'Could not load this system model.');
}
finally {
    loading.value = false;
    scheduleAnalysis();
} }
async function save(): Promise<boolean> { if (readonly.value || !assessment.value?.product_release_id)
    return false; if (scopeIncomplete.value) { error.value = 'Define the system purpose, boundary and operating context before saving.'; openContext(); return false; } finishEdit(); saving.value = true; error.value = ''; try {
    const response = await systemRiskService.save(assessmentId.value, model.value, state.value?.digest ?? null);
    state.value = response;
    model.value = normalizeModel(response.composition!);
    savedText.value = JSON.stringify(model.value);
    beforeEdit = null;
    risks.value = await riskItemService.listByAssessment(assessmentId.value);
    message.value = 'System baseline saved. Security changes reopen review and verification; diagram-only changes preserve them.';
    await analyze();
    return true;
}
catch (e) {
    error.value = (e instanceof Error ? e.message : 'Could not save this baseline. Your local model is preserved.');
    return false;
}
finally {
    saving.value = false;
} }
function scheduleAnalysis() { if (timer)
    clearTimeout(timer); requestId++; analysisStale.value = true; if (!model.value.components.length) {
    analysis.value = null;
    analyzing.value = false;
} if (!loading.value && model.value.components.length)
    timer = setTimeout(analyze, 650); }
async function analyze() { if (loading.value || !model.value.components.length || !assessment.value?.product_release_id)
    return; if (scopeIncomplete.value) { analysisError.value = 'Define the system purpose, boundary and operating context in Model.'; return; } const id = ++requestId; const input = cloneModel(model.value); analyzing.value = true; analysisError.value = ''; try {
    const response = await systemRiskService.analyze(assessmentId.value, input, simulationMode.value, disabledInterfaces.value);
    if (id !== requestId)
        return;
    analysis.value = response;
    analysisStale.value = JSON.stringify(input) !== JSON.stringify(model.value);
    if (!response.simulation)
        baselinePaths.value = response.metrics.exposure_paths;
}
catch (e) {
    if (id === requestId) {
        analysisError.value = (e instanceof Error ? e.message : 'Complete the selected properties and graph references before analyzing.');
        analysisStale.value = true;
    }
}
finally {
    if (id === requestId)
        analyzing.value = false;
} }
function highlight(nodes: string[], edges: string[]) { highlightedNodes.value = nodes; highlightedInterfaces.value = edges; if (nodes.length)
    select('component', nodes[0]);
else if (edges.length)
    select('interface', edges[0]); nextTick(()=>canvas.value?.focusElements(nodes,edges)); }
function exportModel() { const blob = new Blob([JSON.stringify({ format: 'crane-system-model', version: 1, assessment_id: assessmentId.value, assessment_status: assessment.value?.status, model_saved: !dirty.value, composition: model.value, analysis: analysisStale.value ? null : analysis.value }, null, 2)], { type: 'application/json' }); const url = URL.createObjectURL(blob); const link = document.createElement('a'); link.href = url; link.download = 'crane-system-model.json'; link.click(); URL.revokeObjectURL(url); }
async function importModel(event: Event) { const input = event.target as HTMLInputElement; const file = input.files?.[0]; if (!file)
    return; try {
    if (file.size > 5 * 1024 * 1024)
        throw new Error('Model imports must be smaller than 5 MiB.');
    const parsed = JSON.parse(await file.text());
    const imported = parsed.composition ?? parsed.review?.composition ?? parsed;
    if (!Array.isArray(imported.components) || imported.components.length > 200 || !Array.isArray(imported.interfaces) || imported.interfaces.length > 500)
        throw new Error('Choose a CRANE model with at most 200 assets and 500 interfaces.');
    const next = normalizeModel(imported);
    await systemRiskService.analyze(assessmentId.value, next);
    if (model.value.components.length && !window.confirm('Replace the local draft with this imported model? You can undo the change.'))
        return;
    change(() => { model.value = next; model.value.coverage = []; model.value.inventory_reviewed = false; model.value.interfaces_reviewed = false; model.value.residual_conclusion = ''; selection.value = null; });
    message.value = 'Imported design validated. Recheck installation-specific evidence and review obligations before saving.';
    nextTick(() => canvas.value?.fit());
}
catch (e) {
    error.value = (e instanceof Error ? e.message : 'Invalid model file.');
}
finally {
    input.value = '';
} }
function openRisk(finding: ArchitectureFinding, mode: 'create' | 'link' | 'exclude') { if (readonly.value || (finding.rule !== 'manual' && analysisStale.value))
    return; riskFinding.value = finding; riskDialogMode.value = mode; riskError.value = ''; linkedRisk.value = ''; linkReason.value = ''; Object.assign(riskForm, { title: finding.rule === 'manual' ? '' : finding.title.slice(0, 255), threat_scenario: finding.explanation, consequence: '', likelihood: '', impact: '', risk_level: '', likelihood_reason: '', mitigation_plan: finding.recommendation }); }
async function commitRisk() { if (!riskFinding.value || readonly.value)
    return; riskBusy.value = true; riskError.value = ''; try {
    if ((dirty.value || analysis.value?.sources_changed || state.value?.sources_stale) && !(await save()))
        throw new Error('Save the current design successfully before creating or linking a scoped risk.');
    const finding = riskFinding.value;
    let riskId = linkedRisk.value;
    let rationale = linkReason.value;
    if (riskDialogMode.value === 'create') {
        const created = await riskItemService.create({ risk_assessment_id: assessmentId.value, title: riskForm.title, description: finding.rule === 'manual' ? 'User-authored system risk scoped to the saved model.' : `Analysis suggestion ${finding.rule} (${finding.analysis_version}).${finding.source_assessment_id?` Component assessment ${finding.source_assessment_id}; source risk ${finding.source_risk_id}.`:''}`, threat_scenario: riskForm.threat_scenario, asset_affected: finding.instance_keys.join(', ').slice(0, 255) || 'Whole system', likelihood: riskForm.likelihood as RiskLevel, impact: riskForm.impact as RiskLevel, risk_level: riskForm.risk_level as RiskLevel, mitigation_plan: riskForm.mitigation_plan, status: 'open', system_review: { instance_keys: finding.instance_keys, interface_keys: finding.interface_keys, likelihood_reason: riskForm.likelihood_reason, consequence: riskForm.consequence, residual_reason: 'Not yet assessed; controls require verification.', confidence: 'low', verification_revision_ids: [], controls_verified: false } });
        riskId = created.id;
        rationale = `${riskForm.likelihood_reason}\nSystem consequence: ${riskForm.consequence}`;
        risks.value = await riskItemService.listByAssessment(assessmentId.value);
    }
    if (finding.rule === 'manual') {
        riskFinding.value = null;
        message.value = 'Risk saved. Add treatment evidence and assess residual risk before approval.';
        await analyze();
        return;
    }
    change(() => { const key = finding.coverage_key??`analysis:${finding.key}`; const review = model.value.coverage.find(r => r.key === key); if (review) {
        review.disposition = riskDialogMode.value === 'exclude' ? 'excluded' : 'assessed';
        review.rationale = rationale;
        if (riskDialogMode.value === 'exclude') review.risk_item_ids = []; else if (!review.risk_item_ids.includes(riskId))
            review.risk_item_ids.push(riskId);
    }
    else
        model.value.coverage.push({ key, disposition: riskDialogMode.value === 'exclude' ? 'excluded' : 'assessed', rationale, risk_item_ids: riskDialogMode.value === 'exclude' ? [] : [riskId] }); });
    riskFinding.value = null;
    message.value = 'Review decision recorded locally. Save the baseline to retain it; risk treatment and verification remain separate.';
}
catch (e) {
    riskError.value = (e instanceof Error ? e.message : 'Could not link this risk.');
}
finally {
    riskBusy.value = false;
} }
async function successor() { if (!canWrite.value)
    return; try {
    const next = await riskAssessmentService.duplicateVersion(assessmentId.value, { reset_status_to_draft: true });
    await router.push({ name: 'system-modeler', params: { assessmentId: next.id } });
}
catch (e) {
    error.value = (e instanceof Error ? e.message : 'Could not create a successor draft.');
} }
function shortcut(event: KeyboardEvent) { if ((event.target as Element)?.closest('input,textarea,select'))
    return; if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'z') {
    event.preventDefault();
    event.shiftKey ? redo() : undo();
} if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 's') {
    event.preventDefault();
    save();
} }
function beforeUnload(event: BeforeUnloadEvent) { if (dirty.value && !readonly.value) {
    event.preventDefault();
    event.returnValue = '';
} }
onBeforeRouteLeave(() => !dirty.value || readonly.value || window.confirm('Leave without saving this system design?'));
watch(model, () => { baselinePaths.value = null; scheduleAnalysis(); }, { deep: true });
watch([simulationMode, disabledInterfaces], scheduleAnalysis, { deep: true });
watch(assessmentId, load);
onMounted(() => { load(); window.addEventListener('keydown', shortcut); window.addEventListener('beforeunload', beforeUnload); });
onUnmounted(() => { if (timer)
    clearTimeout(timer); requestId++; window.removeEventListener('keydown', shortcut); window.removeEventListener('beforeunload', beforeUnload); });
</script>

<style scoped>
.scope-reminder{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;padding:12px 16px;margin-bottom:16px;border:1px solid var(--color-border);border-radius:8px;font-size:var(--ra-font-body);background:var(--color-surface)}

.model-toolbar input{font:inherit;font-size:var(--ra-font-body);padding:8px 10px;width:150px;min-width:100px;border:1px solid var(--color-border,#dce3ed);border-radius:6px;background:var(--color-surface,white);color:inherit}.studio .toolbar-group{align-items:center;flex-wrap:wrap}.studio .toolbar-group button{font-size:var(--ra-font-control);padding:8px 10px}

.export-menu{position:relative;font-size:var(--ra-font-control)}.export-menu summary{cursor:pointer;padding:7px 8px;border:1px solid var(--color-border,#dce3ed);border-radius:5px}.export-menu>div{position:absolute;top:34px;right:0;display:flex;flex-direction:column;gap:6px;min-width:120px;padding:10px;background:var(--color-surface,white);border:1px solid var(--color-border,#dce3ed);border-radius:8px;z-index:5;box-shadow:0 10px 24px #0f172a15}

.workflow{display:flex;gap:12px;padding:8px 0 20px}.workflow button{flex:1;display:flex;align-items:center;gap:12px;text-align:left;background:var(--color-surface,white);border:1px solid var(--color-border,#dce3ed);border-radius:11px;padding:14px 18px;color:inherit;cursor:pointer}.workflow button>span{display:grid;place-items:center;width:30px;height:30px;border-radius:50%;background:#e2e8f055;color:var(--color-text-muted);font-size:var(--ra-font-body);font-weight:700}.workflow .active{border-color:var(--color-primary);background:var(--color-status-bg)}.workflow .active>span{background:var(--color-primary);color:white}.workflow strong{display:block;font-size:var(--ra-font-body)}.workflow small{display:block;font-size:var(--ra-font-control);color:var(--color-text-muted);margin-top:4px}.step-heading{display:flex;justify-content:space-between;align-items:center;gap:15px;margin-bottom:18px}.step-heading h2{font-size:var(--ra-font-section);margin:0 0 7px}.step-heading p{font-size:var(--ra-font-body);color:var(--color-text-muted);margin:0;line-height:1.7}.studio-layout.step-model{grid-template-columns:245px minmax(0,1fr)}.studio-layout.step-model.has-inspector{grid-template-columns:235px minmax(0,1fr) 300px}.studio-layout.step-analyze{grid-template-columns:minmax(0,1fr) minmax(380px,1fr)}.step-analyze .analytics{grid-column:2;grid-row:1}.step-analyze :deep(.canvas-shell){min-height:550px}.step-analyze :deep(.diagram){height:65vh;min-height:550px}.studio-layout.step-review{display:block}.advanced-tools>summary{padding:15px;font-size:var(--ra-font-control);color:var(--color-status-text);cursor:pointer}.review-panel{background:var(--color-surface,white);border:1px solid var(--color-border,#dce3ed);border-radius:var(--radius-md, 12px);padding:24px}.review-metrics{display:flex;gap:12px;padding-bottom:24px;border-bottom:1px solid var(--color-border,#dce3ed)}.review-metrics>div{flex:1}.review-metrics strong{display:block;font-size:26px}.review-metrics span{display:block;font-size:var(--ra-font-body);color:var(--color-text-muted);margin-top:6px}.review-top{display:flex;justify-content:space-between;align-items:center;margin:20px 0}.review-search{padding:10px;border:1px solid var(--color-border,#dce3ed);border-radius:7px;min-width:260px;background:var(--color-surface,white);color:inherit}.review-table{overflow:auto;max-height:540px;margin:15px 0}.review-table table{border-collapse:collapse;width:100%;font-size:var(--ra-font-body)}.review-table td,.review-table th{text-align:left;padding:13px 10px;border-bottom:1px solid var(--color-border,#dce3ed)}.review-table small{display:block;font-size:var(--ra-font-caption);margin-top:5px;color:var(--color-text-muted)}.review-table button,.review-gaps button{font:inherit;padding:7px;border:1px solid var(--color-border,#dce3ed);border-radius:6px;background:var(--color-surface,white);color:var(--color-status-text);cursor:pointer}.review-gaps{font-size:var(--ra-font-body);padding-top:15px;line-height:1.9}.review-gaps summary{cursor:pointer;font-weight:600}@media(max-width:1150px){.studio-layout.step-analyze{grid-template-columns:1fr}.step-analyze .analytics{grid-column:1;grid-row:auto}.studio-layout.step-model.has-inspector{grid-template-columns:210px minmax(0,1fr)}.step-model.has-inspector :deep(.inspector){grid-column:1/3}}@media(max-width:700px){.workflow{gap:5px}.workflow button{padding:12px 8px;gap:6px}.workflow small{display:none}.studio-layout.step-model,.studio-layout.step-model.has-inspector{grid-template-columns:1fr}.step-model.has-inspector :deep(.inspector){grid-column:1}.step-heading,.review-top{align-items:flex-start;flex-direction:column}}

.studio { padding: 8px 0 30px; color: var(--color-text, #1e293b); }.studio-header { display:flex;justify-content:space-between;align-items:center;gap:20px;margin-bottom:20px; }.back-link{font-size:var(--ra-font-control);color:var(--color-text-muted);text-decoration:none}.title-line{display:flex;align-items:center;gap:10px;margin-top:8px}h1{font-size:var(--text-3xl,1.875rem);letter-spacing:-.04em;margin:0}.studio-icon{background:linear-gradient(135deg,var(--color-primary-2),var(--color-primary-3));color:white;padding:2px 10px;border-radius:10px;font-size:30px}.studio-header p{margin:8px 0 0;font-size:var(--ra-font-body);color:var(--color-text-muted)}.status-badge{font-size:var(--ra-font-caption);text-transform:uppercase;letter-spacing:.06em;padding:5px 8px;background:var(--color-status-bg);color:var(--color-status-text);border-radius:20px}.unsaved{color:#d97706}.header-actions{display:flex;gap:8px;align-items:center;flex-wrap:wrap}.button{font-size:var(--ra-font-control)!important;border-radius:7px;cursor:pointer}.primary{background:var(--color-primary)!important;color:var(--color-button-text)!important;border-color:var(--color-primary)!important}.banner{padding:12px 15px;border:1px solid var(--color-status-border);background:var(--color-status-bg);border-radius:8px;font-size:var(--ra-font-body);margin:12px 0;line-height:1.6}.banner.warning{background:#f59e0b12;border-color:#f59e0b40}.error{color:var(--color-danger-text)}.banner.error{background:#ef444410;border-color:#ef444440}.studio-layout{display:grid;grid-template-columns:225px minmax(0,1fr) 300px;gap:14px;align-items:start}.palette-panel{border:1px solid var(--color-border,#dce3ed);border-radius:var(--radius-md, 12px);background:var(--color-surface,white);overflow:hidden}.palette-heading{padding:17px 12px 12px}.eyebrow{font-size:var(--ra-font-caption);letter-spacing:.1em;text-transform:uppercase;color:var(--color-text-muted)}.palette-heading h2{font-size:var(--ra-font-subtitle);margin:7px 0 12px}.palette-heading input{width:100%;box-sizing:border-box;font:inherit;font-size:var(--ra-font-control);border:1px solid var(--color-border,#dce3ed);border-radius:6px;padding:8px;background:var(--color-surface-soft,#f8fafc);color:inherit}.palette-items{padding:0 6px}.palette-items button{display:flex;align-items:center;gap:8px;width:100%;text-align:left;padding:7px 6px;margin:3px 0;background:none;color:inherit;border:1px solid transparent;border-radius:6px;font-size:var(--ra-font-caption);cursor:grab}.palette-items button:hover{background:var(--color-surface-soft,#f8fafc);border-color:var(--color-border,#dce3ed)}.palette-items small{margin-left:auto;color:var(--color-text-muted)}.palette-symbol{display:flex;align-items:center;justify-content:center;min-width:31px;height:28px;border-radius:6px;font-size:var(--ra-font-caption);font-weight:750}.palette-section{padding:10px 12px;border-top:1px solid var(--color-border,#dce3ed)}.palette-section h3{font-size:var(--ra-font-caption);text-transform:uppercase;letter-spacing:.05em;color:var(--color-text-muted);margin:7px 0 10px}.palette-section button{display:block;width:100%;border:1px solid transparent;color:inherit;background:none;text-align:left;padding:7px 5px;font-size:var(--ra-font-caption);cursor:pointer;border-radius:5px}.palette-section button:hover,.palette-section button.selected{background:var(--color-status-bg);color:var(--color-status-text)}.palette-section p{font-size:var(--ra-font-caption);line-height:1.6;color:var(--color-text-muted)}.design-column{min-width:0}.model-toolbar{display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap;margin-bottom:10px}.toolbar-group{display:flex;gap:5px}.toolbar-group button{border:1px solid var(--color-border,#dce3ed);border-radius:5px;padding:7px 8px;font-size:var(--ra-font-caption);background:var(--color-surface,white);color:inherit;cursor:pointer}button:disabled{opacity:.42;cursor:not-allowed}.hidden{display:none}.canvas-footer{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;font-size:var(--ra-font-caption);color:var(--color-text-muted);padding:10px 3px}.canvas-footer button{font:inherit;background:none;border:0;color:var(--color-status-text);cursor:pointer}.analytics,.review-handoff{grid-column:2/4}.review-handoff{display:flex;gap:20px;align-items:center;justify-content:space-between;padding:18px;border:1px solid var(--color-border,#dce3ed);border-radius:var(--radius-md, 12px);background:var(--color-surface,white)}.review-handoff h2{font-size:15px;margin-top:0}.review-handoff p{font-size:var(--ra-font-body);color:var(--color-text-muted);line-height:1.7;max-width:750px;margin-bottom:0}.review-handoff a{white-space:nowrap}.loading{padding:60px;text-align:center;color:var(--color-text-muted)}.risk-dialog form{padding:20px}.risk-dialog label{display:flex;flex-direction:column;gap:6px;font-size:var(--ra-font-label);font-weight:600;margin-bottom:14px}.risk-dialog input,.risk-dialog textarea,.risk-dialog select{font:inherit;color:inherit;background:var(--color-surface-soft,#f8fafc);border:1px solid var(--color-border,#dce3ed);border-radius:6px;padding:9px;box-sizing:border-box;width:100%;font-size:var(--ra-font-body)}.rating-row{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}.dialog-note{font-size:var(--ra-font-control);line-height:1.7;color:var(--color-text-muted)}.risk-dialog footer{display:flex;gap:8px;justify-content:flex-end;margin-top:20px}@media(max-width:1250px){.studio-layout{grid-template-columns:210px minmax(0,1fr) 260px}.palette-symbol{min-width:25px}.palette-items button{font-size:var(--ra-font-caption)}}@media(max-width:1000px){.studio-layout{grid-template-columns:150px minmax(0,1fr)}.studio-layout>:nth-child(3){grid-column:1/3;max-height:420px}.analytics,.review-handoff{grid-column:1/3}.studio-header{align-items:flex-start}}@media(max-width:650px){.studio-layout{grid-template-columns:1fr}.palette-panel{max-height:220px;overflow:auto}.studio-layout>:nth-child(3),.analytics,.review-handoff{grid-column:1}.studio-header{flex-direction:column}.review-handoff{flex-direction:column;align-items:flex-start}}

.risk-dialog{width:100%;max-height:none;overflow:visible;background:transparent;box-shadow:none;border-radius:0}.risk-dialog form{padding:0}
</style>

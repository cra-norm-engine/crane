<template>
  <section
    class="panel system-risk risk-workspace-panel"
    aria-labelledby="system-risk-heading"
  >
    <header class="panel-header">
      <div>
        <h2 id="system-risk-heading">
          System review
        </h2><p>Review risks, verify controls, resolve approval gaps.</p>
      </div>
      <button
        class="button secondary"
        :disabled="busy"
        @click="load"
      >
        Refresh review
      </button>
    </header>
    <p
      v-if="error"
      role="alert"
      class="error"
    >
      {{ error }}
    </p>
    <p
      v-if="message"
      role="status"
    >
      {{ message }}
    </p>
    <p v-if="!assessment.product_release_id">
      Link this assessment to a release before defining its system baseline.
    </p>
    <template v-else>
      <div class="actions">
        <button
          v-if="!form && editable"
          class="button"
          @click="start"
        >
          Define system
        </button>
        <button
          v-if="!form && editable"
          class="button secondary"
          @click="sortingExample"
        >
          Start from sorting station example
        </button>
        <button
          v-if="form"
          class="button secondary"
          @click="download"
        >
          Export assessment JSON
        </button>
        <button
          v-if="assessment.status === 'approved'"
          class="button"
          :disabled="busy"
          @click="selectForRelease"
        >
          Use for release gate and report
        </button>
      </div>
      <template v-if="form">
        <p
          v-if="state?.sources_stale"
          role="alert"
          class="error"
        >
          Source context has changed. Review the differences and save a current draft baseline.
        </p>
        <p v-if="state?.sources_stale && state.changed_sources?.length">
          Changed inputs: {{ state.changed_sources.join(', ') }}.
        </p>
        <details v-if="state?.source_summary?.length">
          <summary>Retained component evidence</summary>
          <ul>
            <li
              v-for="source in state.source_summary"
              :key="source.claim_key"
            >
              {{ source.claim_key }}: {{ source.title }} · {{ source.assessment_id ? `${source.risk_count} component risk scenarios` : source.sha256 ? 'Retained document with integrity hash' : 'External reference without retained contents' }}
            </li>
          </ul>
        </details>
        <p v-if="assessment.status !== 'draft'">
          This version is locked. Return it to draft for changes during review, or duplicate an approved version.
        </p>
        <details class="setup-details" :open="!state?.composition">
          <summary>System setup and component evidence</summary>
        <fieldset :disabled="!editable || busy">
          <legend>System setup</legend>
          <label>Intended purpose<textarea
            v-model="form.intended_purpose"
            rows="2"
          /></label>
          <label>Product boundary and responsible manufacturer<textarea
            v-model="form.boundary"
            rows="2"
          /></label>
          <label>Deployment conditions and external dependencies<textarea
            v-model="form.deployment_conditions"
            rows="2"
          /></label>
          <label>Lifecycle modes, separated by commas<input
            :value="form.modes.join(', ')"
            @change="setModes"
          ></label>
          <h3>Component instances</h3>
          <p>One entry per component, with its version and configuration.</p>
          <article
            v-for="(component, index) in form.components"
            :key="index"
            class="entry"
          >
            <div class="grid">
              <label>Instance key<input v-model="component.key"></label><label>Name<input v-model="component.name"></label>
              <label>Type<select v-model="component.kind"><option
                v-for="kind in componentKinds"
                :key="kind"
              >{{ kind }}</option></select></label>
              <label>Version<input v-model="component.version"></label><label>Zone<input v-model="component.zone"></label>
              <label>Hosted on<select v-model="component.host_key"><option :value="null">Independent instance</option><option
                v-for="host in form.components.filter(c => c !== component)"
                :key="host.key"
                :value="host.key"
              >{{ host.name || host.key }}</option></select></label>
              <label>Supplier inventory reference<select v-model="component.supplier_component_id"><option :value="null">No supplier reference</option><option
                v-for="c in options.supplier_components"
                :key="c.id"
                :value="c.id"
              >{{ c.label }}</option></select></label>
              <label>Component PDE release<select v-model="component.component_release_id"><option :value="null">No managed component release</option><option
                v-for="r in options.releases.filter(r => r.id !== assessment.product_release_id)"
                :key="r.id"
                :value="r.id"
              >{{ r.label }}</option></select></label>
            </div>
            <label>Configuration and security properties<textarea
              v-model="component.configuration"
              rows="2"
            /></label>
            <button
              class="button secondary"
              @click="form.components.splice(index, 1)"
            >
              Remove component
            </button>
          </article>
          <button
            class="button secondary"
            @click="addComponent"
          >
            Add component instance
          </button>
          <h3>Interfaces and dependencies</h3>
          <article
            v-for="(connection, index) in form.interfaces"
            :key="index"
            class="entry"
          >
            <div class="grid">
              <label>Interface key<input v-model="connection.key"></label>
              <label>Source<select v-model="connection.source"><option
                v-for="c in form.components"
                :key="c.key"
                :value="c.key"
              >{{ c.name }}</option></select></label>
              <label>Target<select v-model="connection.target"><option
                v-for="c in form.components"
                :key="c.key"
                :value="c.key"
              >{{ c.name }}</option></select></label>
              <label>Protocol or dependency<input v-model="connection.protocol"></label>
              <label>Type<select v-model="connection.kind"><option
                v-for="kind in ['data', 'control', 'management', 'update', 'dependency']"
                :key="kind"
              >{{ kind }}</option></select></label>
              <label>Authentication<select v-model="connection.authenticated"><option
                v-for="value in ['unknown', 'yes', 'no']"
                :key="value"
              >{{ value }}</option></select></label>
              <label>Applicable modes<select
                v-model="connection.modes"
                multiple
              ><option
                v-for="mode in form.modes"
                :key="mode"
              >{{ mode }}</option></select></label>
            </div>
            <label>Data, commands, privileges and failure behavior<textarea
              v-model="connection.purpose"
              rows="2"
            /></label>
            <button
              class="button secondary"
              @click="form.interfaces.splice(index, 1)"
            >
              Remove interface
            </button>
          </article>
          <button
            class="button secondary"
            @click="addInterface"
          >
            Add interface or dependency
          </button>
          <h3>Component claims and assumptions</h3>
          <p>Check each component claim in this system.</p>
          <article
            v-for="(claim, index) in form.claims"
            :key="index"
            class="entry"
          >
            <div class="grid">
              <label>Claim key<input v-model="claim.key"></label>
              <label>Component<select v-model="claim.component_key"><option
                v-for="c in form.components"
                :key="c.key"
                :value="c.key"
              >{{ c.name }}</option></select></label>
              <label>Approved component assessment<select
                v-model="claim.source_assessment_id"
                @change="claim.source_revision_id = null"
              ><option :value="null">Choose source document instead</option><option
                v-for="a in sourceAssessments(claim.component_key)"
                :key="a.id"
                :value="a.id"
              >{{ a.label }}</option></select></label>
              <label>Source document revision<select
                v-model="claim.source_revision_id"
                @change="claim.source_assessment_id = null"
              ><option :value="null">Choose assessment instead</option><option
                v-for="d in sourceDocuments(claim.component_key)"
                :key="d.id"
                :value="d.id"
              >{{ d.label }}</option></select></label>
              <label>Page, section or risk reference<input v-model="claim.source_locator"></label>
              <label>Assumptions<select v-model="claim.assumption_status"><option
                v-for="value in ['unknown', 'satisfied', 'contradicted']"
                :key="value"
              >{{ value }}</option></select></label>
              <label>Applicability decision<select v-model="claim.disposition"><option
                v-for="value in ['pending', 'verified', 'adaptation', 'excluded', 'insufficient']"
                :key="value"
              >{{ value }}</option></select></label>
            </div>
            <label>Security claim<textarea
              v-model="claim.claim"
              rows="2"
            /></label>
            <label>Required conditions, assumptions and exclusions<textarea
              v-model="claim.assumptions"
              rows="2"
            /></label>
            <label>Decision and verification rationale<textarea
              v-model="claim.rationale"
              rows="2"
            /></label>
            <label>Station verification evidence<select
              v-model="claim.verification_revision_ids"
              multiple
            ><option
              v-for="d in verificationDocuments"
              :key="d.id"
              :value="d.id"
            >{{ d.label }}</option></select></label>
            <button
              class="button secondary"
              @click="form.claims.splice(index, 1)"
            >
              Remove claim
            </button>
          </article>
          <button
            class="button secondary"
            @click="addClaim"
          >
            Add component claim
          </button>
          <label class="check"><input
            v-model="form.inventory_reviewed"
            type="checkbox"
          > Inventory, hosted software and external dependencies reviewed for completeness</label>
          <label class="check"><input
            v-model="form.interfaces_reviewed"
            type="checkbox"
          > Interfaces and lifecycle modes reviewed, including maintenance and physical access</label>
          <label>System residual-risk conclusion<textarea
            v-model="form.residual_conclusion"
            rows="3"
          /></label>
          <button
            class="button"
            @click="save"
          >
            Save system setup
          </button>
        </fieldset>
        </details>
        <template v-if="state?.composition">
          <h3>Scenario review</h3>
          <p>{{ reviewedCount }} of {{ state.candidates.length }} review entries have a recorded disposition. This measures review progress, not proof that all threats are known.</p>
          <p>Save setup changes first. Assess each scenario in this system.</p>
          <fieldset :disabled="!editable || busy">
            <article
              v-for="candidate in state.candidates"
              :key="candidate.key"
              class="entry"
            >
              <details><summary>{{ candidate.title }}</summary><p>{{ candidate.scenario }}</p>
              <small>Catalogue {{ candidate.rule_version }}</small>
              <label>Disposition<select v-model="decision(candidate.key).disposition"><option value="pending">Pending</option><option value="assessed">Assessed in risk register</option><option value="excluded">Excluded with justification</option></select></label>
              <label>Reasoning<textarea
                v-model="decision(candidate.key).rationale"
                rows="2"
              /></label>
              <label v-if="decision(candidate.key).disposition === 'assessed'">Linked system risks<select
                v-model="decision(candidate.key).risk_item_ids"
                multiple
              ><option
                v-for="r in risks"
                :key="r.id"
                :value="r.id"
              >{{ r.title }}</option></select></label>
              <button
                class="button secondary"
                @click="$emit('draft-scenario', candidate)"
              >
                Draft risk from this scenario
              </button>
              </details>
            </article>
            <button
              class="button"
              @click="save"
            >
              Save coverage review
            </button>
          </fieldset>
          <h3>Verify controls</h3>
          <p>Attach evidence before marking controls as verified.</p>
          <fieldset :disabled="!editable || busy">
            <article
              v-for="risk in risks"
              :key="risk.id"
              class="entry"
            >
              <details :data-risk-verification="risk.id"><summary>{{ risk.title }}</summary>
              <div
                v-if="riskReviews[risk.id]"
                class="grid"
              >
                <label>Affected instances<select
                  v-model="riskReviews[risk.id].instance_keys"
                  multiple
                ><option
                  v-for="c in form.components"
                  :key="c.key"
                  :value="c.key"
                >{{ c.name }}</option></select></label>
                <label>Affected interfaces<select
                  v-model="riskReviews[risk.id].interface_keys"
                  multiple
                ><option
                  v-for="i in form.interfaces"
                  :key="i.key"
                  :value="i.key"
                >{{ i.key }}</option></select></label>
                <label>Likelihood rationale<textarea
                  v-model="riskReviews[risk.id].likelihood_reason"
                  rows="2"
                /></label>
                <label>System consequences, including safety<textarea
                  v-model="riskReviews[risk.id].consequence"
                  rows="2"
                /></label>
                <label>Residual-risk reasoning<textarea
                  v-model="riskReviews[risk.id].residual_reason"
                  rows="2"
                /></label>
                <label>Evidence confidence<select v-model="riskReviews[risk.id].confidence"><option
                  v-for="value in ['low', 'medium', 'high']"
                  :key="value"
                >{{ value }}</option></select></label>
                <label>Verification evidence<select
                  v-model="riskReviews[risk.id].verification_revision_ids"
                  multiple
                ><option
                  v-for="d in verificationDocuments"
                  :key="d.id"
                  :value="d.id"
                >{{ d.label }}</option></select></label>
                <label>Residual risk<select v-model="riskUpdates[risk.id].residual_risk_level"><option :value="null">Not assessed</option><option
                  v-for="value in ['low', 'medium', 'high', 'critical']"
                  :key="value"
                >{{ value }}</option></select></label>
                <label>Treatment status<select v-model="riskUpdates[risk.id].status"><option
                  v-for="value in ['open', 'in_progress', 'mitigated', 'accepted', 'closed']"
                  :key="value"
                >{{ value }}</option></select></label>
              </div>
              <label class="check"><input
                v-model="riskReviews[risk.id].controls_verified"
                type="checkbox"
              > Controls implemented and verified in this system configuration</label>
              <button
                class="button secondary"
                @click="saveRiskReview(risk.id)"
              >
                Save risk verification
              </button>
              </details>
            </article>
          </fieldset>
          <details
            v-if="state.blockers.length"
            open
          >
            <summary>{{ state.blockers.length }} items require attention before approval</summary><ul>
              <li
                v-for="blocker in state.blockers"
                :key="blocker"
              >
                {{ blocker }}
              </li>
            </ul>
          </details>
          <p v-else>
            Checks complete. Independent evidence review is still required.
          </p>
        </template>
      </template>
    </template>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import type { RiskAssessmentDetailRead } from "@/types/risk-assessment";
import type { RiskItemRead, RiskItemUpdate } from "@/types/risk-item";
import type { Candidate, SystemAssessmentState, SystemComposition, SystemOptions, SystemRiskReview } from "@/types/system-risk";
import { systemRiskService } from "@/services/system-risk-service";
import { riskItemService } from "@/services/risk-item-service";

const props = defineProps<{ assessment: RiskAssessmentDetailRead; risks: RiskItemRead[] }>();
const emit = defineEmits<{ 'draft-scenario': [candidate: Candidate]; changed: [] }>();
const state = ref<SystemAssessmentState | null>(null);
const form = ref<SystemComposition | null>(null);
const options = ref<SystemOptions>({releases: [], assessments: [], documents: [], supplier_components: []});
const riskReviews = ref<Record<string, SystemRiskReview>>({});
const riskUpdates = ref<Record<string, RiskItemUpdate>>({});
const busy = ref(false); const error = ref(""); const message = ref("");
const editable = computed(() => props.assessment.status === "draft");
const componentKinds = ["plc", "sensor", "drive", "computer", "software", "network", "safety", "external", "other"];
const verificationDocuments = computed(() => options.value.documents.filter(d => d.product_id === props.assessment.product_id));
const reviewedCount = computed(() => state.value?.candidates.filter(c => form.value?.coverage.some(r => r.key === c.key && r.disposition !== "pending" && r.rationale.trim())).length ?? 0);
const clone = <T,>(value: T): T => JSON.parse(JSON.stringify(value));
function start() { form.value = {schema_version: 1, intended_purpose: "", boundary: "", deployment_conditions: "", modes: ["normal", "maintenance", "update", "recovery"], components: [], interfaces: [], claims: [], coverage: [], inventory_reviewed: false, interfaces_reviewed: false, residual_conclusion: ""}; addComponent(); }
function addComponent() { form.value?.components.push({key: `C${form.value.components.length + 1}`, name: "", kind: "other", version: "", configuration: "", zone: "", host_key: null, supplier_component_id: null, component_release_id: null}); }
function addInterface() { if (form.value) form.value.interfaces.push({key: `I${form.value.interfaces.length + 1}`, source: form.value.components[0]?.key ?? "", target: form.value.components[1]?.key ?? "", protocol: "", purpose: "", kind: "data", authenticated: "unknown", modes: [form.value.modes[0]]}); }
function addClaim() { if (form.value) form.value.claims.push({key: `CLAIM${form.value.claims.length + 1}`, component_key: form.value.components[0]?.key ?? "", claim: "", source_assessment_id: null, source_revision_id: null, source_locator: "", assumptions: "", assumption_status: "unknown", disposition: "pending", rationale: "", verification_revision_ids: []}); }
function setModes(event: Event) { if (form.value) form.value.modes = (event.target as HTMLInputElement).value.split(',').map(s => s.trim()).filter(Boolean); }
function decision(key: string) { let review = form.value!.coverage.find(c => c.key === key); if (!review) { review = {key, disposition: "pending", rationale: "", risk_item_ids: []}; form.value!.coverage.push(review); } return review; }
function sourceAssessments(key: string) { const component = form.value?.components.find(c => c.key === key); return options.value.assessments.filter(a => a.release_id === component?.component_release_id); }
function sourceDocuments(key: string) { const release = options.value.releases.find(r => r.id === form.value?.components.find(c => c.key === key)?.component_release_id); return options.value.documents.filter(d => d.product_id === (release?.product_id ?? props.assessment.product_id)); }
function syncRisks() { for (const risk of props.risks) { riskReviews.value[risk.id] = clone(risk.system_review ?? {instance_keys: [], interface_keys: [], likelihood_reason: "", consequence: "", residual_reason: "", confidence: "low", verification_revision_ids: [], controls_verified: false}); riskUpdates.value[risk.id] = {residual_risk_level: risk.residual_risk_level, status: risk.status}; } }
async function load() { busy.value = true; error.value = ""; try { const [review, choices] = await Promise.all([systemRiskService.get(props.assessment.id), systemRiskService.options(props.assessment.id)]); state.value = review; form.value = clone(review.composition); options.value = choices; syncRisks(); } catch (e) { error.value = (e instanceof Error ? e.message : "Could not load the system assessment."); } finally { busy.value = false; } }
async function save() { if (!form.value) return; busy.value = true; error.value = ""; try { const saved = await systemRiskService.save(props.assessment.id, form.value, state.value?.digest ?? null); state.value = saved; form.value = clone(saved.composition); message.value = "Baseline saved. Architecture changes reopen coverage and verification reviews. Review generated scenarios and remaining gaps."; emit('changed'); } catch (e) { error.value = (e instanceof Error ? e.message : "Could not save the system baseline."); } finally { busy.value = false; } }
async function saveRiskReview(id: string) { busy.value = true; error.value = ""; try { await riskItemService.update(id, {...riskUpdates.value[id], system_review: riskReviews.value[id]}); message.value = "Risk verification saved. Save the baseline after reviewing the updated evidence."; emit('changed'); } catch (e) { error.value = (e instanceof Error ? e.message : "Could not save risk verification."); } finally { busy.value = false; } }
async function selectForRelease() { busy.value = true; error.value = ""; try { await systemRiskService.select(props.assessment.id); message.value = "This assessment is selected for the release gate and report."; } catch (e) { error.value = (e instanceof Error ? e.message : "Could not select the assessment."); } finally { busy.value = false; } }
async function download() { try { await systemRiskService.export(props.assessment.id); } catch (e) { error.value = (e instanceof Error ? e.message : "Export failed."); } }
function sortingExample() {
  start(); const f = form.value!; f.intended_purpose = "Sort objects using sensor measurements, conveyor motion and diverter control."; f.boundary = "Sorting station supplied as an integrated product; confirm manufacturer and included protective functions."; f.deployment_conditions = "Confirm station networks, maintenance access, MES integration and environmental assumptions.";
  f.components = [["PLC", "PLC", "plc", "control"], ["SENSOR1", "Presence sensor 1", "sensor", "control"], ["SENSOR2", "Presence sensor 2", "sensor", "control"], ["DRIVE", "Conveyor motor drive", "drive", "control"], ["IPC", "Mini PC", "computer", "supervision"], ["APP", "Sorting software", "software", "supervision"], ["SAFE", "Protective controls", "safety", "safety"], ["MES", "External MES", "external", "enterprise"]].map(([key, name, kind, zone]) => ({key, name, kind, zone, version: "Confirm actual version", configuration: "Confirm actual configuration and evidence", host_key: key === "APP" ? "IPC" : null, supplier_component_id: null, component_release_id: null}));
  f.interfaces = [["orders", "MES", "APP", "data"], ["commands", "APP", "PLC", "control"], ["presence1", "SENSOR1", "PLC", "data"], ["presence2", "SENSOR2", "PLC", "data"], ["motion", "PLC", "DRIVE", "control"], ["protection", "SAFE", "DRIVE", "dependency"]].map(([key, source, target, kind]) => ({key, source, target, kind, protocol: "Confirm actual protocol or wiring", purpose: "Confirm data, privileges, timing and failure behavior", authenticated: "unknown", modes: ["normal", "recovery"]}));
  message.value = "Illustrative architecture loaded. Replace example values and add real maintenance, update and physical-access paths before review.";
}
watch(() => props.risks, syncRisks, {deep: true});
watch(() => props.assessment.id, load);
onMounted(load);
</script>

<style scoped>
summary{cursor:pointer;font-weight:600}.setup-details{margin:16px 0}.setup-details>summary{padding:12px 0}.entry>details>summary{padding:4px 0}

.system-risk { margin: 1rem 0; }
fieldset { border: 1px solid var(--color-border); border-radius: 8px; padding: 1rem; margin: 1rem 0; min-width: 0; }
.entry { padding: 1rem; margin: 1rem 0; border: 1px solid var(--color-border); border-radius: 8px; }
.grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 0.75rem; }
label { display: flex; flex-direction: column; gap: .3rem; margin: .6rem 0; }
input, textarea, select { font: inherit; color: inherit; background: var(--color-surface); border: 1px solid var(--color-border); border-radius: 5px; padding: .5rem; max-width: 100%; }
select[multiple] { min-height: 5rem; }
.check { flex-direction: row; align-items: center; gap: .5rem; }
.actions { display: flex; flex-wrap: wrap; gap: .5rem; margin: 1rem 0; }
.error { color: var(--color-danger-text)); }
pre { overflow: auto; max-height: 22rem; white-space: pre-wrap; overflow-wrap: anywhere; }
small { color: var(--text-muted, #666); }
h3 { margin-top: 1.5rem; }
button { margin: .25rem .25rem .25rem 0; }
</style>

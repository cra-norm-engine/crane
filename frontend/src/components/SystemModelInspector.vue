<template>
  <aside
    class="inspector risk-workspace-panel"
    aria-label="Model properties"
  >
    <header>
      <span class="eyebrow">{{ selection?.type ?? 'system' }} properties</span><h2>{{ node?.name ?? zone?.name ?? boundary?.name ?? conduit?.name ?? edge?.key ?? 'System context' }}</h2><p
        v-if="selection"
        class="identifier"
      >
        {{ selection.key }}
      </p>
    </header>
    <section
      v-if="node"
      class="profile-guidance"
    >
      <button
        v-if="canManage"
        @click="$emit('capture-profile',node)"
      >
        Save as reusable component
      </button>
      <template v-if="node.profile_snapshot">
        <h3>{{ node.profile_snapshot.name }} · r{{ node.profile_snapshot.revision }}</h3><p>{{ node.profile_snapshot.category }}</p><p>Review these assumptions for this system.</p>
        <details>
          <summary>Assumptions ({{ node.profile_snapshot.definition.assumptions.length }})</summary><ul>
            <li
              v-for="(item,index) in node.profile_snapshot.definition.assumptions"
              :key="index"
            >
              {{ item.replaceAll('{component}',node.name) }}
            </li>
          </ul>
        </details>
        <details>
          <summary>Risk scenarios ({{ node.profile_snapshot.definition.scenarios.length }})</summary><article
            v-for="item in node.profile_snapshot.definition.scenarios"
            :key="item.key"
          >
            <strong>{{ item.title.replaceAll('{component}',node.name) }}</strong><p>{{ item.threat_scenario.replaceAll('{component}',node.name) }}</p><p>{{ item.mitigation_guidance.replaceAll('{component}',node.name) }}</p>
          </article><p>Review and disposition each scenario in the assessment coverage panel.</p>
        </details>
        <details>
          <summary>Evidence expectations</summary><ul>
            <li
              v-for="(item,index) in node.profile_snapshot.definition.evidence_expectations"
              :key="index"
            >
              {{ item }}
            </li>
          </ul>
        </details>
        <details>
          <summary>Suggested interfaces</summary><article
            v-for="item in node.profile_snapshot.definition.interfaces"
            :key="item.key"
          >
            <strong>{{ item.name }} · {{ item.direction }}</strong><p>{{ item.purpose }}</p><button
              :disabled="readonly"
              @click="$emit('profile-interface',node,item)"
            >
              Connect using template
            </button>
          </article>
        </details>
      </template>
    </section>
    <fieldset
      :disabled="readonly"
      @focusin="$emit('before-edit')"
      @change="$emit('edit')"
    >
      <template v-if="node">
        <label>Component risk assessment<select
          v-model="node.assessment_source_id"
          aria-label="Instance component assessment"
          @change="setAssessment"
        ><option :value="null">No linked assessment</option><option
          v-for="item in availableAssessments"
          :key="item.id"
          :value="item.id"
        >{{ item.title }} · {{ item.status.replaceAll('_',' ') }}</option></select></label><p class="note">
          Reuses component risks. Assess their effects in this system.
        </p>
        <label>Asset name<input
          v-model="node.name"
          maxlength="255"
        ></label>
        <label>Asset type<select v-model="node.kind"><option
          v-for="item in PALETTE"
          :key="item.kind"
          :value="item.kind"
        >{{ item.label }}</option></select></label>
        <label>Zone<select v-model="node.zone"><option
          v-for="item in model.zones"
          :key="item.key"
          :value="item.key"
        >{{ item.name }}</option><option
          v-if="!model.zones.length"
          value="unassigned"
        >Unassigned</option></select></label>
        <div class="pair">
          <label>Version<input
            v-model="node.version"
            maxlength="255"
          ></label><label>Criticality<select v-model="node.criticality"><option
            v-for="level in ['unknown','low','medium','high','critical']"
            :key="level"
          >{{ level }}</option></select></label>
        </div>
        <label>Security configuration<textarea
          v-model="node.configuration"
          rows="3"
          maxlength="4000"
        /></label>
        <div class="pair">
          <label>Internet exposure<select v-model="node.internet_exposed"><option
            v-for="value in tri"
            :key="value"
          >{{ value }}</option></select></label><label>Safety relevance<select v-model="node.safety_related"><option
            v-for="value in tri"
            :key="value"
          >{{ value }}</option></select></label>
        </div>
        <details class="property-details">
          <summary>Dependencies and evidence</summary>
        <label>Hosted on<select v-model="node.host_key"><option :value="null">Independent asset</option><option
          v-for="item in model.components.filter(c => c.key !== node!.key)"
          :key="item.key"
          :value="item.key"
        >{{ item.name }}</option></select></label>
        <label>Owner or team<input
          v-model="node.owner"
          maxlength="255"
        ></label>
        <label>Shared identity domain<input
          v-model="node.identity_domain"
          placeholder="e.g. station-management"
          maxlength="255"
        ></label>
        <label>Shared update trust domain<input
          v-model="node.update_domain"
          placeholder="e.g. firmware-signing-key-A"
          maxlength="255"
        ></label>
        <label>Data handled<select
          v-model="node.data_classes"
          multiple
        ><option
          v-for="value in ['public','internal','confidential','restricted','personal','control']"
          :key="value"
        >{{ value }}</option></select></label>
        <label>Supplier component<select v-model="node.supplier_component_id"><option :value="null">No supplier reference</option><option
          v-for="item in options.supplier_components"
          :key="item.id"
          :value="item.id"
        >{{ item.label }}</option></select></label>
        <label>Managed component PDE release<select v-model="node.component_release_id"><option :value="null">No managed component release</option><option
          v-for="item in options.releases.filter(r => r.id !== releaseId)"
          :key="item.id"
          :value="item.id"
        >{{ item.label }}</option></select></label>
        <label>Security notes<textarea
          v-model="node.security_notes"
          rows="3"
          maxlength="4000"
        /></label>
        <div class="evidence-summary">
          <strong>{{ model.claims.filter(c => c.component_key === node!.key).length }} applicability claims</strong><p>Component evidence, assumptions and verification are reviewed in the linked assessment.</p>
        </div>
        </details>
      </template>
      <template v-else-if="edge">
        <div class="pair">
          <label>Source<select v-model="edge.source"><option
            v-for="item in model.components"
            :key="item.key"
            :value="item.key"
          >{{ item.name }}</option></select></label><label>Target<select v-model="edge.target"><option
            v-for="item in model.components"
            :key="item.key"
            :value="item.key"
          >{{ item.name }}</option></select></label>
        </div>
        <label>Connection type<select v-model="edge.kind"><option
          v-for="value in ['data','control','management','update','dependency']"
          :key="value"
        >{{ value }}</option></select></label>
        <label>Protocol or physical dependency<input
          v-model="edge.protocol"
          maxlength="255"
        ></label>
        <label>Traffic, privileges and failure behavior<textarea
          v-model="edge.purpose"
          rows="3"
          maxlength="2000"
        /></label>
        <label class="checkbox"><input
          v-model="edge.bidirectional"
          type="checkbox"
        > Bidirectional communication</label>
        <label>Lifecycle modes<select
          v-model="edge.modes"
          multiple
        ><option
          v-for="value in model.modes"
          :key="value"
        >{{ value }}</option></select></label>
        <label>Conduit<select v-model="edge.conduit_key"><option :value="null">Not assigned</option><option
          v-for="item in matchingConduits"
          :key="item.key"
          :value="item.key"
        >{{ item.name }}</option></select></label>
        <div class="pair">
          <label>Authentication<select v-model="edge.authenticated"><option
            v-for="value in tri"
            :key="value"
          >{{ value }}</option></select></label><label>Authorization<select v-model="edge.authorized"><option
            v-for="value in tri"
            :key="value"
          >{{ value }}</option></select></label>
        </div>
        <div class="pair">
          <label>Integrity / freshness<select v-model="edge.integrity_protected"><option
            v-for="value in tri"
            :key="value"
          >{{ value }}</option></select></label><label>Encryption<select v-model="edge.encrypted"><option
            v-for="value in tri"
            :key="value"
          >{{ value }}</option></select></label>
        </div>
        <label>Data classification<select v-model="edge.data_classification"><option
          v-for="value in ['unknown','public','internal','confidential','restricted']"
          :key="value"
        >{{ value }}</option></select></label>
        <label>Protection design and assumptions<textarea
          v-model="edge.security_notes"
          rows="3"
          maxlength="4000"
        /></label>
        <p class="note">
          These describe the design. Verification evidence is assessed separately.
        </p>
      </template>
      <template v-else-if="zone || boundary">
        <label>Name<input
          v-model="region!.name"
          maxlength="255"
        ></label>
        <label>Description<textarea
          v-model="region!.description"
          rows="3"
          maxlength="4000"
        /></label>
        <label>Color<input
          v-model="region!.color"
          type="color"
        ></label>
        <template v-if="zone">
          <label>Trust level<select v-model="zone.trust_level"><option
            v-for="value in ['unknown','untrusted','restricted','trusted']"
            :key="value"
          >{{ value }}</option></select></label>
          <label>Target security level<select v-model="zone.target_security_level"><option
            v-for="value in ['unknown','SL0','SL1','SL2','SL3','SL4']"
            :key="value"
          >{{ value }}</option></select></label>
          <p class="note">
            A target is a requirement for engineering review, not a certificate or achieved security level.
          </p>
          <h3>Zone members</h3><button
            v-for="item in model.components.filter(c => c.zone === zone!.key)"
            :key="item.key"
            type="button"
            class="member"
            @click="$emit('select', 'component', item.key)"
          >
            {{ item.name }} <span>{{ item.kind }}</span>
          </button>
        </template>
        <template v-if="boundary">
          <label>Zones inside boundary<select
            v-model="boundary.zone_keys"
            multiple
          ><option
            v-for="item in model.zones"
            :key="item.key"
            :value="item.key"
          >{{ item.name }}</option></select></label>
          <label>Additional assets inside boundary<select
            v-model="boundary.component_keys"
            multiple
          ><option
            v-for="item in model.components"
            :key="item.key"
            :value="item.key"
          >{{ item.name }}</option></select></label>
          <p class="note">
            Membership determines boundary crossings. Moving the outline only changes the diagram.
          </p>
        </template>
        <div class="pair">
          <label>Width<input
            v-model.number="region!.width"
            type="number"
            min="240"
            max="20000"
          ></label><label>Height<input
            v-model.number="region!.height"
            type="number"
            min="160"
            max="20000"
          ></label>
        </div>
      </template>
      <template v-else-if="conduit">
        <label>Conduit name<input
          v-model="conduit.name"
          maxlength="255"
        ></label>
        <div class="pair">
          <label>Source zone<select v-model="conduit.source_zone"><option
            v-for="item in model.zones"
            :key="item.key"
            :value="item.key"
          >{{ item.name }}</option></select></label><label>Target zone<select v-model="conduit.target_zone"><option
            v-for="item in model.zones"
            :key="item.key"
            :value="item.key"
          >{{ item.name }}</option></select></label>
        </div>
        <label>Purpose and requirements<textarea
          v-model="conduit.description"
          rows="3"
          maxlength="4000"
        /></label>
        <label>Permitted traffic and services<textarea
          v-model="conduit.permitted_traffic"
          rows="3"
          maxlength="4000"
        /></label>
        <label>Enforcing components<select
          v-model="conduit.enforcement_keys"
          multiple
        ><option
          v-for="item in model.components"
          :key="item.key"
          :value="item.key"
        >{{ item.name }}</option></select></label>
        <label>Verification evidence<select
          v-model="conduit.verification_revision_ids"
          multiple
        ><option
          v-for="item in options.documents.filter(d => d.product_id === productId)"
          :key="item.id"
          :value="item.id"
        >{{ item.label }}</option></select></label>
        <h3>Conduit interfaces</h3><button
          v-for="item in model.interfaces.filter(e => e.conduit_key === conduit!.key)"
          :key="item.key"
          class="member"
          type="button"
          @click="$emit('select', 'interface', item.key)"
        >
          {{ item.key }} <span>{{ item.protocol }}</span>
        </button>
      </template>
      <template v-else>
        <label>Intended purpose<textarea
          :value="model.intended_purpose"
          placeholder="What does this product do, and what must it protect?"
          rows="3"
          maxlength="4000"
          @input="$emit('update-context','intended_purpose',($event.target as HTMLTextAreaElement).value)"
        /></label>
        <label>Product boundary and manufacturer<textarea
          :value="model.boundary"
          placeholder="What is included, what is external, and who integrates it?"
          rows="3"
          maxlength="4000"
          @input="$emit('update-context','boundary',($event.target as HTMLTextAreaElement).value)"
        /></label>
        <label>Deployment conditions<textarea
          :value="model.deployment_conditions"
          placeholder="Where is it used? Include access, dependencies and expected service life."
          rows="3"
          maxlength="4000"
          @input="$emit('update-context','deployment_conditions',($event.target as HTMLTextAreaElement).value)"
        /></label>
        <label>Lifecycle modes<input
          :value="model.modes.join(', ')"
          @change="setModes"
        ></label>
        <p class="note">
          Record unknowns explicitly. Reuse component evidence, then reassess risks in this system.
        </p>
      </template>
    </fieldset>
    <div
      v-if="selection"
      class="inspector-actions"
    >
      <button
        class="button secondary"
        @click="$emit('select', '', '')"
      >
        System context
      </button><button
        v-if="!readonly"
        class="button danger"
        @click="$emit('delete')"
      >
        Delete {{ selection.type }}
      </button>
    </div>
  </aside>
</template>
<script setup lang="ts">
import { computed } from 'vue';
import type { RiskAssessmentRead } from '@/types/risk-assessment';
import type { ProfileInterface } from '@/types/component-profile';
import type { ComponentInstance } from '@/types/system-risk';
import type { SystemOptions, VisualComposition } from '@/types/system-risk';
import { PALETTE } from '@/utils/system-modeler';
const props = defineProps<{
    model: VisualComposition;
    selection: {
        type: string;
        key: string;
    } | null;
    options: SystemOptions;
    productId: string;
    releaseId: string | null;
    readonly: boolean;
    canManage?: boolean;
    assessmentChoices?: RiskAssessmentRead[];
    assessmentId?:string;
}>();
const emit = defineEmits<{
    'update-context':[field:'intended_purpose'|'boundary'|'deployment_conditions'|'modes',value:string|string[]];
    'capture-profile':[node:ComponentInstance];
    'profile-interface':[node:ComponentInstance,template:ProfileInterface];
    'before-edit': [
    ];
    edit: [
    ];
    select: [
        type: string,
        key: string
    ];
    delete: [
    ];
}>();
const tri = ['unknown', 'yes', 'no'];
const availableAssessments=computed(()=>(props.assessmentChoices??[]).filter(a=>a.id!==props.assessmentId&&a.product_release_id!==props.releaseId&&(!node.value?.component_release_id||a.product_release_id===node.value.component_release_id)));
function setAssessment(){const source=availableAssessments.value.find(a=>a.id===node.value?.assessment_source_id);if(node.value&&source)node.value.component_release_id=source.product_release_id??null;}

const node = computed(() => props.selection?.type === 'component' ? props.model.components.find(item => item.key === props.selection!.key) : undefined);
const edge = computed(() => props.selection?.type === 'interface' ? props.model.interfaces.find(item => item.key === props.selection!.key) : undefined);
const zone = computed(() => props.selection?.type === 'zone' ? props.model.zones.find(item => item.key === props.selection!.key) : undefined);
const boundary = computed(() => props.selection?.type === 'boundary' ? props.model.trust_boundaries.find(item => item.key === props.selection!.key) : undefined);
const conduit = computed(() => props.selection?.type === 'conduit' ? props.model.conduits.find(item => item.key === props.selection!.key) : undefined);
const region = computed(() => zone.value ?? boundary.value);
const matchingConduits = computed(() => { if (!edge.value)
    return []; const a = props.model.components.find(c => c.key === edge.value!.source)?.zone, b = props.model.components.find(c => c.key === edge.value!.target)?.zone; return props.model.conduits.filter(c => (c.source_zone === a && c.target_zone === b) || (c.source_zone === b && c.target_zone === a)); });
function setModes(event: Event) {
  const modes=[...new Set((event.target as HTMLInputElement).value.split(',').map(mode=>mode.trim()).filter(Boolean))];
  emit('update-context','modes',modes);
  emit('edit');
}
</script>
<style scoped>
.property-details{margin-top:16px;border-top:1px solid var(--color-border);padding-top:12px}.property-details>summary{cursor:pointer;font-weight:600;margin-bottom:12px}

.profile-guidance{padding:14px;border-bottom:1px solid var(--color-border,#dce3ed);font-size:var(--ra-font-control);line-height:1.6}.profile-guidance h3{font-size:var(--ra-font-body)}.profile-guidance details{margin:10px 0}.profile-guidance article{padding:8px 0}.profile-guidance button{font:inherit;padding:7px;border-radius:5px;border:1px solid var(--color-status-border);background:var(--color-status-bg);color:inherit;cursor:pointer}.profile-guidance li{margin:6px 0}

.inspector { min-width: 0; background: var(--color-surface, #fff); border: 1px solid var(--color-border, #dce3ed); border-radius: var(--radius-md, 12px); overflow: auto; max-height: 82vh; }
header { padding: 18px; border-bottom: 1px solid var(--color-border, #dce3ed); }h2 { font-size: 17px; margin: 5px 0; overflow-wrap: anywhere; }.eyebrow { font-size: var(--ra-font-caption); text-transform: uppercase; letter-spacing: .12em; color: var(--color-text-muted, var(--color-text-muted)); }.identifier { font-family: monospace; font-size: var(--ra-font-control); margin: 4px 0; color: var(--color-text-muted, var(--color-text-muted)); }
fieldset { border: 0; padding: 14px 18px; min-width: 0; margin: 0; }label { display: flex; flex-direction: column; font-size: var(--ra-font-control); font-weight: 600; gap: 5px; margin: 0 0 13px; }.pair { display: grid; grid-template-columns: 1fr 1fr; gap: 9px; }
input,textarea,select { width: 100%; min-width: 0; box-sizing: border-box; border: 1px solid var(--color-border, #ced7e3); border-radius: 6px; padding: 8px; background: var(--color-surface-soft, #f8fafc); color: var(--color-text, #1e293b); font: inherit; font-size: var(--ra-font-body); }select[multiple] { min-height: 85px; }input[type=color] { height: 34px; padding: 3px; }input[type=checkbox] { width: auto; }.checkbox { flex-direction: row; align-items: center; }.note,.evidence-summary p { font-size: var(--ra-font-control); color: var(--color-text-muted, var(--color-text-muted)); line-height: 1.6; }h3 { font-size: var(--ra-font-body); margin-top: 20px; }.member { display: flex; width: 100%; justify-content: space-between; border: 0; background: var(--color-surface-soft, #f1f5f9); border-radius: 5px; margin: 5px 0; padding: 9px; color: inherit; text-align: left; font-size: var(--ra-font-control); cursor: pointer; }.member span { color: var(--color-text-muted, var(--color-text-muted)); }.inspector-actions { display: flex; gap: 7px; padding: 12px; border-top: 1px solid var(--color-border, #dce3ed); font-size: var(--ra-font-control); }.evidence-summary { background: var(--color-surface-soft, #f1f5f9); padding: 12px; border-radius: 6px; font-size: var(--ra-font-body); }
</style>

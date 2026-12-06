<template>
  <AppModal
    :model-value="true"
    :title="locked?'Reusable component':previous?'New component revision':'Create reusable component'"
    size="lg"
    @update:model-value="!$event&&$emit('close')"
  >
    <section class="dialog risk-workspace-dialog">
      <p
        v-if="profile"
        class="muted"
      >
        {{ profile.source==='workspace'?'Reusable component':'Template' }} · Revision {{ profile.revision }} · {{ profile.status }}
      </p><p>Describe your component and link its risk assessment. Reuse it across systems; each integration keeps its own risk decision.</p>
      <form @submit.prevent="save">
        <fieldset :disabled="locked||busy">
          <div class="pair">
            <label>Component name<input
              v-model="form.name"
              required
              maxlength="255"
            ></label><label>Category<input
              v-model="form.category"
              required
              maxlength="80"
              list="profile-categories"
            ><datalist id="profile-categories"><option
              v-for="category in categories"
              :key="category"
            >{{ category }}</option></datalist></label>
          </div>
          <label>Description<textarea
            v-model="form.description"
            maxlength="4000"
          /></label>
          <h3>Component model</h3><div class="pair">
            <label>Component type<select v-model="form.definition.properties.kind"><option
              v-for="item in PALETTE"
              :key="item.kind"
              :value="item.kind"
            >{{ item.label }}</option></select></label>
          </div>
          <details class="advanced">
            <summary>Advanced component properties</summary><label>Default instance name<input
              v-model="form.definition.properties.name"
              required
              maxlength="255"
            ></label>
            <div class="pair">
              <label>Version<input
                v-model="form.definition.properties.version"
                required
                maxlength="255"
              ></label><label>Responsible role<input
                v-model="form.definition.properties.owner"
                maxlength="255"
              ></label>
            </div><label>Configuration<textarea
              v-model="form.definition.properties.configuration"
              required
              maxlength="4000"
            /></label>
            <div class="pair">
              <label>Criticality<select v-model="form.definition.properties.criticality"><option
                v-for="v in ['unknown','low','medium','high','critical']"
                :key="v"
              >{{ v }}</option></select></label><label>Internet exposure<select v-model="form.definition.properties.internet_exposed"><option
                v-for="v in tri"
                :key="v"
              >{{ v }}</option></select></label><label>Safety relevance<select v-model="form.definition.properties.safety_related"><option
                v-for="v in tri"
                :key="v"
              >{{ v }}</option></select></label>
            </div>
            <div class="pair">
              <label>Identity domain<input
                v-model="form.definition.properties.identity_domain"
                maxlength="255"
              ></label><label>Update domain<input
                v-model="form.definition.properties.update_domain"
                maxlength="255"
              ></label>
            </div><label>Security notes<textarea
              v-model="form.definition.properties.security_notes"
              maxlength="4000"
            /></label>
          </details>
          <section class="assessment-link">
            <h3>Component risk assessment</h3><p>Use an existing assessment to suggest risks for every placed instance and its connections.</p><label>Choose an assessment<select
              v-model="sourceSelection"
              aria-label="Source component assessment"
            ><option value="">Choose an assessment…</option><option
              v-for="item in assessments"
              :key="item.id"
              :value="item.id"
            >{{ item.title }} · {{ item.status.replaceAll('_',' ') }} · v{{ item.system_version }}</option></select></label><div class="source-actions">
              <button
                type="button"
                :disabled="!sourceSelection||sourceBusy"
                @click="useAssessment"
              >
                {{ sourceBusy?'Loading…':'Use assessment' }}
              </button><button
                v-if="form.source_assessment_id"
                type="button"
                @click="form.source_assessment_id=null;sourceSelection='';sourceNotice=''"
              >
                Unlink assessment
              </button>
            </div><p v-if="form.source_assessment_id">
              <RouterLink :to="{name:'risk-assessment-detail',params:{assessmentId:form.source_assessment_id}}">
                Open linked assessment ↗
              </RouterLink>
            </p><p
              v-if="sourceNotice"
              role="status"
            >
              {{ sourceNotice }}
            </p>
          </section>
          <details class="advanced">
            <summary>Assumptions and evidence guidance</summary>
            <label>Tags, comma separated<input v-model="tags"></label><label>Assumptions, one per line<textarea
              v-model="assumptions"
              rows="4"
            /></label><label>Evidence expectations, one per line<textarea
              v-model="evidence"
              rows="4"
            /></label>
          </details>
          <details class="advanced">
            <summary>Interfaces · {{ form.definition.interfaces.length }}</summary><h3>Suggested interfaces</h3><p>These are templates. Connections are created explicitly after placing the component.</p>
            <article
              v-for="(item,index) in form.definition.interfaces"
              :key="index"
            >
              <div class="pair">
                <label>Key<input
                  v-model="item.key"
                  required
                  pattern="[a-zA-Z0-9_-]+"
                  maxlength="80"
                ></label><label>Name<input
                  v-model="item.name"
                  required
                  maxlength="255"
                ></label>
              </div><div class="pair">
                <label>Kind<select v-model="item.kind"><option
                  v-for="v in ['data','control','management','update','dependency']"
                  :key="v"
                >{{ v }}</option></select></label><label>Direction<select v-model="item.direction"><option
                  v-for="v in ['in','out','bidirectional']"
                  :key="v"
                >{{ v }}</option></select></label>
              </div><label>Protocol<input
                v-model="item.protocol"
                required
                maxlength="255"
              ></label><label>Purpose<textarea
                v-model="item.purpose"
                required
                maxlength="2000"
              /></label><label>Protection requirements<textarea
                v-model="item.protection_requirements"
                maxlength="4000"
              /></label><button
                type="button"
                @click="form.definition.interfaces.splice(index,1)"
              >
                Remove interface
              </button>
            </article><button
              type="button"
              @click="addInterface"
            >
              ＋ Interface template
            </button>
          </details>
          <details class="advanced">
            <summary>Risk guidance · {{ form.definition.scenarios.length }} scenarios</summary><h3>Assessment scenarios</h3><p>Use {component} for the placed asset name. Scenarios enter assessment coverage without assigned ratings.</p><article
              v-for="(item,index) in form.definition.scenarios"
              :key="index"
            >
              <label>Key<input
                v-model="item.key"
                required
                pattern="[a-zA-Z0-9_-]+"
                maxlength="80"
              ></label><label>Scenario title<input
                v-model="item.title"
                required
                maxlength="255"
              ></label><label>Threat scenario<textarea
                v-model="item.threat_scenario"
                required
                maxlength="4000"
              /></label><label>Treatment and verification guidance<textarea
                v-model="item.mitigation_guidance"
                required
                maxlength="4000"
              /></label><button
                type="button"
                @click="form.definition.scenarios.splice(index,1)"
              >
                Remove scenario
              </button>
            </article><button
              type="button"
              @click="addScenario"
            >
              ＋ Scenario
            </button>
          </details>
          <details>
            <summary>Advanced release traceability</summary><label>Reference release UUID<input
              v-model="reference"
              placeholder="Optional component PDE release"
            ></label><p>Links component evidence for review; approvals and verified controls remain specific to each system.</p>
          </details>
        </fieldset><p
          v-if="error"
          role="alert"
        >
          {{ error }}
        </p><footer>
          <button
            type="button"
            @click="$emit('close')"
          >
            Close
          </button><button
            type="button"
            @click="download"
          >
            Export JSON
          </button><template v-if="canManage">
            <button
              v-if="locked"
              type="button"
              @click="customize"
            >
              Customize as new profile
            </button><button
              v-if="profile?.source==='workspace'&&locked"
              type="button"
              :disabled="busy"
              @click="archive"
            >
              {{ profile.status==='archived'?'Restore':'Archive' }}
            </button><button
              v-if="profile?.source==='workspace'&&locked&&profile.status==='active'"
              type="button"
              @click="revise"
            >
              Create new revision
            </button><button
              v-if="!locked"
              class="primary"
              :disabled="busy"
            >
              {{ busy?'Saving…':previous?'Save new revision':'Save component' }}
            </button>
          </template>
        </footer>
      </form>
    </section>
  </AppModal>
</template>
<script setup lang="ts">
import AppModal from '@/components/AppModal.vue';
import { computed, onMounted, ref, watch } from 'vue';
import { riskAssessmentService } from '@/services/risk-assessment-service';
import type { RiskAssessmentRead } from '@/types/risk-assessment';
import type { ComponentProfile, ComponentProfileWrite } from '@/types/component-profile';
import { componentProfileService } from '@/services/component-profile-service';
import { cloneModel, PALETTE } from '@/utils/system-modeler';
const props=defineProps<{initial:ComponentProfileWrite;profile?:ComponentProfile|null;canManage:boolean;categories:string[]}>();
const emit=defineEmits<{close:[];saved:[profile:ComponentProfile];changed:[]}>();
const form=ref(cloneModel(props.initial)),locked=ref(!!props.profile||!props.canManage),previous=ref<string|null>(null),busy=ref(false),error=ref('');
const tri=['unknown','yes','no'];
watch(()=>form.value.name,(name,previousName)=>{if(form.value.definition.properties.name===previousName)form.value.definition.properties.name=name;});
const assessments=ref<RiskAssessmentRead[]>([]),sourceSelection=ref(props.initial.source_assessment_id??''),sourceBusy=ref(false),sourceNotice=ref('');
onMounted(async()=>{try{assessments.value=await riskAssessmentService.list();}catch{/* Existing component data remains available if assessment choices cannot load. */}});
async function useAssessment(){if(!sourceSelection.value)return;sourceBusy.value=true;error.value='';try{const selected=await componentProfileService.fromAssessment(sourceSelection.value);form.value.source_assessment_id=selected.source_assessment_id;form.value.definition.reference_component_release_id=selected.definition.reference_component_release_id;form.value.definition.scenarios=cloneModel(selected.definition.scenarios);form.value.definition.assumptions=[...new Set([...form.value.definition.assumptions,...selected.definition.assumptions])].slice(0,30);sourceNotice.value=`${selected.source.risk_count} source risks will be considered during analysis. ${selected.source.preview_count} guidance scenarios shown. Source status: ${selected.source.status}. System ratings and verification remain separate.`;}catch{error.value='Could not load this component assessment.';}finally{sourceBusy.value=false;}}

const tags=computed({get:()=>form.value.definition.tags.join(', '),set:(v:string)=>{form.value.definition.tags=v.split(',').map(s=>s.trim()).filter(Boolean);}});
const lines=(text:string)=>text.split('\n').map(s=>s.trim()).filter(Boolean);
const assumptions=computed({get:()=>form.value.definition.assumptions.join('\n'),set:(v:string)=>{form.value.definition.assumptions=lines(v);}}),evidence=computed({get:()=>form.value.definition.evidence_expectations.join('\n'),set:(v:string)=>{form.value.definition.evidence_expectations=lines(v);}});
const reference=computed({get:()=>form.value.definition.reference_component_release_id??'',set:(v:string)=>{form.value.definition.reference_component_release_id=v.trim()||null;}});
function customize(){previous.value=null;locked.value=false;form.value.name+=' copy';}
function revise(){previous.value=props.profile!.id;locked.value=false;}
function addInterface(){form.value.definition.interfaces.push({key:`interface_${Date.now()}`,name:'New interface',kind:'data',direction:'bidirectional',protocol:'Unknown',purpose:'Describe data, privileges, timing and failure behavior',protection_requirements:''});}
function addScenario(){form.value.definition.scenarios.push({key:`scenario_${Date.now()}`,title:'',threat_scenario:'',mitigation_guidance:''});}
function explain(e:unknown){const detail=(e as {response?:{data?:{detail?:unknown}}}).response?.data?.detail;return typeof detail==='string'?detail:detail?JSON.stringify(detail):'Could not save profile. Check the fields and retry.';}
async function save(){busy.value=true;error.value='';try{const result=previous.value?await componentProfileService.revise(previous.value,form.value):await componentProfileService.create(form.value);emit('saved',result);}catch(e){error.value=explain(e);}finally{busy.value=false;}}
async function archive(){if(!props.profile)return;busy.value=true;try{await componentProfileService.archive(props.profile.id,props.profile.status==='archived');emit('changed');emit('close');}catch(e){error.value=explain(e);}finally{busy.value=false;}}
function download(){const url=URL.createObjectURL(new Blob([JSON.stringify({format:'crane-component-profile-1',profile:form.value},null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='component-profile.json';a.click();URL.revokeObjectURL(url);}
</script>
<style scoped>
.advanced{margin:18px 0;padding:14px;border:1px solid var(--color-border,#dce3ed);border-radius:8px}.advanced summary{font-size:var(--ra-font-body);font-weight:600;cursor:pointer}.assessment-link{padding:16px;background:var(--color-status-bg);border:1px solid var(--color-status-border);border-radius:8px;margin:20px 0}.assessment-link h3{margin-top:0}.source-actions{display:flex;gap:8px}.assessment-link a{color:var(--color-status-text)}h2{font-size:var(--ra-font-section);margin:0 0 8px}h3{margin-top:24px}p{font-size:var(--ra-font-body);line-height:1.7;color:var(--color-text-muted)}fieldset{border:0;padding:0;margin:0}label{display:flex;flex-direction:column;gap:6px;font-size:var(--ra-font-label);margin:10px 0}input,textarea,select{font:inherit;padding:9px;border:1px solid var(--color-border,#dce3ed);border-radius:6px;background:var(--color-surface-soft,#f8fafc);color:inherit;box-sizing:border-box;width:100%}.pair{display:flex;gap:14px;flex-wrap:wrap}.pair label{flex:1;min-width:160px}article{padding:12px;border:1px solid var(--color-border,#dce3ed);border-radius:8px;margin-bottom:12px}button{padding:8px 10px;border:1px solid var(--color-border,#dce3ed);border-radius:6px;background:var(--color-surface,white);color:inherit;cursor:pointer;font:inherit;font-size:var(--ra-font-body)}footer{display:flex;gap:8px;justify-content:flex-end;flex-wrap:wrap;margin-top:24px}.primary{background:var(--color-primary);color:var(--color-button-text)}button:disabled{opacity:.4}[role=alert]{color:var(--color-danger-text)}

.dialog{width:100%;max-height:none;overflow:visible;background:transparent;box-shadow:none;border-radius:0}.dialog form{padding:0}.dialog>p{margin-top:0}
</style>

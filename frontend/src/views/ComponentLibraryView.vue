<template>
  <main class="components-page risk-workspace">
    <header>
      <div><span class="eyebrow">SHARED ACROSS CRANE</span><h1>Reusable components</h1><p>Model a component once, link its assessment, and reuse it in your systems.</p></div><button
        v-if="canManage"
        class="primary"
        @click="create"
      >
        ＋ Create component
      </button>
    </header>
    <p
      v-if="error"
      class="error"
      role="alert"
    >
      {{ error }}
    </p><p
      v-if="message"
      role="status"
    >
      {{ message }}
    </p>
    <div class="toolbar">
      <input
        v-model="query"
        aria-label="Search reusable components"
        placeholder="Search components, categories or tags…"
      ><label><input
        v-model="archived"
        type="checkbox"
        @change="load"
      > Show archived</label><button @click="load">
        Refresh
      </button>
    </div>
    <p v-if="busy">
      Loading your components…
    </p>
    <div
      v-else-if="filtered.length"
      class="cards"
    >
      <article
        v-for="profile in filtered"
        :key="profile.id"
      >
        <span class="kind">{{ profile.definition.properties.kind }}</span><h2>{{ profile.name }}</h2><p>{{ profile.description }}</p><div class="meta">
          Revision {{ profile.revision }} · {{ profile.status }} · {{ profile.definition.interfaces.length }} interfaces
        </div><RouterLink
          v-if="profile.assessment"
          :to="{name:'risk-assessment-detail',params:{assessmentId:profile.assessment.id}}"
          class="source"
        >
          ◈ {{ profile.assessment.title }} · {{ profile.assessment.status.replaceAll('_',' ') }}
        </RouterLink><p
          v-else
          class="meta"
        >
          No assessment linked yet
        </p><footer>
          <button @click="edit(profile)">
            View / edit
          </button><button @click="showUsage(profile)">
            Used in systems
          </button>
        </footer>
      </article>
    </div>
    <section
      v-else-if="!busy"
      class="empty"
    >
      <h2>{{ query?'No matching components':'Start with a component you know' }}</h2><p>Create a model for your PLC, sensor, software or another component. Link its existing risk assessment, then place it in any graphical system assessment.</p><button
        v-if="canManage"
        class="primary"
        @click="create"
      >
        Create your first component
      </button>
    </section>
    <section
      v-if="usageTitle"
      class="usage"
    >
      <header>
        <h2>{{ usageTitle }} · used in systems</h2><button @click="usageTitle=''">
          Close
        </button>
      </header><p v-if="usageBusy">
        Finding instances…
      </p><p v-else-if="!usage.length">
        This component has not been placed in a system yet. Open a graphical system assessment and select it from the Components panel.
      </p><RouterLink
        v-for="item in usage"
        :key="item.assessment_id"
        :to="{name:'system-modeler',params:{assessmentId:item.assessment_id}}"
      >
        {{ item.title }} <small>{{ item.status.replaceAll('_',' ') }} · {{ item.instance_keys.join(', ') }}</small><span>Open system →</span>
      </RouterLink>
    </section>
    <ComponentProfileEditor
      v-if="draft"
      :initial="draft"
      :profile="selected"
      :can-manage="canManage"
      :categories="categories"
      @close="draft=null"
      @saved="saved"
      @changed="load"
    />
  </main>
</template>
<script setup lang="ts">
import { computed,onMounted,ref } from 'vue';
import { useRoute } from 'vue-router';
import ComponentProfileEditor from '@/components/ComponentProfileEditor.vue';
import { componentProfileService } from '@/services/component-profile-service';
import { useAuthStore } from '@/stores/auth';
import { emptyProfile } from '@/utils/component-profiles';
import { cloneModel } from '@/utils/system-modeler';
import type { ComponentProfile,ComponentProfileWrite,ComponentUsage } from '@/types/component-profile';
const route=useRoute(),auth=useAuthStore(),canManage=computed(()=>auth.hasPermission('risk_assessment_write'));
const profiles=ref<ComponentProfile[]>([]),query=ref(''),archived=ref(false),busy=ref(false),error=ref(''),message=ref('');
const selected=ref<ComponentProfile|null>(null),draft=ref<ComponentProfileWrite|null>(null),usage=ref<ComponentUsage[]>([]),usageTitle=ref(''),usageBusy=ref(false);
const categories=computed(()=>[...new Set(profiles.value.map(p=>p.category))].sort());
const filtered=computed(()=>profiles.value.filter(p=>`${p.name} ${p.category} ${p.definition.tags.join(' ')}`.toLowerCase().includes(query.value.toLowerCase())));
async function load(){busy.value=true;error.value='';try{profiles.value=(await componentProfileService.list(archived.value,'workspace')).profiles;}catch{error.value='Could not load your components.';}finally{busy.value=false;}}
function create(){selected.value=null;draft.value=emptyProfile();draft.value.name='New component';draft.value.definition.properties.name='New component';draft.value.category='My components';}
function edit(profile:ComponentProfile){selected.value=profile;draft.value={name:profile.name,category:profile.category,description:profile.description,definition:cloneModel(profile.definition),source_assessment_id:profile.source_assessment_id};}
async function saved(profile:ComponentProfile){draft.value=null;message.value=`${profile.name} saved as revision ${profile.revision}. Existing instances keep their selected revision.`;await load();}
let usageRequest=0;
async function showUsage(profile:ComponentProfile){const request=++usageRequest;usageTitle.value=profile.name;usage.value=[];usageBusy.value=true;try{const result=await componentProfileService.usage(profile.id);if(request===usageRequest)usage.value=result;}catch{error.value='Could not load component usage.';}finally{if(request===usageRequest)usageBusy.value=false;}}
onMounted(async()=>{await load();if(route.query.assessment&&canManage.value){try{const {source,...payload}=await componentProfileService.fromAssessment(String(route.query.assessment));selected.value=null;draft.value=payload;message.value=`${source.risk_count} source risks available. Check the component model, then save.`;}catch{error.value='Could not create a component from this assessment.';}}});
</script>
<style scoped>
.components-page{max-width:1280px;margin:auto;padding:16px 0 40px;color:var(--color-text,#1e293b)}header{display:flex;justify-content:space-between;align-items:center;gap:20px}h1{font-size:var(--text-3xl,1.875rem);letter-spacing:-.03em;margin:8px 0}header p{font-size:var(--ra-font-body);color:var(--color-text-muted)}.eyebrow{font-size:var(--ra-font-caption);letter-spacing:.1em;color:var(--color-text-muted)}button{font:inherit;font-size:var(--ra-font-body);padding:10px 13px;border:1px solid var(--color-border,#dce3ed);border-radius:8px;background:var(--color-surface,white);color:inherit;cursor:pointer}.primary{background:var(--color-primary);color:var(--color-button-text);border-color:var(--color-primary)}.toolbar{display:flex;gap:16px;align-items:center;margin:26px 0}.toolbar>input{flex:1;padding:12px;border:1px solid var(--color-border,#dce3ed);border-radius:9px;font:inherit;background:var(--color-surface,white);color:inherit}.toolbar label{font-size:var(--ra-font-label)}.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:18px}.cards article,.usage,.empty{background:var(--color-surface,white);border:1px solid var(--color-border,#dce3ed);border-radius:var(--radius-md, 12px);padding:22px}.kind{font-size:var(--ra-font-caption);color:var(--color-status-text);background:var(--color-status-bg);border-radius:5px;padding:5px 8px}article h2{font-size:var(--ra-font-subtitle);margin:15px 0 8px}article>p{font-size:var(--ra-font-body);line-height:1.7;color:var(--color-text-muted)}.meta{font-size:var(--ra-font-control);color:var(--color-text-muted);margin:14px 0}.source{font-size:var(--ra-font-body);color:var(--color-status-text);text-decoration:none}footer{display:flex;gap:8px;margin-top:22px}.empty{text-align:center;padding:55px 25px}.empty p{max-width:590px;margin:15px auto 25px;line-height:1.8}.usage{margin-top:24px}.usage h2{font-size:var(--ra-font-subtitle)}.usage>a{display:flex;flex-wrap:wrap;gap:16px;align-items:center;text-decoration:none;color:inherit;padding:15px 0;border-bottom:1px solid var(--color-border,#dce3ed)}.usage small{color:var(--color-text-muted)}.usage a span{margin-left:auto;color:var(--color-status-text);font-size:var(--ra-font-body)}.error{color:var(--color-danger-text)}@media(max-width:650px){header,.toolbar{align-items:flex-start;flex-direction:column}.toolbar>input{width:100%;box-sizing:border-box}}
</style>

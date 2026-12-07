<template>
  <section
    class="library risk-workspace-panel"
    aria-label="Component library"
  >
    <header>
      <h2>Components</h2><p>Click or drag to add.</p>
      <button
        v-if="canManage"
        class="create"
        @click="$emit('new')"
      >
        ＋ Create component
      </button>
      <input
        v-model="query"
        aria-label="Search component library"
        placeholder="Find a component…"
      >
      <nav aria-label="Component sources">
        <button
          :class="{active:tab==='mine'}"
          @click="tab='mine'"
        >
          Reusable <small>{{ profiles.length }}</small>
        </button><button
          :class="{active:tab==='shapes'}"
          @click="tab='shapes'"
        >
          Basic
        </button>
      </nav>
    </header>
    <p
      v-if="error"
      class="feedback"
      role="alert"
    >
      {{ error }} <button @click="reload">
        Retry
      </button>
    </p>
    <p
      v-if="loading"
      class="feedback"
    >
      Loading components…
    </p>
    <div
      v-else
      class="items"
    >
      <template v-if="tab==='shapes'">
        <p>Choose a component type.</p><button
          v-for="item in basic"
          :key="item.kind"
          :disabled="readonly"
          :draggable="!readonly"
          @dragstart="drag($event,item.kind)"
          @click="$emit('add',item.kind)"
        >
          <svg viewBox="0 0 24 24" aria-hidden="true"><path :d="NODE_ICONS[item.kind]" /></svg>
          <span>{{ item.label }}</span><span aria-hidden="true">＋</span>
        </button>
      </template>
      <template v-else>
        <article
          v-for="profile in filtered"
          :key="profile.id"
        >
          <button
            class="place"
            :title="profile.description"
            :disabled="readonly||profile.status==='archived'"
            :draggable="!readonly&&profile.status==='active'"
            @dragstart="drag($event,`profile:${profile.id}`)"
            @click="$emit('add',`profile:${profile.id}`)"
          >
            <strong>{{ profile.name }}</strong><small>Revision {{ profile.revision }} · {{ profile.definition.interfaces.length }} interfaces</small><span
              v-if="profile.assessment"
              class="assessment"
            >◈ Assessment {{ profile.assessment.status.replaceAll('_',' ') }}</span><small v-else>No assessment linked</small><small v-if="profile.status==='archived'">Archived</small>
          </button><button
            class="details"
            :aria-label="`Details: ${profile.name}`"
            @click="$emit('open',profile)"
          >
            ⋯
          </button>
        </article>
        <div
          v-if="!filtered.length"
          class="empty"
        >
          <strong>{{ query?'No matches':'No saved components yet' }}</strong><p>Use a basic component or create your own.</p><button @click="tab='shapes'">
            Browse basic components
          </button>
        </div>
      </template>
    </div>
    <footer>
      <RouterLink :to="{name:'component-library'}">
        Manage components ↗
      </RouterLink><details>
        <summary>Library options</summary><label><input
          v-model="archived"
          type="checkbox"
          @change="reload"
        > Show archived</label><button
          v-if="canManage"
          @click="file?.click()"
        >
          Import component JSON
        </button><input
          ref="file"
          type="file"
          accept="application/json,.json"
          hidden
          @change="importProfile"
        >
      </details>
    </footer>
  </section>
</template>
<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';
import { componentProfileService } from '@/services/component-profile-service';
import type { ComponentProfile, ComponentProfileWrite } from '@/types/component-profile';
import { PALETTE } from '@/utils/system-modeler';
import { NODE_ICONS } from '@/utils/system-graph';
defineProps<{readonly:boolean;canManage:boolean}>();
const emit=defineEmits<{add:[kind:string];open:[profile:ComponentProfile];new:[];import:[payload:ComponentProfileWrite];loaded:[profiles:ComponentProfile[]]}>();
const profiles=ref<ComponentProfile[]>([]), query=ref(''),tab=ref('mine'), archived=ref(false),loading=ref(false),error=ref(''),file=ref<HTMLInputElement|null>(null);
const matches=(text:string)=>query.value.toLowerCase().split(/\s+/).every(token=>text.toLowerCase().includes(token));
const filtered=computed(()=>profiles.value.filter(p=>matches([p.name,p.category,p.description,...p.definition.tags].join(' '))));
const basic=computed(()=>PALETTE.filter(p=>matches(`${p.label} ${p.kind}`)));
async function reload(){loading.value=true;error.value='';try{const result=await componentProfileService.list(archived.value,'workspace');profiles.value=result.profiles.filter(p=>p.source==='workspace');emit('loaded',profiles.value);}catch{error.value='Could not load your components.';}finally{loading.value=false;}}
function drag(event:DragEvent,kind:string){event.dataTransfer?.setData('application/crane-element',kind);if(event.dataTransfer)event.dataTransfer.effectAllowed='copy';}
async function importProfile(event:Event){const input=event.target as HTMLInputElement;try{const selected=input.files?.[0];if(!selected)return;if(selected.size>2_000_000)throw Error('Component file is too large.');const data=JSON.parse(await selected.text());const payload=data.profile??data;if(!payload.name||!payload.definition?.properties||!Array.isArray(payload.definition.scenarios))throw Error('Choose a component JSON export.');emit('import',{name:payload.name,category:payload.category,description:payload.description??'',definition:payload.definition,source_assessment_id:null});}catch(e){error.value=e instanceof Error?e.message:'Invalid component JSON';}finally{input.value='';}}
onMounted(async () => { await reload(); if (!profiles.value.length && !error.value) tab.value = 'shapes'; });defineExpose({reload});
</script>
<style scoped>
.items>button{display:flex;align-items:center;gap:10px;padding:12px}.items>button svg{width:24px;height:24px;flex:none;fill:none;stroke:var(--color-status-text);stroke-width:1.6;stroke-linecap:round;stroke-linejoin:round}.items>button span:last-child{margin-left:auto;color:var(--color-text-muted)}

.library{font-size:var(--ra-font-body)}.library header{padding:18px 14px 0}.eyebrow{font-size:var(--ra-font-caption);letter-spacing:.1em;color:var(--color-text-muted)}h2{font-size:var(--ra-font-subtitle);margin:6px 0}p{font-size:var(--ra-font-control);line-height:1.6;color:var(--color-text-muted)}button{font:inherit;border:1px solid var(--color-border,#dce3ed);border-radius:7px;padding:8px;background:var(--color-surface,white);color:inherit;cursor:pointer}.create{width:100%;margin:8px 0 14px;color:var(--color-status-text);background:var(--color-status-bg);border-color:var(--color-status-border);font-weight:600}input:not([type=checkbox]){width:100%;padding:9px;border:1px solid var(--color-border,#dce3ed);border-radius:7px;box-sizing:border-box;font:inherit;background:var(--color-surface,white);color:inherit}nav{display:flex;gap:4px;margin-top:12px;border-bottom:1px solid var(--color-border,#dce3ed)}nav button{flex:1;padding:10px 0;border:0;background:none;font-size:var(--ra-font-control);border-bottom:2px solid transparent;border-radius:0}nav .active{border-color:var(--color-primary);color:var(--color-status-text)}.items{max-height:430px;overflow:auto;padding:6px 10px}.items article{display:flex;border-bottom:1px solid var(--color-border,#dce3ed)}.place{flex:1;min-width:0;text-align:left;border:0;padding:13px 4px;cursor:grab}.place strong{display:block;font-size:var(--ra-font-body)}.place small{display:block;font-size:var(--ra-font-caption);color:var(--color-text-muted);margin-top:5px}.assessment{display:inline-block;font-size:var(--ra-font-caption);color:var(--color-status-text);background:var(--color-status-bg);border-radius:4px;padding:3px 5px;margin-top:6px}.details{border:0}.items>button{display:flex;width:100%;text-align:left;margin:5px 0}.empty{padding:20px 4px}.empty strong{font-size:var(--ra-font-body)}footer{padding:14px;border-top:1px solid var(--color-border,#dce3ed);font-size:var(--ra-font-control)}footer a{color:var(--color-status-text);text-decoration:none}footer details{margin-top:15px;color:var(--color-text-muted)}footer label{display:block;margin:10px 0}.feedback{padding:12px}button:disabled{opacity:.45;cursor:not-allowed}
</style>

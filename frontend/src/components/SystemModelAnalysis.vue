<template>
  <section
    class="analysis-card risk-workspace-panel"
    aria-label="Architecture analytics"
  >
    <header>
      <div><h2>Risk analysis</h2></div><span
        class="analysis-state"
        :class="{working: busy}"
      >{{ busy ? 'Analyzing…' : stale ? 'Model changed · refreshing' : analysis ? 'Analysis current' : 'Complete the model to analyze' }}</span>
    </header>
    <p
      v-if="error"
      class="analysis-error"
      role="alert"
    >
      {{ error }}
    </p>
    <template v-if="analysis">
      <p
        v-if="analysis.sources_changed"
        class="simulation-note"
      >
        Source evidence changed. Save the baseline and reassess affected risks.
      </p>
      <p
        v-if="analysis.baseline_changed"
        class="simulation-note"
      >
        System design changed. Recheck decisions and verification evidence.
      </p>
      <p
        v-if="analysis.simulation"
        class="simulation-note"
      >
        Simulation active · {{ analysis.metrics.exposure_paths }} paths{{ baselinePaths !== null ? ` (full design: ${baselinePaths})` : '' }}. <button class="text-button" @click="$emit('mode', null); $emit('isolate', [])">Reset simulation</button>
      </p>
      <div
        class="tabs"
        role="tablist"
        aria-label="Architecture analysis views"
      >
        <button
          v-for="item in tabs"
          :key="item.key"
          role="tab"
          :aria-selected="tab === item.key"
          :class="{active: tab === item.key}"
          @click="tab = item.key"
        >
          {{ item.label }} <small>{{ item.count }}</small>
        </button>
      </div>
      <div
        v-if="tab==='suggestions'"
        class="tab-content"
      >
        <p>Suggestions require system assessment.</p>
        <div class="filter-row">
          <input
            v-model="suggestionQuery"
            aria-label="Search suggested risks"
            placeholder="Find a component, scenario or path…"
          ><label class="pending-filter"><input
            v-model="onlyPending"
            type="checkbox"
          > Needs review</label>
        </div>
        <p
          v-if="analysis.component_risks?.truncated"
          class="simulation-note"
        >
          Showing {{ analysis.component_risks.propagation_returned }} of {{ analysis.component_risks.propagation_total }} integration suggestions. Review omitted paths where relevant.
        </p>
        <div
          v-if="!suggestions.length"
          class="suggestion-empty"
        >
          <h3>No component suggestions yet</h3><p>Start with Key checks, or link a component assessment in Model.</p><button class="button secondary" @click="tab='findings'">Open key checks</button>
        </div>
        <p v-else-if="!filteredSuggestions.length">
          No matches. Clear filters to see reviewed suggestions.
        </p>
        <article
          v-for="item in filteredSuggestions.slice(0,suggestionsShown)"
          :key="item.key"
          class="finding suggestion"
          :class="item.priority"
        >
          <div class="finding-title">
            <button @click="$emit('highlight',item.instance_keys,item.interface_keys)">
              {{ item.title }}
            </button><span>{{ reviewed(item.key)?'Decision recorded':item.origin==='component_propagation'?'Integration effect':'Component risk' }}</span>
          </div>
          <p class="suggestion-path">
            {{ (item.path?.length ? item.path : item.instance_keys).map(assetName).join(' → ') }}<strong v-if="item.mode"> · {{ item.mode }}</strong>
          </p>
          <div class="card-actions">
            <button class="text-button" @click="$emit('highlight',item.instance_keys,item.interface_keys)">Show path</button>
            <button v-if="!readonly&&!analysis.simulation" class="risk-button" :disabled="stale" @click="$emit('draft',suggestionFinding(item))">Assess risk</button>
          </div>
          <details class="finding-details">
            <summary>Details and options</summary>
            <p>{{ item.scenario }}</p>
            <p class="recommendation">{{ item.mitigation_suggestion }}</p>
            <RouterLink v-if="item.source_assessment_id" :to="{name:'risk-assessment-detail',params:{assessmentId:item.source_assessment_id}}">{{ item.source_assessment_title }} ↗</RouterLink>
            <small v-if="item.source_assessment_status">Source {{ item.source_assessment_status.replaceAll('_',' ') }} · reassess for this system</small>
            <div v-if="!readonly&&!analysis.simulation" class="secondary-actions">
              <button class="text-button" :disabled="stale" @click="$emit('link',suggestionFinding(item))">Link existing risk</button>
              <button class="text-button" :disabled="stale" @click="$emit('exclude',suggestionFinding(item))">Does not apply</button>
            </div>
          </details>
        </article>
        <button
          v-if="filteredSuggestions.length>suggestionsShown"
          class="button secondary"
          @click="suggestionsShown+=5"
        >
          Show more risks
        </button>
      </div>
      <div
        v-if="tab === 'findings'"
        class="tab-content"
      >
        <div class="filter-row">
          <input
            v-model="query"
            placeholder="Find a check…"
            aria-label="Search findings"
          ><select
            v-model="severity"
            aria-label="Finding priority"
          >
            <option value="important">
              Important checks
            </option><option value="all">
              All checks
            </option><option value="high">
              High priority
            </option><option value="medium">
              Medium priority
            </option><option value="info">
              Information
            </option>
          </select>
        </div>
        <article
          v-for="finding in filtered.slice(0, shown)"
          :key="finding.key"
          class="finding"
          :class="finding.severity"
        >
          <div class="finding-title">
            <button @click="$emit('highlight', finding.instance_keys, finding.interface_keys)">
              {{ finding.title }}
            </button><span>{{ finding.severity }} priority</span>
          </div>
          <p class="recommendation">{{ finding.recommendation }}</p>
          <div class="card-actions">
            <button class="text-button" @click="$emit('highlight',finding.instance_keys,finding.interface_keys)">Show path</button>
            <button v-if="!readonly&&!analysis.simulation" class="risk-button" :disabled="stale" @click="$emit('draft',finding)">Assess risk</button>
          </div>
          <details class="finding-details">
            <summary>Details and options</summary>
            <p>{{ finding.explanation }}</p>
            <small>{{ finding.rule }} · {{ finding.analysis_version }}</small>
            <div v-if="!readonly&&!analysis.simulation" class="secondary-actions">
              <button class="text-button" :disabled="stale" @click="$emit('link',finding)">Link existing risk</button>
              <button class="text-button" :disabled="stale" @click="$emit('exclude',finding)">Does not apply</button>
            </div>
          </details>
        </article>
        <button
          v-if="filtered.length > shown"
          class="button secondary"
          @click="shown += 5"
        >
          Show more checks
        </button><p v-if="!filtered.length">
          No checks match. Confirm completeness in Review before approval.
        </p>
      </div>
      <div
        v-if="tab === 'paths'"
        class="tab-content"
      >
        <p>Potential routes from external entry points to critical assets. A route does not establish an exploitable attack.</p>
        <p
          v-if="analysis.paths_truncated"
          class="simulation-note"
        >
          Showing {{ analysis.metrics.paths_returned }} of {{ analysis.metrics.exposure_paths }} paths. The returned list is capped; counts include omitted entry/target pairs.
        </p>
        <button
          v-for="path in analysis.paths.slice(0,pathsShown)"
          :key="`${path.source}-${path.target}`"
          class="path-row"
          @click="$emit('highlight', path.instance_keys, path.interface_keys)"
        >
          <span class="path-chain">{{ path.instance_keys.map(assetName).join(' → ') }}</span><span aria-hidden="true">↗</span>
        </button>
        <button v-if="analysis.paths.length>pathsShown" class="button secondary" @click="pathsShown+=5">Show more paths</button>
        <p v-if="!analysis.paths.length">
          No entry-to-critical paths were found in this model and mode. Check entry points, asset properties and missing interfaces.
        </p>
      </div>
      <details class="advanced-analysis">
        <summary>Advanced analysis</summary>
      <details class="simulation-options">
        <summary>Explore modes and isolation</summary><div class="simulation">
          <div><strong>Explore a different operating condition</strong><p>Preview a mode or isolate connections. Your saved model stays unchanged.</p></div>
          <label>Lifecycle mode<select
            :value="mode ?? ''"
            @change="$emit('mode', ($event.target as HTMLSelectElement).value || null)"
          ><option value="">All modeled modes</option><option
            v-for="value in model.modes"
            :key="value"
          >{{ value }}</option></select></label>
          <label>Temporarily isolate interfaces<select
            multiple
            :value="disabledInterfaces"
            @change="setDisabled"
          ><option
            v-for="edge in model.interfaces"
            :key="edge.key"
            :value="edge.key"
          >{{ edge.key }}</option></select></label>
          <button
            v-if="analysis.simulation"
            class="button secondary"
            @click="$emit('mode', null); $emit('isolate', [])"
          >
            Reset simulation
          </button>
        </div>
      </details>
        <details class="diagnostic" @toggle="impactOpen = ($event.target as HTMLDetailsElement).open">
          <summary>Downstream impact</summary>
          <div v-if="impactOpen" class="tab-content">
        <p>Choose a compromised asset to see what it could reach. Actual impact depends on controls and privileges.</p>
        <label>Assumed-compromised asset<select
          v-model="assumed"
          @change="showImpact"
        ><option value="">Choose an asset</option><option
          v-for="node in model.components"
          :key="node.key"
          :value="node.key"
        >{{ node.name }}</option></select></label>
        <table>
          <thead><tr><th>Asset</th><th>Reachable assets</th><th>Critical reachable</th><th>Structural bottleneck</th></tr></thead><tbody>
            <tr
              v-for="row in analysis.influences"
              :key="row.instance_key"
              @click="assumed = row.instance_key; showImpact()"
            >
              <td>
                <button class="text-button">
                  {{ assetName(row.instance_key) }}
                </button>
              </td><td>{{ row.reachable_count }}</td><td>{{ row.critical_reachable_count }}</td><td>{{ row.structural_bottleneck ? 'Review candidate' : '—' }}</td>
            </tr>
          </tbody>
        </table>
        </div></details>
        <details class="diagnostic" @toggle="matrixOpen = ($event.target as HTMLDetailsElement).open">
          <summary>Zone connections</summary>
          <div v-if="matrixOpen" class="tab-content">
        <p>Observed interface counts between declared zones. A zone box or a conduit label alone does not establish isolation.</p>
        <div class="matrix-wrap">
          <table class="matrix">
            <thead>
              <tr>
                <th>From ↓ / To →</th><th
                  v-for="zone in model.zones"
                  :key="zone.key"
                >
                  {{ zone.name }}
                </th>
              </tr>
            </thead><tbody>
              <tr
                v-for="zone in model.zones"
                :key="zone.key"
              >
                <th>{{ zone.name }}</th><td
                  v-for="target in model.zones"
                  :key="target.key"
                >
                  <button
                    v-if="zoneEdges(zone.key, target.key).length"
                    @click="$emit('highlight', [], zoneEdges(zone.key, target.key))"
                  >
                    {{ zoneEdges(zone.key, target.key).length }}
                  </button><span v-else>—</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <h3>Boundary crossings</h3><button
          v-for="crossing in analysis.crossings"
          :key="crossing.interface_key"
          class="path-row"
          @click="$emit('highlight', [], [crossing.interface_key])"
        >
          <strong>{{ crossing.interface_key }}</strong><span>{{ zoneName(crossing.source_zone) }} → {{ zoneName(crossing.target_zone) }}</span><span>{{ crossing.conduit_key ?? 'No conduit' }}</span>
        </button>
        </div></details>
      <details class="limits">
        <summary>How to interpret this analysis</summary><p>Captured model properties: {{ analysis.metrics.information_completeness_pct }}% ({{ analysis.metrics.captured_properties }} / {{ analysis.metrics.expected_properties }}). This measures model information, not security or compliance.</p><ul>
          <li
            v-for="limit in analysis.limits"
            :key="limit"
          >
            {{ limit }}
          </li>
        </ul>
      </details>
      </details>
    </template>
    <p
      v-else
      class="analysis-empty"
    >
      Add components and connections in Model to begin.
    </p>
  </section>
</template>
<script setup lang="ts">
import { computed, ref } from 'vue';
import type { ArchitectureAnalysis, ArchitectureFinding, ComponentRiskSuggestion, VisualComposition } from '@/types/system-risk';
const props = defineProps<{
    model: VisualComposition;
    analysis: ArchitectureAnalysis | null;
    busy: boolean;
    stale: boolean;
    error: string;
    readonly: boolean;
    mode: string | null;
    disabledInterfaces: string[];
    baselinePaths: number | null;
}>();
const emit = defineEmits<{
    exclude: [finding: ArchitectureFinding];
    highlight: [
        nodes: string[],
        interfaces: string[]
    ];
    draft: [
        finding: ArchitectureFinding
    ];
    link: [
        finding: ArchitectureFinding
    ];
    mode: [
        mode: string | null
    ];
    isolate: [
        keys: string[]
    ];
}>();
const tab = ref('suggestions'), query = ref(''), severity = ref('important'), shown = ref(5), assumed = ref('');
const tabs = computed(() => [
  { key: 'suggestions', label: 'Risks', count: suggestions.value.length },
  { key: 'findings', label: 'Key checks', count: (props.analysis?.findings ?? []).filter(f => f.severity !== 'info').length },
  { key: 'paths', label: 'Paths', count: props.analysis?.metrics.exposure_paths ?? 0 },
]);
const suggestionQuery=ref(''),onlyPending=ref(false),suggestionsShown=ref(5),pathsShown=ref(5);
const impactOpen = ref(false), matrixOpen = ref(false);
const priorityOrder = { high: 0, medium: 1, info: 2 };

const suggestions=computed<ComponentRiskSuggestion[]>(()=>[...(props.analysis?.component_risks?.suggestions??[]),...(props.analysis?.candidates??[]).filter(c=>c.key.startsWith('profile:')&&props.model.components.some(node=>node.key===c.instance_keys[0]&&node.profile_snapshot&&!node.profile_snapshot.profile_id.startsWith('builtin:'))).map(c=>({...c,origin:'profile_guidance',priority:'info' as const,explanation:'Reusable component risk guidance; validate this instance and integration.',source_assessment_id:'',source_assessment_title:'',source_assessment_status:'',source_risk_id:''}))]);
const decidedKeys = computed(() => new Set(props.model.coverage.filter(c => c.disposition !== 'pending' && c.rationale.trim()).map(c => c.key)));
function reviewed(key: string) { return decidedKeys.value.has(key); }
const filteredSuggestions=computed(()=>suggestions.value.filter(item=>(!onlyPending.value||!reviewed(item.key))&&`${item.title} ${item.scenario} ${item.instance_keys.join(' ')}`.toLowerCase().includes(suggestionQuery.value.toLowerCase())).sort((a,b) => Number(reviewed(a.key))-Number(reviewed(b.key)) || priorityOrder[a.priority]-priorityOrder[b.priority]));
function suggestionFinding(item:ComponentRiskSuggestion):ArchitectureFinding{return {key:item.key,coverage_key:item.key,title:item.title,severity:item.priority,explanation:item.scenario,recommendation:item.mitigation_suggestion??'',instance_keys:item.instance_keys,interface_keys:item.interface_keys,zone_keys:[],boundary_keys:[],rule:item.rule_version,analysis_version:'component-risk-1',source_assessment_id:item.source_assessment_id,source_risk_id:item.source_risk_id};}
const filtered = computed(() => (props.analysis?.findings ?? []).filter(finding => (severity.value === 'all' || (severity.value === 'important' ? finding.severity !== 'info' : finding.severity === severity.value)) && `${finding.title} ${finding.explanation} ${finding.rule} ${finding.instance_keys.join(' ')}`.toLowerCase().includes(query.value.toLowerCase())).sort((a,b) => priorityOrder[a.severity]-priorityOrder[b.severity]));
const assetName = (key: string) => props.model.components.find(node => node.key === key)?.name ?? key;
const zoneName = (key: string) => props.model.zones.find(zone => zone.key === key)?.name ?? key;
function setDisabled(event: Event) { emit('isolate', Array.from((event.target as HTMLSelectElement).selectedOptions).map(option => option.value)); }
function showImpact() { emit('highlight', assumed.value ? [assumed.value, ...(props.analysis?.reachability[assumed.value] ?? [])] : [], []); }
function zoneEdges(source: string, target: string) { return props.model.interfaces.filter(edge => !props.disabledInterfaces.includes(edge.key) && (!props.mode || edge.modes.includes(props.mode)) && ((props.model.components.find(node => node.key === edge.source)?.zone === source && props.model.components.find(node => node.key === edge.target)?.zone === target) || (edge.bidirectional && props.model.components.find(node => node.key === edge.target)?.zone === source && props.model.components.find(node => node.key === edge.source)?.zone === target))).map(edge => edge.key); }
</script>
<style scoped>
.card-actions,.secondary-actions{display:flex;align-items:center;justify-content:flex-end;gap:14px;flex-wrap:wrap}.secondary-actions{justify-content:flex-start;margin-top:12px}.finding-details small{display:block;color:var(--color-text-muted);margin-top:8px}.finding-details a{color:var(--color-status-text)}.advanced-analysis{border-top:1px solid var(--color-border);padding:16px 20px;font-size:var(--ra-font-control)}.advanced-analysis>summary,.diagnostic>summary{cursor:pointer;color:var(--color-text-muted);font-weight:600}.diagnostic{margin:16px 0}.tabs small{margin-left:5px;font-size:var(--ra-font-caption);font-weight:600}.path-chain{overflow-wrap:anywhere}.finding-title span{white-space:nowrap}.finding-details{border-top:1px solid var(--color-border);padding-top:10px}

.finding-details{margin:12px 0;font-size:var(--ra-font-control)}.finding-details summary{cursor:pointer;color:var(--color-status-text)}.filter-row{flex-wrap:wrap}

.simulation-options>summary{padding:14px 20px;font-size:var(--ra-font-body);cursor:pointer;background:var(--color-surface-soft,#f8fafc)}.suggestion-empty{padding:25px;border:1px dashed var(--color-border,#cbd5e1);border-radius:8px;font-size:var(--ra-font-body);line-height:1.8}.suggestion-empty h3{margin-top:0}.suggestion-path{padding:9px 12px;background:var(--color-status-bg);border-radius:6px;color:var(--color-status-text)!important;font-size:var(--ra-font-control)!important}.pending-filter{flex-direction:row;align-items:center;font-size:var(--ra-font-control);white-space:nowrap}

.analysis-card { background: var(--color-surface, white); border: 1px solid var(--color-border, #dce3ed); border-radius: var(--radius-md, 12px); overflow: hidden; }header { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 20px; border-bottom: 1px solid var(--color-border, #dce3ed); }h2 { font-size: var(--ra-font-section); margin: 4px 0; }.analysis-state { font-size: var(--ra-font-control); color: #047857; background: #10b98118; border-radius: 20px; padding: 7px 10px; }.analysis-state.working { color: #2563eb; }.simulation { display: flex; align-items: center; gap: 16px; flex-wrap: wrap; padding: 18px; background: var(--color-surface-soft, #f8fafc); }.simulation > div { flex: 1; min-width: 220px; }.simulation strong { font-size: var(--ra-font-body); }.simulation p { font-size: var(--ra-font-control); line-height: 1.6; color: var(--color-text-muted, var(--color-text-muted)); margin-bottom: 0; }.simulation label { min-width: 160px; }.simulation select[multiple] { height: 66px; }label { display: flex; flex-direction: column; gap: 5px; font-size: var(--ra-font-control); }input, select { font: inherit; color: inherit; background: var(--color-surface, white); border: 1px solid var(--color-border, #dce3ed); border-radius: 6px; padding: 8px; }.simulation-note { padding: 12px 20px; background: #f59e0b15; color: #a16207; font-size: var(--ra-font-body); }.tabs { display: flex; overflow: auto; gap: 5px; padding: 0 16px; border-bottom: 1px solid var(--color-border, #dce3ed); }.tabs button { white-space: nowrap; border: 0; background: none; padding: 15px 10px; color: var(--color-text-muted, var(--color-text-muted)); border-bottom: 2px solid transparent; font-size: var(--ra-font-control); cursor: pointer; }.tabs .active { border-color: var(--color-primary); color: var(--color-status-text); }.tab-content { padding: 18px; max-height: 650px; overflow: auto; }.tab-content > p { font-size: var(--ra-font-body); line-height: 1.7; color: var(--color-text-muted, var(--color-text-muted)); }.filter-row { display: flex; align-items: center; gap: 10px; font-size: var(--ra-font-control); margin-bottom: 15px; }.filter-row input { flex: 1; min-width: 100px; }.finding { border: 1px solid var(--color-border, #dce3ed); border-left: 3px solid var(--color-text-muted); padding: 15px; border-radius: 7px; margin: 10px 0; }.finding.high { border-left-color: #f87171; }.finding.medium { border-left-color: #fbbf24; }.finding-title { display: flex; gap: 10px; justify-content: space-between; }.finding-title button { border: 0; background: transparent; padding: 0; color: inherit; font-weight: 650; font-size: var(--ra-font-body); cursor: pointer; text-align: left; }.finding-title span { text-transform: uppercase; font-size: var(--ra-font-caption); color: var(--color-text-muted, var(--color-text-muted)); }.finding p { font-size: var(--ra-font-body); line-height: 1.6; margin-bottom: 8px; }.recommendation { color: var(--color-text-muted, var(--color-text-muted)); }.text-button { color: var(--color-status-text); border: 0; background: none; padding: 2px; font-size: var(--ra-font-control); cursor: pointer; }.risk-button { color: var(--color-status-text); background: var(--color-status-bg); border: 1px solid var(--color-status-border); border-radius: 5px; padding: 5px 9px; cursor: pointer; font-size: var(--ra-font-control); }.path-row { display: flex; gap: 15px; width: 100%; justify-content: space-between; align-items: center; padding: 12px; margin: 8px 0; border: 1px solid var(--color-border, #dce3ed); border-radius: 7px; background: transparent; color: inherit; text-align: left; font-size: var(--ra-font-control); cursor: pointer; }.path-chain { color: var(--color-text-muted, var(--color-text-muted)); flex: 1; }table { width: 100%; border-collapse: collapse; font-size: var(--ra-font-control); }td,th { text-align: left; border-bottom: 1px solid var(--color-border, #dce3ed); padding: 12px; }th { color: var(--color-text-muted, var(--color-text-muted)); font-weight: 500; }.matrix-wrap { overflow: auto; }.matrix td { text-align: center; }.matrix button { background: var(--color-status-bg); border: 0; color: var(--color-status-text); min-width: 30px; border-radius: 5px; padding: 6px; cursor: pointer; }h3 { font-size: var(--ra-font-body); margin-top: 24px; }li { font-size: var(--ra-font-body); line-height: 1.8; margin: 5px 0; }.limits { padding: 15px 20px; border-top: 1px solid var(--color-border, #dce3ed); color: var(--color-text-muted, var(--color-text-muted)); font-size: var(--ra-font-control); }.analysis-empty,.analysis-error { padding: 20px; font-size: var(--ra-font-body); }.analysis-error { color: var(--color-danger-text); }
</style>

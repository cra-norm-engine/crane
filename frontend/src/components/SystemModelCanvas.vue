<template>
  <div
    ref="shell"
    class="canvas-shell"
    :role="expanded?'dialog':'region'"
    :aria-modal="expanded?true:undefined"
    aria-label="System architecture workspace"
    :class="{expanded}"
    :data-graph-theme="effectiveTheme"
    :style="graphStyle"
    tabindex="0"
    @dragover.prevent
    @drop.prevent="drop"
    @keydown="keyboard"
  >
    <header class="canvas-tools">
      <div class="tool-cluster">
        <button
          :aria-expanded="explorerOpen"
          :class="{active:explorerOpen}"
          @click="explorerOpen=!explorerOpen"
        >
          ☷ Explore
        </button><button
          class="risk-toggle"
          @click="explorerOpen=true;explorerTab='Risks'"
        >
          ◈ Risks <small>{{ riskItems.length }}</small>
        </button><span class="tool-divider" /><button
          title="Select and drag elements"
          :class="{active:tool==='select'}"
          @click="$emit('tool','select')"
        >
          ↖ Select
        </button><button
          title="Pan the canvas"
          :class="{active:tool==='pan'}"
          @click="$emit('tool','pan')"
        >
          ✥ Pan
        </button>
      </div><div class="tool-cluster">
        <button
          :disabled="!viewHistory.length"
          aria-label="Previous graph view"
          @click="previousView"
        >
          ←
        </button><button
          aria-label="Zoom in"
          @click="zoom(1.25)"
        >
          ＋
        </button><button
          aria-label="Zoom out"
          @click="zoom(1/1.25)"
        >
          −
        </button><span class="zoom-value">{{ Math.round(pixelWidth/viewport.width*100) }}%</span><button
          title="Fit system · F"
          @click="clearFocus();fit()"
        >
          Fit
        </button><button
          :disabled="!selection"
          @click="focusSelection"
        >
          Focus
        </button><details class="view-options">
          <summary>View ▾</summary><div>
            <label><input
              v-model="showLabels"
              type="checkbox"
            > Connection labels</label><label><input
              v-model="showGrid"
              type="checkbox"
            > Grid</label><label><input
              v-model="showBoundaries"
              type="checkbox"
            > Trust boundaries</label><label><input
              v-model="showConduits"
              type="checkbox"
            > Conduits</label><label><input
              v-model="focusOnly"
              type="checkbox"
            > Hide outside focus</label><label><input
              v-model="snap"
              type="checkbox"
            > Snap to grid</label>
          </div>
        </details><button
          :aria-pressed="expanded"
          :aria-label="expanded?'Exit expanded graph':'Expand graph'"
          @click="expanded=!expanded"
        >
          {{ expanded?'⊠':'⛶' }}
        </button>
      </div>
    </header>
    <div class="graph-stage">
      <svg
        ref="svg"
        class="diagram"
        :viewBox="`${viewport.x} ${viewport.y} ${viewport.width} ${viewport.height}`"
        preserveAspectRatio="none"
        role="group"
        aria-label="Interactive system architecture diagram"
        font-family="system-ui, -apple-system, Segoe UI, sans-serif"
        @pointerdown="backgroundDown"
        @pointermove="pointerMove"
        @pointerup="pointerUp"
        @pointercancel="pointerUp"
        @wheel="wheel"
      >
        <title>System architecture · {{ effectiveTheme }} theme{{ displayOverlay!=='none'?` · Highest linked ${displayOverlay} risk ratings; unverified residuals remain unknown`:'' }}</title>
        <defs><pattern
          :id="`${graphId}-grid`"
          width="24"
          height="24"
          patternUnits="userSpaceOnUse"
        ><circle
          cx="1"
          cy="1"
          r=".8"
          :fill="colors.grid"
        /></pattern><filter
          :id="`${graphId}-shadow`"
          x="-20%"
          y="-30%"
          width="140%"
          height="170%"
        ><feDropShadow
          dx="0"
          dy="3"
          stdDeviation="3"
          :flood-color="colors.shadow"
          flood-opacity=".16"
        /></filter><marker
          v-for="(color,key) in markerColors"
          :id="`${graphId}-${key}`"
          :key="key"
          viewBox="0 0 10 10"
          refX="9"
          refY="5"
          markerWidth="7"
          markerHeight="7"
          orient="auto-start-reverse"
        ><path
          d="M0 0L10 5L0 10Z"
          :fill="color"
        /></marker></defs>
        <rect
          class="graph-background"
          :x="viewport.x"
          :y="viewport.y"
          :width="viewport.width"
          :height="viewport.height"
          :fill="colors.background"
        />
        <rect
          v-if="showGrid"
          class="graph-background"
          :x="viewport.x"
          :y="viewport.y"
          :width="viewport.width"
          :height="viewport.height"
          :fill="`url(#${graphId}-grid)`"
        />
        <g
          v-for="boundary in showBoundaries?model.trust_boundaries:[]"
          :key="`boundary-${boundary.key}`"
          role="button"
          tabindex="0"
          :aria-label="`Trust boundary ${boundary.name}`"
          @keydown.enter="select('boundary',boundary.key)"
        ><rect
          :x="boundary.x"
          :y="boundary.y"
          :width="boundary.width"
          :height="boundary.height"
          rx="24"
          fill="none"
          :stroke="boundary.color"
          :stroke-width="isSelected('boundary',boundary.key)?3:1.5"
          stroke-opacity=".65"
          stroke-dasharray="12 8"
          @pointerdown.stop="startRegion($event,'boundary',boundary.key)"
        /><rect
          :x="boundary.x+14"
          :y="boundary.y-13"
          :width="Math.min(460,boundary.name.length*7+114)"
          height="26"
          rx="8"
          :fill="colors.surface"
          :stroke="colors.border"
          @pointerdown.stop="startRegion($event,'boundary',boundary.key)"
        /><text
          :x="boundary.x+25"
          :y="boundary.y+4"
          :fill="colors.muted"
          font-size="10"
          font-weight="650"
          @pointerdown.stop="startRegion($event,'boundary',boundary.key)"
        >BOUNDARY · {{ boundary.name }}</text><rect
          v-if="isSelected('boundary',boundary.key)&&!readonly"
          :x="boundary.x+boundary.width-10"
          :y="boundary.y+boundary.height-10"
          width="16"
          height="16"
          :fill="boundary.color"
          class="resize"
          @pointerdown.stop="startResize($event,'boundary',boundary.key)"
        /></g>
        <g
          v-for="zone in model.zones"
          :key="`zone-${zone.key}`"
          role="button"
          tabindex="0"
          :aria-label="`Zone ${zone.name}`"
          @keydown.enter="select('zone',zone.key)"
        ><rect
          :x="zone.x"
          :y="zone.y"
          :width="zone.width"
          :height="zone.height"
          rx="18"
          :fill="zone.color"
          fill-opacity=".045"
          :stroke="zone.color"
          :stroke-width="isSelected('zone',zone.key)?2.5:1"
          stroke-opacity=".55"
          @pointerdown.stop="startRegion($event,'zone',zone.key)"
        /><circle
          :cx="zone.x+22"
          :cy="zone.y+22"
          r="4"
          :fill="zone.color"
        /><text
          :x="zone.x+35"
          :y="zone.y+26"
          :fill="colors.text"
          font-size="13"
          font-weight="650"
          @pointerdown.stop="startRegion($event,'zone',zone.key)"
        >{{ zone.name.slice(0,Math.floor((zone.width-50)/7)) }}</text><text
          :x="zone.x+18"
          :y="zone.y+44"
          :fill="colors.muted"
          font-size="10"
          @pointerdown.stop="startRegion($event,'zone',zone.key)"
        >{{ model.components.filter(c=>c.zone===zone.key).length }} components · {{ zone.trust_level }} trust</text><rect
          v-if="isSelected('zone',zone.key)&&!readonly"
          :x="zone.x+zone.width-10"
          :y="zone.y+zone.height-10"
          width="16"
          height="16"
          :fill="zone.color"
          class="resize"
          @pointerdown.stop="startResize($event,'zone',zone.key)"
        /></g>
        <g
          v-for="conduit in model.conduits.filter(c=>showConduits||isSelected('conduit',c.key))"
          :key="`conduit-${conduit.key}`"
          role="button"
          tabindex="0"
          :aria-label="`Conduit ${conduit.name}`"
          @keydown.enter="select('conduit',conduit.key)"
          @pointerdown.stop="select('conduit',conduit.key)"
        ><path
          :d="conduitPath(conduit.source_zone,conduit.target_zone)"
          fill="none"
          :stroke="colors.conduit"
          stroke-width="9"
          stroke-opacity=".2"
          stroke-dasharray="12 8"
        /><text
          :x="conduitMidpoint(conduit.source_zone,conduit.target_zone).x"
          :y="conduitMidpoint(conduit.source_zone,conduit.target_zone).y+15"
          :fill="colors.conduit"
          font-size="10"
          text-anchor="middle"
        >Conduit · {{ conduit.name.slice(0,24) }}</text></g>
        <g
          v-for="node in model.components.filter(n=>n.host_key&&!hiddenKinds.includes('dependency'))"
          :key="`hosting-${node.key}`"
          :opacity="hasFocus&&!focusNodes.includes(node.key)&&!focusNodes.includes(node.host_key!) ? .12 : .65"
        ><path
          :d="edgePath(node.host_key!,node.key)"
          fill="none"
          :stroke="colors.types.software"
          stroke-width="1.5"
          stroke-dasharray="3 6"
          :marker-end="`url(#${graphId}-hosting)`"
        /><text
          v-if="showLabels||focusNodes.includes(node.key)"
          :x="midpoint(node.host_key!,node.key).x+8"
          :y="midpoint(node.host_key!,node.key).y-6"
          :fill="colors.types.software"
          font-size="10"
        >hosted on</text></g>
        <g
          v-for="entry in renderedEdges"
          v-show="!focusOnly||!hasFocus||entry.inFocus"
          :key="`edge-${entry.edge.key}`"
          class="graph-edge"
          :data-edge="entry.edge.key"
          role="button"
          tabindex="0"
          :aria-label="`Connection ${entry.edge.key}: ${entry.edge.source} to ${entry.edge.target}`"
          :opacity="entry.opacity"
          @mouseenter="hoveredEdge=entry.edge.key"
          @mouseleave="hoveredEdge=null"
          @keydown.enter="select('interface',entry.edge.key)"
          @pointerdown.stop="select('interface',entry.edge.key)"
        ><title>{{ entry.edge.key }} · {{ entry.edge.source }} → {{ entry.edge.target }} · {{ entry.edge.kind }} · {{ entry.edge.protocol }} · {{ entry.edge.purpose }}</title><path
          :d="entry.geometry.path"
          fill="none"
          stroke="transparent"
          stroke-width="18"
        /><path
          class="edge-line"
          :d="entry.geometry.path"
          fill="none"
          :stroke="entry.color"
          :stroke-width="entry.emphasis?3.5:1.65"
          :stroke-dasharray="entry.dash"
          :marker-end="`url(#${graphId}-${entry.marker})`"
          :marker-start="entry.edge.bidirectional?`url(#${graphId}-${entry.marker})`:undefined"
        /><g v-if="showLabels||isSelected('interface',entry.edge.key)||hoveredEdge===entry.edge.key||(entry.inFocus&&focusedConnectionCount<=12)"><rect
          :x="entry.geometry.label.x-62"
          :y="entry.geometry.label.y-12"
          width="124"
          height="24"
          rx="8"
          :fill="colors.surface"
          :stroke="entry.color"
          stroke-opacity=".5"
        /><text
          :x="entry.geometry.label.x"
          :y="entry.geometry.label.y+4"
          :fill="colors.text"
          font-size="10"
          font-weight="600"
          text-anchor="middle"
        >{{ entry.edge.key.length>19?entry.edge.key.slice(0,17)+'…':entry.edge.key }}</text></g></g>
        <SystemGraphNode
          v-for="node in model.components"
          v-show="!focusOnly||!hasFocus||focusNodes.includes(node.key)"
          :key="node.key"
          :node="node"
          :shadow-id="`${graphId}-shadow`"
          :theme="effectiveTheme"
          :selected="isSelected('component',node.key)"
          :highlighted="focusNodes.includes(node.key)"
          :dimmed="hasFocus&&!focusNodes.includes(node.key)"
          :readonly="readonly"
          :overlay="displayOverlay"
          :risk="nodeRisk(node.key)"
          :transform="`translate(${point(node).x} ${point(node).y})`"
          class="asset"
          role="button"
          tabindex="0"
          :aria-label="`${node.name}, ${node.kind}, zone ${node.zone}`"
          @port="port(node.key)"
          @pointerdown.stop="startNode($event,node.key)"
          @keydown.enter="select('component',node.key)"
        />
        <text
          v-if="!model.components.length"
          :x="viewport.x+viewport.width/2"
          :y="viewport.y+viewport.height/2"
          text-anchor="middle"
          :fill="colors.muted"
          font-size="17"
        >Add your components or start with a basic shape.</text>
      </svg>
      <aside
        v-if="explorerOpen"
        class="graph-explorer"
        aria-label="Graph explorer"
      >
        <div class="explorer-heading">
          <strong>Explore the system</strong><button
            aria-label="Close graph explorer"
            @click="explorerOpen=false"
          >
            ×
          </button>
        </div><nav aria-label="Graph explorer views">
          <button
            v-for="item in ['Assets','Risks','Zones']"
            :key="item"
            :class="{active:explorerTab===item}"
            @click="explorerTab=item"
          >
            {{ item }} <small>{{ item==='Assets'?model.components.length:item==='Risks'?riskItems.length:model.zones.length }}</small>
          </button>
        </nav><input
          v-model="explorerQuery"
          class="explorer-search"
          :aria-label="`Search graph ${explorerTab.toLowerCase()}`"
          :placeholder="`Find ${explorerTab.toLowerCase()}…`"
        ><div class="explorer-list">
          <template v-if="explorerTab==='Assets'">
            <button
              v-for="node in explorerAssets"
              :key="node.key"
              class="explorer-item"
              :class="{chosen:isSelected('component',node.key)}"
              @click="select('component',node.key);focusNode(node.key)"
            >
              <svg
                viewBox="0 0 24 24"
                :style="{color:typeColor(node.kind,effectiveTheme)}"
              ><path :d="NODE_ICONS[node.kind]??NODE_ICONS.other" /></svg><span><strong>{{ node.name }}</strong><small>{{ node.key }} · {{ node.zone }}</small></span><i
                v-if="nodeRisk(node.key)&&displayOverlay!=='none'"
                :style="{background:riskColor(nodeRisk(node.key)!.level)}"
              />
            </button>
          </template><template v-else-if="explorerTab==='Risks'">
            <p
              v-if="!riskItems.length"
              class="explorer-empty"
            >
              Assessed system risks will appear here. Create them from Analyze → Suggested risks.
            </p><button
              v-for="risk in explorerRisks"
              :key="risk.id"
              class="explorer-item risk-item"
              :class="{chosen:activeRiskId===risk.id}"
              @click="focusRisk(risk.id)"
            >
              <i :style="{background:riskStrokeColor(riskLevel(risk),effectiveTheme)}" /><span><strong>{{ risk.title }}</strong><small>{{ riskLevel(risk) }} · {{ risk.system_review?.instance_keys.length??0 }} assets · {{ riskVerified(risk)?'verified':'needs evidence' }}</small></span>
            </button>
          </template><template v-else>
            <button
              v-for="zone in explorerZones"
              :key="zone.key"
              class="explorer-item"
              @click="focusZone(zone.key)"
            >
              <i :style="{background:zone.color}" /><span><strong>{{ zone.name }}</strong><small>{{ model.components.filter(n=>n.zone===zone.key).length }} components · {{ zone.trust_level }}</small></span>
            </button>
          </template>
        </div><p class="explorer-footnote">
          Navigation and filters change this view, not the saved system or its risk decisions.
        </p>
      </aside>
      <div
        v-if="connecting"
        class="connection-hint"
        role="status"
      >
        {{ tool==='conduit'?'Conduit':'Connection' }} starts at {{ connecting }}. Select its destination. <button @click="connecting=null">
          Cancel
        </button>
      </div>
      <section
        v-if="activeRisk"
        class="risk-focus-card"
        aria-label="Focused system risk"
      >
        <div class="focus-card-top">
          <span :style="{color:riskStrokeColor(riskLevel(activeRisk),effectiveTheme)}">{{ riskLevel(activeRisk).toUpperCase() }} · {{ displayOverlay==='residual'?'RESIDUAL':'INHERENT' }}</span><div>
            <button
              :disabled="riskItems.length<2"
              aria-label="Previous risk"
              @click="cycleRisk(-1)"
            >
              ←
            </button><small>{{ orderedRisks.findIndex(r=>r.id===activeRiskId)+1 }} / {{ orderedRisks.length }}</small><button
              :disabled="riskItems.length<2"
              aria-label="Next risk"
              @click="cycleRisk(1)"
            >
              →
            </button><button
              aria-label="Clear risk focus"
              @click="clearFocus"
            >
              ×
            </button>
          </div>
        </div><strong>{{ activeRisk.title }}</strong><p>{{ activeRisk.threat_scenario }}</p><footer>
          <span>{{ focusNodes.length||focusEdges.length?`${focusNodes.length} scoped assets · ${focusEdges.length} scoped connections`:'No graph scope assigned yet' }}</span><button @click="$emit('review-risk',activeRisk.id)">
            Review risk →
          </button>
        </footer>
      </section>
      <div
        v-else-if="hasFocus"
        class="focus-banner"
      >
        <span>{{ focusNodes.length }} assets in focus</span><button @click="clearFocus">
          Clear focus ×
        </button>
      </div>
      <svg
        class="minimap"
        viewBox="0 0 220 130"
        role="group"
        tabindex="0"
        aria-label="System overview minimap"
        @keydown.stop="minimapKeyboard"
        @pointerdown.stop="navigateMinimap"
      ><title>Click anywhere to navigate. Double-click to fit the system.</title><rect
        width="220"
        height="130"
        rx="10"
        :fill="colors.surface"
      /><g :transform="miniTransform"><rect
        v-for="zone in model.zones"
        :key="zone.key"
        :x="zone.x"
        :y="zone.y"
        :width="zone.width"
        :height="zone.height"
        :fill="zone.color"
        fill-opacity=".12"
        :stroke="zone.color"
        stroke-width="4"
      /><rect
        v-for="node in model.components"
        :key="node.key"
        :x="point(node).x"
        :y="point(node).y"
        :width="NODE_WIDTH"
        :height="NODE_HEIGHT"
        rx="15"
        :fill="displayOverlay!=='none'&&nodeRisk(node.key)?riskColor(nodeRisk(node.key)!.level):typeColor(node.kind,effectiveTheme)"
      /><rect
        :x="viewport.x"
        :y="viewport.y"
        :width="viewport.width"
        :height="viewport.height"
        :fill="colors.focus"
        fill-opacity=".08"
        :stroke="colors.focus"
        stroke-width="8"
      /></g></svg>
    </div>
    <footer class="canvas-legend">
      <div
        class="connection-filters"
        aria-label="Visible connection types"
      >
        <button
          v-for="kind in connectionTypes"
          :key="kind"
          :aria-pressed="!hiddenKinds.includes(kind)"
          :class="{off:hiddenKinds.includes(kind)}"
          @click="toggleKind(kind)"
        >
          <i :style="{background:colors.edges[kind]}" />{{ kind }}
        </button>
      </div><span
        v-if="displayOverlay!=='none'"
        class="overlay-caption"
        title="Badges summarize all linked risks, not only the focused risk."
      >Highest linked {{ displayOverlay }} ratings</span><span class="view-counter">{{ renderedEdges.filter(e=>!focusOnly||!hasFocus||e.inFocus).length }} / {{ model.interfaces.length }} connections</span><span class="canvas-shortcuts">Space + drag to pan · Ctrl/⌘ + wheel to zoom</span>
    </footer>
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, reactive, ref, watch, useId } from 'vue';
import SystemGraphNode from '@/components/SystemGraphNode.vue';
import { GRAPH_THEMES,NODE_ICONS,RISK_COLORS,typeColor,riskColor,riskStrokeColor,connectionGeometry,graphBounds } from '@/utils/system-graph';
import type { GraphTheme } from '@/utils/system-graph';
import type { RiskItemRead } from '@/types/risk-item';
import type { ComponentInstance, ModelPoint, VisualComposition } from '@/types/system-risk';
import { NODE_HEIGHT, NODE_WIDTH } from '@/utils/system-modeler';
const props = withDefaults(defineProps<{
    model: VisualComposition;
    theme?: GraphTheme|'auto';
    riskItems?:RiskItemRead[];
    verificationCurrent?:boolean;
    selection: {
        type: string;
        key: string;
    } | null;
    tool: string;
    readonly?: boolean;
    highlightedNodes?: string[];
    highlightedInterfaces?: string[];
    disabledInterfaces?: string[];
    mode?: string | null;
    riskOverlay?: string;
    riskMap?: Record<string, {
        level: string;
        count: number;
    }>;
}>(), { theme:'auto',riskItems:()=>[],verificationCurrent:true,readonly: false, highlightedNodes: () => [], highlightedInterfaces: () => [], disabledInterfaces: () => [], mode: null, riskOverlay: 'none', riskMap: () => ({}) });
const emit = defineEmits<{
    overlay:[value:string];
    'review-risk':[id:string];
    'clear-focus':[];
    select: [
        type: string,
        key: string
    ];
    tool: [
        tool: string
    ];
    add: [
        kind: string,
        point: ModelPoint
    ];
    connect: [
        source: string,
        target: string,
        kind: string
    ];
    conduit: [
        sourceZone: string,
        targetZone: string
    ];
    'before-edit': [
    ];
    edit: [
    ];
    delete: [
    ];
}>();
const svg = ref<SVGSVGElement | null>(null);
const shell=ref<HTMLElement|null>(null);
let previousFocus:HTMLElement|null=null;
const snap = ref(true);
const connecting = ref<string | null>(null);
const pixelWidth=ref(1000);
const viewport = reactive({ x: -50, y: -70, width: 1400, height: 900 });
let drag: {
    type: string;
    key: string;
    last: ModelPoint;
    start: ModelPoint;
    moved: boolean;
} | null = null;
let resizeObserver: ResizeObserver | null = null;
const connectionTypes = ['data','control','management','update','dependency'] as const;
const rootTheme = ref<GraphTheme>(typeof document!=='undefined'&&document.documentElement.dataset.theme==='light'?'light':'dark');
const effectiveTheme = computed<GraphTheme>(()=>props.theme==='auto'?rootTheme.value:props.theme);
const colors = computed(()=>GRAPH_THEMES[effectiveTheme.value]);
const graphId = `graph-${useId().replaceAll(':','')}`;
const graphStyle = computed(()=>Object.fromEntries(Object.entries(colors.value).filter(([,value])=>typeof value==='string').map(([key,value])=>[`--graph-${key}`,value])));
const markerColors = computed(()=>({...colors.value.edges,selected:colors.value.focus,hosting:colors.value.types.software,...Object.fromEntries(Object.keys(RISK_COLORS).map(key=>[`risk-${key}`,riskStrokeColor(key,effectiveTheme.value)]))}));
const explorerOpen=ref(false),explorerTab=ref('Assets'),explorerQuery=ref(''),expanded=ref(false);
const showLabels=ref(false),showGrid=ref(true),showBoundaries=ref(true),showConduits=ref(false),focusOnly=ref(false),hiddenKinds=ref<string[]>([]),hoveredEdge=ref<string|null>(null);
const activeRiskId=ref<string|null>(null),localFocusNodes=ref<string[]>([]),localFocusEdges=ref<string[]>([]),spaceDown=ref(false);
const viewHistory=ref<{x:number;y:number;width:number;height:number}[]>([]);
let themeObserver:MutationObserver|null=null;
const activeRisk=computed(()=>props.riskItems.find(r=>r.id===activeRiskId.value));
const displayOverlay=computed(()=>activeRisk.value&&props.riskOverlay==='none'?'inherent':props.riskOverlay);
function riskVerified(risk:RiskItemRead){return props.verificationCurrent&&!!risk.system_review?.controls_verified&&!!risk.system_review.verification_revision_ids?.length;}
function riskLevel(risk:RiskItemRead){return displayOverlay.value==='residual'?(!riskVerified(risk)||!risk.residual_risk_level?'unknown':risk.residual_risk_level):risk.risk_level;}
const riskOrder:Record<string,number>={unknown:5,critical:4,high:3,medium:2,low:1};
const orderedRisks=computed(()=>[...props.riskItems].sort((a,b)=>(riskOrder[riskLevel(b)]??0)-(riskOrder[riskLevel(a)]??0)||a.title.localeCompare(b.title)));
const matchQuery=(value:string)=>value.toLowerCase().includes(explorerQuery.value.trim().toLowerCase());
const explorerAssets=computed(()=>props.model.components.filter(n=>matchQuery(`${n.name} ${n.key} ${n.kind} ${n.zone}`)));
const explorerRisks=computed(()=>orderedRisks.value.filter(r=>matchQuery(`${r.title} ${r.threat_scenario} ${r.system_review?.instance_keys.join(' ')??''}`)));
const explorerZones=computed(()=>props.model.zones.filter(z=>matchQuery(`${z.name} ${z.key}`)));
const focusNodes=computed(()=>activeRisk.value?[...(activeRisk.value.system_review?.instance_keys??[]),...props.model.interfaces.filter(e=>activeRisk.value?.system_review?.interface_keys.includes(e.key)).flatMap(e=>[e.source,e.target])].filter((key,index,all)=>all.indexOf(key)===index):localFocusNodes.value.length?localFocusNodes.value:props.highlightedNodes);
const focusEdges=computed(()=>activeRisk.value?.system_review?.interface_keys??(localFocusNodes.value.length?localFocusEdges.value:props.highlightedInterfaces));
const hasFocus=computed(()=>focusNodes.value.length>0||focusEdges.value.length>0);
function linkedRisk(type:'component'|'interface',key:string){
  const linked=props.riskItems.filter(r=>(type==='component'?r.system_review?.instance_keys:r.system_review?.interface_keys)?.includes(key));
  if(!linked.length){const rating=props.riskMap[`${type}:${key}`];return rating&&displayOverlay.value==='residual'&&!props.verificationCurrent?{...rating,level:'unknown'}:rating;}
  const levels=linked.map(r=>riskLevel(r));
  return {count:linked.length,level:displayOverlay.value==='residual'&&levels.includes('unknown')?'unknown':levels.sort((a,b)=>(riskOrder[b]??0)-(riskOrder[a]??0))[0]};
}
const nodeRisk=(key:string)=>linkedRisk('component',key);
const renderedEdges=computed(()=>props.model.interfaces.filter(e=>!hiddenKinds.value.includes(e.kind)).map(edge=>{
  const pair=props.model.interfaces.filter(e=>[e.source,e.target].sort().join('|')===[edge.source,edge.target].sort().join('|'));
  const lane=Math.max(-24,Math.min(24,(pair.findIndex(e=>e.key===edge.key)-(pair.length-1)/2)*12));
  const inFocus=focusEdges.value.includes(edge.key)||(!focusEdges.value.length&&focusNodes.value.includes(edge.source)&&focusNodes.value.includes(edge.target));
  const emphasis=isSelected('interface',edge.key)||inFocus;
  const risk=displayOverlay.value!=='none'?linkedRisk('interface',edge.key):undefined;
  const marker=emphasis?'selected':risk?`risk-${risk.level}`:edge.kind;
  const color=emphasis?colors.value.focus:risk?riskStrokeColor(risk.level,effectiveTheme.value):(colors.value.edges as Record<string,string>)[edge.kind]??colors.value.muted;
  return {edge,geometry:connectionGeometry(props.model,edge.source,edge.target,lane),inFocus,emphasis,marker,color,opacity:props.disabledInterfaces.includes(edge.key)||(props.mode&&!edge.modes.includes(props.mode)) ? .15 : hasFocus.value&&!inFocus ? .12 : .85,dash:props.disabledInterfaces.includes(edge.key)?'6 8':edge.kind==='dependency'?'5 5':edge.kind==='management'?'3 3':edge.kind==='update'?'10 3':undefined};
}));
const focusedConnectionCount=computed(()=>renderedEdges.value.filter(entry=>entry.inFocus).length);
function toggleKind(kind:string){hiddenKinds.value=hiddenKinds.value.includes(kind)?hiddenKinds.value.filter(k=>k!==kind):[...hiddenKinds.value,kind];}
function rememberView(){viewHistory.value.push({...viewport});if(viewHistory.value.length>30)viewHistory.value.shift();}
function previousView(){const last=viewHistory.value.pop();if(!last)return;const rect=svg.value?.getBoundingClientRect();const ratio=rect?.width&&rect.height?rect.width/rect.height:1000/650;Object.assign(viewport,last);viewport.height=viewport.width/ratio;viewport.y=last.y+last.height/2-viewport.height/2;}
function fitBounds(bounds:{x:number;y:number;width:number;height:number},remember=true){
  if(remember)rememberView();const rect=svg.value?.getBoundingClientRect();const width=rect?.width||1000,height=rect?.height||650;
  const obstruction=explorerOpen.value?Math.min(270,width*.45):0;
  pixelWidth.value=width;const ratio=width/height;
  viewport.width=Math.max(bounds.width/(1-obstruction/width),bounds.height*ratio,350);viewport.height=viewport.width/ratio;
  viewport.x=bounds.x+bounds.width/2-viewport.width*(.5+obstruction/(width*2));viewport.y=bounds.y+bounds.height/2-viewport.height/2;
}
function focusElements(keys:string[],edgeKeys:string[]=[],remember=true){const all=new Set([...keys,...props.model.interfaces.filter(e=>edgeKeys.includes(e.key)).flatMap(e=>[e.source,e.target])]);const points=props.model.components.filter(n=>all.has(n.key)).map(n=>({...point(n),width:NODE_WIDTH,height:NODE_HEIGHT}));if(points.length)fitBounds(graphBounds(points,90),remember);}
function focusNode(key:string){activeRiskId.value=null;localFocusNodes.value=[key];localFocusEdges.value=[];nextTick(()=>focusElements([key]));}
function focusPath(keys:string[],edgeKeys:string[]=[]){activeRiskId.value=null;localFocusNodes.value=[];localFocusEdges.value=[];focusElements(keys,edgeKeys);}
function focusZone(key:string){const zone=props.model.zones.find(z=>z.key===key);if(!zone)return;activeRiskId.value=null;localFocusNodes.value=props.model.components.filter(n=>n.zone===key).map(n=>n.key);localFocusEdges.value=props.model.interfaces.filter(e=>localFocusNodes.value.includes(e.source)&&localFocusNodes.value.includes(e.target)).map(e=>e.key);select('zone',key);nextTick(()=>fitBounds({x:zone.x-35,y:zone.y-35,width:zone.width+70,height:zone.height+70}));}
function focusSelection(){if(!props.selection)return;activeRiskId.value=null;const {type,key}=props.selection;if(type==='zone'){focusZone(key);return;}if(type==='component'){const edges=props.model.interfaces.filter(e=>e.source===key||e.target===key);localFocusNodes.value=[...new Set([key,...edges.flatMap(e=>[e.source,e.target])])];localFocusEdges.value=edges.map(e=>e.key);focusElements(localFocusNodes.value,localFocusEdges.value);}else if(type==='interface'){const edge=props.model.interfaces.find(e=>e.key===key);if(edge){localFocusNodes.value=[edge.source,edge.target];localFocusEdges.value=[key];focusElements(localFocusNodes.value,[key]);}}else if(type==='boundary'){const boundary=props.model.trust_boundaries.find(b=>b.key===key);if(boundary){localFocusNodes.value=props.model.components.filter(n=>boundary.component_keys.includes(n.key)||boundary.zone_keys.includes(n.zone)).map(n=>n.key);localFocusEdges.value=props.model.interfaces.filter(e=>localFocusNodes.value.includes(e.source)&&localFocusNodes.value.includes(e.target)).map(e=>e.key);fitBounds({x:boundary.x-35,y:boundary.y-35,width:boundary.width+70,height:boundary.height+70});}}else if(type==='conduit'){const conduit=props.model.conduits.find(c=>c.key===key);if(conduit){localFocusNodes.value=props.model.components.filter(n=>[conduit.source_zone,conduit.target_zone].includes(n.zone)).map(n=>n.key);localFocusEdges.value=props.model.interfaces.filter(e=>e.conduit_key===key).map(e=>e.key);focusElements(localFocusNodes.value,localFocusEdges.value);}}else{fit();}}
function focusRisk(id:string){const risk=props.riskItems.find(r=>r.id===id);if(!risk)return;activeRiskId.value=id;localFocusNodes.value=[];localFocusEdges.value=[];if(props.riskOverlay==='none')emit('overlay','inherent');if(risk.system_review?.instance_keys[0])select('component',risk.system_review.instance_keys[0]);nextTick(()=>focusElements(risk.system_review?.instance_keys??[],risk.system_review?.interface_keys??[]));}
function cycleRisk(direction:number){const risks=orderedRisks.value;if(!risks.length)return;const index=risks.findIndex(r=>r.id===activeRiskId.value);focusRisk(risks[(index+direction+risks.length)%risks.length].id);}
function clearFocus(){activeRiskId.value=null;localFocusNodes.value=[];localFocusEdges.value=[];emit('clear-focus');}
function navigateMinimap(event:PointerEvent){if(event.detail===2){clearFocus();fit();return;}const rect=(event.currentTarget as SVGSVGElement).getBoundingClientRect();if(!rect.width||!rect.height)return;const px=(event.clientX-rect.left)*220/rect.width,py=(event.clientY-rect.top)*130/rect.height;rememberView();viewport.x=extent.value.x+(px-5)/miniScale.value-viewport.width/2;viewport.y=extent.value.y+(py-5)/miniScale.value-viewport.height/2;}
function minimapKeyboard(event:KeyboardEvent){if(event.key==='Escape')keyboard(event);if(event.key==='Enter'){clearFocus();fit();}if(['ArrowLeft','ArrowRight','ArrowUp','ArrowDown'].includes(event.key)){event.preventDefault();viewport.x+=(event.key==='ArrowRight'?1:event.key==='ArrowLeft'?-1:0)*viewport.width*.1;viewport.y+=(event.key==='ArrowDown'?1:event.key==='ArrowUp'?-1:0)*viewport.height*.1;}}
function releaseSpace(event:KeyboardEvent){if(event.code==='Space')spaceDown.value=false;}
function resetPan(){spaceDown.value=false;}

const point = (node: ComponentInstance) => node.position ?? { x: 0, y: 0 };
const isSelected = (type: string, key: string) => props.selection?.type === type && props.selection?.key === key;
function world(event: {
    clientX: number;
    clientY: number;
}): ModelPoint { const rect = svg.value!.getBoundingClientRect(); return { x: viewport.x + (event.clientX - rect.left) * viewport.width / (rect.width || 1), y: viewport.y + (event.clientY - rect.top) * viewport.height / (rect.height || 1) }; }
function select(type: string, key: string) { emit('select', type, key); }
function region(type: string, key: string) { return (type === 'zone' ? props.model.zones : props.model.trust_boundaries).find(item => item.key === key)!; }
function capture(event: PointerEvent) { svg.value?.setPointerCapture?.(event.pointerId); }
function startNode(event: PointerEvent, key: string) { if (event.button === 1 || spaceDown.value || props.tool === 'pan') {
    startPan(event);
    return;
} select('component', key); if (props.tool.startsWith('connect:')) {
    port(key);
    return;
} if (props.readonly || props.tool === 'conduit')
    return; if (props.tool === 'pan') {
    startPan(event);
    return;
} emit('before-edit'); drag = { type: 'component', key, last: world(event), start: world(event), moved: false }; capture(event); }
function startRegion(event: PointerEvent, type: string, key: string) { if(spaceDown.value||event.button===1||props.tool==='pan'){startPan(event);return;} select(type, key); if (props.tool === 'conduit' && type === 'zone' && !props.readonly) {
    if (!connecting.value)
        connecting.value = key;
    else if (connecting.value !== key) {
        emit('conduit', connecting.value, key);
        connecting.value = null;
    }
    return;
} if (props.tool === 'pan') {
    startPan(event);
    return;
} if (props.readonly)
    return; emit('before-edit'); drag = { type, key, last: world(event), start: world(event), moved: false }; capture(event); }
function startResize(event: PointerEvent, type: string, key: string) { emit('before-edit'); drag = { type: `resize:${type}`, key, last: world(event), start: world(event), moved: false }; capture(event); }
function startPan(event: PointerEvent) { drag = { type: 'pan', key: '', last: { x: event.clientX, y: event.clientY }, start: { x: event.clientX, y: event.clientY }, moved: false }; capture(event); }
function backgroundDown(event: PointerEvent) { if (spaceDown.value || event.button === 1 || props.tool === 'pan' || event.target === svg.value || (event.target as Element).tagName === 'rect')
    startPan(event); }
function pointerMove(event: PointerEvent) {
    if (!drag)
        return;
    if (drag.type === 'pan') {
        const rect = svg.value!.getBoundingClientRect();
        viewport.x -= (event.clientX - drag.last.x) * viewport.width / (rect.width || 1);
        viewport.y -= (event.clientY - drag.last.y) * viewport.height / (rect.height || 1);
        drag.last = { x: event.clientX, y: event.clientY };
        return;
    }
    const now = world(event);
    const dx = now.x - drag.last.x, dy = now.y - drag.last.y;
    drag.last = now;
    drag.moved = true;
    if (drag.type === 'component') {
        const node = props.model.components.find(item => item.key === drag!.key)!;
        node.position = { x: point(node).x + dx, y: point(node).y + dy };
    }
    else if (drag.type.startsWith('resize:')) {
        const item = region(drag.type.split(':')[1], drag.key);
        item.width = Math.max(240, item.width + dx);
        item.height = Math.max(160, item.height + dy);
    }
    else {
        const item = region(drag.type, drag.key);
        item.x += dx;
        item.y += dy;
        if (drag.type === 'zone')
            props.model.components.filter(node => node.zone === drag!.key).forEach(node => { node.position = { x: point(node).x + dx, y: point(node).y + dy }; });
    }
}
function pointerUp() { if (drag && drag.type !== 'pan') {
    if (snap.value && drag.type === 'component') {
        const node = props.model.components.find(item => item.key === drag!.key);
        if (node?.position) {
            node.position.x = Math.round(node.position.x / 20) * 20;
            node.position.y = Math.round(node.position.y / 20) * 20;
        }
    }
    if (drag.type === 'component') {
        const node = props.model.components.find(item => item.key === drag!.key);
        if (node) {
            const p = point(node);
            const zone = props.model.zones.filter(z => p.x + NODE_WIDTH/2 >= z.x && p.x + NODE_WIDTH/2 <= z.x + z.width && p.y + NODE_HEIGHT/2 >= z.y && p.y + NODE_HEIGHT/2 <= z.y + z.height).sort((a, b) => a.width * a.height - b.width * b.height)[0];
            if (zone)
                node.zone = zone.key;
        }
    }
    emit('edit');
} drag = null; }
function port(key: string) { if (props.readonly)
    return; if (!connecting.value || props.tool === 'conduit') {
    connecting.value = key;
    if (!props.tool.startsWith('connect:'))
        emit('tool', 'connect:data');
}
else if (connecting.value !== key) {
    emit('connect', connecting.value, key, props.tool.split(':')[1] || 'data');
    connecting.value = null;
} }
function drop(event: DragEvent) { if (props.readonly)
    return; const kind = event.dataTransfer?.getData('application/crane-element'); if (kind)
    emit('add', kind, world(event)); }
function center(key: string): ModelPoint { const node = props.model.components.find(item => item.key === key); const p = node ? point(node) : { x: 0, y: 0 }; return { x: p.x + NODE_WIDTH / 2, y: p.y + NODE_HEIGHT / 2 }; }
function midpoint(source: string, target: string) { const a = center(source), b = center(target); return { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 }; }
function edgePath(source:string,target:string){return connectionGeometry(props.model,source,target).path;}
function conduitMidpoint(source:string,target:string) { const a=props.model.zones.find(zone=>zone.key===source), b=props.model.zones.find(zone=>zone.key===target); return a&&b?{x:(a.x+a.width/2+b.x+b.width/2)/2,y:(a.y+b.y)/2+26}:{x:0,y:0}; }
function conduitPath(source: string, target: string) { const a = props.model.zones.find(zone => zone.key === source), b = props.model.zones.find(zone => zone.key === target); return a && b ? `M ${a.x + a.width / 2} ${a.y + 26} L ${b.x + b.width / 2} ${b.y + 26}` : ''; }
const extent = computed(() => { const items = [...props.model.zones, ...props.model.trust_boundaries, ...props.model.components.map(node => ({ ...point(node), width: NODE_WIDTH, height: NODE_HEIGHT }))]; if (!items.length)
    return { x: 0, y: 0, width: 1200, height: 800 }; const x = Math.min(...items.map(item => item.x)) - 40, y = Math.min(...items.map(item => item.y)) - 50; return { x, y, width: Math.max(...items.map(item => item.x + item.width)) - x + (props.model.interfaces.some(e=>e.source===e.target)?160:40), height: Math.max(...items.map(item => item.y + item.height)) - y + 40 }; });
const miniScale=computed(()=>Math.min(210/extent.value.width,120/extent.value.height));
const miniTransform=computed(()=>`translate(5 5) scale(${miniScale.value}) translate(${-extent.value.x} ${-extent.value.y})`);
function fit(remember=true){fitBounds(extent.value,remember);}
function zoom(scale:number,anchor?:{x:number;y:number}){const u=anchor?.x??(explorerOpen.value ? .63 : .5),v=anchor?.y??.5;const width=Math.min(16000,Math.max(260,viewport.width/scale)),height=viewport.height*width/viewport.width;viewport.x+=(viewport.width-width)*u;viewport.y+=(viewport.height-height)*v;viewport.width=width;viewport.height=height;}
function wheel(event:WheelEvent){if(event.ctrlKey||event.metaKey){event.preventDefault();const rect=svg.value?.getBoundingClientRect();const anchor=rect?.width&&rect.height?{x:(event.clientX-rect.left)/rect.width,y:(event.clientY-rect.top)/rect.height}:undefined;zoom(event.deltaY<0?1.12:1/1.12,anchor);}}
function keyboard(event:KeyboardEvent){
    if(event.key==='Escape'){event.preventDefault();connecting.value=null;if(expanded.value)expanded.value=false;else clearFocus();emit('tool','select');return;}
    if(expanded.value&&event.key==='Tab'){
        const candidates=Array.from(shell.value?.querySelectorAll<HTMLElement>('button:not([disabled]),input,select,summary,[tabindex="0"]')??[]).filter(el=>el.getClientRects().length>0);
        const first=candidates[0],last=candidates.at(-1),active=document.activeElement;
        if(!first){event.preventDefault();shell.value?.focus();return;}
        if(event.shiftKey&&(active===first||active===shell.value)){event.preventDefault();last?.focus();return;}
        if(!event.shiftKey&&active===last){event.preventDefault();first.focus();return;}
    }
    if((event.target as Element).closest('input,textarea,select,button,summary'))return;
    if(event.code==='Space'){event.preventDefault();spaceDown.value=true;}
    if(event.key.toLowerCase()==='f'){event.preventDefault();clearFocus();fit();}
    if(['+','='].includes(event.key)){event.preventDefault();zoom(1.25);}
    if(event.key==='-'){event.preventDefault();zoom(1/1.25);}
 if ((event.key === 'Delete' || event.key === 'Backspace') && !props.readonly) {
    event.preventDefault();
    emit('delete');
} if (props.selection?.type === 'component' && !props.readonly && ['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown'].includes(event.key)) {
    event.preventDefault();
    const node = props.model.components.find(item => item.key === props.selection!.key)!;
    emit('before-edit');
    const amount = event.shiftKey ? 40 : 10;
    node.position = { x: point(node).x + (event.key === 'ArrowRight' ? amount : event.key === 'ArrowLeft' ? -amount : 0), y: point(node).y + (event.key === 'ArrowDown' ? amount : event.key === 'ArrowUp' ? -amount : 0) };
    emit('edit');
} }
function serializeSvg(){if(!svg.value)return '';const copy=svg.value.cloneNode(true) as SVGSVGElement;copy.setAttribute('xmlns','http://www.w3.org/2000/svg');copy.setAttribute('viewBox',`${extent.value.x} ${extent.value.y} ${extent.value.width} ${extent.value.height}`);copy.setAttribute('width',String(extent.value.width));copy.setAttribute('height',String(extent.value.height));copy.querySelectorAll(':scope > .graph-background').forEach(rect=>{for(const key of ['x','y','width','height'] as const)rect.setAttribute(key,String(extent.value[key]));});return new XMLSerializer().serializeToString(copy);}
function exportSvg(){const serialized=serializeSvg();if(!serialized)return;const url=URL.createObjectURL(new Blob([serialized],{type:'image/svg+xml'}));const link=document.createElement('a');link.href=url;link.download=`system-architecture-${effectiveTheme.value}.svg`;link.click();URL.revokeObjectURL(url);}
onMounted(async () => {
    rootTheme.value=document.documentElement.dataset.theme==='light'?'light':'dark';
    if(typeof MutationObserver!=='undefined'){themeObserver=new MutationObserver(()=>{rootTheme.value=document.documentElement.dataset.theme==='light'?'light':'dark';});themeObserver.observe(document.documentElement,{attributes:true,attributeFilter:['data-theme']});}
    window.addEventListener('keyup',releaseSpace);window.addEventListener('blur',resetPan);
    await nextTick(); fit(false); if (typeof ResizeObserver !== 'undefined') {
    resizeObserver = new ResizeObserver(() => { const rect = svg.value?.getBoundingClientRect(); if (rect?.width && rect.height){pixelWidth.value=rect.width;viewport.height = viewport.width * rect.height / rect.width;} });
    if (svg.value)
        resizeObserver.observe(svg.value);
} });
watch(expanded,(value)=>{if(value){previousFocus=document.activeElement as HTMLElement;nextTick(()=>shell.value?.focus());}else nextTick(()=>previousFocus?.isConnected&&previousFocus.focus());});
watch([explorerOpen,expanded],()=>nextTick(()=>{if(activeRisk.value)focusElements(activeRisk.value.system_review?.instance_keys??[],activeRisk.value.system_review?.interface_keys??[],false);else fit(false);}));
watch(()=>[props.highlightedNodes,props.highlightedInterfaces],()=>{activeRiskId.value=null;localFocusNodes.value=[];localFocusEdges.value=[];},{deep:true});
watch(()=>props.riskItems.map(r=>r.id).join('|'),()=>{if(activeRiskId.value&&!props.riskItems.some(r=>r.id===activeRiskId.value))activeRiskId.value=null;});
watch(explorerTab,()=>{explorerQuery.value='';});
watch(() => props.tool, (tool, old) => { if (['select', 'pan', 'conduit'].includes(tool) || old === 'conduit')
    connecting.value = null; });
watch(() => props.model.components.map(node => node.key).join('|'), () => { if (connecting.value && !props.model.components.some(node => node.key === connecting.value))
    connecting.value = null; });
onUnmounted(()=>{resizeObserver?.disconnect();themeObserver?.disconnect();window.removeEventListener('keyup',releaseSpace);window.removeEventListener('blur',resetPan);});
defineExpose({ fit, exportSvg, serializeSvg, focusNode, focusElements:focusPath, focusRisk, beginConnection: (key:string) => { connecting.value=key; } });
</script>


<style scoped>
.canvas-shell{position:relative;overflow:hidden;border:1px solid var(--graph-border);border-radius:16px;background:var(--graph-background);color:var(--graph-text);box-shadow:0 6px 24px #0f172a07;isolation:isolate}.canvas-shell.expanded{position:fixed;inset:16px;z-index:850;display:flex;flex-direction:column;box-shadow:0 0 0 100vmax #02061799}.canvas-shell.expanded .graph-stage{flex:1;min-height:0}.canvas-shell.expanded .diagram{height:100%;min-height:0}.canvas-tools{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:12px 14px;border-bottom:1px solid var(--graph-border);background:var(--graph-surface);position:relative;z-index:4;flex-wrap:wrap}.tool-cluster{display:flex;align-items:center;gap:5px;flex-wrap:wrap}.canvas-shell button{display:inline-flex;align-items:center;justify-content:center;gap:5px;border:1px solid transparent;border-radius:7px;padding:7px 9px;color:var(--graph-muted);background:transparent;cursor:pointer;font:inherit;font-size:11px;line-height:1.3}.canvas-shell button:hover{background:var(--graph-button);color:var(--graph-text)}.canvas-shell button.active,.canvas-shell button.chosen{color:var(--graph-focus);background:var(--graph-selected);border-color:var(--graph-border)}.canvas-shell button:focus-visible,summary:focus-visible,input:focus-visible{outline:2px solid var(--graph-focus);outline-offset:3px}.canvas-shell button:disabled{opacity:.35;cursor:not-allowed}.canvas-shell .risk-toggle{background:var(--graph-button);color:var(--graph-focus);font-weight:650}.risk-toggle small{font-size:10px;padding:1px 5px;background:var(--graph-surface);border-radius:5px}.tool-divider{height:22px;border-right:1px solid var(--graph-border);margin:0 5px}.zoom-value{color:var(--graph-muted);font-size:10px;min-width:34px;text-align:center}.view-options{position:relative;font-size:11px}.view-options summary{padding:7px 9px;cursor:pointer;list-style:none;border-radius:7px}.view-options summary:hover{background:var(--graph-button)}.view-options>div{position:absolute;right:0;top:34px;width:210px;background:var(--graph-surface);border:1px solid var(--graph-border);border-radius:10px;box-shadow:0 12px 30px #02061720;padding:10px}.view-options label{display:flex;align-items:center;gap:9px;padding:9px 5px;font-size:12px;color:var(--graph-text)}.view-options input{accent-color:var(--graph-focus)}.graph-stage{position:relative}.diagram{display:block;width:100%;height:min(75vh,900px);min-height:610px;touch-action:none;user-select:none}.asset{cursor:grab;outline:none}.asset:focus-visible :deep(.node-body){stroke:var(--graph-focus);stroke-width:3}.graph-edge{cursor:pointer;outline:none}.graph-edge:focus-visible .edge-line{stroke:var(--graph-focus);stroke-width:4}.graph-edge:hover .edge-line{stroke-width:3}.resize{cursor:nwse-resize}.minimap{position:absolute;width:170px;height:101px;right:14px;bottom:15px;border:1px solid var(--graph-border);border-radius:11px;cursor:crosshair;box-shadow:0 4px 16px #02061715}.canvas-legend{display:flex;align-items:center;gap:12px;flex-wrap:wrap;padding:9px 14px;background:var(--graph-surface);border-top:1px solid var(--graph-border);font-size:10px;color:var(--graph-muted)}.connection-filters{display:flex;gap:3px;flex-wrap:wrap}.connection-filters button{font-size:10px;padding:5px 7px;text-transform:capitalize}.connection-filters i,.explorer-item>i{display:inline-block;width:7px;height:7px;border-radius:50%;flex:none}.connection-filters .off{opacity:.35;text-decoration:line-through}.view-counter{margin-left:auto;white-space:nowrap}.canvas-shortcuts{font-size:9px}.graph-explorer{position:absolute;top:12px;left:12px;bottom:16px;width:240px;display:flex;flex-direction:column;background:var(--graph-surface);border:1px solid var(--graph-border);box-shadow:0 8px 26px #02061712;border-radius:12px;overflow:hidden;z-index:2}.explorer-heading{display:flex;align-items:center;justify-content:space-between;padding:11px 12px 4px}.explorer-heading strong{font-size:12px}.graph-explorer nav{display:flex;gap:3px;border-bottom:1px solid var(--graph-border);padding:5px 8px 9px}.graph-explorer nav button{flex:1;font-size:10px;padding:7px 4px}.graph-explorer nav small{opacity:.65;font-size:9px}.explorer-search{margin:12px 10px 4px;width:calc(100% - 20px);box-sizing:border-box;font:inherit;font-size:11px;color:var(--graph-text);background:var(--graph-background);border:1px solid var(--graph-border);border-radius:7px;padding:10px}.explorer-list{overflow:auto;min-height:0;padding:7px;flex:1}.canvas-shell .explorer-item{display:flex;text-align:left;justify-content:flex-start;align-items:center;width:100%;gap:10px;padding:11px 8px;margin:3px 0;border-radius:7px}.explorer-item>svg{width:24px;height:24px;flex:none;fill:none;stroke:currentColor;stroke-width:1.6;stroke-linecap:round;stroke-linejoin:round}.explorer-item>span{min-width:0;flex:1}.explorer-item strong{display:block;font-size:11px;font-weight:600;line-height:1.5}.explorer-item small{display:block;font-size:9px;color:var(--graph-muted);line-height:1.5;margin-top:3px}.explorer-footnote,.explorer-empty{font-size:10px;line-height:1.7;color:var(--graph-muted);padding:10px 12px;margin:0}.explorer-footnote{border-top:1px solid var(--graph-border)}.connection-hint{position:absolute;top:15px;left:50%;transform:translateX(-50%);padding:12px 15px;max-width:70%;border:1px solid var(--graph-focus);background:var(--graph-surface);color:var(--graph-text);border-radius:9px;box-shadow:0 6px 20px #02061715;font-size:12px;z-index:3}.risk-focus-card{position:absolute;bottom:14px;left:14px;width:min(470px,calc(100% - 210px));padding:15px 17px;border-radius:12px;border:1px solid var(--graph-border);background:var(--graph-surface);box-shadow:0 6px 24px #02061716;z-index:3}.graph-explorer~.risk-focus-card{left:268px;width:min(440px,calc(100% - 470px))}.focus-card-top{display:flex;align-items:center;justify-content:space-between;gap:10px;margin-bottom:8px}.focus-card-top>span{font-size:9px;letter-spacing:.07em;font-weight:750}.focus-card-top>div{display:flex;align-items:center;gap:3px}.focus-card-top small{font-size:10px;color:var(--graph-muted);white-space:nowrap}.risk-focus-card>strong{font-size:13px;line-height:1.5;display:block}.risk-focus-card p{font-size:11px;line-height:1.7;color:var(--graph-muted);display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;margin:8px 0}.risk-focus-card footer{display:flex;justify-content:space-between;align-items:center;gap:10px;font-size:9px;color:var(--graph-muted)}.risk-focus-card footer button{font-size:10px;color:var(--graph-focus);padding:5px 0}.focus-banner{position:absolute;bottom:16px;left:16px;padding:7px 10px;background:var(--graph-surface);border:1px solid var(--graph-border);border-radius:9px;display:flex;align-items:center;gap:14px;font-size:11px}.graph-explorer~.focus-banner{left:268px}@media(max-width:850px){.canvas-shortcuts{display:none}.graph-explorer~.risk-focus-card{left:268px;right:12px;width:auto;bottom:12px}.risk-focus-card p{display:none}.risk-focus-card footer>span{display:none}.risk-focus-card>strong{font-size:11px}.focus-card-top{flex-wrap:wrap;gap:3px}.minimap{width:130px;height:77px;bottom:140px}.graph-explorer{width:220px}.canvas-tools{padding:9px}.tool-cluster{gap:2px}}@media(max-width:600px){.canvas-shell.expanded{inset:4px}.graph-explorer{width:200px;bottom:155px}.graph-explorer~.risk-focus-card{left:12px;width:auto;right:12px}.risk-focus-card{width:auto;right:12px}.graph-explorer~.focus-banner{left:12px}.diagram{min-height:560px}.canvas-shell button{font-size:10px;padding:7px}.tool-divider,.zoom-value{display:none}.canvas-legend{gap:6px;padding:8px}.view-counter{font-size:9px}.minimap{width:105px;height:62px;bottom:150px}}@media(prefers-reduced-motion:reduce){.canvas-shell :deep(*){transition:none!important}}
</style>

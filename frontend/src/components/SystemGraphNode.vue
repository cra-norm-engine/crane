<template>
  <g
    class="graph-node"
    :data-kind="node.kind"
    :opacity="dimmed ? .22 : 1"
  >
    <title>{{ node.name }} · {{ node.kind }} · {{ node.key }}{{ risk ? ` · ${risk.count} linked risks · ${risk.level}`:'' }}</title>
    <path
      v-if="selected||highlighted"
      :d="shape"
      fill="none"
      :stroke="colors.focus"
      stroke-width="9"
      stroke-opacity=".2"
    />
    <path
      class="node-body"
      :d="shape"
      :fill="colors.node"
      :stroke="selected||highlighted?colors.focus:accent"
      :stroke-width="selected||highlighted?2.8:1.5"
      :stroke-dasharray="node.kind==='external'?'7 4':undefined"
      :filter="`url(#${shadowId})`"
    />
    <path
      v-if="node.kind==='datastore'"
      d="M0 16C0 37 216 37 216 16"
      fill="none"
      :stroke="accent"
      stroke-opacity=".35"
    />
    <g :transform="`translate(${iconX} ${node.kind==='datastore'?34:node.kind==='service'?30:18})`">
      <rect
        x="-5"
        y="-5"
        width="34"
        height="34"
        rx="8"
        :fill="accent"
        fill-opacity=".12"
      /><path
        :d="icon"
        fill="none"
        :stroke="accent"
        stroke-width="1.7"
        stroke-linecap="round"
        stroke-linejoin="round"
      />
    </g>
    <text
      :x="iconX+37"
      :y="node.kind==='datastore'?38:node.kind==='service'?35:23"
      :fill="accent"
      font-size="9"
      font-weight="700"
      letter-spacing="1"
    >
      {{ kindLabel }}
    </text>
    <text
      :x="iconX+37"
      :y="node.kind==='datastore'?53:node.kind==='service'?50:38"
      :fill="colors.muted"
      font-size="9"
    >
      {{ node.key.length>19?node.key.slice(0,17)+'…':node.key }}
    </text>
    <text
      :x="textX"
      :y="nameY"
      :fill="colors.text"
      font-size="12"
      font-weight="650"
    >
      <tspan
        v-for="(line,index) in lines"
        :key="index"
        :x="textX"
        :dy="index?15:0"
      >
        {{ line }}
      </tspan>
    </text>
    <text
      v-if="lines.length===1"
      :x="textX"
      :y="nameY+18"
      :fill="colors.muted"
      font-size="9"
    >
      {{ node.assessment_source_id?'◈ Assessment linked':((node.version||'').toLowerCase().startsWith('unknown')?'Version not specified':node.version||'Version not specified').slice(0,22) }}
    </text>
    <g
      v-if="risk&&overlay!=='none'"
      transform="translate(132 -9)"
    >
      <rect
        width="76"
        height="20"
        rx="6"
        :fill="riskColor(risk.level)"
      /><text
        x="38"
        y="13"
        fill="#ffffff"
        font-size="9"
        font-weight="700"
        text-anchor="middle"
      >
        {{ risk.level==='unknown'?'Unverified':risk.level }} · {{ risk.count }}
      </text><title>Highest linked {{ overlay }} rating. Unverified residual ratings remain unknown.</title>
    </g>
    <circle
      v-if="node.internet_exposed==='yes'"
      cx="196"
      cy="19"
      r="4"
      :fill="colors.types.external"
    >
      <title>Declared internet exposure</title>
    </circle>
    <g
      v-if="!readonly"
      class="node-ports"
    >
      <circle
        v-for="x in [0,216]"
        :key="x"
        :cx="x"
        cy="54"
        r="7"
        :fill="colors.surface"
        :stroke="accent"
        stroke-width="2"
        class="port"
        @pointerdown.stop="$emit('port')"
      >
        <title>Connect {{ node.name }}</title>
      </circle>
    </g>
  </g>
</template>
<script setup lang="ts">
import { computed } from 'vue';
import type { ComponentInstance } from '@/types/system-risk';
import { NODE_ICONS,NODE_SHAPES,riskColor,typeColor,GRAPH_THEMES } from '@/utils/system-graph';
import type { GraphTheme } from '@/utils/system-graph';
import { PALETTE } from '@/utils/system-modeler';
const props=defineProps<{node:ComponentInstance;theme:GraphTheme;selected:boolean;highlighted:boolean;dimmed:boolean;readonly:boolean;overlay:string;shadowId?:string;risk?:{level:string;count:number}}>();
defineEmits<{port:[]}>();
const colors=computed(()=>GRAPH_THEMES[props.theme]),accent=computed(()=>typeColor(props.node.kind,props.theme));
const shape=computed(()=>NODE_SHAPES[props.node.kind]??NODE_SHAPES.other),icon=computed(()=>NODE_ICONS[props.node.kind]??NODE_ICONS.other);
const kindLabel=computed(()=>PALETTE.find(p=>p.kind===props.node.kind)?.symbol??'ASSET');
const iconX=computed(()=>props.node.kind==='sensor'?28:props.node.kind==='actuator'?25:18);
const textX=computed(()=>props.node.kind==='sensor'?23:props.node.kind==='actuator'?22:16);
const nameY=computed(()=>props.node.kind==='service'?70:props.node.kind==='datastore'?78:62);
const lines=computed(()=>{const words=props.node.name.split(/\s+/);const result:string[]=[];let line='';for(const word of words){if((line+' '+word).trim().length>27&&line){result.push(line);line=word;}else line=(line+' '+word).trim();}if(line)result.push(line);const shown=result.slice(0,2).map(s=>s.length>29?s.slice(0,27)+'…':s);if(result.length>2)shown[1]=shown[1].slice(0,22)+'…';return shown;});
</script>
<style scoped>
.graph-node{font-family:system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;transition:opacity .16s}.node-body{transition:stroke .12s,fill .18s}.port{cursor:crosshair}.node-ports{opacity:.45}.graph-node:hover .node-ports,.graph-node:focus .node-ports{opacity:1}text{pointer-events:none}
</style>

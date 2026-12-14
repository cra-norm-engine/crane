<template>
  <ol v-if="visual.kind === 'chain'" class="visual-chain">
    <li v-for="(item, index) in visual.items" :key="index">{{ item }}</li>
  </ol>
  <template v-else-if="visual.kind === 'matrix'">
    <div class="matrix-scroll">
      <table class="risk-matrix">
        <caption>Likelihood × impact <span>Demo · ★ Replay example</span></caption>
        <thead><tr><th scope="col">Likelihood</th><th v-for="impact in impacts" :key="impact" scope="col">{{ impact }}</th></tr></thead>
        <tbody>
          <tr v-for="(likelihood, index) in likelihoods" :key="likelihood">
            <th scope="row">{{ likelihood }}</th>
            <td v-for="(impact, impactIndex) in impacts" :key="impact">
              <button
                class="matrix-cell" type="button"
                :class="visual.mode === 'estimation' ? levelClass((4 - index) * (impactIndex + 1)) : (4 - index) * (impactIndex + 1) > threshold ? 'needs-treatment' : 'acceptable'"
                :aria-label="`${likelihood} (${4 - index}) × ${impact} (${impactIndex + 1}) = ${(4 - index) * (impactIndex + 1)}`"
                :aria-pressed="selectedLikelihood === 4 - index && selectedImpact === impactIndex + 1"
                @click="selectedLikelihood = 4 - index; selectedImpact = impactIndex + 1"
              >{{ index === 1 && impactIndex === 2 ? '★ ' : '' }}{{ (4 - index) * (impactIndex + 1) }}</button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
    <template v-if="visual.mode === 'evaluation'">
      <label class="threshold">Acceptance threshold: <strong>{{ threshold }}</strong>
        <input v-model.number="threshold" type="range" min="1" max="15" aria-label="Illustrative acceptance threshold">
      </label>
      <div class="visual-result" role="status"><strong>{{ treatmentCount }} / 16 need treatment</strong><span>Score {{ selectedScore }} · {{ selectedScore > threshold ? 'Treat' : 'Accept with rationale' }}</span></div>
    </template>
    <template v-else>
      <div class="visual-result" role="status"><strong>{{ selectedScore }} · {{ levelName(selectedScore) }}</strong><span>{{ likelihoods[4 - selectedLikelihood] }} × {{ impacts[selectedImpact - 1] }}</span></div>
      <ul class="matrix-legend" aria-label="Illustrative risk levels"><li class="low">Low: 1–3</li><li class="medium">Medium: 4–6</li><li class="high">High: 7–9</li><li class="critical">Critical: 10–16</li></ul>
    </template>
  </template>
  <template v-else>
    <div class="treatment-ladder">
      <button v-for="(option, index) in riskTreatmentOptions" :key="option.title" type="button" :style="{ '--treatment-color': option.color, width: `${100 - index * 9}%` }" :aria-pressed="selectedTreatment === index" @click="selectedTreatment = index">{{ option.title }}</button>
    </div>
    <p class="visual-result" role="status">{{ treatmentSummaries[selectedTreatment] }}</p>
    <details :key="selectedTreatment" class="visual-details"><summary>Conditions</summary><p>{{ riskTreatmentOptions[selectedTreatment]!.description }}</p></details>
  </template>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue';
import { riskTreatmentOptions, type RiskWorkflowVisual } from '@/data/risk-workflow';

defineProps<{ visual: RiskWorkflowVisual }>();
const likelihoods = ['Almost certain', 'Likely', 'Possible', 'Rare'];
const impacts = ['Minor', 'Moderate', 'Major', 'Severe'];
const selectedLikelihood = ref(3);
const selectedImpact = ref(3);
const threshold = ref(6);
const selectedTreatment = ref(0);
const treatmentSummaries = [
  'Remove the risky component, interface or use.',
  'Reduce likelihood or impact, then reassess.',
  'Justify acceptance and disclose inherent risks.',
  'Document acceptable residual risk and communicate responsibilities.',
];
const selectedScore = computed(() => selectedLikelihood.value * selectedImpact.value);
const treatmentCount = computed(() => [1, 2, 3, 4].reduce((count, likelihood) => count + [1, 2, 3, 4].filter(impact => likelihood * impact > threshold.value).length, 0));
function levelClass(score: number): string { return score <= 3 ? 'low' : score <= 6 ? 'medium' : score <= 9 ? 'high' : 'critical'; }
function levelName(score: number): string { return score <= 3 ? 'Low' : score <= 6 ? 'Medium' : score <= 9 ? 'High' : 'Critical'; }
</script>

<style scoped>
.visual-chain { display: flex; flex-wrap: wrap; align-items: center; gap: .75rem 1.5rem; list-style: none; margin: 0; padding: 0; }
.visual-chain li { position: relative; border: 1px solid var(--step-color); border-radius: 2rem; padding: .35rem .75rem; background: color-mix(in srgb, var(--step-color) 12%, var(--color-surface)); }
.visual-chain li:not(:last-child)::after { content: '→'; position: absolute; right: -1.25rem; color: var(--color-text-muted); }
.visual-details { color: var(--color-text-muted); font-size: var(--ra-font-caption); margin-top: .75rem; }
.visual-details summary { cursor: pointer; }
.matrix-scroll { overflow-x: auto; }
.risk-matrix { border-spacing: 4px; width: 100%; min-width: 280px; table-layout: fixed; }
.risk-matrix caption { text-align: left; padding-bottom: .75rem; font-size: var(--ra-font-body); font-weight: 600; }
.risk-matrix caption span { display: block; font-size: var(--ra-font-caption); font-weight: 400; color: var(--color-text-muted); margin-top: .2rem; }
.risk-matrix th { font-size: var(--ra-font-caption); font-weight: 500; }
.risk-matrix th:first-child { width: 72px; }
.matrix-cell { width: 100%; min-height: 44px; border: 0; border-radius: .4rem; cursor: pointer; font: inherit; font-weight: 700; }
.matrix-cell:hover { filter: brightness(.96); }
.matrix-cell[aria-pressed=true] { outline: 2px solid var(--color-text); outline-offset: 1px; }
.low, .acceptable { background: #dcfce7; color: #14532d; }
.medium { background: #fef9c3; color: #713f12; }
.high { background: #ffedd5; color: #7c2d12; }
.critical, .needs-treatment { background: #fee2e2; color: #7f1d1d; }
.threshold { display: block; margin-top: 1rem; }
.threshold input { display: block; width: 100%; accent-color: var(--step-color); }
.visual-result { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: .4rem; margin: .75rem 0; padding: .75rem; background: var(--color-bg-secondary); border-radius: .5rem; font-size: var(--ra-font-body); }
.visual-result span { color: var(--color-text-muted); font-size: var(--ra-font-caption); }
.matrix-legend { display: flex; flex-wrap: wrap; gap: .5rem; list-style: none; padding: 0; }
.matrix-legend li { padding: .25rem .5rem; border-radius: .25rem; font-size: var(--ra-font-caption); }
.treatment-ladder { display: flex; flex-direction: column; gap: .5rem; }
.treatment-ladder button { padding: .75rem; border: 1px solid var(--color-border); border-left: 3px solid var(--treatment-color); border-radius: .5rem; background: color-mix(in srgb, var(--treatment-color) 10%, var(--color-surface)); font: inherit; font-weight: 600; text-align: left; color: var(--color-text); cursor: pointer; }
.treatment-ladder button[aria-pressed=true] { outline: 2px solid var(--color-text); outline-offset: 2px; }
</style>

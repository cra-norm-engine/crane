<template>
  <div class="expandable-text">
    <p :id="contentId" :class="{ 'is-expanded': expanded }">{{ displayedText }}</p>
    <button v-if="isLong" type="button" :aria-expanded="expanded" :aria-controls="contentId" :aria-label="`${expanded ? 'See less' : 'See more'}: ${label}`" @click="expanded = !expanded">
      {{ expanded ? 'See less' : 'See more' }}
    </button>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, useId, watch } from 'vue';

const props = defineProps<{ text?: string | null; label: string }>();
const contentId = useId();
const expanded = ref(false);
const content = computed(() => props.text?.trim() || '—');
const isLong = computed(() => content.value.length > 180);
const displayedText = computed(() => isLong.value && !expanded.value ? `${content.value.slice(0, 180).trimEnd()}…` : content.value);
watch(() => props.text, () => { expanded.value = false; });
</script>

<style scoped>
.expandable-text { min-width: 0; font-size: 13px; line-height: 1.5; overflow-wrap: anywhere; }
.expandable-text p { margin: 0; }
.expandable-text .is-expanded { white-space: pre-wrap; }
.expandable-text button { display: block; margin-top: 5px; padding: 3px 0; border: 0; background: none; color: var(--color-primary); font: inherit; font-size: 12px; font-weight: 600; cursor: pointer; }
.expandable-text button:hover { text-decoration: underline; }
.expandable-text button:focus-visible { outline: 2px solid var(--color-primary); outline-offset: 3px; border-radius: 2px; }
</style>

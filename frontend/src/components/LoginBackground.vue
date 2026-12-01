<template>
<div class="login-objects" aria-hidden="true">
      <svg ref="network" class="cyber-network" viewBox="0 0 1440 900" fill="none">
        <defs><marker id="login-flow-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="m2 1 6 4-6 4" /></marker></defs>
        <g class="network-scene">
          <g class="network-track"><path v-for="(edge, index) in edges" :key="index" :d="edge" /></g>
          <g class="network-packets"><path v-for="(edge, index) in edges" :key="index" class="network-packet" pathLength="1000" :d="edge" :style="packetStyles[index]" /></g>
          <g v-if="cursor" class="cursor-network">
            <path v-for="(edge, index) in cursorEdges" :key="index" :d="edge" />
            <circle :cx="cursor.x" :cy="cursor.y" r="4" class="cursor-core" />
            <circle :cx="cursor.x" :cy="cursor.y" r="14" class="cursor-ring" />
          </g>
          <foreignObject :x="positions[0].x" :y="positions[0].y" width="200" height="155"><div xmlns="http://www.w3.org/1999/xhtml" class="cyber-object cyber-sbom"><span class="cyber-kicker">SBOM</span><svg viewBox="0 0 120 62" fill="none"><path d="M60 14v16M20 45V30h80v15M60 30v15"/><rect x="46" y="2" width="28" height="16" rx="4"/><rect x="6" y="44" width="28" height="16" rx="4"/><rect x="46" y="44" width="28" height="16" rx="4"/><rect x="86" y="44" width="28" height="16" rx="4"/></svg><span class="cyber-code">Component inventory</span></div></foreignObject>
          <foreignObject :x="positions[1].x" :y="positions[1].y" width="220" height="110"><div xmlns="http://www.w3.org/1999/xhtml" class="cyber-object"><span class="cyber-kicker">Vulnerability</span><strong>CVE-20XX-0000</strong><span class="cyber-code">Match known vulnerabilities</span></div></foreignObject>
          <foreignObject :x="positions[2].x" :y="positions[2].y" width="220" height="130"><div xmlns="http://www.w3.org/1999/xhtml" class="cyber-object cyber-cvss"><span class="cyber-kicker">CVSS severity</span><div class="cyber-score"><strong>7.5</strong><span>HIGH</span></div><div class="cyber-meter"><i /><i /><i /><i /><i /><i /><i /><i /><i /><i /></div></div></foreignObject>
          <foreignObject :x="positions[3].x" :y="positions[3].y" width="200" height="130"><div xmlns="http://www.w3.org/1999/xhtml" class="cyber-object cyber-shield"><svg viewBox="0 0 48 48" fill="none"><path d="m24 4 15 6v11c0 11-15 22-15 22S9 32 9 21V10L24 4Z"/><path d="m17 23 5 5 10-11"/></svg><span class="cyber-kicker">Mitigation</span><span class="cyber-code">Resolve &amp; verify</span></div></foreignObject>
          <foreignObject :x="positions[4].x" :y="positions[4].y" width="210" height="100"><div xmlns="http://www.w3.org/1999/xhtml" class="cyber-object"><span class="cyber-kicker">Integrity check</span><strong>SHA-256</strong><span class="cyber-code">a3f8 · 09ce · 7b2d</span></div></foreignObject>
          <foreignObject :x="positions[5].x" :y="positions[5].y" width="210" height="100"><div xmlns="http://www.w3.org/1999/xhtml" class="cyber-object cyber-evidence"><span class="cyber-kicker">Release evidence</span><strong>Signed record</strong><span class="cyber-code">Traceable to the release</span></div></foreignObject>
        </g>
      </svg>
    </div>
</template>

<script setup lang="ts">
import { computed, onMounted, onBeforeUnmount, ref } from 'vue';

// Keep the sign-in area clear; random motion stays within the outer lanes.
const nodes = [
  { x: 90, y: 570, w: 200, h: 155 },
  { x: 80, y: 190, w: 220, h: 110 },
  { x: 1140, y: 185, w: 220, h: 130 },
  { x: 1150, y: 570, w: 200, h: 130 },
  { x: 80, y: 775, w: 210, h: 100 },
  { x: 1070, y: 775, w: 210, h: 100 },
].map(node => ({ ...node, x: node.x + (Math.random() - .5) * 28, y: node.y + (Math.random() - .5) * 24,
  phase: Math.random() * Math.PI * 2, speed: .55 + Math.random() * .55, sway: 15 + Math.random() * 18 }));
const packetStyles = Array.from({ length: 5 }, () => ({ animationDuration: `${4 + Math.random() * 5}s`, animationDelay: `${-Math.random() * 9}s` }));
const time = ref(0);
const network = ref<SVGSVGElement | null>(null);
const cursor = ref<{ x: number; y: number } | null>(null);
let pointerTarget: { x: number; y: number } | null = null;
function attraction(x: number, y: number): number {
  return cursor.value ? Math.max(-24, Math.min(24, (x - y) * .035)) : 0;
}
const positions = computed(() => nodes.map(node => ({ ...node,
  x: node.x + Math.sin(time.value * node.speed + node.phase) * node.sway + attraction(cursor.value?.x ?? 0, node.x + node.w / 2),
  y: node.y + Math.cos(time.value * node.speed * .73 + node.phase) * 14 + attraction(cursor.value?.y ?? 0, node.y + node.h / 2),
})));
const edges = computed(() => {
  const [sbom, cve, cvss, shield, hash, evidence] = positions.value;
  const top = 85;
  const bottom = 887;
  return [
    `M${sbom.x + sbom.w / 2} ${sbom.y} C${sbom.x + sbom.w / 2} ${sbom.y - 100} ${cve.x + cve.w / 2} ${cve.y + cve.h + 100} ${cve.x + cve.w / 2} ${cve.y + cve.h}`,
    `M${cve.x + cve.w} ${cve.y + cve.h / 2} C390 ${cve.y + cve.h / 2} 310 ${top} 440 ${top} H1000 C1130 ${top} 1050 ${cvss.y + cvss.h / 2} ${cvss.x} ${cvss.y + cvss.h / 2}`,
    `M${cvss.x + cvss.w / 2} ${cvss.y + cvss.h} C${cvss.x + cvss.w / 2} 420 ${shield.x + shield.w / 2} 470 ${shield.x + shield.w / 2} ${shield.y}`,
    `M${shield.x + shield.w / 2} ${shield.y + shield.h} C${shield.x + shield.w / 2} ${shield.y + shield.h + 40} ${evidence.x + evidence.w / 2} ${evidence.y - 40} ${evidence.x + evidence.w / 2} ${evidence.y}`,
    `M${hash.x + hash.w} ${hash.y + hash.h / 2} C370 ${hash.y + hash.h / 2} 320 ${bottom} 440 ${bottom} H940 C1040 ${bottom} 980 ${evidence.y + evidence.h / 2} ${evidence.x} ${evidence.y + evidence.h / 2}`,
  ];
});
const cursorEdges = computed(() => {
  const point = cursor.value;
  if (!point) return [];
  return positions.value.map(node => ({ x: node.x + node.w / 2, y: node.y + node.h / 2 }))
    .sort((a, b) => Math.hypot(a.x - point.x, a.y - point.y) - Math.hypot(b.x - point.x, b.y - point.y))
    .slice(0, 2).map(node => `M${node.x} ${node.y} Q${(node.x + point.x) / 2} ${point.y} ${point.x} ${point.y}`);
});
function followPointer(event: PointerEvent): void {
  if (motion.matches || event.pointerType === 'touch' || !network.value) return;
  const rect = network.value.getBoundingClientRect();
  const scale = Math.min(rect.width / 1440, rect.height / 900);
  if (!scale) return;
  const x = (event.clientX - rect.left - (rect.width - 1440 * scale) / 2) / scale;
  const y = (event.clientY - rect.top - (rect.height - 900 * scale) / 2) / scale;
  pointerTarget = x >= 0 && x <= 1440 && y >= 0 && y <= 900 ? { x, y } : null;
}
function releasePointer(): void { pointerTarget = null; cursor.value = null; }
function leaveWindow(event: PointerEvent): void { if (!event.relatedTarget) releasePointer(); }
let frame = 0;
let startedAt: number | undefined;
let motion: MediaQueryList;
function animate(now: number): void {
  startedAt ??= now;
  time.value = (now - startedAt) / 1000;
  if (pointerTarget) {
    const previous = cursor.value ?? pointerTarget;
    cursor.value = { x: previous.x + (pointerTarget.x - previous.x) * .15, y: previous.y + (pointerTarget.y - previous.y) * .15 };
  } else cursor.value = null;
  frame = requestAnimationFrame(animate);
}
function updateMotion(): void {
  cancelAnimationFrame(frame);
  if (motion.matches) releasePointer();
  if (!motion.matches) frame = requestAnimationFrame(animate);
}
onMounted(() => {
  motion = window.matchMedia('(prefers-reduced-motion: reduce)');
  motion.addEventListener('change', updateMotion);
  window.addEventListener('pointermove', followPointer, { passive: true });
  window.addEventListener('pointerout', leaveWindow);
  window.addEventListener('blur', releasePointer);
  updateMotion();
});
onBeforeUnmount(() => {
  cancelAnimationFrame(frame);
  motion?.removeEventListener('change', updateMotion);
  window.removeEventListener('pointermove', followPointer);
  window.removeEventListener('pointerout', leaveWindow);
  window.removeEventListener('blur', releasePointer);
});
</script>

<style scoped>
.login-objects { position: absolute; inset: 0; z-index: -1; overflow: hidden; pointer-events: none; user-select: none; }
.cyber-network { position: absolute; inset: 0; width: 100%; height: 100%; }
.cursor-network { stroke: var(--color-primary); stroke-width: 1; opacity: .5; }
.cursor-network path { stroke-dasharray: 4 7; }
.cursor-core { fill: var(--color-primary); }
.cursor-ring { opacity: .4; }
.network-track { stroke: var(--color-primary); stroke-width: 1; opacity: .35; marker-end: url(#login-flow-arrow); }
#login-flow-arrow path { stroke: var(--color-primary); stroke-width: 1.5; }
.network-packets { stroke: var(--color-primary); opacity: .65; }
.network-packet { stroke-dasharray: 24 976; stroke-linecap: round; stroke-width: 2; animation: network-transmit 5s linear infinite; }
@keyframes network-transmit { to { stroke-dashoffset: -1000; } }
.cyber-object { --cyber-accent: var(--color-primary); box-sizing: border-box; height: 100%; display: flex; flex-direction: column; justify-content: center; align-items: flex-start; gap: 10px; padding: 14px 18px; border: 1px solid color-mix(in srgb, var(--cyber-accent) 32%, transparent); border-radius: 12px; background: color-mix(in srgb, var(--cyber-accent) 4%, transparent); color: var(--cyber-accent); opacity: .72; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }
.cyber-kicker { font-size: 9px; font-weight: 500; text-transform: uppercase; letter-spacing: .1em; }
.cyber-object > strong { font-size: 16px; font-weight: 500; letter-spacing: .02em; }
.cyber-code { font-size: 9px; opacity: .75; }
.cyber-object svg { stroke: currentColor; stroke-width: 1.4; stroke-linecap: round; stroke-linejoin: round; }
.cyber-sbom { --cyber-accent: var(--color-info); }
.cyber-sbom svg { width: 120px; height: 62px; }
.cyber-cvss { --cyber-accent: var(--color-warning); }
.cyber-score { display: flex; align-items: center; gap: 14px; }
.cyber-score strong { font-size: 32px; font-weight: 500; line-height: 1; }
.cyber-score > span { font-size: 9px; letter-spacing: .08em; border: 1px solid currentColor; padding: 4px 6px; border-radius: 4px; }
.cyber-meter { display: flex; gap: 3px; }
.cyber-meter i { width: 9px; height: 4px; border-radius: 2px; background: currentColor; }
.cyber-meter i:nth-child(8) { opacity: .5; }
.cyber-meter i:nth-child(n+9) { opacity: .15; }
.cyber-shield { align-items: center; }
.cyber-shield svg { width: 44px; height: 44px; }
@media (max-width: 900px) { .cyber-network { opacity: .3; min-width: 1100px; width: 1100px; left: 50%; transform: translateX(-50%); } }
@media (prefers-reduced-motion: reduce) { .network-packet { animation: none; } .network-packet { stroke-dasharray: none; stroke-width: 1; opacity: .2; } }
</style>

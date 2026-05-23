<script setup lang="ts">
// Demand-Radar-Tabelle: Empfehlung je Produkt + Quadrant + Score.
import { computed } from "vue";
import type { RecommendationPayload } from "../types/api";

const props = defineProps<{
  recommendation: RecommendationPayload;
}>();

const itemsByTerm = computed(
  () => Object.fromEntries(props.recommendation.items.map((it) => [it.term, it])),
);

function scoreFor(term: string): number | string {
  return itemsByTerm.value[term]?.opportunity_score ?? "–";
}
function quadrantFor(term: string): string {
  return itemsByTerm.value[term]?.quadrant ?? "";
}
function quadClass(quadrant: string): string {
  if (quadrant.startsWith("Star")) return "q-star";
  if (quadrant.startsWith("Cash Cow")) return "q-cash";
  if (quadrant.startsWith("Wette")) return "q-bet";
  return "q-drop";
}
function actionClass(action: string): string {
  return `a-${action}`;
}
</script>

<template>
  <section class="card">
    <h2>Geschäftsempfehlung (Demand Radar)</h2>
    <p class="summary">{{ recommendation.strategy }}</p>
    <table>
      <thead>
        <tr>
          <th>Produkt</th><th>Empfehlung</th><th>Score</th><th>Einordnung</th><th>Begründung</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="(a, i) in recommendation.actions" :key="i">
          <td>{{ a.term }}</td>
          <td><span class="action" :class="actionClass(a.action)">{{ a.action }}</span></td>
          <td>{{ scoreFor(a.term) }}</td>
          <td><span class="badge" :class="quadClass(quadrantFor(a.term))">{{ quadrantFor(a.term) }}</span></td>
          <td class="reason">{{ a.reason }}</td>
        </tr>
      </tbody>
    </table>
    <p class="source">Quelle: {{ recommendation.source }} · Stand {{ recommendation.generated_for }}</p>
  </section>
</template>

<style scoped>
.card {
  background: #fff;
  border: 1px solid #e5e7eb;
  border-radius: 12px;
  padding: 1.25rem 1.5rem;
  margin-top: 1.5rem;
}
.summary { font-weight: 600; }
.source { color: #9ca3af; font-size: 0.8rem; }
.reason { color: #4b5563; font-size: 0.85rem; }
.badge, .action {
  display: inline-block;
  padding: 0.1rem 0.5rem;
  border-radius: 999px;
  font-size: 0.78rem;
  font-weight: 600;
  white-space: nowrap;
}
.q-star { background: #dcfce7; color: #166534; }
.q-cash { background: #dbeafe; color: #1e40af; }
.q-bet { background: #ffedd5; color: #9a3412; }
.q-drop { background: #f3f4f6; color: #6b7280; }
.a-pushen { background: #16a34a; color: #fff; }
.a-halten { background: #2563eb; color: #fff; }
.a-testen { background: #f59e0b; color: #fff; }
.a-auslisten { background: #9ca3af; color: #fff; }
table { width: 100%; border-collapse: collapse; }
th, td { text-align: left; padding: 0.4rem 0.6rem; border-bottom: 1px solid #f0f0f0; }
</style>

<script setup lang="ts">
// Suchanfragen-Insights je Begriff: Top-/Rising-Queries (Data Service) plus
// KI-gestuetzte qualitative Interpretation (AI Service). Der/die Nutzer:in
// waehlt einen Begriff im Dropdown; Daten werden bei Wechsel neu geladen.
import { ref, watch } from "vue";
import { useApi } from "../composables/useApi";
import type { InsightsPayload, RelatedQueriesPayload } from "../types/api";

const props = defineProps<{
  terms: string[];
}>();

const api = useApi();

const selectedTerm = ref<string>(props.terms[0] ?? "");
const related = ref<RelatedQueriesPayload | null>(null);
const insights = ref<InsightsPayload | null>(null);
const loading = ref(false);
const error = ref<string | null>(null);

async function load(term: string) {
  if (!term) return;
  loading.value = true;
  error.value = null;
  related.value = null;
  insights.value = null;
  try {
    const [r, i] = await Promise.all([
      api.fetchRelated(term),
      api.fetchInsights(term),
    ]);
    related.value = r;
    insights.value = i;
  } catch (e: unknown) {
    error.value =
      e instanceof Error ? e.message : "Insights konnten nicht geladen werden.";
  } finally {
    loading.value = false;
  }
}

watch(selectedTerm, (t) => load(t), { immediate: true });
</script>

<template>
  <section class="card">
    <header class="head">
      <h2>Suchanfragen-Insights</h2>
      <label>
        Begriff:
        <select v-model="selectedTerm">
          <option v-for="t in terms" :key="t" :value="t">{{ t }}</option>
        </select>
      </label>
    </header>

    <p v-if="loading" class="hint">Lade Insights …</p>
    <p v-if="error" class="error">Fehler: {{ error }}</p>

    <div v-if="!loading && !error && related" class="grid">
      <div>
        <h3>Top-Suchanfragen</h3>
        <table>
          <thead>
            <tr><th>Suchanfrage</th><th class="num">Interesse</th></tr>
          </thead>
          <tbody>
            <tr v-for="q in related.top" :key="'t-' + q.query">
              <td>{{ q.query }}</td>
              <td class="num">{{ q.interest }}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <div>
        <h3>Steigende Suchanfragen</h3>
        <table>
          <thead>
            <tr><th>Suchanfrage</th><th class="num">Steigerung</th></tr>
          </thead>
          <tbody>
            <tr v-for="q in related.rising" :key="'r-' + q.query">
              <td>{{ q.query }}</td>
              <td class="num">
                <span v-if="q.breakout" class="badge breakout">Breakout</span>
                <span v-else>{{ q.increase_pct?.toFixed(0) }}%</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <div v-if="!loading && !error && insights" class="insights">
      <h3>KI-Insight</h3>
      <p class="summary">{{ insights.summary }}</p>

      <div v-if="insights.brand_focus.length" class="row">
        <strong>Marken:</strong>
        <span
          v-for="b in insights.brand_focus"
          :key="b.brand"
          class="chip brand"
          :title="b.evidence.join(' · ')"
        >{{ b.brand }}</span>
      </div>

      <div v-if="insights.retailer_focus.length" class="row">
        <strong>Handel:</strong>
        <span
          v-for="r in insights.retailer_focus"
          :key="r"
          class="chip retailer"
        >{{ r }}</span>
      </div>

      <div v-if="insights.recipe_demand" class="row">
        <span class="chip recipe">Rezept-/DIY-Nachfrage erkennbar</span>
      </div>

      <div v-if="insights.breakout_themes.length" class="row">
        <strong>Aufkommend:</strong>
        <span
          v-for="t in insights.breakout_themes"
          :key="t"
          class="chip breakout"
        >{{ t }}</span>
      </div>

      <p class="source">Quelle: {{ insights.source }}</p>
    </div>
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
.head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.5rem;
}
.head h2 { margin: 0; }
.head select { margin-left: 0.4rem; padding: 0.2rem 0.4rem; }
.hint { color: #6b7280; font-size: 0.85rem; }
.error { color: #dc2626; }
.grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 1.25rem;
  margin-top: 0.75rem;
}
@media (max-width: 640px) {
  .grid { grid-template-columns: 1fr; }
}
h3 { font-size: 0.95rem; margin: 0.5rem 0; }
table { width: 100%; border-collapse: collapse; font-size: 0.88rem; }
th, td { text-align: left; padding: 0.3rem 0.5rem; border-bottom: 1px solid #f0f0f0; }
.num { text-align: right; white-space: nowrap; }
.insights { margin-top: 1rem; padding-top: 0.75rem; border-top: 1px dashed #e5e7eb; }
.summary { font-weight: 600; color: #1f2937; }
.row { margin: 0.4rem 0; display: flex; flex-wrap: wrap; align-items: center; gap: 0.4rem; }
.row strong { color: #4b5563; font-size: 0.85rem; }
.chip {
  display: inline-block;
  padding: 0.1rem 0.55rem;
  border-radius: 999px;
  font-size: 0.78rem;
  font-weight: 600;
  white-space: nowrap;
}
.chip.brand { background: #ede9fe; color: #5b21b6; }
.chip.retailer { background: #dbeafe; color: #1e40af; }
.chip.recipe { background: #fef3c7; color: #92400e; }
.chip.breakout, .badge.breakout { background: #fee2e2; color: #991b1b; }
.source { color: #9ca3af; font-size: 0.8rem; margin-top: 0.5rem; }
</style>

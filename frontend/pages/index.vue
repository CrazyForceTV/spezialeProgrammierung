<script setup lang="ts">
// Dashboard: laedt Zeitreihe + Ranking (Data Service) und die Interpretation
// (AI Service) ueber HTTP und stellt zwei Visualisierungen sowie die
// AI-Aussagen und eine Kennzahlen-Tabelle dar.
import { onMounted, ref } from "vue";
import DayAnalysisCard from "../components/DayAnalysisCard.vue";
import DemandRadarTable from "../components/DemandRadarTable.vue";
import LineChart from "../components/LineChart.vue";
import MetricsTable from "../components/MetricsTable.vue";
import RankingChart from "../components/RankingChart.vue";
import RelatedQueriesPanel from "../components/RelatedQueriesPanel.vue";
import { useApi } from "../composables/useApi";
import type {
  DayAnalysisPayload,
  DaySelection,
  MetricsPayload,
  RecommendationPayload,
  SeriesPayload,
} from "../types/api";

const api = useApi();

const series = ref<SeriesPayload | null>(null);
const metrics = ref<MetricsPayload | null>(null);
const ai = ref<RecommendationPayload | null>(null);
const error = ref<string | null>(null);
const loading = ref(true);

const dayAnalysis = ref<DayAnalysisPayload | null>(null);
const dayLoading = ref(false);
const dayError = ref<string | null>(null);

async function onSelectDay(sel: DaySelection) {
  dayLoading.value = true;
  dayError.value = null;
  dayAnalysis.value = null;
  try {
    dayAnalysis.value = await api.fetchDayAnalysis(sel.term, sel.date);
  } catch (e: unknown) {
    dayError.value = e instanceof Error ? e.message : "Tagesanalyse fehlgeschlagen.";
  } finally {
    dayLoading.value = false;
  }
}

onMounted(async () => {
  try {
    const [s, m, a] = await Promise.all([
      api.fetchSeries(),
      api.fetchMetrics(),
      api.fetchRecommendation(),
    ]);
    series.value = s;
    metrics.value = m;
    ai.value = a;
  } catch (e: unknown) {
    error.value = e instanceof Error ? e.message : "Daten konnten nicht geladen werden.";
  } finally {
    loading.value = false;
  }
});
</script>

<template>
  <main class="page">
    <header>
      <h1>Cold Drinks — Google Trends Analyse (DE)</h1>
      <p class="sub">
        Suchinteresse der letzten 30 Tage. Werte sind relativ (0–100).
      </p>
    </header>

    <p v-if="loading">Lade Daten …</p>
    <p v-if="error" class="error">Fehler: {{ error }}</p>

    <template v-if="!loading && !error && series && metrics && ai">
      <section class="card">
        <h2>Zeitverlauf</h2>
        <p class="hint">Tipp: Klicke auf einen Punkt der Linie für eine KI-Tagesanalyse.</p>
        <LineChart :dates="series.dates" :series="series.series" @select="onSelectDay" />
      </section>

      <DayAnalysisCard
        :analysis="dayAnalysis"
        :loading="dayLoading"
        :error="dayError"
      />

      <section class="card">
        <h2>Ranking nach Interesse</h2>
        <RankingChart :ranking="metrics.ranking" />
      </section>

      <DemandRadarTable :recommendation="ai" />

      <RelatedQueriesPanel :terms="metrics.terms" />

      <MetricsTable :metrics="metrics" />
    </template>
  </main>
</template>

<style scoped>
.page {
  max-width: 900px;
  margin: 0 auto;
  padding: 2rem 1rem;
  font-family: system-ui, sans-serif;
  color: #1f2937;
}
h1 { font-size: 1.6rem; margin-bottom: 0.25rem; }
.sub { color: #6b7280; margin-top: 0; }
.card {
  background: #fff;
  border: 1px solid #e5e7eb;
  border-radius: 12px;
  padding: 1.25rem 1.5rem;
  margin-top: 1.5rem;
}
.hint { color: #6b7280; font-size: 0.85rem; margin-top: 0; }
.error { color: #dc2626; }
</style>

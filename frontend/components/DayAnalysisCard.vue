<script setup lang="ts">
// Tagesanalyse-Block: zeigt die vom AI-Service zurueckgelieferte Erklaerung
// fuer einen vom Nutzer angeklickten Datenpunkt.
import type { DayAnalysisPayload } from "../types/api";

defineProps<{
  analysis: DayAnalysisPayload | null;
  loading: boolean;
  error: string | null;
}>();
</script>

<template>
  <section class="card day-card">
    <h2>Tagesanalyse (KI)</h2>
    <p v-if="!analysis && !loading && !error" class="muted">
      Noch kein Tag ausgewählt — klicke oben auf einen Datenpunkt.
    </p>
    <p v-if="loading">Analysiere ausgewählten Tag …</p>
    <p v-if="error" class="error">Fehler: {{ error }}</p>
    <template v-if="analysis && !loading">
      <p class="day-head">
        <strong>{{ analysis.term }}</strong> am
        <strong>{{ analysis.date }}</strong>
        ({{ analysis.context.weekday }}) — Wert
        <strong>{{ analysis.context.value }}</strong>/100
        <span v-if="analysis.context.is_peak" class="peak">★ Monats-Peak</span>
      </p>
      <p class="summary">{{ analysis.explanation }}</p>
      <ul>
        <li v-for="(f, i) in analysis.factors" :key="i">{{ f }}</li>
      </ul>
      <p class="source">Quelle: {{ analysis.source }}</p>
    </template>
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
.day-card { border-color: #c7d2fe; }
.summary { font-weight: 600; }
.source { color: #9ca3af; font-size: 0.8rem; }
.error { color: #dc2626; }
.muted { color: #9ca3af; }
.day-head { margin-top: 0; }
.peak { color: #d97706; font-weight: 600; margin-left: 0.5rem; }
</style>

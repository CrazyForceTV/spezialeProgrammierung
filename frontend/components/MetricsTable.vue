<script setup lang="ts">
// Kennzahlen-Tabelle: Mean, Peak, Trend je Begriff (Begleit-Tabelle zum Chart).
import type { MetricsPayload } from "../types/api";

defineProps<{
  metrics: MetricsPayload;
}>();
</script>

<template>
  <section class="card">
    <h2>Kennzahlen</h2>
    <table>
      <thead>
        <tr><th>Begriff</th><th>Mean</th><th>Peak</th><th>am</th><th>Trend</th></tr>
      </thead>
      <tbody>
        <tr v-for="term in metrics.terms" :key="term">
          <td>{{ term }}</td>
          <td>{{ metrics.metrics[term].mean }}</td>
          <td>{{ metrics.metrics[term].peak.value }}</td>
          <td>{{ metrics.metrics[term].peak.date }}</td>
          <td>{{ metrics.metrics[term].trend.direction }}</td>
        </tr>
      </tbody>
    </table>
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
table { width: 100%; border-collapse: collapse; }
th, td { text-align: left; padding: 0.4rem 0.6rem; border-bottom: 1px solid #f0f0f0; }
</style>

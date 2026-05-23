<script setup lang="ts">
// Visualisierung 2: Ranking nach durchschnittlichem Interesse (Bar Chart).
import { computed } from "vue";
import {
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Legend,
  LinearScale,
  Title,
  Tooltip,
} from "chart.js";
import { Bar } from "vue-chartjs";
import type { RankingEntry } from "../types/api";

ChartJS.register(CategoryScale, LinearScale, BarElement, Title, Tooltip, Legend);

const props = defineProps<{
  ranking: RankingEntry[];
}>();

const chartData = computed(() => ({
  labels: props.ranking.map((r) => r.term),
  datasets: [
    {
      label: "Durchschnittliches Interesse (Mean)",
      data: props.ranking.map((r) => r.mean),
      backgroundColor: "#2563eb",
    },
  ],
}));

const chartOptions = {
  responsive: true,
  maintainAspectRatio: false,
  indexAxis: "y" as const,
  scales: { x: { beginAtZero: true, max: 100 } },
  plugins: { legend: { display: false } },
};
</script>

<template>
  <div class="chart-box">
    <Bar :data="chartData" :options="chartOptions" />
  </div>
</template>

<style scoped>
.chart-box {
  height: 320px;
}
</style>

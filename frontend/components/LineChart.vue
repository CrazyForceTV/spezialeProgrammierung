<script setup lang="ts">
// Visualisierung 1: Zeitverlauf (Line Chart) zum Vergleich aller Begriffe.
import { computed } from "vue";
import {
  CategoryScale,
  Chart as ChartJS,
  Legend,
  LinearScale,
  LineElement,
  PointElement,
  Title,
  Tooltip,
} from "chart.js";
import { Line } from "vue-chartjs";
import type { DaySelection } from "../types/api";

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
);

const props = defineProps<{
  dates: string[];
  series: Record<string, number[]>;
}>();

const emit = defineEmits<{
  select: [DaySelection];
}>();

const palette = ["#2563eb", "#16a34a", "#dc2626", "#9333ea", "#f59e0b"];

const terms = computed(() => Object.keys(props.series));

const chartData = computed(() => ({
  labels: props.dates,
  datasets: Object.entries(props.series).map(([term, values], i) => ({
    label: term,
    data: values,
    borderColor: palette[i % palette.length],
    backgroundColor: palette[i % palette.length],
    tension: 0.3,
    pointRadius: 0,
    pointHoverRadius: 5,
    pointHitRadius: 10,
    borderWidth: 2,
  })),
}));

interface ChartClickPoint {
  datasetIndex: number;
  index: number;
}

const chartOptions = {
  responsive: true,
  maintainAspectRatio: false,
  interaction: { mode: "index" as const, intersect: false },
  scales: { y: { beginAtZero: true, max: 100 } },
  plugins: { legend: { position: "bottom" as const } },
  onClick(event: unknown, _elements: unknown, chart: {
    getElementsAtEventForMode: (
      e: unknown,
      mode: string,
      opts: { intersect: boolean },
      useFinalPosition: boolean,
    ) => ChartClickPoint[];
  }) {
    const points = chart.getElementsAtEventForMode(
      event,
      "nearest",
      { intersect: true },
      false,
    );
    if (!points.length) return;
    const { datasetIndex, index } = points[0];
    const term = terms.value[datasetIndex];
    emit("select", {
      term,
      date: props.dates[index],
      value: props.series[term][index],
    });
  },
  onHover(event: { native?: { target?: HTMLElement } }, elements: unknown[]) {
    const target = event?.native?.target;
    if (target) target.style.cursor = elements.length ? "pointer" : "default";
  },
};
</script>

<template>
  <div class="chart-box">
    <Line :data="chartData" :options="chartOptions" />
  </div>
</template>

<style scoped>
.chart-box {
  height: 360px;
}
</style>

import { mount } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";

// Chart.js und vue-chartjs sind in einem Vitest-Lauf ueberfluessig (kein DOM-Render
// fuer die Tests noetig); wir stubben den Bar-Wrapper auf ein leeres Div.
vi.mock("vue-chartjs", () => ({
  Bar: { name: "Bar", props: ["data", "options"], template: "<div />" },
}));
vi.mock("chart.js", () => ({
  Chart: { register: vi.fn() },
  CategoryScale: {},
  LinearScale: {},
  BarElement: {},
  Title: {},
  Tooltip: {},
  Legend: {},
}));

import RankingChart from "../components/RankingChart.vue";

describe("RankingChart", () => {
  it("mappt ranking-Prop auf chartData.labels", () => {
    const ranking = [
      { term: "Eistee", mean: 61.47 },
      { term: "Energy Drink", mean: 44.47 },
    ];
    const wrapper = mount(RankingChart, { props: { ranking } });
    const bar = wrapper.findComponent({ name: "Bar" });
    expect(bar.exists()).toBe(true);
    expect(bar.props("data").labels).toEqual(["Eistee", "Energy Drink"]);
    expect(bar.props("data").datasets[0].data).toEqual([61.47, 44.47]);
  });
});

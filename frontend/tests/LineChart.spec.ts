import { mount } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";

vi.mock("vue-chartjs", () => ({
  Line: { name: "Line", props: ["data", "options"], template: "<div />" },
}));
vi.mock("chart.js", () => ({
  Chart: { register: vi.fn() },
  CategoryScale: {},
  LinearScale: {},
  PointElement: {},
  LineElement: {},
  Title: {},
  Tooltip: {},
  Legend: {},
}));

import LineChart from "../components/LineChart.vue";

describe("LineChart", () => {
  const dates = ["2026-05-01", "2026-05-02", "2026-05-03"];
  const series = {
    Eistee: [80, 100, 90],
    "Energy Drink": [40, 45, 42],
  };

  it("baut chartData aus dates+series", () => {
    const wrapper = mount(LineChart, { props: { dates, series } });
    const chart = wrapper.findComponent({ name: "Line" });
    expect(chart.props("data").labels).toEqual(dates);
    expect(chart.props("data").datasets).toHaveLength(2);
    expect(chart.props("data").datasets[0].label).toBe("Eistee");
  });

  it("emittiert select-Event mit term+date+value bei Klick", () => {
    const wrapper = mount(LineChart, { props: { dates, series } });
    const chart = wrapper.findComponent({ name: "Line" });
    // Simulierter Klick: Chart.js liefert datasetIndex+index zurueck.
    const fakeChart = {
      getElementsAtEventForMode: () => [{ datasetIndex: 0, index: 1 }],
    };
    chart.props("options").onClick(null, [], fakeChart);

    const emitted = wrapper.emitted("select");
    expect(emitted).toBeTruthy();
    expect(emitted![0][0]).toEqual({ term: "Eistee", date: "2026-05-02", value: 100 });
  });
});

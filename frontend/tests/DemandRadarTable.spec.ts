import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";

import DemandRadarTable from "../components/DemandRadarTable.vue";
import type { RecommendationPayload } from "../types/api";

const recommendation: RecommendationPayload = {
  generated_for: "2026-05-21",
  source: "rule-based",
  strategy: "Eistee aktiv pushen.",
  items: [
    {
      term: "Eistee",
      level7: 70,
      momentum: "steigend",
      slope: 0.8,
      volatility: 12,
      opportunity_score: 60,
      quadrant: "Star — jetzt pushen",
    },
    {
      term: "Cold Brew Kaffee",
      level7: 2,
      momentum: "stabil",
      slope: 0,
      volatility: 1,
      opportunity_score: 5,
      quadrant: "Auslisten/Beobachten",
    },
  ],
  actions: [
    { term: "Eistee", action: "pushen", reason: "Score 60 hoch" },
    { term: "Cold Brew Kaffee", action: "auslisten", reason: "Score 5 zu niedrig" },
  ],
};

describe("DemandRadarTable", () => {
  it("rendert eine Zeile pro action", () => {
    const wrapper = mount(DemandRadarTable, { props: { recommendation } });
    expect(wrapper.findAll("tbody tr")).toHaveLength(2);
  });

  it("ordnet Quadranten den richtigen CSS-Klassen zu", () => {
    const wrapper = mount(DemandRadarTable, { props: { recommendation } });
    const badges = wrapper.findAll(".badge");
    expect(badges[0].classes()).toContain("q-star");
    expect(badges[1].classes()).toContain("q-drop");
  });

  it("ordnet Aktionen den richtigen CSS-Klassen zu", () => {
    const wrapper = mount(DemandRadarTable, { props: { recommendation } });
    const actions = wrapper.findAll(".action");
    expect(actions[0].classes()).toContain("a-pushen");
    expect(actions[1].classes()).toContain("a-auslisten");
  });

  it("zeigt Score-Wert aus items an", () => {
    const wrapper = mount(DemandRadarTable, { props: { recommendation } });
    expect(wrapper.text()).toContain("60");
  });
});

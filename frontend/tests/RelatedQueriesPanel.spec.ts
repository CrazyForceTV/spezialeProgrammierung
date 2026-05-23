import { flushPromises, mount } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";

import type { InsightsPayload, RelatedQueriesPayload } from "../types/api";

const related: RelatedQueriesPayload = {
  term: "Eistee",
  top: [
    { query: "pfanner eistee", interest: 100, increase_pct: -10, breakout: false },
    { query: "lipton eistee", interest: 60, increase_pct: -10, breakout: false },
  ],
  rising: [
    { query: "protein eistee", interest: 14, increase_pct: null, breakout: true },
    { query: "italienischer eistee", interest: 5, increase_pct: null, breakout: true },
  ],
};

const insights: InsightsPayload = {
  term: "Eistee",
  brand_focus: [
    { brand: "Pfanner", evidence: ["pfanner eistee"] },
    { brand: "Lipton", evidence: ["lipton eistee"] },
  ],
  retailer_focus: ["Lidl"],
  recipe_demand: true,
  breakout_themes: ["protein eistee"],
  summary: "Markenprägend bei 'Eistee' sind Pfanner, Lipton.",
  source: "rule-based",
  cached: false,
};

vi.mock("../composables/useApi", () => ({
  useApi: () => ({
    fetchRelated: vi.fn().mockResolvedValue(related),
    fetchInsights: vi.fn().mockResolvedValue(insights),
  }),
}));

import RelatedQueriesPanel from "../components/RelatedQueriesPanel.vue";

describe("RelatedQueriesPanel", () => {
  it("rendert Top- und Rising-Queries sowie Marken-Chips nach dem Laden", async () => {
    const wrapper = mount(RelatedQueriesPanel, {
      props: { terms: ["Eistee", "Energy Drink"] },
    });
    await flushPromises();

    const text = wrapper.text();
    expect(text).toContain("pfanner eistee");
    expect(text).toContain("protein eistee");
    expect(text).toContain("Pfanner");
    expect(text).toContain("Lipton");
    expect(text).toContain("Lidl");
  });

  it("kennzeichnet Breakout-Eintraege als Badge", async () => {
    const wrapper = mount(RelatedQueriesPanel, { props: { terms: ["Eistee"] } });
    await flushPromises();

    expect(wrapper.findAll(".badge.breakout").length).toBeGreaterThan(0);
  });

  it("zeigt Rezept-Bedarf als Chip an", async () => {
    const wrapper = mount(RelatedQueriesPanel, { props: { terms: ["Eistee"] } });
    await flushPromises();

    expect(wrapper.text()).toContain("Rezept-/DIY-Nachfrage");
  });

  it("rendert ein Dropdown mit allen uebergebenen Termen", async () => {
    const wrapper = mount(RelatedQueriesPanel, {
      props: { terms: ["Eistee", "Energy Drink"] },
    });
    await flushPromises();

    const options = wrapper.findAll("option");
    expect(options).toHaveLength(2);
    expect(options[1].text()).toBe("Energy Drink");
  });
});

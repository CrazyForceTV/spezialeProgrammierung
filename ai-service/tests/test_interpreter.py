"""Unit-Tests fuer die regelbasierte Interpretation (Fallback ohne OpenAI)."""

from __future__ import annotations

from app.interpreter import (
    QUADRANT_ACTION,
    _day_rule_based,
    _insights_rule_based,
    _recommend_rule_based,
    insights,
    interpret_day,
    recommend,
    top_brands_for_term,
)


def _opportunity_payload() -> dict:
    return {
        "category": "Cold Drinks",
        "region": "DE",
        "generated_for": "2026-05-21",
        "items": [
            {
                "term": "Eistee",
                "level7": 70.0,
                "momentum": "steigend",
                "slope": 0.8,
                "volatility": 12.0,
                "opportunity_score": 60.0,
                "quadrant": "Star — jetzt pushen",
            },
            {
                "term": "Energy Drink",
                "level7": 40.0,
                "momentum": "stabil",
                "slope": 0.0,
                "volatility": 5.0,
                "opportunity_score": 38.0,
                "quadrant": "Cash Cow — halten/beobachten",
            },
            {
                "term": "Cold Brew Kaffee",
                "level7": 2.0,
                "momentum": "stabil",
                "slope": 0.0,
                "volatility": 1.0,
                "opportunity_score": 5.0,
                "quadrant": "Auslisten/Beobachten",
            },
        ],
    }


def test_recommend_rule_based_assigns_known_actions() -> None:
    payload = _opportunity_payload()
    result = _recommend_rule_based(payload)
    assert result["source"] == "rule-based"
    assert len(result["actions"]) == len(payload["items"])
    valid_actions = set(QUADRANT_ACTION.values()) | {"beobachten"}
    for a in result["actions"]:
        assert a["action"] in valid_actions
        assert a["reason"]


def test_recommend_rule_based_star_gets_pushen() -> None:
    result = _recommend_rule_based(_opportunity_payload())
    eistee = next(a for a in result["actions"] if a["term"] == "Eistee")
    assert eistee["action"] == "pushen"


def test_recommend_falls_back_without_api_key() -> None:
    result = recommend(_opportunity_payload())
    assert result["source"] == "rule-based"


def _day_context(**overrides) -> dict:
    base = {
        "term": "Eistee",
        "date": "2026-05-02",
        "weekday": "Samstag",
        "value": 100,
        "mean": 60.0,
        "delta_mean": 40.0,
        "delta_prev": 20,
        "delta_7d": 25,
        "zscore": 2.5,
        "level": "ungewoehnlich hoch",
        "rank_today": 1,
        "rank_total": 5,
        "is_peak": True,
        "is_low": False,
    }
    base.update(overrides)
    return base


def test_day_rule_based_peak_mentions_high() -> None:
    result = _day_rule_based(_day_context())
    assert result["source"] == "rule-based"
    assert any("Höchstwert" in f for f in result["factors"])
    assert "100/100" in result["explanation"]


def test_day_rule_based_normal_day() -> None:
    ctx = _day_context(
        value=55,
        delta_mean=-5,
        delta_prev=2,
        delta_7d=1,
        zscore=0.2,
        level="im normalen Bereich",
        rank_today=2,
        is_peak=False,
    )
    result = _day_rule_based(ctx)
    assert any("Normaler Tag" in f for f in result["factors"])


def test_interpret_day_falls_back_without_api_key() -> None:
    result = interpret_day(_day_context())
    assert result["source"] == "rule-based"


# --- Insights / Related Queries -------------------------------------------


def _eistee_related_payload() -> dict:
    return {
        "term": "Eistee",
        "top": [
            {"query": "pfanner eistee", "interest": 100, "increase_pct": -10.0, "breakout": False},
            {"query": "lipton eistee", "interest": 60, "increase_pct": -10.0, "breakout": False},
            {"query": "eistee rezept", "interest": 26, "increase_pct": 60.0, "breakout": False},
            {"query": "eistee lidl", "interest": 25, "increase_pct": 40.0, "breakout": False},
            {"query": "arizona eistee", "interest": 17, "increase_pct": -10.0, "breakout": False},
        ],
        "rising": [
            {"query": "protein eistee", "interest": 14, "increase_pct": None, "breakout": True},
            {"query": "italienischer eistee", "interest": 5, "increase_pct": None, "breakout": True},
            {"query": "eistee selber machen", "interest": 39, "increase_pct": 6.0, "breakout": False},
        ],
    }


def test_insights_rule_based_detects_brands_and_retailers() -> None:
    result = _insights_rule_based(_eistee_related_payload())
    assert result["term"] == "Eistee"
    assert result["source"] == "rule-based"
    brand_names = [b["brand"] for b in result["brand_focus"]]
    assert "Pfanner" in brand_names
    assert "Lipton" in brand_names
    assert "Arizona" in brand_names
    assert "Lidl" in result["retailer_focus"]


def test_insights_rule_based_detects_recipe_demand() -> None:
    result = _insights_rule_based(_eistee_related_payload())
    assert result["recipe_demand"] is True


def test_insights_rule_based_lists_breakouts_only() -> None:
    result = _insights_rule_based(_eistee_related_payload())
    assert "protein eistee" in result["breakout_themes"]
    assert "eistee selber machen" not in result["breakout_themes"]


def test_insights_rule_based_summary_mentions_top_brand() -> None:
    result = _insights_rule_based(_eistee_related_payload())
    assert "Pfanner" in result["summary"]


def test_insights_falls_back_without_api_key() -> None:
    result = insights(_eistee_related_payload())
    assert result["source"] == "rule-based"


def test_top_brands_for_term_returns_ordered_list() -> None:
    brands = top_brands_for_term(_eistee_related_payload(), limit=3)
    assert len(brands) == 3
    assert brands[0] == "Pfanner"


def test_insights_rule_based_handles_no_brands() -> None:
    payload = {
        "term": "Cold Brew Kaffee",
        "top": [
            {"query": "cold brew rezept", "interest": 50, "increase_pct": None, "breakout": True},
            {"query": "kalter kaffee", "interest": 6, "increase_pct": None, "breakout": True},
        ],
        "rising": [
            {"query": "cold brew kaffee kaufen", "interest": 11, "increase_pct": None, "breakout": True},
        ],
    }
    result = _insights_rule_based(payload)
    assert result["brand_focus"] == []
    assert result["recipe_demand"] is True
    assert "nicht von wenigen dominanten Marken" in result["summary"]

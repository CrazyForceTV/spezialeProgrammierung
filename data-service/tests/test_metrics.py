"""Unit-Tests fuer die Kennzahlen-Berechnung."""

from __future__ import annotations

import pytest

from app.metrics import (
    RELEVANT_TERMS,
    _classify_trend,
    _quadrant,
    compute_metrics,
    compute_opportunity,
    get_day_context,
)


def test_compute_metrics_ranking_sorted_by_mean() -> None:
    result = compute_metrics()
    means = [entry["mean"] for entry in result["ranking"]]
    assert means == sorted(means, reverse=True)
    assert set(entry["term"] for entry in result["ranking"]) <= set(RELEVANT_TERMS)


def test_compute_metrics_each_term_has_required_fields() -> None:
    result = compute_metrics()
    for term, m in result["metrics"].items():
        assert term in RELEVANT_TERMS
        assert 0 <= m["mean"] <= 100
        assert 0 <= m["peak"]["value"] <= 100
        assert m["trend"]["direction"] in ("steigend", "fallend", "stabil")


def test_opportunity_score_in_range_0_100() -> None:
    result = compute_opportunity()
    for it in result["items"]:
        assert 0 <= it["opportunity_score"] <= 100
        assert it["quadrant"] in {
            "Star — jetzt pushen",
            "Cash Cow — halten/beobachten",
            "Wette — Nische testen",
            "Auslisten/Beobachten",
        }


def test_opportunity_items_sorted_by_score_desc() -> None:
    result = compute_opportunity()
    scores = [it["opportunity_score"] for it in result["items"]]
    assert scores == sorted(scores, reverse=True)


@pytest.mark.parametrize(
    ("slope", "high", "expected"),
    [
        (0.5, True, "Star — jetzt pushen"),
        (0.0, True, "Star — jetzt pushen"),
        (-0.5, True, "Cash Cow — halten/beobachten"),
        (0.5, False, "Wette — Nische testen"),
        (0.0, False, "Auslisten/Beobachten"),
        (-0.5, False, "Auslisten/Beobachten"),
    ],
)
def test_quadrant_classification(slope: float, high: bool, expected: str) -> None:
    assert _quadrant(slope, high) == expected


def test_classify_trend_zero_for_constant_series() -> None:
    import numpy as np

    direction, slope = _classify_trend(np.array([10.0, 10.0, 10.0, 10.0]))
    assert direction == "stabil"
    assert slope == 0.0


def test_get_day_context_known_date_returns_peak_when_applicable() -> None:
    ctx = get_day_context("Eistee", "2026-05-02")
    assert ctx["term"] == "Eistee"
    assert ctx["date"] == "2026-05-02"
    assert ctx["value"] == 100
    assert ctx["is_peak"] is True
    assert ctx["weekday"] == "Samstag"
    assert ctx["rank_today"] == 1


def test_get_day_context_unknown_term_raises_valueerror() -> None:
    with pytest.raises(ValueError, match="Unbekannter Begriff"):
        get_day_context("Mate Tee", "2026-05-02")


def test_get_day_context_unknown_date_raises_valueerror() -> None:
    with pytest.raises(ValueError, match="Kein Datenpunkt"):
        get_day_context("Eistee", "1999-01-01")

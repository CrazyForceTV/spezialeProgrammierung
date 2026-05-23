"""Unit-Tests fuer das Einlesen und Parsen der Top-/Rising-Queries."""

from __future__ import annotations

import pytest

from app.related_queries import (
    RELEVANT_TERMS,
    _parse_increase,
    _slug,
    get_related_queries,
)


@pytest.mark.parametrize(
    ("term", "expected"),
    [
        ("Eistee", "eistee"),
        ("Energy Drink", "energy-drink"),
        ("Cold Brew Kaffee", "cold-brew-kaffee"),
        ("Iced Latte", "iced-latte"),
    ],
)
def test_slug_matches_filename_convention(term: str, expected: str) -> None:
    assert _slug(term) == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("80 %", (80.0, False)),
        ("-10 %", (-10.0, False)),
        ("Breakout", (None, True)),
        ("breakout", (None, True)),
    ],
)
def test_parse_increase_handles_known_formats(
    raw: str, expected: tuple[float | None, bool]
) -> None:
    assert _parse_increase(raw) == expected


def test_get_related_queries_returns_top_and_rising() -> None:
    result = get_related_queries("Eistee")
    assert result["term"] == "Eistee"
    assert result["top"], "Top-Queries dürfen nicht leer sein"
    assert result["rising"], "Rising-Queries dürfen nicht leer sein"


def test_get_related_queries_rising_breakouts_have_no_percent() -> None:
    result = get_related_queries("Eistee")
    for q in result["rising"]:
        if q["breakout"]:
            assert q["increase_pct"] is None


def test_get_related_queries_unknown_term_raises_valueerror() -> None:
    with pytest.raises(ValueError, match="Unbekannter Begriff"):
        get_related_queries("Mate Tee")


def test_get_related_queries_works_for_all_relevant_terms() -> None:
    for term in RELEVANT_TERMS:
        result = get_related_queries(term)
        assert result["term"] == term
        assert isinstance(result["top"], list)
        assert isinstance(result["rising"], list)

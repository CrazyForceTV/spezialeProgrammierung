"""Smoke-Tests fuer die FastAPI-Endpoints mit gemocktem Data Service."""

from __future__ import annotations

import httpx
import respx
from fastapi.testclient import TestClient

from app.main import (
    DATA_SERVICE_URL,
    _day_cache,
    _insights_cache,
    _rec_cache,
    app,
)


def test_health() -> None:
    client = TestClient(app)
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def _opportunity_fixture() -> dict:
    return {
        "category": "Cold Drinks",
        "region": "DE",
        "generated_for": "2026-05-21",
        "items": [
            {
                "term": "Eistee",
                "level7": 70.0,
                "momentum": "stabil",
                "slope": 0.0,
                "volatility": 10.0,
                "opportunity_score": 60.0,
                "quadrant": "Star — jetzt pushen",
            }
        ],
    }


def _related_fixture(term: str = "Eistee") -> dict:
    return {
        "term": term,
        "top": [
            {"query": "pfanner eistee", "interest": 100, "increase_pct": -10.0, "breakout": False},
            {"query": "lipton eistee", "interest": 60, "increase_pct": -10.0, "breakout": False},
        ],
        "rising": [
            {"query": "protein eistee", "interest": 14, "increase_pct": None, "breakout": True},
        ],
    }


@respx.mock
def test_recommendation_calls_data_service() -> None:
    _rec_cache.clear()
    respx.get(f"{DATA_SERVICE_URL}/opportunity").mock(
        return_value=httpx.Response(200, json=_opportunity_fixture())
    )
    respx.get(f"{DATA_SERVICE_URL}/related").mock(
        return_value=httpx.Response(200, json=_related_fixture())
    )
    client = TestClient(app)
    resp = client.get("/recommendation")
    assert resp.status_code == 200
    body = resp.json()
    assert body["strategy"]
    assert body["actions"][0]["term"] == "Eistee"


@respx.mock
def test_recommendation_502_when_upstream_down() -> None:
    _rec_cache.clear()
    respx.get(f"{DATA_SERVICE_URL}/opportunity").mock(
        side_effect=httpx.ConnectError("down")
    )
    client = TestClient(app)
    resp = client.get("/recommendation")
    assert resp.status_code == 502
    assert resp.json()["detail"] == "Upstream data service unavailable"


@respx.mock
def test_recommendation_tolerates_missing_related_data() -> None:
    """Fehlende Related-Queries blockieren die Empfehlung nicht (best-effort)."""
    _rec_cache.clear()
    respx.get(f"{DATA_SERVICE_URL}/opportunity").mock(
        return_value=httpx.Response(200, json=_opportunity_fixture())
    )
    respx.get(f"{DATA_SERVICE_URL}/related").mock(
        return_value=httpx.Response(404, json={"detail": "no data"})
    )
    client = TestClient(app)
    resp = client.get("/recommendation")
    assert resp.status_code == 200
    body = resp.json()
    assert body["actions"][0]["term"] == "Eistee"


@respx.mock
def test_recommendation_caches_response() -> None:
    _rec_cache.clear()
    route = respx.get(f"{DATA_SERVICE_URL}/opportunity").mock(
        return_value=httpx.Response(200, json=_opportunity_fixture())
    )
    respx.get(f"{DATA_SERVICE_URL}/related").mock(
        return_value=httpx.Response(200, json=_related_fixture())
    )
    client = TestClient(app)

    first = client.get("/recommendation")
    assert first.status_code == 200

    second = client.get("/recommendation")
    assert second.status_code == 200
    assert second.json() == first.json()

    # Cache verhindert zweiten Upstream-Call.
    assert route.call_count == 1


@respx.mock
def test_day_analysis_caches_response() -> None:
    _day_cache.clear()
    ctx_response = {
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
    route = respx.get(f"{DATA_SERVICE_URL}/day").mock(
        return_value=httpx.Response(200, json=ctx_response)
    )

    client = TestClient(app)
    first = client.get("/day-analysis", params={"term": "Eistee", "date": "2026-05-02"})
    assert first.status_code == 200
    assert first.json()["cached"] is False

    second = client.get("/day-analysis", params={"term": "Eistee", "date": "2026-05-02"})
    assert second.status_code == 200
    assert second.json()["cached"] is True

    # Cache verhindert zweiten Upstream-Call.
    assert route.call_count == 1


def test_day_analysis_rejects_unknown_term() -> None:
    client = TestClient(app)
    resp = client.get("/day-analysis", params={"term": "Mate Tee", "date": "2026-05-02"})
    assert resp.status_code == 422


def test_day_analysis_rejects_invalid_date() -> None:
    client = TestClient(app)
    resp = client.get("/day-analysis", params={"term": "Eistee", "date": "not-a-date"})
    assert resp.status_code == 422


@respx.mock
def test_insights_calls_data_service_and_returns_brand_focus() -> None:
    _insights_cache.clear()
    respx.get(f"{DATA_SERVICE_URL}/related").mock(
        return_value=httpx.Response(200, json=_related_fixture())
    )
    client = TestClient(app)
    resp = client.get("/insights", params={"term": "Eistee"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["term"] == "Eistee"
    brand_names = [b["brand"] for b in body["brand_focus"]]
    assert "Pfanner" in brand_names
    assert body["cached"] is False


@respx.mock
def test_insights_caches_per_term() -> None:
    _insights_cache.clear()
    route = respx.get(f"{DATA_SERVICE_URL}/related").mock(
        return_value=httpx.Response(200, json=_related_fixture())
    )
    client = TestClient(app)

    first = client.get("/insights", params={"term": "Eistee"})
    assert first.status_code == 200
    assert first.json()["cached"] is False

    second = client.get("/insights", params={"term": "Eistee"})
    assert second.status_code == 200
    assert second.json()["cached"] is True

    assert route.call_count == 1


def test_insights_rejects_unknown_term() -> None:
    client = TestClient(app)
    resp = client.get("/insights", params={"term": "Mate Tee"})
    assert resp.status_code == 422


@respx.mock
def test_insights_502_when_upstream_down() -> None:
    _insights_cache.clear()
    respx.get(f"{DATA_SERVICE_URL}/related").mock(
        side_effect=httpx.ConnectError("down")
    )
    client = TestClient(app)
    resp = client.get("/insights", params={"term": "Eistee"})
    assert resp.status_code == 502

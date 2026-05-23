"""Smoke-Tests fuer die FastAPI-Endpoints."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health() -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_metrics_endpoint_shape() -> None:
    resp = client.get("/metrics")
    assert resp.status_code == 200
    body = resp.json()
    assert body["category"] == "Cold Drinks"
    assert isinstance(body["ranking"], list)
    assert len(body["ranking"]) > 0


def test_opportunity_endpoint_shape() -> None:
    resp = client.get("/opportunity")
    assert resp.status_code == 200
    body = resp.json()
    assert "items" in body
    for it in body["items"]:
        assert "opportunity_score" in it
        assert "quadrant" in it


def test_series_endpoint_shape() -> None:
    resp = client.get("/series")
    assert resp.status_code == 200
    body = resp.json()
    assert isinstance(body["dates"], list)
    assert isinstance(body["series"], dict)


def test_day_endpoint_peak() -> None:
    resp = client.get("/day", params={"term": "Eistee", "date": "2026-05-02"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["is_peak"] is True


def test_day_endpoint_unknown_term_rejected() -> None:
    resp = client.get("/day", params={"term": "Mate Tee", "date": "2026-05-02"})
    assert resp.status_code == 422


def test_day_endpoint_invalid_date_rejected() -> None:
    resp = client.get("/day", params={"term": "Eistee", "date": "not-a-date"})
    assert resp.status_code == 422


def test_related_endpoint_shape() -> None:
    resp = client.get("/related", params={"term": "Eistee"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["term"] == "Eistee"
    assert isinstance(body["top"], list)
    assert isinstance(body["rising"], list)
    assert len(body["top"]) > 0
    sample = body["top"][0]
    assert {"query", "interest", "increase_pct", "breakout"} <= set(sample)


def test_related_endpoint_respects_limit() -> None:
    resp = client.get("/related", params={"term": "Eistee", "limit": 3})
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["top"]) <= 3
    assert len(body["rising"]) <= 3


def test_related_endpoint_unknown_term_rejected() -> None:
    resp = client.get("/related", params={"term": "Mate Tee"})
    assert resp.status_code == 422


def test_related_endpoint_breakout_flag_typed() -> None:
    resp = client.get("/related", params={"term": "Eistee"})
    body = resp.json()
    for q in body["rising"]:
        assert isinstance(q["breakout"], bool)
        if q["breakout"]:
            assert q["increase_pct"] is None

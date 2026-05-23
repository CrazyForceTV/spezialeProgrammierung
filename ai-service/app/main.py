"""AI Service — FastAPI-API, die Kennzahlen vom Data Service interpretiert.

Der Service holt die berechneten Kennzahlen ueber HTTP vom Data Service und
erzeugt daraus eine automatische, datenbasierte Interpretation. Es findet kein
direkter Dateizugriff statt.
"""

from __future__ import annotations

import datetime as _dt
import logging
import os
from typing import Any

import httpx
from cachetools import TTLCache
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.interpreter import (
    RELEVANT_TERMS,
    insights,
    interpret_day,
    recommend,
    top_brands_for_term,
)

logger = logging.getLogger(__name__)
logging.basicConfig(level=os.environ.get("LOG_LEVEL", "INFO"))

DATA_SERVICE_URL = os.environ.get("DATA_SERVICE_URL", "http://localhost:8000")
ALLOWED_ORIGINS = [
    o.strip()
    for o in os.environ.get("ALLOWED_ORIGINS", "http://localhost:3000").split(",")
    if o.strip()
]

app = FastAPI(title="Cold Drinks AI Service", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["GET"],
    allow_headers=["*"],
)

# Begrenzter Cache fuer die Tagesanalyse (DoS-Schutz). Die zugrunde liegende
# CSV ist statisch, daher liefert (term, date) immer dasselbe Ergebnis. So wird
# OpenAI pro Tag nur einmal aufgerufen — wiederholte Klicks sparen Tokens und
# Antwortzeit, ohne dass der Cache unbeschraenkt waechst.
_day_cache: TTLCache[tuple[str, str], dict[str, Any]] = TTLCache(maxsize=500, ttl=3600)

# Cache fuer die Sortimentsempfehlung. /recommendation hat keine Parameter,
# daher reicht ein Single-Slot-Cache; pro Stunde wird OpenAI nur einmal
# aufgerufen, jeder weitere Browser-Refresh bedient sich aus dem Cache.
_rec_cache: TTLCache[str, dict[str, Any]] = TTLCache(maxsize=1, ttl=3600)

# Cache fuer die qualitativen Insights. Schluessel = Term; bei 5 Begriffen
# reicht ein kleiner Slot, TTL identisch zur Tagesanalyse.
_insights_cache: TTLCache[str, dict[str, Any]] = TTLCache(maxsize=10, ttl=3600)


# --- Response Models -------------------------------------------------------


class HealthResponse(BaseModel):
    status: str


class ActionItem(BaseModel):
    term: str
    action: str
    reason: str


class RecommendationResponse(BaseModel):
    items: list[dict[str, Any]]
    generated_for: str
    strategy: str
    actions: list[ActionItem]
    source: str


class DayContext(BaseModel):
    term: str
    date: str
    weekday: str
    value: int
    is_peak: bool


class DayAnalysisResponse(BaseModel):
    term: str
    date: str
    context: dict[str, Any]
    explanation: str
    factors: list[str]
    source: str
    cached: bool


class BrandFocus(BaseModel):
    brand: str
    evidence: list[str]


class InsightsResponse(BaseModel):
    term: str
    brand_focus: list[BrandFocus]
    retailer_focus: list[str]
    recipe_demand: bool
    breakout_themes: list[str]
    summary: str
    source: str
    cached: bool


# --- Routes ----------------------------------------------------------------


@app.get("/health", response_model=HealthResponse)
def health() -> dict[str, str]:
    return {"status": "ok"}


def _fetch_brand_context(terms: list[str]) -> dict[str, list[str]]:
    """Pro Term die Top-Marken aus /related extrahieren — best-effort.

    Fehler einzelner Terms blockieren die Empfehlung nicht: fehlt ein Eintrag
    im brand_context, formuliert die KI fuer diesen Term wie bisher abstrakt.
    """
    context: dict[str, list[str]] = {}
    for term in terms:
        try:
            r = httpx.get(
                f"{DATA_SERVICE_URL}/related",
                params={"term": term},
                timeout=5.0,
            )
            r.raise_for_status()
            context[term] = top_brands_for_term(r.json())
        except httpx.HTTPError:
            logger.warning("Related-Queries fuer '%s' nicht verfügbar", term)
    return context


@app.get("/recommendation", response_model=RecommendationResponse)
def recommendation() -> dict[str, Any]:
    """Opportunity-Kennzahlen abrufen und in eine Sortimentsempfehlung uebersetzen."""
    if "default" in _rec_cache:
        return _rec_cache["default"]

    try:
        resp = httpx.get(f"{DATA_SERVICE_URL}/opportunity", timeout=10.0)
        resp.raise_for_status()
    except httpx.HTTPError as exc:
        logger.exception("Data Service nicht erreichbar (/opportunity)")
        raise HTTPException(
            status_code=502,
            detail="Upstream data service unavailable",
        ) from exc

    payload = resp.json()
    brand_context = _fetch_brand_context([it["term"] for it in payload["items"]])
    result = recommend(payload, brand_context=brand_context)
    response = {
        "items": payload["items"],
        "generated_for": payload["generated_for"],
        **result,
    }
    _rec_cache["default"] = response
    return response


@app.get("/insights", response_model=InsightsResponse)
def insights_endpoint(
    term: str = Query(..., min_length=1, max_length=64),
) -> dict[str, Any]:
    """Qualitative Insights je Begriff aus Top-/Rising-Queries.

    Erkennt dominante Marken, Handelsketten, Rezept-Nachfrage und sprunghaft
    wachsende Themen. Ergebnis pro Begriff gecached.
    """
    if term not in RELEVANT_TERMS:
        raise HTTPException(status_code=422, detail="Unknown term")

    if term in _insights_cache:
        return {**_insights_cache[term], "cached": True}

    try:
        resp = httpx.get(
            f"{DATA_SERVICE_URL}/related",
            params={"term": term},
            timeout=10.0,
        )
        resp.raise_for_status()
    except httpx.HTTPStatusError as exc:
        logger.warning(
            "Data Service status %s for /related", exc.response.status_code
        )
        raise HTTPException(
            status_code=exc.response.status_code,
            detail="Upstream returned error",
        ) from exc
    except httpx.HTTPError as exc:
        logger.exception("Data Service nicht erreichbar (/related)")
        raise HTTPException(
            status_code=502,
            detail="Upstream data service unavailable",
        ) from exc

    payload = resp.json()
    result = insights(payload)
    _insights_cache[term] = result
    return {**result, "cached": False}


@app.get("/day-analysis", response_model=DayAnalysisResponse)
def day_analysis(
    term: str = Query(..., min_length=1, max_length=64),
    date: _dt.date = Query(...),
) -> dict[str, Any]:
    """Tageskontext vom Data Service abrufen und plausibel erklaeren.

    Ergebnisse werden pro (term, date) gecacht; ein erneuter Aufruf liefert die
    gespeicherte Antwort ohne weiteren OpenAI-Call.
    """
    if term not in RELEVANT_TERMS:
        raise HTTPException(status_code=422, detail="Unknown term")

    date_str = date.isoformat()
    key = (term, date_str)
    if key in _day_cache:
        return {**_day_cache[key], "cached": True}

    try:
        resp = httpx.get(
            f"{DATA_SERVICE_URL}/day",
            params={"term": term, "date": date_str},
            timeout=10.0,
        )
        resp.raise_for_status()
    except httpx.HTTPStatusError as exc:
        logger.warning("Data Service status %s for /day", exc.response.status_code)
        raise HTTPException(
            status_code=exc.response.status_code,
            detail="Upstream returned error",
        ) from exc
    except httpx.HTTPError as exc:
        logger.exception("Data Service nicht erreichbar (/day)")
        raise HTTPException(
            status_code=502,
            detail="Upstream data service unavailable",
        ) from exc

    ctx = resp.json()
    result = interpret_day(ctx)
    payload = {"term": term, "date": date_str, "context": ctx, **result}
    _day_cache[key] = payload
    return {**payload, "cached": False}

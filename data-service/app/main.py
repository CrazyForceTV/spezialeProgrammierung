"""Data Service — FastAPI-API, die berechnete Kennzahlen als JSON bereitstellt.

Verantwortlich fuer das Einlesen der CSV, die Datenbereinigung und die Berechnung
von Mean, Peak und Trend. Andere Services greifen ausschliesslich ueber HTTP zu.
"""

from __future__ import annotations

import datetime as _dt
import logging
import os
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.metrics import (
    RELEVANT_TERMS,
    compute_metrics,
    compute_opportunity,
    get_day_context,
    get_ranking,
    get_series,
)
from app.related_queries import get_related_queries

logger = logging.getLogger(__name__)
logging.basicConfig(level=os.environ.get("LOG_LEVEL", "INFO"))

ALLOWED_ORIGINS = [
    o.strip()
    for o in os.environ.get("ALLOWED_ORIGINS", "http://localhost:3000").split(",")
    if o.strip()
]

app = FastAPI(title="Cold Drinks Data Service", version="1.0.0")

# CORS auf konfigurierte Origins beschraenken (Default: lokales Frontend).
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["GET"],
    allow_headers=["*"],
)


# --- Response Models -------------------------------------------------------


class HealthResponse(BaseModel):
    status: str


# --- Routes ----------------------------------------------------------------


@app.get("/health", response_model=HealthResponse)
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/metrics")
def metrics() -> dict[str, Any]:
    """Mean, Peak und Trend je Begriff plus Ranking nach Mean."""
    return compute_metrics()


@app.get("/series")
def series() -> dict[str, Any]:
    """Roh-Zeitreihe fuer die Zeitverlaufs-Visualisierung."""
    return get_series()


@app.get("/ranking")
def ranking() -> dict[str, Any]:
    """Begriffe sortiert nach durchschnittlichem Interesse."""
    return get_ranking()


@app.get("/opportunity")
def opportunity() -> dict[str, Any]:
    """Opportunity-Score + Sortiments-Einordnung je Getraenk (Demand Radar)."""
    return compute_opportunity()


@app.get("/day")
def day(
    term: str = Query(..., min_length=1, max_length=64),
    date: _dt.date = Query(...),
) -> dict[str, Any]:
    """Numerischer Kontext eines einzelnen Tages fuer einen Begriff."""
    if term not in RELEVANT_TERMS:
        raise HTTPException(status_code=422, detail="Unknown term")
    try:
        return get_day_context(term, date.isoformat())
    except ValueError as exc:
        logger.info("Day-Context Lookup fehlgeschlagen: %s", exc)
        raise HTTPException(status_code=404, detail="No data for given parameters") from exc


@app.get("/related")
def related(
    term: str = Query(..., min_length=1, max_length=64),
    limit: int = Query(15, ge=1, le=50),
) -> dict[str, Any]:
    """Top- und Rising-Queries je Begriff (Google-Trends-Export, strukturiert)."""
    if term not in RELEVANT_TERMS:
        raise HTTPException(status_code=422, detail="Unknown term")
    try:
        return get_related_queries(term, limit=limit)
    except FileNotFoundError as exc:
        logger.error("Related-Queries-CSV fehlt: %s", exc)
        raise HTTPException(status_code=404, detail="No related-queries data") from exc

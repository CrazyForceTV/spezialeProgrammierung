"""Einlesen der Top- und Rising-Queries je Begriff (Google-Trends-Export).

Die Top- und Rising-Queries liegen pro Begriff in eigenen CSV-Dateien neben der
Zeitreihe (`data/time_series.csv`). Diese Datei kapselt das Slug-Mapping und
die Bereinigung der Roh-CSVs zu einer JSON-freundlichen Struktur, damit der
Data Service nur strukturierte Daten ausliefert — die qualitative Deutung
(Marken, Händler, Rezepte) findet im AI Service statt.
"""

from __future__ import annotations

import os
from functools import lru_cache
from typing import Literal

import pandas as pd

from app.metrics import CSV_PATH, RELEVANT_TERMS

# Beide Query-Typen liegen im selben Verzeichnis wie die Zeitreihe.
DATA_DIR = os.path.dirname(CSV_PATH)

QueryKind = Literal["top", "rising"]


def _slug(term: str) -> str:
    """Begriff in das im Dateinamen verwendete Slug-Format überführen."""
    return term.lower().replace(" ", "-")


def _csv_path(kind: QueryKind, term: str) -> str:
    return os.path.join(DATA_DIR, f"{kind}_queries_{_slug(term)}.csv")


def _parse_increase(raw: str) -> tuple[float | None, bool]:
    """`'80 %'` → (80.0, False); `'Breakout'` → (None, True)."""
    text = str(raw).strip()
    if text.lower() == "breakout":
        return None, True
    # Form: "80 %" oder "-10 %"
    try:
        return float(text.replace("%", "").strip()), False
    except ValueError:
        return None, False


@lru_cache(maxsize=10)
def _load(kind: QueryKind, term: str) -> list[dict]:
    """CSV einlesen und in eine Liste normalisierter Einträge konvertieren."""
    path = _csv_path(kind, term)
    df = pd.read_csv(path)
    # Erwartete Spalten: "query", "search interest", "increase percent".
    entries: list[dict] = []
    for _, row in df.iterrows():
        increase_pct, breakout = _parse_increase(row["increase percent"])
        entries.append(
            {
                "query": str(row["query"]),
                "interest": int(row["search interest"]),
                "increase_pct": increase_pct,
                "breakout": breakout,
            }
        )
    return entries


def get_related_queries(term: str, limit: int = 15) -> dict:
    """Top- und Rising-Queries für einen Begriff als JSON-Struktur.

    `limit` deckelt jede der beiden Listen, damit der Frontend-Payload
    überschaubar bleibt. Beide Listen kommen bereits in der von Google Trends
    vorgegebenen Reihenfolge (Top nach Interesse absteigend, Rising nach
    Steigerung absteigend mit Breakouts oben).
    """
    if term not in RELEVANT_TERMS:
        raise ValueError(f"Unbekannter Begriff: {term}")

    return {
        "term": term,
        "top": _load("top", term)[:limit],
        "rising": _load("rising", term)[:limit],
    }

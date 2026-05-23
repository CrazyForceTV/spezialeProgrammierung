"""Einlesen, Bereinigung und Kennzahlen-Berechnung der Google-Trends-CSV.

Es werden ausschliesslich die 5 thematisch relevanten Begriffe der Kategorie
"Cold Drinks" verwendet. Die durchgehenden Nullspalten ("Matcha Latte kalt",
"Softdrinks") werden bewusst ausgefiltert, damit die Auswertung der von Google
Trends erlaubten Regel von maximal 5 Begriffen entspricht.
"""

from __future__ import annotations

import os
from functools import lru_cache

import numpy as np
import pandas as pd

# Pfad zur CSV-Datei (im Container via Env ueberschreibbar).
CSV_PATH = os.environ.get("CSV_PATH", "/app/data/time_series.csv")

# Die 5 verwendeten Begriffe (Reihenfolge = Anzeige-Reihenfolge im Frontend).
RELEVANT_TERMS = [
    "Eistee",
    "Eiskaffee",
    "Energy Drink",
    "Iced Latte",
    "Cold Brew Kaffee",
]

# Schwellwert fuer die Trend-Klassifikation (Steigung pro Tag).
TREND_THRESHOLD = 0.3

# Gewichtung des Opportunity-Scores.
# Niveau zaehlt mehr als Momentum, weil aktuelle Nachfrage geschaeftsrelevanter
# ist als kurzfristiger Trend — Momentum ist dafuer der Tiebreaker.
LEVEL_WEIGHT = 0.65
MOMENTUM_WEIGHT = 0.35

# Mapping der Trend-Steigung auf einen 0-100-Score (50 = neutral).
MOMENTUM_BASELINE = 50.0
MOMENTUM_SCALE = 15.0

# Fenster fuer "aktuelles Niveau" und "aktuelles Momentum" — beide auf die
# letzten 7 Tage, damit Quadrant-Einordnung und Score auf demselben Zeitraum
# basieren (vorher: Niveau 7T, Steigung gesamte Reihe → Inkonsistenz).
RECENT_WINDOW_DAYS = 7


def _load_dataframe() -> pd.DataFrame:
    """CSV einlesen, Datum parsen und auf die relevanten Begriffe reduzieren."""
    df = pd.read_csv(CSV_PATH)
    df["Time"] = pd.to_datetime(df["Time"])
    df = df.sort_values("Time").reset_index(drop=True)

    # Datenbereinigung: nur vorhandene relevante Spalten behalten, NaN -> 0.
    available = [t for t in RELEVANT_TERMS if t in df.columns]
    df[available] = df[available].fillna(0).astype(float)
    return df[["Time"] + available]


@lru_cache(maxsize=1)
def _cached_df() -> pd.DataFrame:
    return _load_dataframe()


def _classify_trend(values: np.ndarray) -> tuple[str, float]:
    """Trendrichtung ueber lineare Regression (Steigung) bestimmen."""
    x = np.arange(len(values))
    slope = float(np.polyfit(x, values, 1)[0]) if len(values) > 1 else 0.0
    if slope > TREND_THRESHOLD:
        direction = "steigend"
    elif slope < -TREND_THRESHOLD:
        direction = "fallend"
    else:
        direction = "stabil"
    return direction, round(slope, 3)


def compute_metrics() -> dict:
    """Mean, Peak und Trend je Begriff plus Ranking nach Mean berechnen."""
    df = _cached_df()
    terms = [c for c in df.columns if c != "Time"]

    metrics = {}
    for term in terms:
        series = df[term].to_numpy()
        peak_idx = int(np.argmax(series))
        direction, slope = _classify_trend(series)
        metrics[term] = {
            "mean": round(float(series.mean()), 2),
            "peak": {
                "value": int(series[peak_idx]),
                "date": df["Time"].iloc[peak_idx].strftime("%Y-%m-%d"),
            },
            "trend": {"direction": direction, "slope": slope},
        }

    ranking = sorted(
        ({"term": t, "mean": metrics[t]["mean"]} for t in terms),
        key=lambda item: item["mean"],
        reverse=True,
    )

    return {
        "category": "Cold Drinks",
        "region": "DE",
        "terms": terms,
        "metrics": metrics,
        "ranking": ranking,
    }


def get_series() -> dict:
    """Roh-Zeitreihe fuer die Line-Chart (Datum + Werte je Begriff)."""
    df = _cached_df()
    terms = [c for c in df.columns if c != "Time"]
    return {
        "dates": df["Time"].dt.strftime("%Y-%m-%d").tolist(),
        "series": {term: df[term].astype(int).tolist() for term in terms},
    }


def get_ranking() -> dict:
    """Begriffe sortiert nach Mean (fuer den Bar-Chart)."""
    return {"ranking": compute_metrics()["ranking"]}


def _quadrant(slope: float, high: bool) -> str:
    """Begriff in die Sortiments-Matrix einordnen (Demand Radar)."""
    if high and slope >= -TREND_THRESHOLD:
        return "Star — jetzt pushen"
    if high and slope < -TREND_THRESHOLD:
        return "Cash Cow — halten/beobachten"
    if not high and slope > TREND_THRESHOLD:
        return "Wette — Nische testen"
    return "Auslisten/Beobachten"


def compute_opportunity() -> dict:
    """Opportunity-Score je Getraenk als Entscheidungsgrundlage (Demand Radar).

    Misst pro Begriff das aktuelle Nachfrageniveau und das Momentum (jeweils
    auf den letzten 7 Tagen) und verdichtet beides zu einem Score (0-100) plus
    einer Sortiments-Einordnung (pushen / halten / testen / auslisten).
    """
    df = _cached_df()
    terms = [c for c in df.columns if c != "Time"]

    levels = {t: float(df[t].to_numpy()[-RECENT_WINDOW_DAYS:].mean()) for t in terms}
    median_level = float(np.median(list(levels.values())))

    items = []
    for term in terms:
        series = df[term].to_numpy()
        recent = series[-RECENT_WINDOW_DAYS:]
        level7 = round(levels[term], 2)
        direction, slope = _classify_trend(recent)
        momentum_score = min(
            100.0, max(0.0, MOMENTUM_BASELINE + slope * MOMENTUM_SCALE)
        )
        opportunity_score = round(
            LEVEL_WEIGHT * level7 + MOMENTUM_WEIGHT * momentum_score, 1
        )
        items.append(
            {
                "term": term,
                "level7": level7,
                "momentum": direction,
                "slope": slope,
                "volatility": round(float(series.std()), 2),
                "opportunity_score": opportunity_score,
                "quadrant": _quadrant(slope, level7 >= median_level),
            }
        )

    items.sort(key=lambda it: it["opportunity_score"], reverse=True)
    return {
        "category": "Cold Drinks",
        "region": "DE",
        "generated_for": df["Time"].iloc[-1].strftime("%Y-%m-%d"),
        "items": items,
    }


_WEEKDAYS_DE = [
    "Montag",
    "Dienstag",
    "Mittwoch",
    "Donnerstag",
    "Freitag",
    "Samstag",
    "Sonntag",
]


def get_day_context(term: str, date: str) -> dict:
    """Numerischer Kontext eines einzelnen Tages fuer einen Begriff.

    Liefert Wert, Abweichung zum Vortag und zum Mittelwert, Peak-Lage sowie den
    Wochentag — die Grundlage, die der AI Service interpretiert.
    """
    df = _cached_df()
    terms = [c for c in df.columns if c != "Time"]
    if term not in terms:
        raise ValueError(f"Unbekannter Begriff: {term}")

    date_strs = df["Time"].dt.strftime("%Y-%m-%d").tolist()
    if date not in date_strs:
        raise ValueError(f"Kein Datenpunkt fuer Datum: {date}")

    i = date_strs.index(date)
    series = df[term].to_numpy()
    value = int(series[i])
    mean = round(float(series.mean()), 2)
    std = float(series.std())

    prev_value = int(series[i - 1]) if i > 0 else None
    delta_prev = (value - prev_value) if prev_value is not None else None

    # Wie ungewoehnlich ist der Wert FUER DIESEN Begriff? (z-Score)
    zscore = round((value - mean) / std, 2) if std > 0 else 0.0
    if zscore >= 1.0:
        level = "ungewoehnlich hoch"
    elif zscore <= -1.0:
        level = "ungewoehnlich niedrig"
    else:
        level = "im normalen Bereich"

    # Rang unter allen Begriffen an genau diesem Tag (1 = hoechstes Interesse).
    day_values = {t: int(df[t].to_numpy()[i]) for t in terms}
    order = sorted(day_values, key=lambda t: day_values[t], reverse=True)
    rank_today = order.index(term) + 1

    # Kurzfristiges Momentum: Abweichung vom Mittel der letzten 7 Tage.
    window = series[max(0, i - 6) : i + 1]
    delta_7d = round(value - float(window.mean()), 2)

    return {
        "term": term,
        "date": date,
        "weekday": _WEEKDAYS_DE[df["Time"].iloc[i].weekday()],
        "value": value,
        "prev_value": prev_value,
        "delta_prev": delta_prev,
        "mean": mean,
        "delta_mean": round(value - mean, 2),
        "zscore": zscore,
        "level": level,
        "rank_today": rank_today,
        "rank_total": len(terms),
        "delta_7d": delta_7d,
        "is_peak": value == int(series.max()),
        "is_low": value == int(series.min()),
        "series_min": int(series.min()),
        "series_max": int(series.max()),
    }

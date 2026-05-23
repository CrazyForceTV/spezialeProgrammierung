"""AI-Interpretationsschicht: uebersetzt berechnete Kennzahlen in Aussagen.

Die Interpretation basiert ausschliesslich auf den vom Data Service gelieferten
Kennzahlen (Mean, Peak, Trend) — kein Chatbot, keine reine Textgenerierung.
Ohne gueltigen OPENAI_API_KEY greift ein regelbasierter Fallback, damit die
Anwendung jederzeit lauffaehig bleibt.
"""

from __future__ import annotations

import json
import logging
import os

logger = logging.getLogger(__name__)

OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "").strip()
OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")

# Whitelist der gueltigen Begriffe (Quelle: Data Service). Hier dupliziert,
# damit der AI Service als getrennte Deploy-Einheit eingehende Parameter
# unabhaengig validieren kann.
RELEVANT_TERMS = (
    "Eistee",
    "Eiskaffee",
    "Energy Drink",
    "Iced Latte",
    "Cold Brew Kaffee",
)


# --- Demand Radar: Sortiments- & Einkaufsempfehlung ------------------------

# Empfohlene Aktion je Matrix-Quadrant (Fallback und Prompt-Anhalt).
QUADRANT_ACTION = {
    "Star — jetzt pushen": "pushen",
    "Cash Cow — halten/beobachten": "halten",
    "Wette — Nische testen": "testen",
    "Auslisten/Beobachten": "auslisten",
}


def _opportunity_facts(payload: dict, brand_context: dict[str, list[str]] | None = None) -> str:
    """Opportunity-Kennzahlen als faktische Grundlage fuer den Prompt.

    Wenn `brand_context` (term -> Top-Marken aus den Top-Queries) übergeben wird,
    bekommt die KI je Begriff die wichtigsten Marken als Anhalt — Empfehlungen
    können dann konkret ("Eistee pushen, Schwerpunkt Pfanner/Lipton") statt
    abstrakt formuliert werden.
    """
    lines = [
        f"- {it['term']}: Score={it['opportunity_score']}, "
        f"Niveau(7T)={it['level7']}, Momentum={it['momentum']} (Steigung {it['slope']}), "
        f"Volatilitaet={it['volatility']}, Einordnung={it['quadrant']}"
        for it in payload["items"]
    ]
    text = (
        f"Kategorie {payload['category']} (Region {payload['region']}), "
        f"Stand {payload['generated_for']}.\n"
        "Opportunity-Score = 0.65*Niveau(letzte 7 Tage) + 0.35*Momentum, Skala 0-100.\n"
        "Werte sind relatives Suchinteresse (0-100), kein absoluter Absatz.\n\n"
        "Produkte:\n" + "\n".join(lines)
    )
    if brand_context:
        brand_lines = [
            f"- {term}: {', '.join(brands)}"
            for term, brands in brand_context.items()
            if brands
        ]
        if brand_lines:
            text += (
                "\n\nTop-Marken pro Begriff (aus Top-Queries; nutze sie für "
                "konkrete Sortimentsschwerpunkte):\n" + "\n".join(brand_lines)
            )
    return text


def _recommend_rule_based(payload: dict) -> dict:
    """Deterministische Sortimentsempfehlung aus den Quadranten (Fallback)."""
    actions = []
    for it in payload["items"]:
        action = QUADRANT_ACTION.get(it["quadrant"], "beobachten")
        reason = (
            f"Score {it['opportunity_score']}/100 bei Niveau {it['level7']} und "
            f"{it['momentum']}em Momentum → {it['quadrant']}."
        )
        actions.append({"term": it["term"], "action": action, "reason": reason})

    top = payload["items"][0]
    push = [a["term"] for a in actions if a["action"] == "pushen"]
    bet = [a["term"] for a in actions if a["action"] == "testen"]
    strategy = (
        f"'{top['term']}' hat mit Score {top['opportunity_score']} die größte Chance und "
        f"gehört prominent platziert. "
        + (f"Aktiv bewerben: {', '.join(push)}. " if push else "")
        + (f"Als Wachstumswette klein testen: {', '.join(bet)}. " if bet else "")
        + "Stabile Dauerläufer im Sortiment halten, schwache Begriffe nur beobachten."
    )
    return {"strategy": strategy, "actions": actions, "source": "rule-based"}


def _recommend_openai(
    payload: dict, brand_context: dict[str, list[str]] | None = None
) -> dict:
    """Sortimentsempfehlung via OpenAI auf Basis der Opportunity-Kennzahlen."""
    from openai import OpenAI

    client = OpenAI(api_key=OPENAI_API_KEY)
    system = (
        "Du bist Category-/Sortiments-Berater für einen Getränkehändler. Leite "
        "ausschliesslich aus den uebergebenen Kennzahlen (Opportunity-Score, Niveau, "
        "Momentum, Quadrant) je Getraenk eine KONKRETE Einkaufs-/Sortimentsempfehlung ab: "
        "'pushen', 'halten', 'testen' oder 'auslisten'. Wenn pro Begriff Top-Marken "
        "uebergeben werden, nenne in der Begruendung konkret die wichtigsten Marken, statt "
        "nur den Begriff abstrakt zu wiederholen. Begruende jede Empfehlung kurz mit den "
        "konkreten Zahlen. Gib zusaetzlich eine Gesamtstrategie (2-3 Saetze). Keine "
        "Floskeln, erfinde keine Zahlen. Antworte als JSON mit 'strategy' (String) und "
        "'actions' (Liste aus {term, action, reason})."
    )
    response = client.chat.completions.create(
        model=OPENAI_MODEL,
        temperature=0.7,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": _opportunity_facts(payload, brand_context)},
        ],
    )
    data = json.loads(response.choices[0].message.content)
    data["source"] = f"openai:{OPENAI_MODEL}"
    return data


def recommend(
    payload: dict, brand_context: dict[str, list[str]] | None = None
) -> dict:
    """Sortimentsempfehlung erzeugen — OpenAI falls Key vorhanden, sonst Fallback."""
    if OPENAI_API_KEY:
        try:
            return _recommend_openai(payload, brand_context)
        except Exception:  # noqa: BLE001 - Fallback bei jedem API-Fehler
            logger.exception("OpenAI-Aufruf fuer Empfehlung fehlgeschlagen, nutze Fallback")
            result = _recommend_rule_based(payload)
            result["source"] = "rule-based-fallback"
            return result
    return _recommend_rule_based(payload)


# --- Tagesgenaue Ereignis-Analyse ------------------------------------------

# Fixe Kalender-Anhaltspunkte im Datenfenster (Apr-Mai 2026). Dienen als
# nachvollziehbarer Kontext; es werden bewusst KEINE Tagesnachrichten erfunden.
HOLIDAYS_DE = {
    "2026-05-01": "Tag der Arbeit (Feiertag, Freitag)",
    "2026-05-10": "Muttertag (Sonntag)",
    "2026-05-14": "Christi Himmelfahrt / Vatertag (Feiertag, Donnerstag)",
}

# Begriffsspezifische Nachfrage-Treiber, damit die KI je Produkt unterschiedlich
# argumentiert statt ueberall "Wochenende + warmes Wetter" zu nennen.
TERM_DRIVERS = {
    "Eistee": "Klassisches Sommergetraenk; stark wetter-, hitze- und wochenendgetrieben.",
    "Eiskaffee": "Café-/Genussgetraenk; reagiert auf warme Tage und Ausflugswetter, aber auch auf Werktags-Routinen.",
    "Energy Drink": "Alltags- und Leistungsgetraenk; eher werktags, an Arbeits-, Lern- und Pruefungsphasen gebunden, kaum wetterabhaengig.",
    "Iced Latte": "Trendiges Café-/Lifestyle-Getraenk; jüngere, urbane Zielgruppe, Social-Media-affin.",
    "Cold Brew Kaffee": "Nischen-/Aufsteigerprodukt mit niedrigem Niveau; kleine absolute Aenderungen wirken stark, eher Trend- als Wetterthema.",
}


def _day_facts(ctx: dict) -> str:
    """Tageskontext als faktische Grundlage fuer den Prompt aufbereiten."""
    holiday = HOLIDAYS_DE.get(ctx["date"], "kein bekannter Feiertag")
    driver = TERM_DRIVERS.get(ctx["term"], "")
    return (
        f"Begriff: {ctx['term']}\n"
        f"Typische Nachfrage-Treiber dieses Begriffs: {driver}\n"
        f"Datum: {ctx['date']} ({ctx['weekday']})\n"
        f"Relativer Suchwert (0-100): {ctx['value']}\n"
        f"Einordnung fuer DIESEN Begriff: {ctx.get('level')} (z-Score {ctx.get('zscore')})\n"
        f"Rang an diesem Tag unter allen {ctx.get('rank_total')} Begriffen: "
        f"Platz {ctx.get('rank_today')}\n"
        f"Abweichung zum Vortag: {ctx.get('delta_prev')}\n"
        f"Abweichung zum 7-Tage-Schnitt: {ctx.get('delta_7d')}\n"
        f"Abweichung zum Monatsmittel ({ctx['mean']}): {ctx['delta_mean']}\n"
        f"Monats-Hoechstwert: {'ja' if ctx['is_peak'] else 'nein'}; "
        f"Monats-Tiefstwert: {'ja' if ctx.get('is_low') else 'nein'}\n"
        f"Kalender-Kontext: {holiday}"
    )


def _day_rule_based(ctx: dict) -> dict:
    """Deterministische, begriffsspezifische Tageserklaerung (Fallback)."""
    term = ctx["term"]
    weekday = ctx["weekday"]
    is_weekend = weekday in ("Samstag", "Sonntag")
    weather_driven = term in ("Eistee", "Eiskaffee", "Iced Latte")
    holiday = HOLIDAYS_DE.get(ctx["date"])

    factors = []
    # 1) Lage einordnen (ungewoehnlich vs. normal) anhand z-Score/Rang.
    if ctx["is_peak"]:
        factors.append(f"Monats-Höchstwert ({ctx['value']}/100) für '{term}'.")
    elif ctx.get("is_low"):
        factors.append(f"Monats-Tiefstwert ({ctx['value']}/100) für '{term}'.")
    elif ctx.get("level") == "ungewoehnlich hoch":
        factors.append(f"Für '{term}' ungewöhnlich hoher Tag (z-Score {ctx['zscore']}).")
    elif ctx.get("level") == "ungewoehnlich niedrig":
        factors.append(f"Für '{term}' ungewöhnlich ruhiger Tag (z-Score {ctx['zscore']}).")
    else:
        factors.append(f"Normaler Tag für '{term}', nahe dem üblichen Niveau.")

    # 2) Tagesrang unter allen Begriffen.
    if ctx.get("rank_today") == 1:
        factors.append("Meistgesuchtes der fünf Getränke an diesem Tag.")

    # 3) Begriffsspezifischer Treiber (nur wenn passend).
    notable = ctx["is_peak"] or ctx.get("level") == "ungewoehnlich hoch"
    if holiday and (is_weekend or weather_driven or term == "Eiskaffee"):
        factors.append(f"{holiday} — an freien Tagen mehr Freizeitkonsum.")
    if notable and weather_driven and is_weekend:
        factors.append("Wochenende + Frühsommerwetter passen zum Konsum kalter Getränke.")
    if notable and term == "Energy Drink" and not is_weekend:
        factors.append("Werktags-Spitze – passt zu Arbeits-/Lernkontext statt Wetter.")
    if notable and term == "Cold Brew Kaffee":
        factors.append("Niedriges Niveau: schon kleine Schwankungen wirken stark (Nischentrend).")
    if ctx.get("delta_7d") is not None and ctx["delta_7d"] >= 10:
        factors.append(f"Klar über dem 7-Tage-Schnitt (+{ctx['delta_7d']}).")

    explanation = (
        f"Am {ctx['date']} ({weekday}) lag '{term}' bei {ctx['value']}/100 "
        f"(Platz {ctx.get('rank_today')} von {ctx.get('rank_total')}, "
        f"{ctx.get('level')}). "
        + (
            "Der Ausschlag passt zu den typischen Treibern dieses Getränks."
            if notable
            else "Es gibt keinen besonderen Anlass – ein durchschnittlicher Tag."
        )
    )
    return {"explanation": explanation, "factors": factors[:3], "source": "rule-based"}


def _day_openai(ctx: dict) -> dict:
    """Tageserklaerung via OpenAI auf Basis des Kalender-/Saison-Kontexts."""
    from openai import OpenAI

    client = OpenAI(api_key=OPENAI_API_KEY)
    system = (
        "Du erklaerst, welche plausiblen Faktoren einen bestimmten relativen "
        "Google-Trends-Wert (0-100) an einem konkreten Tag erklaeren koennten.\n"
        "WICHTIG fuer eine treffende, NICHT austauschbare Erklaerung:\n"
        "- Richte dich nach den begriffsspezifischen Nachfrage-Treibern. Nenne Wetter/"
        "Wochenende NUR, wenn der Begriff dafuer anfaellig ist UND die Zahlen es stuetzen."
        " Bei Energy Drink z. B. eher Arbeits-/Lernkontext statt Wetter.\n"
        "- Beziehe dich konkret auf die uebergebenen Zahlen: Rang des Tages, z-Score/"
        "Einordnung, Abweichung zu Vortag/7-Tage-Schnitt, Peak/Tief.\n"
        "- Unterscheide klar zwischen einem ungewoehnlichen Ausschlag und einem normalen "
        "Tag (an normalen Tagen ist die richtige Aussage: kein besonderer Anlass).\n"
        "- Vermeide Standardfloskeln; jede Erklaerung soll zu genau diesem Begriff und Tag "
        "passen. ERFINDE KEINE konkreten Nachrichten/Einzelereignisse.\n"
        "Antworte als JSON mit 'explanation' (2-3 Saetze, nennt konkrete Zahlen) und "
        "'factors' (2-3 kurze, begriffsspezifische Faktoren)."
    )
    response = client.chat.completions.create(
        model=OPENAI_MODEL,
        temperature=0.9,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": _day_facts(ctx)},
        ],
    )
    data = json.loads(response.choices[0].message.content)
    data["source"] = f"openai:{OPENAI_MODEL}"
    return data


def interpret_day(ctx: dict) -> dict:
    """Tageserklaerung erzeugen — OpenAI falls Key vorhanden, sonst Fallback."""
    if OPENAI_API_KEY:
        try:
            return _day_openai(ctx)
        except Exception:  # noqa: BLE001 - Fallback bei jedem API-Fehler
            logger.exception("OpenAI-Aufruf fuer Tagesanalyse fehlgeschlagen, nutze Fallback")
            result = _day_rule_based(ctx)
            result["source"] = "rule-based-fallback"
            return result
    return _day_rule_based(ctx)


# --- Qualitative Insights aus Top-/Rising-Queries --------------------------

# Marken-Whitelist (untere Schreibweise). Substring-Match — die Query-Listen
# sind klein genug, dass falsche Treffer praktisch nicht vorkommen.
BRAND_WHITELIST: tuple[str, ...] = (
    # Eistee
    "pfanner", "lipton", "arizona", "rauch", "elephant bay", "volvic",
    "san benedetto", "jana", "teekanne",
    # Eiskaffee / Cold Brew / Iced Latte
    "more nutrition", "more", "nescafe", "bärenmarke", "krüger", "hochwald",
    "nespresso", "nestle", "esn", "starbucks", "mcdonald's", "mcdonalds",
    "ironmaxx",
    # Energy Drink
    "monster", "red bull", "fresubin", "holy", "rockstar", "effect", "booster",
    "dextro", "powerade", "celsius", "bullit", "carabao", "sting", "relentless",
)
RETAILER_WHITELIST: tuple[str, ...] = (
    "lidl", "rewe", "edeka", "aldi", "kaufland", "penny", "netto",
)
RECIPE_TOKENS: tuple[str, ...] = ("rezept", "selber machen", "machen")


def _normalize_brand(name: str) -> str:
    """Marken-Schreibweise zum Anzeigen normalisieren (Title Case mit Ausnahmen)."""
    special = {
        "mcdonald's": "McDonald's",
        "mcdonalds": "McDonald's",
        "red bull": "Red Bull",
        "elephant bay": "Elephant Bay",
        "san benedetto": "San Benedetto",
        "more nutrition": "More Nutrition",
        "bärenmarke": "Bärenmarke",
        "esn": "ESN",
    }
    return special.get(name, name.title())


def _detect_brands(queries: list[dict]) -> list[dict]:
    """Marken aus den Queries extrahieren, mit Beleg-Liste je Marke."""
    evidence: dict[str, list[str]] = {}
    interest_sum: dict[str, int] = {}
    seen_pairs: set[tuple[str, str]] = set()
    for q in queries:
        text = q["query"].lower()
        for brand in BRAND_WHITELIST:
            if brand in text and (brand, text) not in seen_pairs:
                seen_pairs.add((brand, text))
                evidence.setdefault(brand, []).append(q["query"])
                interest_sum[brand] = interest_sum.get(brand, 0) + int(q["interest"])
    # Sortierung nach Summe des Suchinteresses → relevanteste Marken zuerst.
    ordered = sorted(evidence, key=lambda b: interest_sum.get(b, 0), reverse=True)
    return [
        {"brand": _normalize_brand(b), "evidence": evidence[b][:3]}
        for b in ordered
    ]


def _detect_retailers(queries: list[dict]) -> list[str]:
    found = []
    for q in queries:
        text = q["query"].lower()
        for r in RETAILER_WHITELIST:
            if r in text and r.title() not in found:
                found.append(r.title())
    return found


def _detect_recipe_demand(queries: list[dict]) -> bool:
    return any(
        any(token in q["query"].lower() for token in RECIPE_TOKENS)
        for q in queries
    )


def _breakout_themes(rising: list[dict], limit: int = 5) -> list[str]:
    breakouts = [q["query"] for q in rising if q.get("breakout")]
    return breakouts[:limit]


def _insights_facts(payload: dict) -> str:
    """Top- und Rising-Queries als Faktenblock für den Prompt aufbereiten."""
    def _fmt(q: dict) -> str:
        if q.get("breakout"):
            tag = "BREAKOUT"
        elif q.get("increase_pct") is not None:
            tag = f"{q['increase_pct']:+.0f}%"
        else:
            tag = ""
        return f'  - "{q["query"]}" (interest {q["interest"]}{", " + tag if tag else ""})'

    top_block = "\n".join(_fmt(q) for q in payload["top"][:15])
    rising_block = "\n".join(_fmt(q) for q in payload["rising"][:15])
    return (
        f"Begriff: {payload['term']}\n"
        f"Top-Queries (sortiert nach Suchinteresse, 0-100):\n{top_block}\n\n"
        f"Rising-Queries (sortiert nach Steigerung, 'Breakout' = neu/sprunghaft):\n"
        f"{rising_block}"
    )


def _insights_rule_based(payload: dict) -> dict:
    """Deterministische Insights aus Marken-/Händler-/Rezept-Whitelist (Fallback)."""
    term = payload["term"]
    combined = list(payload["top"]) + list(payload["rising"])
    brands = _detect_brands(combined)
    retailers = _detect_retailers(combined)
    recipe = _detect_recipe_demand(combined)
    breakouts = _breakout_themes(payload["rising"])

    summary_parts: list[str] = []
    if brands:
        top_brands = ", ".join(b["brand"] for b in brands[:3])
        summary_parts.append(f"Markenprägend bei '{term}' sind {top_brands}.")
    else:
        summary_parts.append(
            f"'{term}' wird nicht von wenigen dominanten Marken getragen."
        )
    if retailers:
        summary_parts.append(
            f"Handelsketten im Fokus: {', '.join(retailers[:3])}."
        )
    if recipe:
        summary_parts.append("Rezept-/DIY-Nachfrage ist sichtbar.")
    if breakouts:
        summary_parts.append(f"Aufkommende Themen: {', '.join(breakouts[:3])}.")

    return {
        "term": term,
        "brand_focus": brands[:5],
        "retailer_focus": retailers[:5],
        "recipe_demand": recipe,
        "breakout_themes": breakouts,
        "summary": " ".join(summary_parts),
        "source": "rule-based",
    }


def _insights_openai(payload: dict) -> dict:
    """KI-Variante der Insights — gleiche Struktur, mit besseren Formulierungen."""
    from openai import OpenAI

    client = OpenAI(api_key=OPENAI_API_KEY)
    system = (
        "Du analysierst Google-Trends-Top- und Rising-Queries einer Produktkategorie "
        "und leitest daraus qualitative Insights ab. Erfinde nichts: jede genannte "
        "Marke, jeder Händler und jedes Thema muss als Substring in den übergebenen "
        "Queries vorkommen.\n"
        "Antworte als JSON mit den Feldern:\n"
        "- 'brand_focus' (Liste aus {brand: string, evidence: [string, ...]}) — bis zu 5 "
        "dominante Marken mit 1-3 wörtlichen Belegen aus den Queries.\n"
        "- 'retailer_focus' (Liste aus string) — bis zu 5 erwähnte Handelsketten.\n"
        "- 'recipe_demand' (bool) — ob Rezept-/DIY-Anfragen relevant sind.\n"
        "- 'breakout_themes' (Liste aus string) — bis zu 5 sprunghaft wachsende Themen.\n"
        "- 'summary' (string, 2-3 Sätze) — was diese Queries über die Käufer:innen verraten."
    )
    response = client.chat.completions.create(
        model=OPENAI_MODEL,
        temperature=0.6,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": _insights_facts(payload)},
        ],
    )
    data = json.loads(response.choices[0].message.content)
    data["term"] = payload["term"]
    data["source"] = f"openai:{OPENAI_MODEL}"
    # Defaultwerte falls die KI ein Feld weggelassen hat.
    data.setdefault("brand_focus", [])
    data.setdefault("retailer_focus", [])
    data.setdefault("recipe_demand", False)
    data.setdefault("breakout_themes", [])
    data.setdefault("summary", "")
    return data


def insights(payload: dict) -> dict:
    """Insights erzeugen — OpenAI falls Key vorhanden, sonst Fallback."""
    if OPENAI_API_KEY:
        try:
            return _insights_openai(payload)
        except Exception:  # noqa: BLE001 - Fallback bei jedem API-Fehler
            logger.exception("OpenAI-Aufruf fuer Insights fehlgeschlagen, nutze Fallback")
            result = _insights_rule_based(payload)
            result["source"] = "rule-based-fallback"
            return result
    return _insights_rule_based(payload)


def top_brands_for_term(payload: dict, limit: int = 3) -> list[str]:
    """Top-N Marken als reine Namensliste (für /recommendation-Prompt-Kontext)."""
    brands = _detect_brands(list(payload["top"]) + list(payload["rising"]))
    return [b["brand"] for b in brands[:limit]]

# Cold Drinks — Google Trends Analyse (Deutschland)

Containerisierte Anwendung, die Google-Trends-Suchdaten der Kategorie **Cold Drinks**
verarbeitet, visualisiert und AI-gestützt interpretiert. Drei Services kommunizieren
ausschließlich über HTTP: ein **Data Service** (Kennzahlen), ein **AI Service**
(Interpretation) und ein **Nuxt-Frontend** (Visualisierung).

## 1. Executive Summary

Untersucht wurde die Kategorie *Cold Drinks* mit fünf thematisch vergleichbaren Begriffen
über die letzten 30 Tage in Deutschland. Die Anwendung liest die exportierte CSV ein,
berechnet pro Begriff Durchschnitt, Höchstwert, Trend und einen **Opportunity-Score** und
lässt daraus von einer KI eine konkrete **Sortiments- und Einkaufsempfehlung** ableiten
(„Demand Radar"). Die zentrale Erkenntnis ist, dass **Eistee** das Suchinteresse klar
dominiert und am 2. Mai 2026 seinen Höchstwert von 100 erreicht — also klar zum *Pushen*.
**Energy Drink** liegt auf konstant hohem Niveau (stabiler *Cash Cow*), während
**Eiskaffee** stark schwankt und **Iced Latte** sowie **Cold Brew Kaffee** im unteren
Bereich liegen — Cold Brew als kleine *Wachstumswette*. Damit wird relatives Suchinteresse
zu einer konkreten Geschäftsentscheidung.

## 2. Ziele des Projekts

Ziel des Projekts ist es, rohe und relative Google-Trends-Daten in nachvollziehbare,
datenbasierte Aussagen zu überführen — eine Tabelle mit Werten zwischen 0 und 100 ist
für sich genommen schwer zu deuten. Methodisch verdichten wir pro Begriff das aktuelle
Niveau (letzte 7 Tage) und das Momentum (Steigung) zu einem **Opportunity-Score**
(Gewichtung 0.65 Niveau, 0.35 Momentum), aus dem die Sortimentsempfehlung abgeleitet
wird. Untersucht wird, welche kalten Getränke im Frühsommer das größte Suchinteresse
auf sich ziehen und wie es sich entwickelt. Über die Top- und Rising-Queries löst sich
der Trend zusätzlich auf Marken- (z. B. Pfanner, Lipton, Monster) und Begriffsebene
auf, inklusive Breakouts wie *italienischer eistee*. Es geht ausdrücklich nicht um
absolute Verkaufszahlen, sondern um relatives Suchinteresse.

## 3. Anwendung und Nutzung

Die Anwendung wird lokal mit Docker Compose gestartet (siehe Abschnitt *How to start*);
alternativ läuft sie unverändert im Kubernetes-Cluster (Docker Desktop / kind / minikube)
über `kubectl apply -k .`. Nach dem Start ruft man im Browser das Dashboard auf, das
automatisch die Zeitreihe, das Ranking, die Demand-Radar-Empfehlung und die KI-
Tagesanalyse beim Klick auf einen Punkt der Linie lädt. Über das Insights-Panel lassen
sich pro Begriff Top- und Rising-Suchanfragen ansehen. Potenzielle Nutzer:innen sind
Personen aus Marketing, Produktmanagement oder Marktforschung, die schnell einen
Überblick über Such-Trends benötigen, ohne selbst Daten aufbereiten zu müssen.

## 4. Datenanalyse und Ergebnisse

Ranking nach durchschnittlichem Interesse: Eistee (≈ 61) vor Energy Drink (≈ 44),
Eiskaffee (≈ 40), Iced Latte (≈ 20) und Cold Brew Kaffee (≈ 2). Der auffälligste Peak
liegt bei Eistee mit dem Maximalwert 100 am 2. Mai 2026 (wetter-/ereignisbedingt).
Eiskaffee schwankt stark, Energy Drink bleibt durchgehend gefragt, Cold Brew Kaffee
auf Nischenniveau. Die Top-Queries zeigen klar markenprägende Kategorien: Eistee
wird von *Pfanner*, *Lipton* und *Arizona* getragen, Energy Drink von *Monster*,
*Red Bull* und auffallend *Fresubin*. Bei Cold Brew Kaffee überwiegen dagegen
Rezept-Suchen (`cold brew rezept`) — typisches Aufsteigerprodukt ohne dominante
Marke. Rising-Queries weisen *Breakouts* wie *protein eistee* und *italienischer
eistee* aus, also wachsende Subsegmente innerhalb etablierter Kategorien.

## 5. Visualisierung

Die Anwendung kombiniert vier aufeinander abgestimmte Darstellungen, damit sich Niveau,
Verlauf und Empfehlung gegenseitig stützen. Ein Liniendiagramm zeigt den Zeitverlauf
aller fünf Begriffe, ein Balkendiagramm das Ranking nach Mean. Eine Demand-Radar-Tabelle
verdichtet pro Produkt Score, Quadrant und KI-Empfehlung, eine Kennzahlen-Tabelle liefert
Mean, Peak und Trend im Detail. Das Liniendiagramm ist interaktiv: Klick auf einen
Datenpunkt erzeugt eine KI-Tagesanalyse, die den Wert über Kalender- und Saison-Kontext
(Feiertage, Wochentag, Wetter) plausibel erklärt. Ein Insights-Panel zeigt pro Begriff
Top- und Rising-Suchanfragen tabellarisch und fasst die dominanten Marken, Handelsketten
und Rezept-Themen KI-gestützt als Chips zusammen.

## 6. Herausforderungen und Learnings

Fachlich war die korrekte Deutung der relativen 0–100-Skala die Hauptaufgabe — sie bildet
nur Verhältnisse ab, kein absolutes Volumen. Technisch trennen wir strikt: nur der Data
Service liest die CSV, alle anderen Services kommunizieren ausschließlich über HTTP. Der Browser
spricht ausschließlich mit dem Frontend; data-service und ai-service sind nur intern
erreichbar, das Frontend proxied `/api/data/*` und `/api/ai/*` über Nuxt-Server-Routen
(BFF-Pattern, durchgesetzt zusätzlich per NetworkPolicy). Um Kosten und Antwortzeit zu senken,
cachen wir die KI-Tagesanalyse pro `(term, date)` (TTLCache, max. 500 Einträge, 1h) und
die Empfehlung als Single-Slot. Als Lerneffekt nehmen wir mit, dass strukturierte
Kennzahlen den AI-Output deutlich konkreter und nachvollziehbarer machen als reine
Textgenerierung — die Prompts referenzieren ausschließlich übergebene Zahlen und Listen.

## 7. Zukunftsvision

Naheliegend wäre ein automatisierter, wöchentlicher Pull direkt aus der Google-Trends-
API statt manueller CSV-Exporte. Auf der AI-Seite ließen sich konkrete Modelle ergänzen:
**Prophet** oder **ARIMA** für eine 7- bis 30-Tage-Prognose je Begriff und **Isolation
Forest** oder z-Score-basierte Detektion für Anomalien, die ungewöhnliche Tagesabweichungen
aktiv per Webhook oder Slack-Alert melden, sobald sie eine konfigurierbare Schwelle
überschreiten. Inhaltlich wäre ein Vergleich mehrerer Kategorien (z. B. Cold Drinks vs.
Supplements) und Regionen (DE/AT/CH) interessant, um saisonale Muster gegeneinander zu
spiegeln. Im Frontend fehlen aktuell noch Filter (Begriffe ein-/ausblenden), CSV-Exporte
der berechneten Kennzahlen und eine permanente Ablage historischer Snapshots zum
Vergleich über Monate.

---

## Architektur

```
Browser ──HTTP──> Frontend (Nuxt 3, :3000)
                     │
        ┌────────────┴─────────────┐
        ▼ HTTP                      ▼ HTTP
  Data Service (:8000)        AI Service (:8001)
        ▲                            │
        └──────── HTTP ──────────────┘
```

- **Data Service** (Python/FastAPI): liest CSV, berechnet Mean/Peak/Trend +
  **Opportunity-Score**, liefert JSON.
- **AI Service** (Python/FastAPI): holt Kennzahlen per HTTP, erzeugt mit OpenAI eine
  Sortimentsempfehlung und je Tag eine Ereignis-Erklärung. Ohne API-Key: regelbasierter
  Fallback.
- **Frontend** (Nuxt 3): zwei Visualisierungen, Geschäftsempfehlung und Tabellen.

Verwendete Begriffe (5): Eistee, Eiskaffee, Energy Drink, Iced Latte, Cold Brew Kaffee.
Nullspalten *Matcha Latte kalt* / *Softdrinks* wurden ausgefiltert (max. 5 Begriffe).

## How to start (Docker)

```bash
cp .env.example .env   # OPENAI_API_KEY eintragen, ggf. LOCAL_PORT anpassen
docker compose up -d --build

# Nur das Frontend ist extern erreichbar — Data/AI laufen intern (BFF):
# Frontend:    http://localhost:${LOCAL_PORT}             (Default 3000)
# Data API:    http://localhost:${LOCAL_PORT}/api/data/metrics
# AI API:      http://localhost:${LOCAL_PORT}/api/ai/recommendation
```

## How to start (Kubernetes)

Voraussetzung: Cluster (Docker Desktop / kind / minikube).

```bash
# 1. Versionierte Images bauen (Tag-Names muessen zu k8s/*.yaml passen)
docker build -t cold-drinks/data-service:1.0.1 ./data-service
docker build -t cold-drinks/ai-service:1.0.1   ./ai-service
docker build -t cold-drinks/frontend:1.0.1     ./frontend

# (kind) Images in den Cluster laden:
# kind load docker-image cold-drinks/data-service:1.0.1 cold-drinks/ai-service:1.0.1 cold-drinks/frontend:1.0.1

# 2. ingress-nginx installieren (Pflicht — ohne Controller hat die Ingress-
#    Ressource keine ADDRESS und nichts ist ueber Port 80 erreichbar)
kubectl apply -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/controller-v1.11.3/deploy/static/provider/cloud/deploy.yaml
kubectl wait -n ingress-nginx --for=condition=ready pod --selector=app.kubernetes.io/component=controller --timeout=120s

# 3. CSV-Verzeichnis als ConfigMap (Data-Service mountet es read-only;
#    enthält Zeitreihe + Top-/Rising-Queries pro Begriff)
kubectl create configmap csv-data --from-file=data/

# 4. OpenAI-Key in der Repo-Root-Datei .env eintragen (Single Source of Truth
#    fuer Docker Compose und Kubernetes; .env ist gitignored).
cp .env.example .env
#    danach .env oeffnen und OPENAI_API_KEY=sk-... eintragen.

# 5. Manifeste deployen (Kustomize generiert das Secret aus .env)
kubectl apply -k .

# 6a. Aufruf ueber den Ingress (ingress-nginx horcht cluster-weit auf Port 80;
#     nur das Frontend ist extern erreichbar, /api/data und /api/ai werden
#     vom Frontend-Pod intern an die Cluster-Services proxied — BFF-Pattern):
#     http://localhost/                      -> Frontend
#     http://localhost/api/data/metrics      -> Data API (via Frontend-Proxy)
#     http://localhost/api/ai/recommendation -> AI API   (via Frontend-Proxy)

# 6b. Eigenen Port nutzen (LOCAL_PORT aus .env, Default 3000)
#     Wenn Port 80 belegt ist oder man einen anderen Host-Port will,
#     statt des Ingress einfach port-forwarden:
source .env  # bzw. unter PowerShell: . .\.env  (oder $env:LOCAL_PORT=3000)
kubectl port-forward svc/frontend ${LOCAL_PORT:-3000}:3000
#     Aufruf:  http://localhost:${LOCAL_PORT}
```

## Sicherheit

Hardening-Layer im Überblick:

- **Container non-root**: alle Dockerfiles nutzen einen non-root User (UID 10001 / `node`).
- **K8s `securityContext`**: `runAsNonRoot`, `readOnlyRootFilesystem`, alle Capabilities gedroppt, `seccompProfile: RuntimeDefault`.
- **CORS** auf konfigurierte Origins (statt `*`), **Input-Validation** per Whitelist + Typen → ungültiges erzeugt `HTTP 422`.
- **NetworkPolicy** Default-Deny + explizite Allow-Regeln (siehe [k8s/network-policy.yaml](k8s/network-policy.yaml)).
- **Begrenzter Cache** (`TTLCache(maxsize=500, ttl=3600)`) gegen DoS.
- **Kein Exception-Leakage** nach außen; **Secret-Hygiene**: `.env` ist gitignored.

## Image-Scan (Trivy)

[Trivy](https://aquasecurity.github.io/trivy/) prüft Container-Images auf bekannte CVEs
in OS-Paketen und Sprach-Dependencies — ergänzt die Härtung um die Frage, ob die
Base-Images (`python:3.12-slim`, `node:20-slim`) noch sicher sind.

```bash
trivy image --severity HIGH,CRITICAL cold-drinks/data-service:1.0.0
trivy image --severity HIGH,CRITICAL cold-drinks/ai-service:1.0.0
trivy image --severity HIGH,CRITICAL cold-drinks/frontend:1.0.0
```

Erwartet: keine `HIGH`/`CRITICAL`-Funde. Sonst Base-Image-Tag aktualisieren oder per
SHA256-Digest pinnen (`FROM python:3.12-slim@sha256:<digest>`).

## Tests

Backend (Pytest + respx-Mocks) — je Service `python -m venv .venv`,
`.venv/bin/pip install -r requirements-dev.txt`, dann `.venv/bin/pytest`
(unter Windows: `.venv\Scripts\pytest`). Erwartete Counts: data-service ~30,
ai-service ~22. Frontend: `cd frontend && npm ci && npm test` (~11 Tests).
Linting: `ruff check .` in den Python-Services, `npm run lint && npm run typecheck`
im Frontend.

## Repository-Inhalt

- `data-service/`, `ai-service/`, `frontend/` — Code, Dockerfile, Tests je Service
- `docker-compose.yml`, `k8s/` — lokale und Kubernetes-Bereitstellung
- `data/time_series.csv` — Interest over time (Export Google Trends, 30 Tage, DE)
- `data/top_queries_*.csv`, `data/rising_queries_*.csv` — Top- und Rising-Queries je Begriff
- `notebooklm_pitch.md` — Quelltext fuer den Audio-Pitch (NotebookLM)
- `Pitch.m4a` — fertiger Audio-Pitch (ca. 2 Min, NotebookLM Audio Overview)
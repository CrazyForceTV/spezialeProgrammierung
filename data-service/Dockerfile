FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Anwendungscode ins Image kopieren. Die CSV wird zur Laufzeit als Volume
# (Compose) bzw. ConfigMap (Kubernetes) gemountet, damit Datenupdates kein
# Image-Rebuild benoetigen.
COPY app ./app

# Non-root User aus Sicherheitsgruenden: Container laeuft NICHT als root.
RUN adduser --disabled-password --gecos "" --uid 10001 appuser \
 && mkdir -p /app/data \
 && chown -R appuser:appuser /app
USER appuser

ENV CSV_PATH=/app/data/time_series.csv

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

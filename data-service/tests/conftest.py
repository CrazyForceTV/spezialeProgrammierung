"""Test-Konfiguration: CSV-Pfad auf die im Repo enthaltene Datei verweisen.

Die Tests laufen ausserhalb des Containers, daher muss CSV_PATH umgesetzt
werden, bevor `app.metrics` importiert wird.
"""

from __future__ import annotations

import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CSV_FILE = REPO_ROOT / "data" / "time_series.csv"

os.environ["CSV_PATH"] = str(CSV_FILE)

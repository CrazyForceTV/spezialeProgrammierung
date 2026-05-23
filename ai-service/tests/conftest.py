"""Test-Setup: stelle sicher, dass kein OPENAI_API_KEY gesetzt ist.

Tests muessen den regelbasierten Fallback testen und duerfen keine echten
OpenAI-Calls absetzen.
"""

from __future__ import annotations

import os

os.environ.pop("OPENAI_API_KEY", None)

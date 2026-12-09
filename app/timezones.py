"""Orari con fuso: i voli arrivano con orari locali senza fuso, qui si convertono in UTC.

Il fuso di ogni aeroporto sta in `app/data/airports.json` (campo `tz`, nome IANA).
Se manca o non e' valido si ricade sugli orari locali, senza errori.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

AIRPORTS_FILE = Path(__file__).resolve().parent / "data" / "airports.json"


@lru_cache
def _tz_names() -> dict[str, str]:
    try:
        data = json.loads(AIRPORTS_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {a["iata"]: a["tz"] for a in data if a.get("iata") and a.get("tz")}


@lru_cache(maxsize=None)
def airport_zone(iata: str) -> ZoneInfo | None:
    """Fuso dell'aeroporto, o None se sconosciuto o non valido."""
    name = _tz_names().get((iata or "").upper())
    if not name:
        return None
    try:
        return ZoneInfo(name)
    except Exception:  # fuso non valido o database fusi assente
        return None


def to_utc(local_iso: str, iata: str) -> datetime | None:
    """Orario locale ISO dell'aeroporto -> datetime UTC (con fuso). None se il fuso non e' noto."""
    zone = airport_zone(iata)
    if zone is None:
        return None
    return datetime.fromisoformat(local_iso).replace(tzinfo=zone).astimezone(timezone.utc)


def enough_gap(arrival_iso: str, arrival_airport: str, departure_iso: str, departure_airport: str,
               gap: timedelta) -> bool:
    """True se la partenza e' almeno `gap` dopo l'arrivo.

    Confronta in UTC quando i fusi di entrambi gli aeroporti sono noti,
    altrimenti sugli orari locali cosi' come sono.
    """
    arr = to_utc(arrival_iso, arrival_airport)
    dep = to_utc(departure_iso, departure_airport)
    if arr is not None and dep is not None:
        return dep >= arr + gap
    return datetime.fromisoformat(departure_iso) >= datetime.fromisoformat(arrival_iso) + gap

"""Prezzo più basso per ogni giorno (sola andata), per colorare il calendario.

Usa la libreria open source `flights`/fli (0.11+): Google ha spento il vecchio servizio
"calendar graph", quindi la libreria legge la pagina di Google Flights di ogni singolo
giorno (più richieste in parallelo). Con fasce orarie e scali massimi il prezzo è quello
del volo più economico che li rispetta.
"""

from __future__ import annotations

import threading
from datetime import date, timedelta

from .cache import TTLCache
from .config import settings
from .flights import GoogleHints

MAX_DAYS = 61
_cache = TTLCache(6 * 60 * 60, max_items=500)  # i prezzi del calendario cambiano lentamente
_lock = threading.Lock()  # una ricerca di calendario alla volta: ognuna fa già tante richieste in parallelo


class DatePricesError(Exception):
    pass


def _airports(codes: list[str]):
    from fli.models import Airport

    out = []
    for c in codes:
        a = getattr(Airport, c.upper(), None)
        if a is not None:
            out.append([a, 0])
    return out


def fetch_date_prices(origins: list[str], destinations: list[str], start: str, end: str,
                      adults: int = 1, hints: GoogleHints | None = None) -> dict[str, float]:
    """{'YYYY-MM-DD': prezzo minimo} per i giorni tra start ed end (inclusi). Bloccante.

    Con `hints` (fasce orarie di partenza/arrivo e massimo di scali) il prezzo di ogni giorno è quello
    del volo più economico che rispetta quei limiti, come sul calendario di Google Flights.
    """
    d0, d1 = date.fromisoformat(start), date.fromisoformat(end)
    today = date.today()
    if d0 < today:
        d0 = today
    if d1 < d0:
        return {}
    if (d1 - d0).days + 1 > MAX_DAYS:
        d1 = d0 + timedelta(days=MAX_DAYS - 1)

    key = (tuple(sorted(origins)), tuple(sorted(destinations)), d0.isoformat(), d1.isoformat(), adults, hints)
    cached = _cache.get(key)
    if cached is not None:
        return cached

    from fli.models import (DateSearchFilters, FlightSegment, MaxStops, PassengerInfo, SeatType,
                            TimeRestrictions, TripType)
    from fli.search import SearchDates

    search = SearchDates()

    restrictions = None
    stops = MaxStops.ANY
    if hints is not None:
        if any(v is not None for v in (hints.earliest_departure_hour, hints.latest_departure_hour,
                                       hints.earliest_arrival_hour, hints.latest_arrival_hour)):
            restrictions = TimeRestrictions(
                earliest_departure=hints.earliest_departure_hour, latest_departure=hints.latest_departure_hour,
                earliest_arrival=hints.earliest_arrival_hour, latest_arrival=hints.latest_arrival_hour)
        stops = {0: MaxStops.NON_STOP, 1: MaxStops.ONE_STOP_OR_FEWER,
                 2: MaxStops.TWO_OR_FEWER_STOPS}.get(hints.max_stops, MaxStops.ANY)

    def one_pair(o: str, d: str) -> dict[str, float]:
        dep, arr = _airports([o]), _airports([d])
        if not dep or not arr:
            return {}
        filters = DateSearchFilters(
            trip_type=TripType.ONE_WAY,
            passenger_info=PassengerInfo(adults=adults),
            flight_segments=[FlightSegment(departure_airport=dep, arrival_airport=arr, travel_date=d0.isoformat(),
                                         time_restrictions=restrictions)],
            stops=stops,
            seat_type=SeatType.ECONOMY,
            from_date=d0.isoformat(),
            to_date=d1.isoformat(),
        )
        with _lock:
            found = search.search(filters, currency=settings.currency, language=settings.language, country="IT")
        return {r.date[0].date().isoformat(): round(r.price) for r in found or [] if r.price and r.price > 0}

    # Una ricerca per coppia di aeroporti; per ogni giorno si tiene il prezzo minimo.
    prices: dict[str, float] = {}
    errors = []
    pairs = [(o, d) for o in origins for d in destinations if o != d]
    for o, d in pairs:
        try:
            got = one_pair(o, d)
        except Exception as exc:  # rete, limiti di Google
            errors.append(f"{o}-{d}: {exc}")
            continue
        for day, p in got.items():
            if d0.isoformat() <= day <= d1.isoformat() and (day not in prices or p < prices[day]):
                prices[day] = p
    if not prices and errors:
        raise DatePricesError("; ".join(errors)[:300])
    if not prices:
        return {}  # niente cache per i risultati vuoti
    _cache.set(key, prices)
    return prices

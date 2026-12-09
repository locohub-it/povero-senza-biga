from datetime import timedelta

from app import timezones
from app.flights import Itinerary, Segment
from app.search import build_chains
from app.timezones import airport_zone, enough_gap, to_utc


def it(o, d, dep, arr, fn, price=20):
    return Itinerary(origin=o, destination=d, date=dep[:10], price=price, currency="EUR", airlines=["X"],
                     segments=[Segment(o, "", d, "", dep, arr, 100, fn, "X", "")])


def test_airports_have_valid_zone():
    assert str(airport_zone("BRI")) == "Europe/Rome"
    assert str(airport_zone("LHR")) == "Europe/London"
    assert str(airport_zone("JFK")) == "America/New_York"
    assert airport_zone("ZZZ") is None


def test_to_utc():
    assert to_utc("2026-12-15T12:00", "FCO").hour == 11   # Roma UTC+1
    assert to_utc("2026-12-15T12:00", "LHR").hour == 12   # Londra UTC+0
    assert to_utc("2026-12-15T12:00", "ZZZ") is None


def test_local_looks_ok_but_utc_not():
    # arrivo a Londra 10:00 (UTC 10:00), ripartenza da Roma 12:30 (UTC 11:30): locale 2h30, UTC 1h30
    first = [it("BRI", "LHR", "2026-12-15T06:00", "2026-12-15T10:00", "A1")]
    second = [it("FCO", "BRI", "2026-12-15T12:30", "2026-12-15T13:30", "A2")]
    assert build_chains([first, second], 2, 10) == []
    # stessa coppia con soglia 1h: passa
    assert len(build_chains([first, second], 1, 10)) == 1


def test_local_looks_bad_but_utc_ok():
    # arrivo a Roma 10:00 (UTC 09:00), ripartenza da Londra 11:30 (UTC 11:30): locale 1h30, UTC 2h30
    first = [it("LHR", "FCO", "2026-12-15T05:00", "2026-12-15T10:00", "A1")]
    second = [it("LHR", "BRI", "2026-12-15T11:30", "2026-12-15T14:30", "A2")]
    assert len(build_chains([first, second], 2, 10)) == 1


def test_far_timezones():
    # arrivo a New York 20:00 (UTC 01:00 del 16), ripartenza da Roma 06:00 del 16 (UTC 05:00): 4h
    assert enough_gap("2026-12-15T20:00", "JFK", "2026-12-16T06:00", "FCO", timedelta(hours=4))
    assert not enough_gap("2026-12-15T20:00", "JFK", "2026-12-16T06:00", "FCO", timedelta(hours=5))


def test_unknown_airport_falls_back_to_local():
    # senza fuso per uno dei due: orari locali, come prima
    assert enough_gap("2026-12-15T10:00", "ZZZ", "2026-12-15T13:00", "LHR", timedelta(hours=3))
    assert not enough_gap("2026-12-15T10:00", "LHR", "2026-12-15T12:59", "ZZZ", timedelta(hours=3))


def test_invalid_zone_falls_back_to_local(monkeypatch):
    monkeypatch.setattr(timezones, "_tz_names", lambda: {"AAA": "Not/AZone", "BBB": "Europe/Rome"})
    timezones.airport_zone.cache_clear()
    try:
        assert airport_zone("AAA") is None
        assert enough_gap("2026-12-15T10:00", "AAA", "2026-12-15T13:00", "BBB", timedelta(hours=3))
    finally:
        timezones.airport_zone.cache_clear()

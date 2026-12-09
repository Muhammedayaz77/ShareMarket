from datetime import datetime, timezone

from backend.app.api.routes.broker import normalize_candle_timestamp


def test_naive_angel_one_timestamp_is_interpreted_as_ist():
    value = normalize_candle_timestamp("2026-12-09T09:15:00")
    assert value == datetime(2026, 12, 9, 3, 45)


def test_offset_aware_timestamp_is_converted_to_utc():
    value = normalize_candle_timestamp("2026-12-09T09:15:00+05:30")
    assert value == datetime(2026, 12, 9, 3, 45)


def test_z_timestamp_remains_utc():
    value = normalize_candle_timestamp("2026-12-09T03:45:00Z")
    assert value == datetime(2026, 12, 9, 3, 45)

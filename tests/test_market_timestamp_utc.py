from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from backend.app.api.routes.market import _as_utc_aware


def test_naive_database_timestamp_is_treated_as_utc():
    value = _as_utc_aware(datetime(2026, 12, 14, 3, 45))
    assert value == datetime(2026, 12, 14, 3, 45, tzinfo=timezone.utc)


def test_offset_aware_timestamp_is_normalized_to_utc():
    value = _as_utc_aware(datetime(2026, 12, 14, 9, 15, tzinfo=ZoneInfo("Asia/Kolkata")))
    assert value == datetime(2026, 12, 14, 3, 45, tzinfo=timezone.utc)

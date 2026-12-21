from datetime import datetime, timezone
from decimal import Decimal

import pytest

from scripts.import_nse_bhavcopy import parse_date, parse_decimal, pick


def test_parse_udiff_trade_date_to_utc_naive():
    result = parse_date("2026-12-18")
    assert result == datetime(2026, 12, 17, 18, 30)


def test_parse_legacy_date():
    assert parse_date("18-12-2026") == datetime(2026, 12, 17, 18, 30)


def test_pick_udiff_column_alias():
    assert pick({"TckrSymb": "RELIANCE"}, "symbol") == "RELIANCE"


def test_parse_decimal_rejects_non_positive_prices():
    with pytest.raises(ValueError):
        parse_decimal("0", "close")


def test_parse_decimal_removes_thousands_separator():
    assert parse_decimal("1,234.50", "close") == Decimal("1234.50")

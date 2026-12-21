from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from datetime import datetime, time, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.app.db.session import SessionLocal, init_db
from backend.app.repositories.market_data import MarketDataRepository

IST = ZoneInfo("Asia/Kolkata")
ALIASES = {
    "symbol": ("TckrSymb", "SYMBOL", "Symbol", "symbol"),
    "series": ("SctySrs", "SERIES", "Series", "series"),
    "date": ("TradDt", "BizDt", "TIMESTAMP", "Date", "date"),
    "open": ("OpnPric", "OPEN_PRICE", "OPEN", "Open", "open"),
    "high": ("HghPric", "HIGH_PRICE", "HIGH", "High", "high"),
    "low": ("LwPric", "LOW_PRICE", "LOW", "Low", "low"),
    "close": ("ClsPric", "CLOSE_PRICE", "CLOSE", "Close", "close"),
    "volume": ("TtlTradgVol", "TOTTRDQTY", "TOTAL_TRADED_QUANTITY", "Volume", "volume"),
}


def pick(row: dict[str, str], field: str) -> str:
    for name in ALIASES[field]:
        value = row.get(name)
        if value not in (None, ""):
            return str(value).strip()
    raise ValueError(f"Missing required NSE bhavcopy column for {field}; columns={list(row)}")


def parse_date(value: str) -> datetime:
    value = value.strip()
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%d-%b-%Y"):
        try:
            return datetime.strptime(value, fmt).replace(tzinfo=IST).astimezone(timezone.utc).replace(tzinfo=None)
        except ValueError:
            pass
    raise ValueError(f"Unsupported NSE trade date: {value}")


def parse_decimal(value: str, field: str) -> Decimal:
    try:
        number = Decimal(value.replace(",", "").strip())
    except (InvalidOperation, AttributeError) as exc:
        raise ValueError(f"Invalid {field}: {value}") from exc
    if not number.is_finite() or number <= 0:
        raise ValueError(f"Invalid non-positive {field}: {value}")
    return number


def import_bhavcopy(path: Path, db) -> dict:
    repository = MarketDataRepository(db)
    imported = skipped = 0
    trade_dates: set[str] = set()
    instruments: dict[str, dict] = {}
    candle_rows: list[dict] = []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            raise ValueError("The supplied file is not a readable CSV.")
        for row in reader:
            try:
                symbol = pick(row, "symbol").upper()
                series = pick(row, "series").upper()
                if not re.fullmatch(r"[A-Z0-9&.-]{1,32}", symbol) or series != "EQ":
                    skipped += 1
                    continue
                candle_time = parse_date(pick(row, "date"))
                open_price = parse_decimal(pick(row, "open"), "open")
                high = parse_decimal(pick(row, "high"), "high")
                low = parse_decimal(pick(row, "low"), "low")
                close = parse_decimal(pick(row, "close"), "close")
                volume = int(pick(row, "volume").replace(",", ""))
                if volume < 0 or high < max(open_price, close, low) or low > min(open_price, close, high):
                    skipped += 1
                    continue
                token = f"NSE-EOD:{symbol}"
                instruments[token] = {
                    "exchange": "NSE", "symbol": symbol, "name": symbol,
                    "symbol_token": token, "instrument_type": "EQ",
                    "is_active": True, "source": "NSE_BHAVCOPY",
                }
                candle_rows.append({
                    "exchange": "NSE", "symbol_token": token, "interval": "ONE_DAY",
                    "candle_time": candle_time, "open": open_price, "high": high,
                    "low": low, "close": close, "volume": volume,
                    "provider": "NSE_BHAVCOPY",
                })
                imported += 1
                trade_dates.add(candle_time.date().isoformat())
            except (ValueError, TypeError):
                skipped += 1
    repository.upsert_instruments(list(instruments.values()))
    repository.upsert_candles(candle_rows)
    return {
        "provider": "NSE_BHAVCOPY",
        "data_type": "OFFICIAL_NSE_END_OF_DAY",
        "file": path.name,
        "rows_imported": imported,
        "rows_skipped": skipped,
        "trade_dates_utc": sorted(trade_dates),
        "note": "EOD-only data; not intraday candles and not suitable for live intraday signals.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Import an officially downloaded NSE equity UDiFF/bhavcopy CSV.")
    parser.add_argument("csv_file", type=Path, help="Path to the official NSE bhavcopy CSV (already downloaded).")
    args = parser.parse_args()
    if not args.csv_file.is_file():
        parser.error(f"File not found: {args.csv_file}")
    init_db()
    with SessionLocal() as db:
        result = import_bhavcopy(args.csv_file, db)
    print(json.dumps(result, indent=2))
    return 0 if result["rows_imported"] else 2


if __name__ == "__main__":
    raise SystemExit(main())

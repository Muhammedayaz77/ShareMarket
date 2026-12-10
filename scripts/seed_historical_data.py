from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.app.db.session import SessionLocal, init_db
from backend.app.services.historical_data import YAHOO_SYMBOLS, download_and_store_yahoo_history


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Download Yahoo Finance historical NSE candles and save them to the configured database."
    )
    parser.add_argument("--period", default="30d", help="Yahoo period, e.g. 5d, 1mo, 3mo (5m data is usually limited to recent history).")
    parser.add_argument("--interval", choices=("5m", "15m", "1d"), default="5m")
    parser.add_argument("--symbols", default=",".join(YAHOO_SYMBOLS), help="Comma-separated NSE symbols without .NS")
    parser.add_argument("--export-dir", default="data/historical_test_data", help="Also save downloaded source-labelled CSV files here.")
    args = parser.parse_args()

    symbols = tuple(value.strip().upper() for value in args.symbols.split(",") if value.strip())
    if not symbols:
        parser.error("At least one symbol is required.")

    init_db()
    with SessionLocal() as db:
        result = download_and_store_yahoo_history(db, symbols, args.period, args.interval, args.export_dir)
    print(json.dumps(result, indent=2))
    print(f"CSV export directory: {args.export_dir}")
    if result["candles_stored"] == 0:
        print("No candles were stored. Check internet access, Yahoo availability, symbols and date range.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

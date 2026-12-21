from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.app.models.entities import Candle, Instrument
from backend.app.repositories.market_data import MarketDataRepository

logger = logging.getLogger(__name__)

INTERVAL_MAP = {"5m": "FIVE_MINUTE", "1d": "ONE_DAY"}


class DatabaseHandler:
    """Single market-data access point used by API/services.

    Historical CSV data and future broker candles share the same normalized
    Candle/Instrument schema. Consumers should use these methods rather than
    reading CSV files or querying a provider directly.
    """

    def __init__(self, db: Session):
        self.db = db
        self.repository = MarketDataRepository(db)

    def list_instruments(self, exchange: str = "NSE") -> list[Instrument]:
        return self.repository.list_equity_instruments(exchange)

    def get_candles(
        self, exchange: str, token: str, interval: str,
        start: datetime, end: datetime,
    ) -> list[Candle]:
        # Source boundary: currently reads normalized historical/broker rows
        # from SQL storage. Future live-provider routing belongs here only.
        return self.repository.candles(exchange, token, interval, start, end)

    def get_data_status(self) -> dict[str, Any]:
        rows = self.db.execute(
            select(
                Candle.provider, Candle.interval, func.count(Candle.id),
                func.min(Candle.candle_time), func.max(Candle.candle_time),
            ).group_by(Candle.provider, Candle.interval)
            .order_by(Candle.provider, Candle.interval)
        ).all()
        active = self.db.scalar(
            select(func.count(Instrument.id)).where(Instrument.is_active.is_(True))
        ) or 0
        return {
            "active_instruments": active,
            "total_candles": sum(row[2] for row in rows),
            "datasets": [{
                "provider": provider,
                "interval": interval,
                "candle_count": count,
                "first_timestamp": first.isoformat() if first else None,
                "last_timestamp": last.isoformat() if last else None,
                "data_type": ({
                    "YAHOO_FINANCE": "HISTORICAL_TEST_DATA",
                    "NSE_BHAVCOPY": "OFFICIAL_NSE_END_OF_DAY",
                    "ANGEL_ONE_HISTORICAL": "BROKER_HISTORICAL",
                    "ANGEL_ONE_WEBSOCKET": "LIVE_MARKET_DATA",
                }.get(provider, "SOURCE_LABELLED_MARKET_DATA")),
            } for provider, interval, count, first, last in rows],
        }


def seed_historical_csv_data(db: Session, repository_root: Path | None = None) -> dict[str, Any]:
    """Import committed historical CSV snapshots into SQL storage once.

    This is intentionally idempotent: if Yahoo test candles already exist,
    startup will not duplicate or overwrite them.
    """
    root = repository_root or Path(__file__).resolve().parents[3]
    data_dir = root / "data" / "historical_test_data"
    manifest_path = data_dir / "manifest.json"
    if not manifest_path.exists():
        return {"status": "SKIPPED", "reason": "Historical data manifest not found.", "candles_imported": 0}

    existing = db.scalar(select(func.count(Candle.id)).where(Candle.provider == "YAHOO_FINANCE")) or 0
    if existing:
        return {"status": "ALREADY_LOADED", "candles_imported": 0, "existing_candles": existing}

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("classification") != "HISTORICAL_TEST_DATA_NOT_OFFICIAL_NSE_NOT_LIVE":
        raise ValueError("Historical CSV manifest classification is missing or unexpected.")

    instruments: dict[str, Instrument] = {}
    candles: list[Candle] = []
    loaded_datasets = 0

    for dataset in manifest.get("datasets", []):
        if dataset.get("status") != "DOWNLOADED" or int(dataset.get("rows", 0)) <= 0:
            continue
        symbol = str(dataset["symbol"]).upper()
        interval_key = str(dataset["interval"])
        interval = INTERVAL_MAP.get(interval_key)
        if interval is None:
            continue
        csv_path = data_dir / f"{symbol}_{interval_key}.csv"
        if not csv_path.exists():
            logger.warning("Historical CSV missing: %s", csv_path)
            continue

        frame = pd.read_csv(csv_path, index_col="timestamp", parse_dates=["timestamp"])
        required = {"open", "high", "low", "close", "volume"}
        if not required.issubset(frame.columns):
            logger.warning("Skipping malformed historical CSV: %s", csv_path)
            continue

        token = f"YF:{symbol}"
        instruments.setdefault(token, Instrument(
            exchange="NSE",
            symbol=symbol,
            name=f"{symbol} (Yahoo historical test data)",
            symbol_token=token,
            instrument_type="EQ",
            is_active=True,
            source="YAHOO_FINANCE",
        ))

        for timestamp, row in frame.iterrows():
            values = pd.to_numeric(row[list(required)], errors="coerce")
            if values.isna().any():
                continue
            open_price, high, low, close = (float(row[key]) for key in ("open", "high", "low", "close"))
            if min(open_price, high, low, close) <= 0:
                continue
            if high < max(open_price, close, low) or low > min(open_price, close, high):
                continue
            stamp = pd.Timestamp(timestamp)
            if stamp.tzinfo is None:
                stamp = stamp.tz_localize("Asia/Kolkata")
            stamp = stamp.tz_convert("UTC").to_pydatetime().replace(tzinfo=None)
            candles.append(Candle(
                exchange="NSE",
                symbol_token=token,
                interval=interval,
                candle_time=stamp,
                open=open_price,
                high=high,
                low=low,
                close=close,
                volume=max(0, int(row["volume"])),
                provider="YAHOO_FINANCE",
                received_at=datetime.now(timezone.utc).replace(tzinfo=None),
            ))
        loaded_datasets += 1

    db.add_all(instruments.values())
    db.add_all(candles)
    db.commit()
    result = {
        "status": "LOADED" if candles else "NO_DATA",
        "symbols": len(instruments),
        "datasets": loaded_datasets,
        "candles_imported": len(candles),
        "classification": manifest.get("classification"),
        "source": manifest.get("source"),
    }
    logger.info("Historical CSV seed result: %s", result)
    return result

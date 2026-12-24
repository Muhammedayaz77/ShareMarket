from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session
from backend.app.models.entities import Candle, Instrument

class MarketDataRepository:
    def __init__(self, db: Session):
        self.db = db

    def upsert_instruments(self, rows: list[dict]) -> int:
        count = 0
        for row in rows:
            item = self.db.scalar(select(Instrument).where(
                Instrument.exchange == row["exchange"],
                Instrument.symbol_token == row["symbol_token"],
            ))
            if item is None:
                self.db.add(Instrument(**row))
            else:
                for key, value in row.items():
                    setattr(item, key, value)
            count += 1
        self.db.commit()
        return count

    def list_equity_instruments(self, exchange: str = "NSE") -> list[Instrument]:
        return list(self.db.scalars(select(Instrument).where(
            Instrument.exchange == exchange,
            Instrument.is_active.is_(True),
            Instrument.instrument_type.in_([None, "EQ", "EQUITY"]),
        ).order_by(Instrument.symbol)).all())

    def upsert_candles(self, rows: list[dict]) -> int:
        count = 0
        for row in rows:
            key = (row["exchange"], row["symbol_token"], row["interval"], row["candle_time"])
            item = self.db.scalar(select(Candle).where(
                Candle.exchange == key[0], Candle.symbol_token == key[1],
                Candle.interval == key[2], Candle.candle_time == key[3],
            ))
            if item is None:
                self.db.add(Candle(**row))
            else:
                for field in ("open", "high", "low", "close", "volume", "provider"):
                    if field in row:
                        setattr(item, field, row[field])
                item.received_at = row.get("received_at", datetime.now(timezone.utc))
            count += 1
        self.db.commit()
        return count

    def candles(self, exchange: str, token: str, interval: str, start: datetime, end: datetime) -> list[Candle]:
        return list(self.db.scalars(select(Candle).where(
            Candle.exchange == exchange, Candle.symbol_token == token,
            Candle.interval == interval, Candle.candle_time >= start,
            Candle.candle_time <= end,
        ).order_by(Candle.candle_time)).all())

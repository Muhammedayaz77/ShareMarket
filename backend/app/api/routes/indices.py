from __future__ import annotations

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.dependencies import get_angel_one_service
from backend.app.db.session import get_db
from backend.app.models.entities import Candle
from backend.app.services.angel_one import AngelOneService
from backend.app.services.index_analysis import INDEX_UNIVERSE, build_index_analysis
from backend.app.repositories.market_data import MarketDataRepository

router = APIRouter(prefix="/market/indices", tags=["index-analysis"])


class IndexHistoryRequest(BaseModel):
    interval: str = Field(default="FIVE_MINUTE", pattern="^(ONE_MINUTE|FIVE_MINUTE|FIFTEEN_MINUTE|THIRTY_MINUTE|ONE_HOUR)$")
    days: int = Field(default=5, ge=1, le=30)


def _index_or_404(index_key: str) -> dict:
    item = INDEX_UNIVERSE.get(index_key.lower())
    if item is None:
        raise HTTPException(status_code=404, detail="Supported indices: nifty50, sensex.")
    return item


@router.get("")
def list_indices(angel: AngelOneService = Depends(get_angel_one_service)) -> dict:
    definitions = list(INDEX_UNIVERSE.values())
    if not angel.status().get("connected"):
        return {"connected": False, "provider": "Angel One SmartAPI", "items": [
            {**item, "quote": None, "status": "BROKER_NOT_CONNECTED"} for item in definitions
        ]}
    exchange_tokens: dict[str, list[str]] = {}
    for item in definitions:
        exchange_tokens.setdefault(item["exchange"], []).append(item["symbol_token"])
    try:
        response = angel.market_quote("OHLC", exchange_tokens)
        fetched = ((response.get("data") or {}).get("fetched") or [])
        by_token = {str(row.get("symbolToken")): row for row in fetched}
        items = []
        for item in definitions:
            quote = by_token.get(item["symbol_token"])
            items.append({
                **item,
                "quote": quote,
                "status": "LIVE_QUOTE" if quote else "QUOTE_UNAVAILABLE",
            })
        return {"connected": True, "provider": "Angel One SmartAPI", "received_at": datetime.now(timezone.utc).isoformat(), "items": items}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Angel One index quote request failed: {exc}") from exc


@router.post("/{index_key}/history")
def fetch_index_history(
    index_key: str,
    request: IndexHistoryRequest,
    db: Session = Depends(get_db),
    angel: AngelOneService = Depends(get_angel_one_service),
) -> dict:
    item = _index_or_404(index_key)
    if not angel.status().get("connected"):
        raise HTTPException(status_code=409, detail="Connect Angel One before fetching index history.")
    now = datetime.now(ZoneInfo("Asia/Kolkata"))
    start = now - timedelta(days=request.days)
    params = {
        "exchange": item["exchange"],
        "symboltoken": item["symbol_token"],
        "interval": request.interval,
        "fromdate": start.strftime("%Y-%m-%d %H:%M"),
        "todate": now.strftime("%Y-%m-%d %H:%M"),
    }
    try:
        response = angel.historical_candles(params)
        rows = response.get("data") or []
        normalized = []
        for row in rows:
            if not isinstance(row, (list, tuple)) or len(row) < 6:
                continue
            parsed = datetime.fromisoformat(str(row[0]).replace("Z", "+00:00"))
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=ZoneInfo("Asia/Kolkata"))
            stamp = parsed.astimezone(timezone.utc).replace(tzinfo=None)
            o, h, low, close = map(float, row[1:5])
            if min(o, h, low, close) <= 0 or h < max(o, low, close) or low > min(o, h, close):
                continue
            normalized.append({
                "exchange": item["exchange"], "symbol_token": item["symbol_token"],
                "interval": request.interval, "candle_time": stamp,
                "open": o, "high": h, "low": low, "close": close,
                "volume": 0, "provider": "ANGEL_ONE_INDEX_HISTORICAL",
            })
        stored = MarketDataRepository(db).upsert_candles(normalized) if normalized else 0
        return {
            "index": item["name"], "exchange": item["exchange"], "interval": request.interval,
            "requested_days": request.days, "received_candles": len(normalized),
            "stored_candles": stored, "provider": "Angel One SmartAPI",
            "volume_note": "Index volume is not available as traded volume; stored as zero and excluded from analysis.",
        }
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Index history request failed: {exc}") from exc


@router.get("/{index_key}/candles")
def get_index_candles(
    index_key: str,
    interval: str = Query(default="FIVE_MINUTE", pattern="^(ONE_MINUTE|FIVE_MINUTE|FIFTEEN_MINUTE|THIRTY_MINUTE|ONE_HOUR)$"),
    limit: int = Query(default=300, ge=50, le=1000),
    db: Session = Depends(get_db),
) -> dict:
    item = _index_or_404(index_key)
    rows = db.scalars(
        select(Candle).where(
            Candle.exchange == item["exchange"],
            Candle.symbol_token == item["symbol_token"],
            Candle.interval == interval,
            Candle.provider.in_(["ANGEL_ONE_INDEX_HISTORICAL", "ANGEL_ONE_INDEX_WEBSOCKET"]),
        ).order_by(Candle.candle_time.desc()).limit(limit)
    ).all()
    rows = list(reversed(rows))
    if not rows:
        return {"index": item["name"], "interval": interval, "count": 0, "items": []}
    frame = pd.DataFrame([{
        "timestamp": row.candle_time, "open": float(row.open), "high": float(row.high),
        "low": float(row.low), "close": float(row.close), "volume": 0,
    } for row in rows])
    calculated = __import__("backend.app.services.indicators", fromlist=["calculate_indicators"]).calculate_indicators(frame)
    items = []
    for candle in calculated.to_dict(orient="records"):
        stamp = candle["timestamp"].replace(tzinfo=timezone.utc)
        items.append({
            "time": int(stamp.timestamp()),
            "open": float(candle["open"]), "high": float(candle["high"]),
            "low": float(candle["low"]), "close": float(candle["close"]),
            "volume": 0,
            "ema_9": None if pd.isna(candle["ema_9"]) else float(candle["ema_9"]),
            "ema_20": None if pd.isna(candle["ema_20"]) else float(candle["ema_20"]),
            "ema_50": None if pd.isna(candle["ema_50"]) else float(candle["ema_50"]),
            "vwap": None if pd.isna(candle["vwap"]) else float(candle["vwap"]),
        })
    return {"index": item["name"], "interval": interval, "count": len(items), "items": items}


@router.get("/{index_key}/analysis")
def analyse_index(
    index_key: str,
    interval: str = Query(default="FIVE_MINUTE", pattern="^(ONE_MINUTE|FIVE_MINUTE|FIFTEEN_MINUTE|THIRTY_MINUTE|ONE_HOUR)$"),
    limit: int = Query(default=200, ge=50, le=1000),
    db: Session = Depends(get_db),
) -> dict:
    item = _index_or_404(index_key)
    rows = db.scalars(
        select(Candle).where(
            Candle.exchange == item["exchange"],
            Candle.symbol_token == item["symbol_token"],
            Candle.interval == interval,
            Candle.provider.in_(["ANGEL_ONE_INDEX_HISTORICAL", "ANGEL_ONE_INDEX_WEBSOCKET"]),
        ).order_by(Candle.candle_time.desc()).limit(limit)
    ).all()
    rows = list(reversed(rows))
    if not rows:
        return {
            "index": item["name"], "exchange": item["exchange"], "status": "NO_DATA",
            "direction": "WAIT", "score": 0,
            "message": "No stored Angel One index candles. Connect Angel One and fetch history first.",
        }
    frame = pd.DataFrame([{
        "timestamp": row.candle_time, "open": float(row.open), "high": float(row.high),
        "low": float(row.low), "close": float(row.close), "volume": 0,
    } for row in rows])
    result = build_index_analysis(frame, interval)
    last_time = rows[-1].candle_time.replace(tzinfo=timezone.utc)
    age_seconds = max(0, (datetime.now(timezone.utc) - last_time).total_seconds())
    result.update({
        "index": item["name"], "exchange": item["exchange"],
        "symbol_token": item["symbol_token"],
        "last_candle_at": last_time.isoformat(),
        "data_age_seconds": int(age_seconds),
        "data_freshness": "FRESH" if age_seconds <= 600 else "STALE",
        "warning": "Analysis uses stored historical candles. Refresh quotes separately; stale candles must not be treated as a live signal.",
    })
    if age_seconds > 600:
        result["direction"] = "WAIT"
        result["observation"] = "Stored candles are stale. Refresh market data before drawing a directional conclusion."
        result.setdefault("risks", []).append("Data is older than 10 minutes.")
    return result

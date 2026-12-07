from datetime import datetime
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.app.core.config import get_settings
from backend.app.services.angel_one import (
    AngelOneNotConfiguredError,
    angel_one_service,
)

router = APIRouter(prefix="/broker/angelone", tags=["broker"])


class QuoteRequest(BaseModel):
    mode: Literal["LTP", "OHLC", "FULL"] = "FULL"
    exchange_tokens: dict[str, list[str]] = Field(
        min_length=1,
        description='Example: {"NSE": ["3045"]}. Use the official Angel One instrument master token.',
    )


class CandleRequest(BaseModel):
    exchange: Literal["NSE", "BSE"] = "NSE"
    symboltoken: str = Field(min_length=1, max_length=32)
    interval: Literal["ONE_MINUTE", "THREE_MINUTE", "FIVE_MINUTE", "TEN_MINUTE", "FIFTEEN_MINUTE", "THIRTY_MINUTE", "ONE_HOUR", "ONE_DAY"]
    fromdate: datetime
    todate: datetime


@router.get("/status")
def broker_status() -> dict:
    return angel_one_service.status()


@router.post("/connect")
def connect_broker() -> dict:
    try:
        return angel_one_service.connect()
    except AngelOneNotConfiguredError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Angel One connection failed: {exc}") from exc


@router.post("/market-data/quote")
def market_quote(request: QuoteRequest) -> dict:
    try:
        return angel_one_service.market_quote(request.mode, request.exchange_tokens)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.post("/market-data/candles")
def historical_candles(request: CandleRequest) -> dict:
    if request.fromdate >= request.todate:
        raise HTTPException(status_code=422, detail="fromdate must be earlier than todate.")
    settings = get_settings()
    _ = settings  # Keep configuration validation in the API process before broker access.
    params = {
        "exchange": request.exchange,
        "symboltoken": request.symboltoken,
        "interval": request.interval,
        "fromdate": request.fromdate.strftime("%Y-%m-%d %H:%M"),
        "todate": request.todate.strftime("%Y-%m-%d %H:%M"),
    }
    try:
        return angel_one_service.historical_candles(params)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

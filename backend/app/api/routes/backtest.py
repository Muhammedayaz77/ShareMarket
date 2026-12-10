from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select
from backend.app.db.session import get_db
from backend.app.models.entities import Candle
from pydantic import BaseModel, Field
import pandas as pd
from backend.app.services.backtesting import run_backtest
from backend.app.services.database_handler import DatabaseHandler
from backend.app.core.dependencies import get_database_handler

router = APIRouter(prefix="/backtest", tags=["backtesting"])

class BacktestRequest(BaseModel):
    candles: list[dict] = Field(min_length=60, max_length=20000)
    starting_capital: Decimal = Field(default=Decimal("5000"), gt=0, le=Decimal("10000"))
    risk_per_trade: Decimal = Field(default=Decimal("25"), gt=0, le=Decimal("50"))

@router.post("/run")
def backtest(request: BacktestRequest) -> dict:
    try:
        return run_backtest(pd.DataFrame(request.candles), request.starting_capital, request.risk_per_trade)
    except (ValueError, KeyError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/run-stored")
def backtest_stored_candles(token: str, start: str, end: str, interval: str = "FIVE_MINUTE",
                            starting_capital: Decimal = Decimal("5000"),
                            risk_per_trade: Decimal = Decimal("25"),
                            handler: DatabaseHandler = Depends(get_database_handler)) -> dict:
    from datetime import datetime
    if starting_capital <= 0 or starting_capital > Decimal("10000"):
        raise HTTPException(status_code=422, detail="Starting capital must be between ₹1 and ₹10,000.")
    if risk_per_trade < Decimal("25") or risk_per_trade > Decimal("50"):
        raise HTTPException(status_code=422, detail="Risk per trade must be ₹25–₹50.")
    start_dt, end_dt = datetime.fromisoformat(start), datetime.fromisoformat(end)
    if start_dt >= end_dt:
        raise HTTPException(status_code=422, detail="start must be earlier than end.")
    rows = handler.get_candles("NSE", token, interval, start_dt, end_dt)
    if len(rows) < 60:
        raise HTTPException(status_code=422, detail="At least 60 stored historical candles are required.")
    frame = pd.DataFrame([{"timestamp": x.candle_time, "open": float(x.open), "high": float(x.high),
        "low": float(x.low), "close": float(x.close), "volume": x.volume} for x in rows])
    result = run_backtest(frame, starting_capital, risk_per_trade)
    providers = sorted({row.provider for row in rows})
    result["source"] = ", ".join(providers) if providers else "Stored market candles"
    result["data_type"] = "HISTORICAL_TEST_DATA" if providers and set(providers) == {"YAHOO_FINANCE"} else "SOURCE_LABELLED_MARKET_DATA"
    result["candles_used"] = len(rows)
    result["period"] = {"start": start, "end": end, "interval": interval}
    return result

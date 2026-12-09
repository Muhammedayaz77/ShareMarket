from decimal import Decimal
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
import pandas as pd
from backend.app.services.backtesting import run_backtest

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

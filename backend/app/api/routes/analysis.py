from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
import pandas as pd
from backend.app.services.indicators import calculate_indicators
from backend.app.services.scanner import scan_candidates

router = APIRouter(prefix="/analysis", tags=["analysis"])

class CandleInput(BaseModel):
    timestamp: str
    open: float = Field(gt=0)
    high: float = Field(gt=0)
    low: float = Field(gt=0)
    close: float = Field(gt=0)
    volume: int = Field(ge=0)

class IndicatorRequest(BaseModel):
    candles: list[CandleInput] = Field(min_length=1, max_length=5000)

@router.post("/indicators")
def calculate(request: IndicatorRequest) -> dict:
    try:
        frame = calculate_indicators(pd.DataFrame([c.model_dump() for c in request.candles]))
        frame = frame.where(pd.notna(frame), None)
        return {"count": len(frame), "items": frame.to_dict(orient="records"), "data_type": "request_supplied_ohlcv"}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

@router.post("/scan/rank")
def rank_candidates(candidates: list[dict]) -> dict:
    if len(candidates) > 2000:
        raise HTTPException(status_code=422, detail="Maximum 2000 candidates per scan.")
    return scan_candidates(candidates)

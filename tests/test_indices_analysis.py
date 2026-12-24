import pandas as pd
import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.db.session import Base
from backend.app.models.entities import Candle
from backend.app.repositories.market_data import MarketDataRepository


from backend.app.services.index_analysis import INDEX_UNIVERSE, build_index_analysis


@pytest.fixture
def db():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = session_factory()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(engine)
        engine.dispose()


def test_supported_index_tokens_and_segments():
    assert INDEX_UNIVERSE["nifty50"]["symbol_token"] == "99926000"
    assert INDEX_UNIVERSE["nifty50"]["exchange"] == "NSE"
    assert INDEX_UNIVERSE["sensex"]["symbol_token"] == "99919000"
    assert INDEX_UNIVERSE["sensex"]["exchange"] == "BSE"


def test_index_analysis_waits_for_minimum_candle_history():
    frame = pd.DataFrame({
        "timestamp": pd.date_range("2026-12-01", periods=20, freq="5min"),
        "open": [100.0] * 20, "high": [101.0] * 20,
        "low": [99.0] * 20, "close": [100.0] * 20, "volume": [0] * 20,
    })
    result = build_index_analysis(frame, "FIVE_MINUTE")
    assert result["status"] == "INSUFFICIENT_DATA"
    assert result["direction"] == "WAIT"


def test_index_analysis_outputs_price_only_direction_and_levels():
    close = [100 + i * 0.2 for i in range(80)]
    frame = pd.DataFrame({
        "timestamp": pd.date_range("2026-12-01", periods=80, freq="5min"),
        "open": close, "high": [x + 0.5 for x in close],
        "low": [x - 0.5 for x in close], "close": close, "volume": [0] * 80,
    })
    result = build_index_analysis(frame, "FIVE_MINUTE")
    assert result["status"] == "READY"
    assert result["direction"] in {"BULLISH", "BEARISH", "WAIT"}
    assert result["levels"]["support"] < result["levels"]["resistance"]
    assert "volume" in result["volume_note"].lower()


def test_duplicate_index_candle_upsert_refreshes_existing_row(db):
    repository = MarketDataRepository(db)
    candle = {
        "exchange": "NSE",
        "symbol_token": "99926000",
        "interval": "FIVE_MINUTE",
        "candle_time": pd.Timestamp("2026-12-01T03:45:00Z").to_pydatetime().replace(tzinfo=None),
        "open": 100.0,
        "high": 102.0,
        "low": 99.0,
        "close": 101.0,
        "volume": 0,
        "provider": "ANGEL_ONE_INDEX_HISTORICAL",
    }
    repository.upsert_candles([candle])
    changed = {**candle, "close": 101.5, "provider": "ANGEL_ONE_INDEX_WEBSOCKET"}
    repository.upsert_candles([changed])
    rows = list(db.scalars(select(Candle)).all())
    assert len(rows) == 1
    assert float(rows[0].close) == 101.5
    assert rows[0].provider == "ANGEL_ONE_INDEX_WEBSOCKET"

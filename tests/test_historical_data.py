from datetime import datetime
from decimal import Decimal

import pandas as pd
import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.db.session import Base
from backend.app.models.entities import Candle, Instrument
from backend.app.services.historical_data import store_yahoo_history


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


def test_yahoo_history_is_saved_as_source_labelled_test_data(db):
    index = pd.date_range("2026-11-30 09:15", periods=3, freq="5min", tz="Asia/Kolkata")
    frame = pd.DataFrame({
        "Open": [100.0, 101.0, 100.5],
        "High": [102.0, 102.0, 101.5],
        "Low": [99.5, 100.0, 100.0],
        "Close": [101.0, 100.5, 101.2],
        "Volume": [1000, 1200, 900],
    }, index=index)

    result = store_yahoo_history(db, "SBIN", frame, "5m")

    assert result["stored"] == 3
    assert result["provider"] == "YAHOO_FINANCE"
    assert result["data_type"] == "HISTORICAL_TEST_DATA"
    instrument = db.scalar(select(Instrument).where(Instrument.symbol_token == "YF:SBIN"))
    assert instrument is not None
    assert instrument.source == "YAHOO_FINANCE"
    candles = list(db.scalars(select(Candle).order_by(Candle.candle_time)).all())
    assert len(candles) == 3
    assert all(item.provider == "YAHOO_FINANCE" for item in candles)
    assert candles[0].candle_time == datetime(2026, 11, 30, 3, 45)


def test_yahoo_history_rejects_invalid_ohlc(db):
    frame = pd.DataFrame({
        "Open": [100.0], "High": [99.0], "Low": [98.0],
        "Close": [100.0], "Volume": [100],
    }, index=pd.DatetimeIndex(["2026-11-30 09:15"], tz="Asia/Kolkata"))
    result = store_yahoo_history(db, "SBIN", frame, "5m")
    assert result["stored"] == 0
    assert db.scalar(select(Candle.id)) is None


def test_yahoo_history_rejects_unsupported_interval(db):
    with pytest.raises(ValueError):
        store_yahoo_history(db, "SBIN", pd.DataFrame(), "2m")

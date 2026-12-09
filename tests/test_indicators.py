import pandas as pd
import pytest
from backend.app.services.indicators import calculate_indicators
from backend.app.services.ranking import score_candidate
from backend.app.services.scanner import scan_candidates

def sample_candles(count=80):
    return pd.DataFrame({
        "timestamp": pd.date_range("2026-01-01 09:15", periods=count, freq="5min"),
        "open": [100 + i * 0.2 for i in range(count)],
        "high": [101 + i * 0.2 for i in range(count)],
        "low": [99 + i * 0.2 for i in range(count)],
        "close": [100.5 + i * 0.2 for i in range(count)],
        "volume": [1000 + (i % 7) * 100 for i in range(count)],
    })

def test_indicator_engine_calculates_required_columns():
    result = calculate_indicators(sample_candles())
    for column in ("rsi_14", "ema_9", "ema_20", "ema_50", "vwap", "macd", "macd_signal", "atr_14"):
        assert column in result.columns
    assert result.iloc[-1]["ema_50"] > 0
    assert result.iloc[-1]["atr_14"] > 0

def test_indicator_engine_rejects_missing_ohlcv():
    with pytest.raises(ValueError):
        calculate_indicators(pd.DataFrame({"close": [1]}))

def test_scanner_does_not_force_three_signals():
    result = scan_candidates([])
    assert result["buy"] == []
    assert result["sell"] == []
    assert result["forced_signals"] is False

def test_ranker_rejects_unconfirmed_falling_stock():
    row = {"close": 90, "ema_9": 95, "ema_20": 100, "ema_50": 105, "vwap": 98, "rsi_14": 50, "macd": -1, "macd_signal": -0.5, "volume_ratio": 0.8, "atr_14": 2}
    assert score_candidate(row) is None

def test_rank_score_is_bounded_to_100():
    row = {"close": 120, "ema_9": 119, "ema_20": 118, "ema_50": 117, "vwap": 118,
           "rsi_14": 62, "macd": 1.2, "macd_signal": 1.0, "volume_ratio": 2.2, "atr_14": 1.5}
    result = score_candidate(row)
    assert result is not None
    assert 0 <= result.score <= 100

def test_risk_engine_respects_capital_and_loss_limits():
    from decimal import Decimal
    from backend.app.services.risk import build_trade_plan
    plan = build_trade_plan("BUY", Decimal("100"), Decimal("99"), Decimal("102"),
                            Decimal("50"), open_positions=0)
    assert plan.quantity > 0
    assert plan.capital_required <= Decimal("5000")
    assert plan.maximum_estimated_loss <= Decimal("50")
    assert plan.reward_risk >= Decimal("1.5")


def test_risk_engine_rejects_second_open_position():
    from decimal import Decimal
    from backend.app.services.risk import build_trade_plan
    with pytest.raises(ValueError):
        build_trade_plan("BUY", Decimal("100"), Decimal("99"), Decimal("102"),
                         Decimal("25"), open_positions=1)


def test_risk_engine_rejects_low_reward_risk():
    from decimal import Decimal
    from backend.app.services.risk import build_trade_plan
    with pytest.raises(ValueError):
        build_trade_plan("BUY", Decimal("100"), Decimal("99"), Decimal("100.5"),
                         Decimal("25"), open_positions=0)

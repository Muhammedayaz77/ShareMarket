import pandas as pd

from backend.app.services.index_analysis import INDEX_UNIVERSE, build_index_analysis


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

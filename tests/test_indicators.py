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


def test_backtest_requires_sufficient_candle_history():
    from backend.app.services.backtesting import run_backtest
    with pytest.raises(ValueError):
        run_backtest(sample_candles(30))


def test_paper_trade_prevents_duplicate_idempotency_key():
    from decimal import Decimal
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy.pool import StaticPool
    from backend.app.db.session import Base
    from backend.app.models.entities import Order, Position, TradeJournal
    from backend.app.services.paper_trading import open_paper_position
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    with Session() as db:
        first = open_paper_position(db, symbol="TEST", token="123", side="BUY", quantity=1,
                                    price=Decimal("100"), idempotency_key="same-key")
        second = open_paper_position(db, symbol="TEST", token="123", side="BUY", quantity=1,
                                     price=Decimal("100"), idempotency_key="same-key")
        assert first["duplicate"] is False
        assert second["duplicate"] is True
        assert db.query(Position).count() == 1


def test_daily_loss_allowance_stops_new_risk():
    from decimal import Decimal
    from backend.app.services.risk import remaining_daily_loss
    assert remaining_daily_loss(Decimal("0"), Decimal("100")) == Decimal("100")
    assert remaining_daily_loss(Decimal("-75"), Decimal("100")) == Decimal("25")
    assert remaining_daily_loss(Decimal("-100"), Decimal("100")) == Decimal("0")
    assert remaining_daily_loss(Decimal("-120"), Decimal("100")) == Decimal("0")


def test_backtest_returns_cost_and_drawdown_metrics():
    from backend.app.services.backtesting import run_backtest
    result = run_backtest(sample_candles(80))
    assert "estimated_charges_and_slippage" in result
    assert "maximum_drawdown_percent" in result
    assert result["open_position_at_end"] is False


def test_candle_aggregator_converts_smartapi_paise_to_rupees():
    from decimal import Decimal
    from backend.app.services.candle_aggregator import CandleAggregator
    assert CandleAggregator._to_price(12345) == Decimal("123.45")


def test_schema_compiles_for_mysql_dialect():
    from sqlalchemy import create_mock_engine
    from backend.app.db.session import Base
    from backend.app.models import entities  # noqa: F401
    statements = []
    engine = create_mock_engine("mysql+pymysql://", lambda sql, *args, **kwargs: statements.append(str(sql.compile(dialect=engine.dialect))))
    Base.metadata.create_all(engine)
    assert any("market_candles" in statement for statement in statements)


def test_ranker_confirms_both_bullish_and_bearish_setups():
    buy = {"close":120,"ema_9":119,"ema_20":118,"ema_50":117,"vwap":118,
           "rsi_14":62,"macd":1.2,"macd_signal":1.0,"volume_ratio":2.2,"atr_14":1.5}
    sell = {"close":80,"ema_9":81,"ema_20":82,"ema_50":83,"vwap":82,
            "rsi_14":38,"macd":-1.2,"macd_signal":-1.0,"volume_ratio":2.2,"atr_14":1.5}
    assert score_candidate(buy).direction == "BUY"
    assert score_candidate(sell).direction == "SELL"


def test_scanner_caps_each_direction_at_three():
    from backend.app.services.scanner import scan_candidates
    buy = {"close":120,"ema_9":119,"ema_20":118,"ema_50":117,"vwap":118,
           "rsi_14":62,"macd":1.2,"macd_signal":1.0,"volume_ratio":2.2,"atr_14":1.5}
    candidates = [{"symbol": f"BUY{i}", "indicators": buy} for i in range(5)]
    result = scan_candidates(candidates, limit_per_side=3)
    assert len(result["buy"]) == 3
    assert result["sell"] == []
    assert result["forced_signals"] is False


def test_vwap_resets_at_new_trading_session():
    frame = sample_candles(40)
    frame["timestamp"] = list(pd.date_range("2026-01-01 09:15", periods=20, freq="5min")) + list(pd.date_range("2026-01-02 09:15", periods=20, freq="5min"))
    result = calculate_indicators(frame)
    first_new_session = result.iloc[20]
    expected = (first_new_session["high"] + first_new_session["low"] + first_new_session["close"]) / 3
    assert first_new_session["vwap"] == pytest.approx(expected)


def test_paper_position_close_creates_net_pnl_journal():
    from decimal import Decimal
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy.pool import StaticPool
    from backend.app.db.session import Base
    from backend.app.models.entities import TradeJournal
    from backend.app.services.paper_trading import open_paper_position, close_paper_position
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    with Session() as db:
        opened = open_paper_position(db, symbol="TEST", token="123", side="BUY", quantity=1,
                                      price=Decimal("100"), idempotency_key="paper-close-test")
        closed = close_paper_position(db, opened["position_id"], Decimal("102"), "unit test")
        journal = db.query(TradeJournal).one()
        assert closed["status"] == "CLOSED"
        assert journal.net_pnl == Decimal("2") - journal.charges
        assert journal.charges > 0


def test_paper_position_auto_closes_when_stop_is_hit():
    from datetime import datetime, timezone
    from decimal import Decimal
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy.pool import StaticPool
    from backend.app.db.session import Base
    from backend.app.models.entities import Position, TradeJournal
    from backend.app.services.paper_trading import open_paper_position, monitor_paper_position
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    with Session() as db:
        open_paper_position(db, symbol="TEST", token="999", side="BUY", quantity=1,
            price=Decimal("100"), stop_loss=Decimal("99"), target=Decimal("102"),
            idempotency_key="paper-stop-test")
        result = monitor_paper_position(db, "999", Decimal("98.50"), datetime(2026, 12, 9, 4, 0, tzinfo=timezone.utc))
        assert result is not None
        assert result["exit_reason"] == "STOP_LOSS"
        assert db.query(Position).one().status == "CLOSED"
        assert db.query(TradeJournal).one().notes == "STOP_LOSS"


def test_sebi_fee_rate_matches_ten_rupees_per_crore():
    from decimal import Decimal
    from backend.app.services.charges import SEBI_RATE
    crore = Decimal("10000000")
    assert crore * SEBI_RATE == Decimal("10")


def test_instrument_master_normalizes_nse_cash_segment():
    from backend.app.services.instrument_master import normalize_nse_equities
    rows = normalize_nse_equities([
        {"exch_seg":"nse_cm","symbol":"SBIN-EQ","token":"3045","name":"SBIN",
         "instrumenttype":"","lotsize":"1","tick_size":"5.000000"},
        {"exch_seg":"nfo","symbol":"NIFTY26DEC-FUT","token":"999","instrumenttype":"FUT"},
    ])
    assert len(rows) == 1
    assert rows[0]["exchange"] == "NSE"
    assert rows[0]["symbol"] == "SBIN"
    assert rows[0]["symbol_token"] == "3045"
    assert rows[0]["tick_size"] == 0.05

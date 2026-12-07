# Architecture

## Backend

```text
backend/
  app/
    api/routes/       # FastAPI endpoints; request/response handling only
    core/             # Settings, logging, security primitives
    models/           # SQLAlchemy persistence models
    repositories/     # Database access
    services/
      market_data/    # Broker/provider adapters and candle normalization
      indicators/     # RSI, EMA, VWAP, MACD, ATR, volume metrics
      scanner/        # Eligibility, signal rules, candidate selection
      ranking/        # Configurable deterministic 100-point score
      risk/           # Capital, quantity, loss, liquidity and R:R checks
      execution/      # Manual/paper order workflows; live adapter gated
    main.py
```

## Frontend

```text
frontend/
  index.html
  static/
    css/
    js/
      models/
      services/
      viewmodels/
      views/
      controllers/
```

The current starter uses one small entry module. As features are introduced, code will move into the folders above without replacing the vanilla JavaScript stack.

## Core boundaries

1. Broker adapters return normalized market/order data; they do not make strategy decisions.
2. Indicator services calculate values deterministically from validated OHLCV data.
3. Scanner rules generate candidates; ranking orders valid candidates but never forces a fixed count.
4. Risk service is the final authority for quantity and order eligibility.
5. Execution service must revalidate risk and duplicate-order constraints immediately before any order submission.
6. API routes orchestrate services and serialize results; they do not contain trading logic.
7. Persist all decisions needed to audit a scan, signal, order, position, and exit.

## Safety invariants

- Auto trading is OFF by default.
- Broker connectivity does not imply permission to trade.
- No order can bypass the risk service.
- Daily loss limit, maximum capital, per-trade risk and simultaneous-position limits are hard constraints.
- Paper trading and manual execution are implemented and tested before live automation.
